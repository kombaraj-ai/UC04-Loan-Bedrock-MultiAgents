variable "name_prefix" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "embedding_model_id" {
  type = string
}

variable "vector_store_type" {
  type = string
}

variable "kb_service_role_arn" {
  type = string
}

variable "kb_service_role_id" {
  type = string
}

variable "policy_docs_bucket_arn" {
  type = string
}

variable "policy_docs_bucket_name" {
  type = string
}

variable "log_retention_days" {
  type = number
}

# --- S3 Vectors inputs (only used when vector_store_type == "S3_VECTORS") ---
variable "s3vectors_vector_bucket_arn" {
  type    = string
  default = null
}

variable "s3vectors_index_arn" {
  type    = string
  default = null
}

variable "s3vectors_index_name" {
  type    = string
  default = null
}

# --- OpenSearch Serverless inputs (only used when vector_store_type == "OPENSEARCH_SERVERLESS") ---
variable "opensearch_collection_arn" {
  type    = string
  default = null
}

variable "opensearch_index_name" {
  type    = string
  default = null
}

variable "opensearch_vector_field_name" {
  type    = string
  default = null
}

variable "opensearch_text_field_name" {
  type    = string
  default = null
}

variable "opensearch_metadata_field_name" {
  type    = string
  default = null
}

variable "tags" {
  type    = map(string)
  default = {}
}
