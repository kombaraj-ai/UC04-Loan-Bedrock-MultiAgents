terraform {
  required_version = ">= 1.15.7"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.27.0, < 7.0.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = ">= 2.4.0"
    }
    random = {
      source  = "hashicorp/random"
      version = ">= 3.6.0"
    }
    opensearch = {
      source  = "opensearch-project/opensearch"
      version = ">= 2.2.0"
    }
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = local.common_tags
  }
}

# Only exercised when var.vector_store_type == "OPENSEARCH_SERVERLESS". The
# endpoint is unknown until the collection is created (module.vectorstore_opensearch),
# which Terraform resolves as an apply-time provider configuration - no resources
# reference this provider when S3 Vectors is selected, so it stays inert.
provider "opensearch" {
  url               = local.opensearch_endpoint
  healthcheck       = false
  aws_region        = var.aws_region
  sign_aws_requests = true
}

data "aws_caller_identity" "current" {}
data "aws_region" "current" {}
