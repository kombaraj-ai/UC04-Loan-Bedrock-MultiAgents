# Fill these in with the outputs from `terraform/bootstrap` after running it once.
# Usage: terraform init -backend-config=environments/prod.backend.hcl
bucket         = "smartloan-tfstate-XXXXXXXX"
key            = "prod/smartloan.tfstate"
region         = "us-east-1"
dynamodb_table = "smartloan-tfstate-lock"
