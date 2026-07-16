output "storage_type" {
  value = "S3_VECTORS"
}

output "vector_bucket_name" {
  value = aws_s3vectors_vector_bucket.kb.vector_bucket_name
}

output "vector_bucket_arn" {
  value = aws_s3vectors_vector_bucket.kb.vector_bucket_arn
}

output "index_name" {
  value = aws_s3vectors_index.kb.index_name
}

output "index_arn" {
  value = aws_s3vectors_index.kb.index_arn
}
