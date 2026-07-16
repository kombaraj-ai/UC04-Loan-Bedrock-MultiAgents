# S3 Vectors backend for the Bedrock Knowledge Base - the cheapest serverless
# vector store option (no always-on compute, unlike OpenSearch Serverless).
#
# NOTE: aws_s3vectors_* resources landed in hashicorp/aws v6.24.0, and the
# S3_VECTORS storage_configuration branch of aws_bedrockagent_knowledge_base
# landed in v6.27.0 (see terraform/providers.tf version pin). This is recent
# provider surface - re-check field names against the provider docs for
# whatever version actually gets resolved (`terraform providers` /
# `terraform init` will report the resolved version) before first apply.

resource "aws_s3vectors_vector_bucket" "kb" {
  vector_bucket_name = "${var.name_prefix}-kb-vectors"

  encryption_configuration {
    sse_type = "AES256"
  }
}

resource "aws_s3vectors_index" "kb" {
  vector_bucket_name = aws_s3vectors_vector_bucket.kb.vector_bucket_name
  index_name         = "${var.name_prefix}-kb-index"
  data_type          = "float32"
  dimension          = var.embedding_dimension
  distance_metric    = "cosine"

  metadata_configuration {
    non_filterable_metadata_keys = ["AMAZON_BEDROCK_TEXT"]
  }
}
