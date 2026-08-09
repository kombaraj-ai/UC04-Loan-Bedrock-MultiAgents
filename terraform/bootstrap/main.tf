# One-time bootstrap: creates the S3 bucket used as the remote backend for
# the main `terraform/` root module. This module keeps its own local state
# (chicken-and-egg: the backend for the backend can't live in the backend it
# creates) and is applied exactly once per AWS account/region before
# `terraform init` is run in the main root module.
#
# State locking uses S3's native lockfile support (`use_lockfile = true` on
# the "s3" backend block, terraform/backend.tf) instead of a DynamoDB lock
# table - available since Terraform 1.10, so no separate lock table is
# provisioned here.
#
# Usage:
#   cd terraform/bootstrap
#   terraform init
#   terraform apply -var="project_name=smartloan"
#   # then copy the printed state_bucket value into ../environments/<env>.backend.hcl

terraform {
  required_version = ">= 1.15.7"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.27.0, < 7.0.0"
    }
    random = {
      source  = "hashicorp/random"
      version = ">= 3.6.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

variable "project_name" {
  type    = string
  default = "smartloan"
}

variable "aws_region" {
  type    = string
  default = "us-east-1"
}

resource "random_id" "suffix" {
  byte_length = 4
}

resource "aws_s3_bucket" "tf_state" {
  bucket = "${var.project_name}-tfstate-${random_id.suffix.hex}"

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_s3_bucket_versioning" "tf_state" {
  bucket = aws_s3_bucket.tf_state.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "tf_state" {
  bucket = aws_s3_bucket.tf_state.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "aws:kms"
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "tf_state" {
  bucket                  = aws_s3_bucket.tf_state.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

output "state_bucket" {
  value = aws_s3_bucket.tf_state.bucket
}
