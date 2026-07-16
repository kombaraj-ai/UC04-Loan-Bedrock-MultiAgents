variable "project_name" {
  description = "Short project prefix used in resource names."
  type        = string
  default     = "smartloan"
}

variable "environment" {
  description = "Deployment environment name (dev, staging, prod)."
  type        = string
  default     = "dev"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be one of: dev, staging, prod."
  }
}

variable "aws_region" {
  description = "AWS region to deploy into. Must have Bedrock Agents, the chosen foundation model, and (if selected) OpenSearch Serverless / S3 Vectors available."
  type        = string
  default     = "us-east-1"
}

variable "vector_store_type" {
  description = "Vector store backend for the Bedrock Knowledge Base."
  type        = string
  default     = "S3_VECTORS"

  validation {
    condition     = contains(["S3_VECTORS", "OPENSEARCH_SERVERLESS"], var.vector_store_type)
    error_message = "vector_store_type must be either S3_VECTORS or OPENSEARCH_SERVERLESS."
  }
}

variable "foundation_model_id" {
  description = "Bedrock foundation model ID (or cross-region inference profile ID) used by every agent. Defaults to the Amazon Nova Lite inference profile. Swappable later to a Claude model ID - left unconstrained intentionally."
  type        = string
  default     = "us.amazon.nova-lite-v1:0"
}

variable "embedding_model_id" {
  description = "Bedrock embedding model ID used by the Knowledge Base."
  type        = string
  default     = "amazon.titan-embed-text-v2:0"
}

variable "embedding_dimension" {
  description = "Vector dimension produced by the embedding model (Titan Embed v2 supports 256/512/1024)."
  type        = number
  default     = 1024
}

variable "alert_email" {
  description = "Email address subscribed to the operational SNS alert topic. Leave blank to skip the subscription."
  type        = string
  default     = ""
}

variable "cognito_callback_urls" {
  description = "Allowed OAuth callback URLs for the Cognito hosted UI (loan-officer console). Include at least one even in API-only test setups."
  type        = list(string)
  default     = ["https://localhost:3000/callback"]
}

variable "log_retention_days" {
  description = "CloudWatch Logs retention for Lambda / agent invocation logs."
  type        = number
  default     = 30
}

variable "tags" {
  description = "Additional tags merged into every resource's default tags."
  type        = map(string)
  default     = {}
}

locals {
  name_prefix = "${var.project_name}-${var.environment}"

  common_tags = merge(
    {
      Project     = var.project_name
      Environment = var.environment
      ManagedBy   = "terraform"
    },
    var.tags
  )

  opensearch_endpoint = var.vector_store_type == "OPENSEARCH_SERVERLESS" ? try(module.vectorstore_opensearch[0].collection_endpoint, "") : ""
}
