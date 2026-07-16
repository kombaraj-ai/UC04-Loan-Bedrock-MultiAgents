output "api_endpoint" {
  value = aws_apigatewayv2_stage.default.invoke_url
}

output "http_api_id" {
  value = aws_apigatewayv2_api.this.id
}

output "api_submit_function_name" {
  value = aws_lambda_function.api_submit.function_name
}

output "api_status_function_name" {
  value = aws_lambda_function.api_status.function_name
}

output "user_pool_id" {
  value = aws_cognito_user_pool.this.id
}

output "user_pool_domain" {
  value = aws_cognito_user_pool_domain.this.domain
}

output "web_client_id" {
  value = aws_cognito_user_pool_client.web.id
}

output "service_client_id" {
  value = aws_cognito_user_pool_client.service.id
}

output "service_client_secret" {
  value     = aws_cognito_user_pool_client.service.client_secret
  sensitive = true
}
