# Single Bedrock Knowledge Base resource whose storage_configuration is built
# conditionally from whichever vector-store module the root module activated
# (S3 Vectors or OpenSearch Serverless) - no duplication of the KB resource
# itself between the two backends.

resource "aws_bedrockagent_knowledge_base" "this" {
  name     = "${var.name_prefix}-lending-policy-kb"
  role_arn = var.kb_service_role_arn

  knowledge_base_configuration {
    type = "VECTOR"
    vector_knowledge_base_configuration {
      embedding_model_arn = "arn:aws:bedrock:${var.aws_region}::foundation-model/${var.embedding_model_id}"
    }
  }

  storage_configuration {
    type = var.vector_store_type

    dynamic "s3_vectors_configuration" {
      for_each = var.vector_store_type == "S3_VECTORS" ? [1] : []
      content {
        vector_bucket_arn = var.s3vectors_vector_bucket_arn
        index_name        = var.s3vectors_index_name
      }
    }

    dynamic "opensearch_serverless_configuration" {
      for_each = var.vector_store_type == "OPENSEARCH_SERVERLESS" ? [1] : []
      content {
        collection_arn    = var.opensearch_collection_arn
        vector_index_name = var.opensearch_index_name

        field_mapping {
          vector_field   = var.opensearch_vector_field_name
          text_field     = var.opensearch_text_field_name
          metadata_field = var.opensearch_metadata_field_name
        }
      }
    }
  }

  tags = var.tags
}

resource "aws_bedrockagent_data_source" "policy_docs" {
  name              = "${var.name_prefix}-policy-docs"
  knowledge_base_id = aws_bedrockagent_knowledge_base.this.id

  data_source_configuration {
    type = "S3"
    s3_configuration {
      bucket_arn = var.policy_docs_bucket_arn
    }
  }

  vector_ingestion_configuration {
    chunking_configuration {
      chunking_strategy = "FIXED_SIZE"
      fixed_size_chunking_configuration {
        max_tokens         = 512
        overlap_percentage = 20
      }
    }
  }
}

# Vector-store-specific data-plane permissions for the KB role. Attached here
# (rather than in modules/iam) since it needs the concrete vector-store ARNs,
# which aren't known until the active vectorstore-* module has been applied.
resource "aws_iam_role_policy" "kb_vector_store_access" {
  name = "${var.name_prefix}-kb-vectorstore-access"
  role = var.kb_service_role_id

  policy = var.vector_store_type == "S3_VECTORS" ? jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "s3vectors:GetVectors", "s3vectors:PutVectors", "s3vectors:QueryVectors",
        "s3vectors:GetIndex", "s3vectors:ListVectors"
      ]
      Resource = [var.s3vectors_vector_bucket_arn, var.s3vectors_index_arn]
    }]
    }) : jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["aoss:APIAccessAll"]
      Resource = [var.opensearch_collection_arn]
    }]
  })
}

# ---------------------------------------------------------------------------
# Auto-sync: EventBridge rule (policy-docs bucket already emits S3 events,
# see modules/storage) -> Lambda -> Bedrock StartIngestionJob.
# ---------------------------------------------------------------------------
data "archive_file" "autosync_lambda" {
  type        = "zip"
  source_dir  = "${path.module}/../../../lambda_src/kb_autosync"
  output_path = "${path.module}/build/kb_autosync.zip"
}

resource "aws_iam_role" "autosync_lambda" {
  name = "${var.name_prefix}-kb-autosync-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })

  tags = var.tags
}

resource "aws_iam_role_policy_attachment" "autosync_lambda_basic" {
  role       = aws_iam_role.autosync_lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "autosync_lambda_bedrock" {
  name = "${var.name_prefix}-kb-autosync-bedrock"
  role = aws_iam_role.autosync_lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["bedrock:StartIngestionJob"]
      Resource = [aws_bedrockagent_knowledge_base.this.arn]
    }]
  })
}

resource "aws_lambda_function" "autosync" {
  function_name    = "${var.name_prefix}-kb-autosync"
  role             = aws_iam_role.autosync_lambda.arn
  handler          = "handler.lambda_handler"
  runtime          = "python3.12"
  timeout          = 30
  filename         = data.archive_file.autosync_lambda.output_path
  source_code_hash = data.archive_file.autosync_lambda.output_base64sha256

  environment {
    variables = {
      KNOWLEDGE_BASE_ID = aws_bedrockagent_knowledge_base.this.id
      DATA_SOURCE_ID    = aws_bedrockagent_data_source.policy_docs.data_source_id
    }
  }

  tags = var.tags
}

resource "aws_cloudwatch_log_group" "autosync" {
  name              = "/aws/lambda/${aws_lambda_function.autosync.function_name}"
  retention_in_days = var.log_retention_days
  tags              = var.tags
}

resource "aws_cloudwatch_event_rule" "policy_docs_uploaded" {
  name = "${var.name_prefix}-kb-policy-doc-upload"

  event_pattern = jsonencode({
    source      = ["aws.s3"]
    detail-type = ["Object Created"]
    detail = {
      bucket = { name = [var.policy_docs_bucket_name] }
    }
  })

  tags = var.tags
}

resource "aws_cloudwatch_event_target" "autosync" {
  rule      = aws_cloudwatch_event_rule.policy_docs_uploaded.name
  target_id = "kb-autosync-lambda"
  arn       = aws_lambda_function.autosync.arn
}

resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowEventBridgeInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.autosync.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.policy_docs_uploaded.arn
}
