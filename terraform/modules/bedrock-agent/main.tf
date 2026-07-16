# Reusable module: one Bedrock Agent + (optional) Action Group + (optional)
# Knowledge Base association + (optional) alias. Used both for the 5
# collaborator agents and for the supervisor (with agent_collaboration =
# "SUPERVISOR", no action group, create_alias = false - see terraform/main.tf
# for how the supervisor's alias and agent_collaborator associations are
# sequenced at the root level).
#
# NOTE: the function_schema block shape below (member_functions / parameters
# with map_block_key) reflects the terraform-provider-aws SDK's usual pattern
# for representing a map-of-objects as repeated blocks. This is genuinely new
# provider surface - verify field names against the resolved provider version
# docs before first apply (see terraform/providers.tf for the version pin).

resource "aws_iam_role" "agent" {
  name = "${var.name_prefix}-${var.name}-agent-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "bedrock.amazonaws.com" }
      Action    = "sts:AssumeRole"
      Condition = {
        StringEquals = { "aws:SourceAccount" = var.aws_account_id }
        ArnLike      = { "aws:SourceArn" = "arn:aws:bedrock:${var.aws_region}:${var.aws_account_id}:agent/*" }
      }
    }]
  })

  tags = var.tags
}

# Broad-but-InvokeModel-only grant covering both bare foundation-model IDs
# (e.g. a future Claude swap) and cross-region inference profiles (Nova Lite
# requires the latter - it rejects on-demand invocation by bare model ID).
resource "aws_iam_role_policy" "invoke_model" {
  name = "${var.name_prefix}-${var.name}-invoke-model"
  role = aws_iam_role.agent.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"]
      Resource = [
        "arn:aws:bedrock:*::foundation-model/*",
        "arn:aws:bedrock:${var.aws_region}:${var.aws_account_id}:inference-profile/*"
      ]
    }]
  })
}

resource "aws_iam_role_policy" "knowledge_base_retrieve" {
  count = var.knowledge_base_arn != null ? 1 : 0
  name  = "${var.name_prefix}-${var.name}-kb-retrieve"
  role  = aws_iam_role.agent.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["bedrock:Retrieve", "bedrock:RetrieveAndGenerate"]
      Resource = [var.knowledge_base_arn]
    }]
  })
}

resource "aws_iam_role_policy" "invoke_collaborators" {
  count = length(var.collaborator_agent_alias_arns) > 0 ? 1 : 0
  name  = "${var.name_prefix}-${var.name}-invoke-collaborators"
  role  = aws_iam_role.agent.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["bedrock:InvokeAgent"]
      Resource = var.collaborator_agent_alias_arns
    }]
  })
}

resource "aws_bedrockagent_agent" "this" {
  agent_name                  = "${var.name_prefix}-${var.name}"
  agent_resource_role_arn     = aws_iam_role.agent.arn
  foundation_model            = var.foundation_model_id
  instruction                 = var.instruction
  agent_collaboration         = var.agent_collaboration
  prepare_agent               = var.prepare_agent
  idle_session_ttl_in_seconds = var.idle_session_ttl_seconds

  dynamic "guardrail_configuration" {
    for_each = var.guardrail_id != null ? [1] : []
    content {
      guardrail_identifier = var.guardrail_id
      guardrail_version    = var.guardrail_version
    }
  }

  tags = var.tags
}

resource "aws_bedrockagent_agent_action_group" "this" {
  count = var.action_group_type != null ? 1 : 0

  action_group_name = var.action_group_name
  agent_id          = aws_bedrockagent_agent.this.id
  agent_version     = "DRAFT"

  action_group_executor {
    lambda = var.lambda_arn
  }

  dynamic "function_schema" {
    for_each = var.action_group_type == "FUNCTION" ? [1] : []
    content {
      member_functions {
        dynamic "functions" {
          for_each = var.functions
          content {
            name        = functions.value.name
            description = functions.value.description

            dynamic "parameters" {
              for_each = functions.value.parameters
              content {
                map_block_key = parameters.value.name
                type          = parameters.value.type
                description   = parameters.value.description
                required      = parameters.value.required
              }
            }
          }
        }
      }
    }
  }

  dynamic "api_schema" {
    for_each = var.action_group_type == "OPENAPI" ? [1] : []
    content {
      payload = var.openapi_schema_json
    }
  }
}

resource "aws_bedrockagent_agent_knowledge_base_association" "this" {
  count = var.knowledge_base_id != null ? 1 : 0

  agent_id             = aws_bedrockagent_agent.this.id
  agent_version        = "DRAFT"
  knowledge_base_id    = var.knowledge_base_id
  description          = var.knowledge_base_description
  knowledge_base_state = "ENABLED"
}

resource "aws_lambda_permission" "invoke_from_bedrock" {
  count = var.lambda_arn != null ? 1 : 0

  statement_id  = "AllowBedrockInvoke-${var.name}"
  action        = "lambda:InvokeFunction"
  function_name = var.lambda_function_name
  principal     = "bedrock.amazonaws.com"
  source_arn    = aws_bedrockagent_agent.this.agent_arn
}

resource "aws_bedrockagent_agent_alias" "this" {
  count = var.create_alias ? 1 : 0

  agent_alias_name = var.alias_name
  agent_id         = aws_bedrockagent_agent.this.id
  tags             = var.tags

  depends_on = [
    aws_bedrockagent_agent_action_group.this,
    aws_bedrockagent_agent_knowledge_base_association.this,
  ]
}
