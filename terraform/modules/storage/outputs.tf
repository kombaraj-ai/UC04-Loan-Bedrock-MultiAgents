output "applicant_docs_bucket_name" {
  value = aws_s3_bucket.applicant_docs.bucket
}

output "applicant_docs_bucket_arn" {
  value = aws_s3_bucket.applicant_docs.arn
}

output "policy_docs_bucket_name" {
  value = aws_s3_bucket.policy_docs.bucket
}

output "policy_docs_bucket_arn" {
  value = aws_s3_bucket.policy_docs.arn
}

output "kms_key_arn" {
  value = aws_kms_key.data.arn
}

output "kms_key_id" {
  value = aws_kms_key.data.key_id
}
