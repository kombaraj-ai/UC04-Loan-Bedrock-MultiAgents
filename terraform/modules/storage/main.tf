# S3 buckets + a shared CMK for encrypting applicant PII at rest (bank
# statements, tax IDs) and the lending-policy corpus feeding the Knowledge Base.

resource "aws_kms_key" "data" {
  description             = "${var.name_prefix} - S3/DynamoDB encryption key (applicant PII, lending data)"
  deletion_window_in_days = 30
  enable_key_rotation     = true
  tags                    = var.tags
}

resource "aws_kms_alias" "data" {
  name          = "alias/${var.name_prefix}-data"
  target_key_id = aws_kms_key.data.key_id
}

# ---------------------------------------------------------------------------
# Applicant source documents (uploaded bank statements, tax returns, etc.)
# ---------------------------------------------------------------------------
resource "aws_s3_bucket" "applicant_docs" {
  bucket = "${var.name_prefix}-applicant-docs"
  tags   = var.tags
}

resource "aws_s3_bucket_versioning" "applicant_docs" {
  bucket = aws_s3_bucket.applicant_docs.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "applicant_docs" {
  bucket = aws_s3_bucket.applicant_docs.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.data.arn
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "applicant_docs" {
  bucket                  = aws_s3_bucket.applicant_docs.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_lifecycle_configuration" "applicant_docs" {
  bucket = aws_s3_bucket.applicant_docs.id

  rule {
    id     = "expire-noncurrent-versions"
    status = "Enabled"

    noncurrent_version_expiration {
      noncurrent_days = 365
    }
  }
}

# ---------------------------------------------------------------------------
# Lending policy / guideline corpus (Knowledge Base source, auto-synced)
# ---------------------------------------------------------------------------
resource "aws_s3_bucket" "policy_docs" {
  bucket = "${var.name_prefix}-policy-docs"
  tags   = var.tags
}

resource "aws_s3_bucket_versioning" "policy_docs" {
  bucket = aws_s3_bucket.policy_docs.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "policy_docs" {
  bucket = aws_s3_bucket.policy_docs.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.data.arn
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "policy_docs" {
  bucket                  = aws_s3_bucket.policy_docs.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# EventBridge notifications so the KB auto-sync Lambda can react to new/updated policy docs.
resource "aws_s3_bucket_notification" "policy_docs" {
  bucket      = aws_s3_bucket.policy_docs.id
  eventbridge = true
}
