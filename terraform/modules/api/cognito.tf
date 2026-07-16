# Cognito User Pool secures the public API. A "web" client supports human
# loan-officer login (authorization-code flow, hosted UI); a "service" client
# supports machine-to-machine calls (client-credentials flow) for automated
# testing / internal system integration - no authorization_type=NONE anywhere.

resource "aws_cognito_user_pool" "this" {
  name = "${var.name_prefix}-users"

  password_policy {
    minimum_length    = 12
    require_lowercase = true
    require_uppercase = true
    require_numbers   = true
    require_symbols   = true
  }

  auto_verified_attributes = ["email"]

  tags = var.tags
}

resource "aws_cognito_user_pool_domain" "this" {
  domain       = "${var.name_prefix}-auth-${data.aws_caller_identity.current.account_id}"
  user_pool_id = aws_cognito_user_pool.this.id
}

resource "aws_cognito_resource_server" "loan_api" {
  identifier   = "loan-api"
  name         = "Loan Application API"
  user_pool_id = aws_cognito_user_pool.this.id

  scope {
    scope_name        = "applications.readwrite"
    scope_description = "Submit and read loan applications"
  }
}

resource "aws_cognito_user_pool_client" "web" {
  name         = "${var.name_prefix}-web-client"
  user_pool_id = aws_cognito_user_pool.this.id

  generate_secret                      = false
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes                 = ["openid", "email", "profile"]
  callback_urls                        = var.cognito_callback_urls
  supported_identity_providers         = ["COGNITO"]

  explicit_auth_flows = ["ALLOW_USER_PASSWORD_AUTH", "ALLOW_REFRESH_TOKEN_AUTH"]
}

resource "aws_cognito_user_pool_client" "service" {
  name         = "${var.name_prefix}-service-client"
  user_pool_id = aws_cognito_user_pool.this.id

  generate_secret                      = true
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["client_credentials"]
  allowed_oauth_scopes                 = ["loan-api/applications.readwrite"]
  supported_identity_providers         = ["COGNITO"]

  depends_on = [aws_cognito_resource_server.loan_api]
}

data "aws_caller_identity" "current" {}
