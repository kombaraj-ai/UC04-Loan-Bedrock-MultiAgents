# Async orchestration: Step Functions decouples the public API from Bedrock's
# multi-agent invocation latency (a full 5-collaborator pass can exceed API
# Gateway's ~30s integration timeout). Bedrock's native multi-agent
# collaboration handles the actual supervisor -> collaborator fan-out inside
# a single invoke_agent call - this state machine does NOT re-implement that
# orchestration, it only wraps it for async durability + status tracking.

resource "aws_sns_topic" "decisions" {
  name = "${var.name_prefix}-loan-decisions"
  tags = var.tags
}

resource "aws_sns_topic_subscription" "alert_email" {
  count     = var.alert_email != "" ? 1 : 0
  topic_arn = aws_sns_topic.decisions.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

# ---------------------------------------------------------------------------
# agent_invoker Lambda
# ---------------------------------------------------------------------------
data "archive_file" "agent_invoker" {
  type        = "zip"
  source_dir  = "${path.module}/../../../lambda_src/agent_invoker"
  output_path = "${path.module}/build/agent_invoker.zip"
}

resource "aws_iam_role" "agent_invoker" {
  name = "${var.name_prefix}-agent-invoker-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })

  tags = var.tags
}

resource "aws_iam_role_policy_attachment" "agent_invoker_basic" {
  role       = aws_iam_role.agent_invoker.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy_attachment" "agent_invoker_xray" {
  role       = aws_iam_role.agent_invoker.name
  policy_arn = "arn:aws:iam::aws:policy/AWSXRayDaemonWriteAccess"
}

resource "aws_iam_role_policy" "agent_invoker_permissions" {
  name = "${var.name_prefix}-agent-invoker-permissions"
  role = aws_iam_role.agent_invoker.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["bedrock:InvokeAgent"]
        Resource = [var.supervisor_agent_arn, "${var.supervisor_agent_arn}/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["dynamodb:UpdateItem", "dynamodb:GetItem"]
        Resource = [var.loan_applications_table_arn]
      },
      {
        Effect   = "Allow"
        Action   = ["dynamodb:PutItem"]
        Resource = [var.audit_log_table_arn]
      }
    ]
  })
}

resource "aws_lambda_function" "agent_invoker" {
  function_name    = "${var.name_prefix}-agent-invoker"
  role             = aws_iam_role.agent_invoker.arn
  handler          = "handler.lambda_handler"
  runtime          = "python3.12"
  timeout          = 300
  memory_size      = 512
  filename         = data.archive_file.agent_invoker.output_path
  source_code_hash = data.archive_file.agent_invoker.output_base64sha256

  tracing_config {
    mode = "Active"
  }

  environment {
    variables = {
      SUPERVISOR_AGENT_ID       = var.supervisor_agent_id
      SUPERVISOR_AGENT_ALIAS_ID = var.supervisor_agent_alias_id
      APPLICATIONS_TABLE        = var.loan_applications_table_name
      AUDIT_TABLE               = var.audit_log_table_name
    }
  }

  tags = var.tags
}

resource "aws_cloudwatch_log_group" "agent_invoker" {
  name              = "/aws/lambda/${aws_lambda_function.agent_invoker.function_name}"
  retention_in_days = var.log_retention_days
  tags              = var.tags
}

# ---------------------------------------------------------------------------
# State machine
# ---------------------------------------------------------------------------
resource "aws_iam_role" "state_machine" {
  name = "${var.name_prefix}-loan-orchestration-sfn-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "states.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })

  tags = var.tags
}

resource "aws_iam_role_policy" "state_machine_permissions" {
  name = "${var.name_prefix}-sfn-permissions"
  role = aws_iam_role.state_machine.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["lambda:InvokeFunction"]
        Resource = [aws_lambda_function.agent_invoker.arn]
      },
      {
        Effect   = "Allow"
        Action   = ["dynamodb:UpdateItem"]
        Resource = [var.loan_applications_table_arn]
      },
      {
        Effect   = "Allow"
        Action   = ["sns:Publish"]
        Resource = [aws_sns_topic.decisions.arn]
      }
    ]
  })
}

resource "aws_cloudwatch_log_group" "state_machine" {
  name              = "/aws/vendedlogs/states/${var.name_prefix}-loan-orchestration"
  retention_in_days = var.log_retention_days
  tags              = var.tags
}

resource "aws_sfn_state_machine" "loan_orchestration" {
  name     = "${var.name_prefix}-loan-orchestration"
  role_arn = aws_iam_role.state_machine.arn

  logging_configuration {
    log_destination        = "${aws_cloudwatch_log_group.state_machine.arn}:*"
    include_execution_data = true
    level                  = "ALL"
  }

  definition = jsonencode({
    Comment = "Async loan application orchestration - invokes the Bedrock Supervisor Agent (native multi-agent collaboration handles the actual specialist fan-out) and persists the decision."
    StartAt = "InvokeSupervisorAgent"
    States = {
      InvokeSupervisorAgent = {
        Type     = "Task"
        Resource = aws_lambda_function.agent_invoker.arn
        Retry = [{
          ErrorEquals     = ["States.ALL"]
          IntervalSeconds = 5
          MaxAttempts     = 2
          BackoffRate     = 2.0
        }]
        Catch = [{
          ErrorEquals = ["States.ALL"]
          ResultPath  = "$.error"
          Next        = "MarkFailed"
        }]
        Next = "NotifyDecision"
      }
      NotifyDecision = {
        Type     = "Task"
        Resource = "arn:aws:states:::sns:publish"
        Parameters = {
          "TopicArn"  = aws_sns_topic.decisions.arn
          "Message.$" = "States.Format('Loan application {} decisioned: {}', $.applicationId, $.decision)"
        }
        End = true
      }
      MarkFailed = {
        Type     = "Task"
        Resource = "arn:aws:states:::dynamodb:updateItem"
        Parameters = {
          TableName = var.loan_applications_table_name
          Key = {
            applicationId = { "S.$" = "$.applicationId" }
          }
          UpdateExpression = "SET #s = :s, updatedAt = :u"
          ExpressionAttributeNames = {
            "#s" = "status"
          }
          ExpressionAttributeValues = {
            ":s" = { S = "FAILED" }
            ":u" = { "S.$" = "$$.State.EnteredTime" }
          }
        }
        End = true
      }
    }
  })

  tags = var.tags
}
