# The five Bedrock Action Group tool Lambdas, one per collaborator agent.
# aws_lambda_permission grants for Bedrock invocation are NOT created here -
# they're scoped per-owning-agent ARN in modules/bedrock-agent instead, since
# that's where the agent ARN is actually known.

locals {
  functions = {
    document_intake = {
      source_dir  = "${path.module}/../../../lambda_src/document_intake"
      handler     = "handler.lambda_handler"
      environment = { APPLICANT_DOCS_BUCKET = var.applicant_docs_bucket_name }
      timeout     = 60
    }
    kyb_verification = {
      source_dir  = "${path.module}/../../../lambda_src/kyb_verification"
      handler     = "handler.lambda_handler"
      environment = {}
      timeout     = 15
    }
    risk_underwriting = {
      source_dir  = "${path.module}/../../../lambda_src/risk_underwriting"
      handler     = "handler.lambda_handler"
      environment = {}
      timeout     = 15
    }
    compliance_aml = {
      source_dir  = "${path.module}/../../../lambda_src/compliance_aml"
      handler     = "handler.lambda_handler"
      environment = {}
      timeout     = 15
    }
    pricing_offer = {
      source_dir  = "${path.module}/../../../lambda_src/pricing_offer"
      handler     = "handler.lambda_handler"
      environment = {}
      timeout     = 15
    }
  }
}

data "archive_file" "this" {
  for_each    = local.functions
  type        = "zip"
  source_dir  = each.value.source_dir
  output_path = "${path.module}/build/${each.key}.zip"
}

resource "aws_iam_role" "this" {
  for_each = local.functions
  name     = "${var.name_prefix}-${replace(each.key, "_", "-")}-role"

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

resource "aws_iam_role_policy_attachment" "basic_execution" {
  for_each   = local.functions
  role       = aws_iam_role.this[each.key].name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# document_intake alone needs Textract + read access to the applicant docs bucket.
resource "aws_iam_role_policy" "document_intake_extra" {
  name = "${var.name_prefix}-document-intake-extra"
  role = aws_iam_role.this["document_intake"].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["textract:AnalyzeDocument"]
        Resource = "*"
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject"]
        Resource = ["${var.applicant_docs_bucket_arn}/*"]
      }
    ]
  })
}

resource "aws_lambda_function" "this" {
  for_each = local.functions

  function_name    = "${var.name_prefix}-${replace(each.key, "_", "-")}"
  role             = aws_iam_role.this[each.key].arn
  handler          = each.value.handler
  runtime          = "python3.12"
  timeout          = each.value.timeout
  filename         = data.archive_file.this[each.key].output_path
  source_code_hash = data.archive_file.this[each.key].output_base64sha256

  dynamic "environment" {
    for_each = length(each.value.environment) > 0 ? [each.value.environment] : []
    content {
      variables = environment.value
    }
  }

  tags = var.tags
}

resource "aws_cloudwatch_log_group" "this" {
  for_each          = local.functions
  name              = "/aws/lambda/${aws_lambda_function.this[each.key].function_name}"
  retention_in_days = var.log_retention_days
  tags              = var.tags
}
