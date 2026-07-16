project_name        = "smartloan"
environment         = "prod"
aws_region          = "us-east-1"
vector_store_type   = "S3_VECTORS"
foundation_model_id = "us.amazon.nova-lite-v1:0"
embedding_model_id  = "amazon.titan-embed-text-v2:0"
embedding_dimension = 1024
log_retention_days  = 90
alert_email         = "kombaraj@gmail.com"

cognito_callback_urls = [
  "https://loans.example.com/callback"
]

tags = {
  CostCenter = "smartloan-prod"
}
