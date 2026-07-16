# HTTP API Gateway + submit/status Lambdas, secured end-to-end by the Cognito
# JWT authorizer defined in cognito.tf.

# ---------------------------------------------------------------------------
# submit Lambda: POST /applications
# ---------------------------------------------------------------------------
data "archive_file" "api_submit" {
  type        = "zip"
  source_dir  = "${path.module}/../../../lambda_src/api_submit"
  output_path = "${path.module}/build/api_submit.zip"
}

resource "aws_iam_role" "api_submit" {
  name = "${var.name_prefix}-api-submit-role"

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

resource "aws_iam_role_policy_attachment" "api_submit_basic" {
  role       = aws_iam_role.api_submit.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy_attachment" "api_submit_xray" {
  role       = aws_iam_role.api_submit.name
  policy_arn = "arn:aws:iam::aws:policy/AWSXRayDaemonWriteAccess"
}

resource "aws_iam_role_policy" "api_submit_permissions" {
  name = "${var.name_prefix}-api-submit-permissions"
  role = aws_iam_role.api_submit.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["dynamodb:PutItem"]
        Resource = [var.loan_applications_table_arn]
      },
      {
        Effect   = "Allow"
        Action   = ["states:StartExecution"]
        Resource = [var.state_machine_arn]
      }
    ]
  })
}

resource "aws_lambda_function" "api_submit" {
  function_name    = "${var.name_prefix}-api-submit"
  role             = aws_iam_role.api_submit.arn
  handler          = "handler.lambda_handler"
  runtime          = "python3.12"
  timeout          = 10
  filename         = data.archive_file.api_submit.output_path
  source_code_hash = data.archive_file.api_submit.output_base64sha256

  tracing_config {
    mode = "Active"
  }

  environment {
    variables = {
      APPLICATIONS_TABLE = var.loan_applications_table_name
      STATE_MACHINE_ARN  = var.state_machine_arn
    }
  }

  tags = var.tags
}

resource "aws_cloudwatch_log_group" "api_submit" {
  name              = "/aws/lambda/${aws_lambda_function.api_submit.function_name}"
  retention_in_days = var.log_retention_days
  tags              = var.tags
}

# ---------------------------------------------------------------------------
# status Lambda: GET /applications/{id}
# ---------------------------------------------------------------------------
data "archive_file" "api_status" {
  type        = "zip"
  source_dir  = "${path.module}/../../../lambda_src/api_status"
  output_path = "${path.module}/build/api_status.zip"
}

resource "aws_iam_role" "api_status" {
  name = "${var.name_prefix}-api-status-role"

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

resource "aws_iam_role_policy_attachment" "api_status_basic" {
  role       = aws_iam_role.api_status.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy_attachment" "api_status_xray" {
  role       = aws_iam_role.api_status.name
  policy_arn = "arn:aws:iam::aws:policy/AWSXRayDaemonWriteAccess"
}

resource "aws_iam_role_policy" "api_status_permissions" {
  name = "${var.name_prefix}-api-status-permissions"
  role = aws_iam_role.api_status.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["dynamodb:GetItem"]
      Resource = [var.loan_applications_table_arn]
    }]
  })
}

resource "aws_lambda_function" "api_status" {
  function_name    = "${var.name_prefix}-api-status"
  role             = aws_iam_role.api_status.arn
  handler          = "handler.lambda_handler"
  runtime          = "python3.12"
  timeout          = 10
  filename         = data.archive_file.api_status.output_path
  source_code_hash = data.archive_file.api_status.output_base64sha256

  tracing_config {
    mode = "Active"
  }

  environment {
    variables = {
      APPLICATIONS_TABLE = var.loan_applications_table_name
    }
  }

  tags = var.tags
}

resource "aws_cloudwatch_log_group" "api_status" {
  name              = "/aws/lambda/${aws_lambda_function.api_status.function_name}"
  retention_in_days = var.log_retention_days
  tags              = var.tags
}

# ---------------------------------------------------------------------------
# HTTP API
# ---------------------------------------------------------------------------
resource "aws_apigatewayv2_api" "this" {
  name          = "${var.name_prefix}-loan-api"
  protocol_type = "HTTP"

  cors_configuration {
    allow_origins = var.cognito_callback_urls
    allow_methods = ["GET", "POST"]
    allow_headers = ["content-type", "authorization"]
  }

  tags = var.tags
}

resource "aws_apigatewayv2_authorizer" "cognito" {
  api_id           = aws_apigatewayv2_api.this.id
  authorizer_type  = "JWT"
  identity_sources = ["$request.header.Authorization"]
  name             = "${var.name_prefix}-cognito-authorizer"

  jwt_configuration {
    audience = [aws_cognito_user_pool_client.web.id, aws_cognito_user_pool_client.service.id]
    issuer   = "https://cognito-idp.${var.aws_region}.amazonaws.com/${aws_cognito_user_pool.this.id}"
  }
}

resource "aws_apigatewayv2_integration" "submit" {
  api_id                 = aws_apigatewayv2_api.this.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.api_submit.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_integration" "status" {
  api_id                 = aws_apigatewayv2_api.this.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.api_status.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "submit" {
  api_id             = aws_apigatewayv2_api.this.id
  route_key          = "POST /applications"
  target             = "integrations/${aws_apigatewayv2_integration.submit.id}"
  authorization_type = "JWT"
  authorizer_id      = aws_apigatewayv2_authorizer.cognito.id
}

resource "aws_apigatewayv2_route" "status" {
  api_id             = aws_apigatewayv2_api.this.id
  route_key          = "GET /applications/{id}"
  target             = "integrations/${aws_apigatewayv2_integration.status.id}"
  authorization_type = "JWT"
  authorizer_id      = aws_apigatewayv2_authorizer.cognito.id
}

resource "aws_cloudwatch_log_group" "api_access_logs" {
  name              = "/aws/apigateway/${var.name_prefix}-loan-api"
  retention_in_days = var.log_retention_days
  tags              = var.tags
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.this.id
  name        = "$default"
  auto_deploy = true

  default_route_settings {
    throttling_rate_limit  = 50
    throttling_burst_limit = 20
  }

  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.api_access_logs.arn
    format = jsonencode({
      requestId        = "$context.requestId"
      ip               = "$context.identity.sourceIp"
      requestTime      = "$context.requestTime"
      httpMethod       = "$context.httpMethod"
      routeKey         = "$context.routeKey"
      status           = "$context.status"
      integrationError = "$context.integrationErrorMessage"
    })
  }

  tags = var.tags
}

resource "aws_lambda_permission" "allow_apigw_submit" {
  statement_id  = "AllowAPIGatewayInvokeSubmit"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.api_submit.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.this.execution_arn}/*/*"
}

resource "aws_lambda_permission" "allow_apigw_status" {
  statement_id  = "AllowAPIGatewayInvokeStatus"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.api_status.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.this.execution_arn}/*/*"
}
