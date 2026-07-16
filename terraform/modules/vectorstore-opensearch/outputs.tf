output "storage_type" {
  value = "OPENSEARCH_SERVERLESS"
}

output "collection_arn" {
  value = aws_opensearchserverless_collection.kb.arn
}

output "collection_endpoint" {
  value = aws_opensearchserverless_collection.kb.collection_endpoint
}

output "index_name" {
  value = opensearch_index.kb.name
}

output "vector_field_name" {
  value = local.vector_field
}

output "text_field_name" {
  value = local.text_field
}

output "metadata_field_name" {
  value = local.metadata_field
}
