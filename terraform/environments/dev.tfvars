project_name        = "smartloan"
environment         = "dev"
aws_region          = "us-east-1"
vector_store_type   = "S3_VECTORS"
foundation_model_id = "us.amazon.nova-lite-v1:0"
embedding_model_id  = "amazon.titan-embed-text-v2:0"
embedding_dimension = 1024
log_retention_days  = 14
alert_email         = ""

cognito_callback_urls = [
  "https://localhost:3000/callback"
]

tags = {
  CostCenter = "smartloan-dev"
}
