# Service role assumed by the Bedrock Knowledge Base to read the policy-docs
# corpus and call the embedding model. Vector-store-specific permissions
# (S3 Vectors or OpenSearch Serverless data-plane access) are attached
# separately by modules/knowledge-base once the active vector store's ARNs
# are known, to avoid a circular module dependency.
resource "aws_iam_role" "kb_service_role" {
  name = "${var.name_prefix}-kb-service-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "bedrock.amazonaws.com" }
      Action    = "sts:AssumeRole"
      Condition = {
        StringEquals = { "aws:SourceAccount" = var.aws_account_id }
        ArnLike      = { "aws:SourceArn" = "arn:aws:bedrock:${var.aws_region}:${var.aws_account_id}:knowledge-base/*" }
      }
    }]
  })

  tags = var.tags
}

resource "aws_iam_role_policy" "kb_s3_access" {
  name = "${var.name_prefix}-kb-s3-access"
  role = aws_iam_role.kb_service_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:ListBucket"]
        Resource = [var.policy_docs_bucket_arn, "${var.policy_docs_bucket_arn}/*"]
      }
    ]
  })
}

resource "aws_iam_role_policy" "kb_embedding_model_access" {
  name = "${var.name_prefix}-kb-embedding-access"
  role = aws_iam_role.kb_service_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["bedrock:InvokeModel"]
        Resource = ["arn:aws:bedrock:${var.aws_region}::foundation-model/${var.embedding_model_id}"]
      }
    ]
  })
}
