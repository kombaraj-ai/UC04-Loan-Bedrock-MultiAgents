# Operational alarms + a single at-a-glance dashboard covering the async
# request path: API Gateway -> Step Functions -> agent_invoker Lambda.

resource "aws_cloudwatch_metric_alarm" "orchestration_failures" {
  alarm_name          = "${var.name_prefix}-orchestration-failures"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "ExecutionsFailed"
  namespace           = "AWS/States"
  period              = 300
  statistic           = "Sum"
  threshold           = 0
  alarm_description   = "One or more loan-orchestration Step Functions executions failed."
  alarm_actions       = [var.alarm_topic_arn]
  treat_missing_data  = "notBreaching"

  dimensions = {
    StateMachineArn = var.state_machine_arn
  }

  tags = var.tags
}

resource "aws_cloudwatch_metric_alarm" "agent_invoker_errors" {
  alarm_name          = "${var.name_prefix}-agent-invoker-errors"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "Errors"
  namespace           = "AWS/Lambda"
  period              = 300
  statistic           = "Sum"
  threshold           = 0
  alarm_description   = "The Bedrock Supervisor Agent invoker Lambda is erroring."
  alarm_actions       = [var.alarm_topic_arn]
  treat_missing_data  = "notBreaching"

  dimensions = {
    FunctionName = var.agent_invoker_function_name
  }

  tags = var.tags
}

resource "aws_cloudwatch_metric_alarm" "api_5xx" {
  alarm_name          = "${var.name_prefix}-api-5xx"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "5xx"
  namespace           = "AWS/ApiGateway"
  period              = 300
  statistic           = "Sum"
  threshold           = 5
  alarm_description   = "Elevated 5xx rate on the loan application HTTP API."
  alarm_actions       = [var.alarm_topic_arn]
  treat_missing_data  = "notBreaching"

  dimensions = {
    ApiId = var.http_api_id
  }

  tags = var.tags
}

resource "aws_cloudwatch_dashboard" "this" {
  dashboard_name = "${var.name_prefix}-overview"

  dashboard_body = jsonencode({
    widgets = [
      {
        type   = "metric"
        x      = 0
        y      = 0
        width  = 12
        height = 6
        properties = {
          title  = "Step Functions - Loan Orchestration"
          region = var.aws_region
          metrics = [
            ["AWS/States", "ExecutionsSucceeded", "StateMachineArn", var.state_machine_arn],
            ["AWS/States", "ExecutionsFailed", "StateMachineArn", var.state_machine_arn],
            ["AWS/States", "ExecutionTime", "StateMachineArn", var.state_machine_arn]
          ]
          view = "timeSeries"
        }
      },
      {
        type   = "metric"
        x      = 12
        y      = 0
        width  = 12
        height = 6
        properties = {
          title  = "Agent Invoker Lambda"
          region = var.aws_region
          metrics = [
            ["AWS/Lambda", "Invocations", "FunctionName", var.agent_invoker_function_name],
            ["AWS/Lambda", "Errors", "FunctionName", var.agent_invoker_function_name],
            ["AWS/Lambda", "Duration", "FunctionName", var.agent_invoker_function_name]
          ]
          view = "timeSeries"
        }
      },
      {
        type   = "metric"
        x      = 0
        y      = 6
        width  = 12
        height = 6
        properties = {
          title  = "API Submit / Status Lambdas"
          region = var.aws_region
          metrics = [
            ["AWS/Lambda", "Invocations", "FunctionName", var.api_submit_function_name],
            ["AWS/Lambda", "Invocations", "FunctionName", var.api_status_function_name],
            ["AWS/Lambda", "Errors", "FunctionName", var.api_submit_function_name],
            ["AWS/Lambda", "Errors", "FunctionName", var.api_status_function_name]
          ]
          view = "timeSeries"
        }
      },
      {
        type   = "metric"
        x      = 12
        y      = 6
        width  = 12
        height = 6
        properties = {
          title  = "HTTP API"
          region = var.aws_region
          metrics = [
            ["AWS/ApiGateway", "Count", "ApiId", var.http_api_id],
            ["AWS/ApiGateway", "4xx", "ApiId", var.http_api_id],
            ["AWS/ApiGateway", "5xx", "ApiId", var.http_api_id]
          ]
          view = "timeSeries"
        }
      }
    ]
  })
}
