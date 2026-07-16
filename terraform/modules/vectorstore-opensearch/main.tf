# OpenSearch Serverless (VECTORSEARCH) backend for the Bedrock Knowledge Base.
#
# The native hashicorp/aws provider can create the collection and its security/
# access policies, but NOT the vector index itself (no k-NN field mapping
# resource exists in that provider). The community opensearch-project/opensearch
# provider's `opensearch_index` resource fills that gap - this is the same
# pattern AWS's own reference module (aws-ia/terraform-aws-opensearch-serverless)
# uses. Its provider block (terraform/providers.tf) is configured with the
# collection endpoint computed here, resolved as an apply-time provider value.

locals {
  collection_name = "${var.name_prefix}-kb-vectors"
  index_name      = "${var.name_prefix}-kb-index"
  vector_field    = "bedrock-knowledge-base-default-vector"
  text_field      = "AMAZON_BEDROCK_TEXT_CHUNK"
  metadata_field  = "AMAZON_BEDROCK_METADATA"
  data_principals = distinct(concat([var.kb_service_role_arn], var.additional_data_access_principals))
}

resource "aws_opensearchserverless_security_policy" "encryption" {
  name = "${var.name_prefix}-kb-enc"
  type = "encryption"

  policy = jsonencode({
    Rules = [
      {
        ResourceType = "collection"
        Resource     = ["collection/${local.collection_name}"]
      }
    ]
    AWSOwnedKey = true
  })
}

resource "aws_opensearchserverless_security_policy" "network" {
  name = "${var.name_prefix}-kb-net"
  type = "network"

  policy = jsonencode([
    {
      Description = "Public access for Bedrock KB + Terraform-managed index creation"
      Rules = [
        {
          ResourceType = "collection"
          Resource     = ["collection/${local.collection_name}"]
        },
        {
          ResourceType = "dashboard"
          Resource     = ["collection/${local.collection_name}"]
        }
      ]
      AllowFromPublic = true
    }
  ])
}

resource "aws_opensearchserverless_collection" "kb" {
  name = local.collection_name
  type = "VECTORSEARCH"

  tags = var.tags

  depends_on = [
    aws_opensearchserverless_security_policy.encryption,
    aws_opensearchserverless_security_policy.network,
  ]
}

resource "aws_opensearchserverless_access_policy" "data" {
  name = "${var.name_prefix}-kb-data"
  type = "data"

  policy = jsonencode([
    {
      Rules = [
        {
          ResourceType = "collection"
          Resource     = ["collection/${local.collection_name}"]
          Permission   = ["aoss:CreateCollectionItems", "aoss:DescribeCollectionItems", "aoss:UpdateCollectionItems"]
        },
        {
          ResourceType = "index"
          Resource     = ["index/${local.collection_name}/*"]
          Permission = [
            "aoss:CreateIndex", "aoss:DescribeIndex", "aoss:UpdateIndex", "aoss:DeleteIndex",
            "aoss:ReadDocument", "aoss:WriteDocument"
          ]
        }
      ]
      Principal = local.data_principals
    }
  ])
}

# The actual vector index + k-NN field mapping. Created via the community
# opensearch provider once the collection is reachable and the data access
# policy grants the apply-time identity permission to create it.
resource "opensearch_index" "kb" {
  name               = local.index_name
  number_of_shards   = 2
  number_of_replicas = 0

  mappings = jsonencode({
    properties = {
      (local.vector_field) = {
        type      = "knn_vector"
        dimension = var.embedding_dimension
        method = {
          name       = "hnsw"
          engine     = "faiss"
          space_type = "l2"
        }
      }
      (local.text_field)     = { type = "text" }
      (local.metadata_field) = { type = "text", index = false }
    }
  })

  index_knn = true

  depends_on = [aws_opensearchserverless_access_policy.data]
}
