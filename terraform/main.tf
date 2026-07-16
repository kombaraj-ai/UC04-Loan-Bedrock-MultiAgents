# Root module - wires together modules/* per terraform/README.md build order:
# storage -> dynamodb -> vector store (per var.vector_store_type) -> knowledge-base
# -> guardrails -> lambda-functions -> bedrock-agent (x5 collaborators + supervisor)
# -> agent collaborators -> step-functions -> api -> observability

module "storage" {
  source      = "./modules/storage"
  name_prefix = local.name_prefix
  tags        = local.common_tags
}

module "dynamodb" {
  source      = "./modules/dynamodb"
  name_prefix = local.name_prefix
  kms_key_arn = module.storage.kms_key_arn
  tags        = local.common_tags
}

module "iam" {
  source                 = "./modules/iam"
  name_prefix            = local.name_prefix
  aws_region             = var.aws_region
  aws_account_id         = data.aws_caller_identity.current.account_id
  policy_docs_bucket_arn = module.storage.policy_docs_bucket_arn
  embedding_model_id     = var.embedding_model_id
  tags                   = local.common_tags
}

module "vectorstore_s3vectors" {
  count               = var.vector_store_type == "S3_VECTORS" ? 1 : 0
  source              = "./modules/vectorstore-s3vectors"
  name_prefix         = local.name_prefix
  embedding_dimension = var.embedding_dimension
  tags                = local.common_tags
}

module "vectorstore_opensearch" {
  count               = var.vector_store_type == "OPENSEARCH_SERVERLESS" ? 1 : 0
  source              = "./modules/vectorstore-opensearch"
  name_prefix         = local.name_prefix
  embedding_dimension = var.embedding_dimension
  kb_service_role_arn = module.iam.kb_service_role_arn

  # Grants the identity running `terraform apply` data-plane access so the
  # opensearch provider can create the vector index in the same apply.
  additional_data_access_principals = [data.aws_caller_identity.current.arn]

  tags = local.common_tags
}

module "guardrails" {
  source      = "./modules/guardrails"
  name_prefix = local.name_prefix
  tags        = local.common_tags
}

module "knowledge_base" {
  source = "./modules/knowledge-base"

  name_prefix             = local.name_prefix
  aws_region              = var.aws_region
  embedding_model_id      = var.embedding_model_id
  vector_store_type       = var.vector_store_type
  kb_service_role_arn     = module.iam.kb_service_role_arn
  kb_service_role_id      = module.iam.kb_service_role_id
  policy_docs_bucket_arn  = module.storage.policy_docs_bucket_arn
  policy_docs_bucket_name = module.storage.policy_docs_bucket_name
  log_retention_days      = var.log_retention_days

  s3vectors_vector_bucket_arn = try(module.vectorstore_s3vectors[0].vector_bucket_arn, null)
  s3vectors_index_arn         = try(module.vectorstore_s3vectors[0].index_arn, null)
  s3vectors_index_name        = try(module.vectorstore_s3vectors[0].index_name, null)

  opensearch_collection_arn      = try(module.vectorstore_opensearch[0].collection_arn, null)
  opensearch_index_name          = try(module.vectorstore_opensearch[0].index_name, null)
  opensearch_vector_field_name   = try(module.vectorstore_opensearch[0].vector_field_name, null)
  opensearch_text_field_name     = try(module.vectorstore_opensearch[0].text_field_name, null)
  opensearch_metadata_field_name = try(module.vectorstore_opensearch[0].metadata_field_name, null)

  tags = local.common_tags
}

module "lambda_functions" {
  source = "./modules/lambda-functions"

  name_prefix                = local.name_prefix
  applicant_docs_bucket_name = module.storage.applicant_docs_bucket_name
  applicant_docs_bucket_arn  = module.storage.applicant_docs_bucket_arn
  log_retention_days         = var.log_retention_days
  tags                       = local.common_tags
}

# =============================================================================
# Collaborator agents (5) - three Function Schema, two OpenAPI Schema.
# =============================================================================

module "agent_document_intake" {
  source = "./modules/bedrock-agent"

  name                 = "document-intake"
  name_prefix          = local.name_prefix
  aws_region           = var.aws_region
  aws_account_id       = data.aws_caller_identity.current.account_id
  foundation_model_id  = var.foundation_model_id
  action_group_name    = "document-intake-tools"
  action_group_type    = "FUNCTION"
  lambda_arn           = module.lambda_functions.function_arns["document_intake"]
  lambda_function_name = module.lambda_functions.function_names["document_intake"]

  instruction = <<-EOT
    You are the Document Intake & OCR specialist for a small-business loan
    underwriting pipeline. Given the S3 key of an applicant's uploaded bank
    statement or tax return, use the extract_financial_document tool to pull
    structured financial fields via OCR. Return only the extracted fields -
    do not make lending decisions or risk assessments.
  EOT

  functions = [
    {
      name        = "extract_financial_document"
      description = "Extracts structured key/value financial fields from an applicant-uploaded document in S3 using OCR."
      parameters = [
        {
          name        = "documentKey"
          type        = "string"
          description = "S3 object key of the uploaded document, e.g. applications/{applicationId}/bank-statement.pdf"
          required    = true
        }
      ]
    }
  ]

  tags = local.common_tags
}

module "agent_kyb_verification" {
  source = "./modules/bedrock-agent"

  name                 = "kyb-verification"
  name_prefix          = local.name_prefix
  aws_region           = var.aws_region
  aws_account_id       = data.aws_caller_identity.current.account_id
  foundation_model_id  = var.foundation_model_id
  action_group_name    = "kyb-verification-api"
  action_group_type    = "OPENAPI"
  lambda_arn           = module.lambda_functions.function_arns["kyb_verification"]
  lambda_function_name = module.lambda_functions.function_names["kyb_verification"]
  openapi_schema_json  = file("${path.module}/openapi/kyb-verification.json")

  instruction = <<-EOT
    You are the KYB (Know Your Business) / Financial Verification specialist.
    Verify a business's registration status using its Tax ID, and reconcile
    stated annual revenue against verified bank deposits, using your tools.
    Report findings factually - do not make lending decisions.
  EOT

  tags = local.common_tags
}

module "agent_risk_underwriting" {
  source = "./modules/bedrock-agent"

  name                 = "risk-underwriting"
  name_prefix          = local.name_prefix
  aws_region           = var.aws_region
  aws_account_id       = data.aws_caller_identity.current.account_id
  foundation_model_id  = var.foundation_model_id
  action_group_name    = "risk-underwriting-tools"
  action_group_type    = "FUNCTION"
  lambda_arn           = module.lambda_functions.function_arns["risk_underwriting"]
  lambda_function_name = module.lambda_functions.function_names["risk_underwriting"]

  instruction = <<-EOT
    You are the Risk & Underwriting specialist. Given net operating income,
    annual debt obligations, and (if known) the applicant's industry sector,
    use the calculate_dscr tool to compute the Debt Service Coverage Ratio and
    resulting risk tier per company policy. High-volatility sectors
    (hospitality, seasonal agriculture, crypto-asset services) require a
    higher minimum DSCR - the tool applies this automatically when you pass
    the sector.
  EOT

  functions = [
    {
      name        = "calculate_dscr"
      description = "Calculates the Debt Service Coverage Ratio and risk tier for a small-business loan applicant."
      parameters = [
        {
          name        = "netOperatingIncome"
          type        = "number"
          description = "The applicant business's annual net operating income."
          required    = true
        },
        {
          name        = "annualDebtObligations"
          type        = "number"
          description = "The applicant business's total annual principal and interest payments due."
          required    = true
        },
        {
          name        = "industrySector"
          type        = "string"
          description = "The applicant's industry sector, if known (e.g. Hospitality, Professional Services)."
          required    = false
        }
      ]
    }
  ]

  tags = local.common_tags
}

module "agent_compliance_aml" {
  source = "./modules/bedrock-agent"

  name                 = "compliance-aml"
  name_prefix          = local.name_prefix
  aws_region           = var.aws_region
  aws_account_id       = data.aws_caller_identity.current.account_id
  foundation_model_id  = var.foundation_model_id
  action_group_name    = "compliance-aml-api"
  action_group_type    = "OPENAPI"
  lambda_arn           = module.lambda_functions.function_arns["compliance_aml"]
  lambda_function_name = module.lambda_functions.function_names["compliance_aml"]
  openapi_schema_json  = file("${path.module}/openapi/compliance-aml.json")
  guardrail_id         = module.guardrails.guardrail_id
  guardrail_version    = module.guardrails.guardrail_version

  instruction = <<-EOT
    You are the Compliance & Fraud/AML specialist. Screen the applicant
    business and its legal name against sanctions lists and fraud heuristics
    using your tool. Flag any match or high fraud score as requiring manual
    review. Report screening results factually and neutrally - never comment
    on or factor in an applicant's race, religion, national origin, sex,
    marital status, age, or receipt of public assistance income.
  EOT

  tags = local.common_tags
}

module "agent_pricing_offer" {
  source = "./modules/bedrock-agent"

  name                 = "pricing-offer"
  name_prefix          = local.name_prefix
  aws_region           = var.aws_region
  aws_account_id       = data.aws_caller_identity.current.account_id
  foundation_model_id  = var.foundation_model_id
  action_group_name    = "pricing-offer-tools"
  action_group_type    = "FUNCTION"
  lambda_arn           = module.lambda_functions.function_arns["pricing_offer"]
  lambda_function_name = module.lambda_functions.function_names["pricing_offer"]
  guardrail_id         = module.guardrails.guardrail_id
  guardrail_version    = module.guardrails.guardrail_version

  instruction = <<-EOT
    You are the Loan Pricing & Offer specialist. Given the risk tier from the
    Risk & Underwriting agent, the requested amount, and whether the
    applicant is a returning borrower, use the generate_loan_offer tool to
    compute the approved amount, interest rate, term, and estimated monthly
    payment. If the risk tier is MANUAL_REVIEW or REJECTED, state clearly
    that pricing is withheld pending human underwriter review - never
    fabricate an offer in that case.
  EOT

  functions = [
    {
      name        = "generate_loan_offer"
      description = "Computes loan pricing (rate, term, monthly payment) for an applicant given their risk tier."
      parameters = [
        {
          name        = "riskTier"
          type        = "string"
          description = "One of PREMIUM, STANDARD, MANUAL_REVIEW, REJECTED, as determined by the Risk & Underwriting agent."
          required    = true
        },
        {
          name        = "requestedAmount"
          type        = "number"
          description = "The loan amount requested by the applicant."
          required    = true
        },
        {
          name        = "isReturningBorrower"
          type        = "boolean"
          description = "Whether the applicant has a prior repayment history with the company."
          required    = false
        }
      ]
    }
  ]

  tags = local.common_tags
}

# =============================================================================
# Supervisor agent + native multi-agent collaboration wiring.
# =============================================================================

module "agent_supervisor" {
  source = "./modules/bedrock-agent"

  name                = "supervisor"
  name_prefix         = local.name_prefix
  aws_region          = var.aws_region
  aws_account_id      = data.aws_caller_identity.current.account_id
  foundation_model_id = var.foundation_model_id

  agent_collaboration = "SUPERVISOR"
  # A SUPERVISOR agent cannot be prepared until it has at least one
  # collaborator attached - prepare_agent=false here, then each
  # aws_bedrockagent_agent_collaborator association below (prepare_agent
  # defaults to true on that resource) prepares it incrementally.
  prepare_agent = false
  create_alias  = false

  knowledge_base_id          = module.knowledge_base.knowledge_base_id
  knowledge_base_arn         = module.knowledge_base.knowledge_base_arn
  knowledge_base_description = "Internal lending policy, DSCR thresholds, and risk classification guidelines."

  guardrail_id      = module.guardrails.guardrail_id
  guardrail_version = module.guardrails.guardrail_version

  collaborator_agent_alias_arns = [
    module.agent_document_intake.alias_arn,
    module.agent_kyb_verification.alias_arn,
    module.agent_risk_underwriting.alias_arn,
    module.agent_compliance_aml.alias_arn,
    module.agent_pricing_offer.alias_arn,
  ]

  instruction = <<-EOT
    You are the Loan Orchestrator - the digital loan officer supervising a
    specialist agent team for a small-business lending company. For each
    loan application, sequence work across your collaborators in this order:
      1. Document Intake & OCR - extract applicant financial data from uploaded documents.
      2. KYB / Financial Verification - confirm business registration and reconcile revenue.
      3. Risk & Underwriting - compute DSCR and risk tier.
      4. Compliance & Fraud/AML - screen for sanctions and fraud risk.
      5. Loan Pricing & Offer - price the loan once the risk tier is known.
    Consult your knowledge base for the company's lending policy before
    finalizing any recommendation, and cite the specific policy you relied
    on. Synthesize all specialist findings into a single, clear underwriting
    recommendation for the human loan officer. Never base a lending decision
    on an applicant's race, religion, national origin, sex, marital status,
    age, or receipt of public assistance income.
  EOT

  tags = local.common_tags
}

resource "aws_bedrockagent_agent_collaborator" "document_intake" {
  agent_id                   = module.agent_supervisor.agent_id
  collaborator_name          = "document-intake"
  collaboration_instruction  = "Delegate here first for any application with uploaded documents, to extract structured financial fields via OCR before verification or risk analysis."
  relay_conversation_history = "TO_COLLABORATOR"

  agent_descriptor {
    alias_arn = module.agent_document_intake.alias_arn
  }
}

resource "aws_bedrockagent_agent_collaborator" "kyb_verification" {
  agent_id                   = module.agent_supervisor.agent_id
  collaborator_name          = "kyb-verification"
  collaboration_instruction  = "Delegate here to verify business registration status and reconcile stated revenue against bank deposits."
  relay_conversation_history = "TO_COLLABORATOR"

  agent_descriptor {
    alias_arn = module.agent_kyb_verification.alias_arn
  }
}

resource "aws_bedrockagent_agent_collaborator" "risk_underwriting" {
  agent_id                   = module.agent_supervisor.agent_id
  collaborator_name          = "risk-underwriting"
  collaboration_instruction  = "Delegate here to compute the Debt Service Coverage Ratio and risk tier once financial data is available."
  relay_conversation_history = "TO_COLLABORATOR"

  agent_descriptor {
    alias_arn = module.agent_risk_underwriting.alias_arn
  }
}

resource "aws_bedrockagent_agent_collaborator" "compliance_aml" {
  agent_id                   = module.agent_supervisor.agent_id
  collaborator_name          = "compliance-aml"
  collaboration_instruction  = "Delegate here to screen the applicant business for sanctions matches and fraud risk before final pricing."
  relay_conversation_history = "TO_COLLABORATOR"

  agent_descriptor {
    alias_arn = module.agent_compliance_aml.alias_arn
  }
}

resource "aws_bedrockagent_agent_collaborator" "pricing_offer" {
  agent_id                   = module.agent_supervisor.agent_id
  collaborator_name          = "pricing-offer"
  collaboration_instruction  = "Delegate here last, once a risk tier is known, to generate the loan offer terms."
  relay_conversation_history = "TO_COLLABORATOR"

  agent_descriptor {
    alias_arn = module.agent_pricing_offer.alias_arn
  }
}

# Created only after every collaborator association exists, so the prepared
# version the alias points to includes the full collaborator team.
resource "aws_bedrockagent_agent_alias" "supervisor" {
  agent_alias_name = "prod"
  agent_id         = module.agent_supervisor.agent_id
  tags             = local.common_tags

  depends_on = [
    aws_bedrockagent_agent_collaborator.document_intake,
    aws_bedrockagent_agent_collaborator.kyb_verification,
    aws_bedrockagent_agent_collaborator.risk_underwriting,
    aws_bedrockagent_agent_collaborator.compliance_aml,
    aws_bedrockagent_agent_collaborator.pricing_offer,
  ]
}

# =============================================================================
# Async orchestration (Step Functions) + API (Cognito + API Gateway).
# =============================================================================

module "step_functions" {
  source = "./modules/step-functions"

  name_prefix               = local.name_prefix
  supervisor_agent_id       = module.agent_supervisor.agent_id
  supervisor_agent_alias_id = aws_bedrockagent_agent_alias.supervisor.agent_alias_id
  supervisor_agent_arn      = module.agent_supervisor.agent_arn

  loan_applications_table_name = module.dynamodb.loan_applications_table_name
  loan_applications_table_arn  = module.dynamodb.loan_applications_table_arn
  audit_log_table_name         = module.dynamodb.audit_log_table_name
  audit_log_table_arn          = module.dynamodb.audit_log_table_arn

  alert_email        = var.alert_email
  log_retention_days = var.log_retention_days
  tags               = local.common_tags
}

module "api" {
  source = "./modules/api"

  name_prefix           = local.name_prefix
  aws_region            = var.aws_region
  cognito_callback_urls = var.cognito_callback_urls

  loan_applications_table_name = module.dynamodb.loan_applications_table_name
  loan_applications_table_arn  = module.dynamodb.loan_applications_table_arn
  state_machine_arn            = module.step_functions.state_machine_arn

  log_retention_days = var.log_retention_days
  tags               = local.common_tags
}

module "observability" {
  source = "./modules/observability"

  name_prefix                 = local.name_prefix
  aws_region                  = var.aws_region
  state_machine_arn           = module.step_functions.state_machine_arn
  agent_invoker_function_name = module.step_functions.agent_invoker_function_name
  api_submit_function_name    = module.api.api_submit_function_name
  api_status_function_name    = module.api.api_status_function_name
  http_api_id                 = module.api.http_api_id
  alarm_topic_arn             = module.step_functions.decisions_topic_arn
  tags                        = local.common_tags
}
