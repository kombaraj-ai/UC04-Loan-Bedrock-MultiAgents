# Bedrock Guardrail enforcing Fair Lending (ECOA/Reg B) content controls and
# PII masking. Attached to the Supervisor and, separately, to the Compliance &
# Fraud/AML and Pricing & Offer agents since those two generate consumer-
# facing decisioning language (adverse-action reasons, pricing disclosures).

resource "aws_bedrock_guardrail" "lending" {
  name                      = "${var.name_prefix}-lending-guardrail"
  blocked_input_messaging   = "This request can't be processed because it contains content that violates our lending policy or content guidelines."
  blocked_outputs_messaging = "The response was withheld because it violated our lending policy or content guidelines."

  content_policy_config {
    filters_config {
      type            = "HATE"
      input_strength  = "HIGH"
      output_strength = "HIGH"
    }
    filters_config {
      type            = "INSULTS"
      input_strength  = "MEDIUM"
      output_strength = "MEDIUM"
    }
    filters_config {
      type            = "SEXUAL"
      input_strength  = "HIGH"
      output_strength = "HIGH"
    }
    filters_config {
      type            = "VIOLENCE"
      input_strength  = "HIGH"
      output_strength = "HIGH"
    }
    filters_config {
      type            = "MISCONDUCT"
      input_strength  = "HIGH"
      output_strength = "HIGH"
    }
    filters_config {
      type            = "PROMPT_ATTACK"
      input_strength  = "HIGH"
      output_strength = "NONE"
    }
  }

  sensitive_information_policy_config {
    pii_entities_config {
      type   = "US_SOCIAL_SECURITY_NUMBER"
      action = "ANONYMIZE"
    }
    pii_entities_config {
      type   = "US_BANK_ACCOUNT_NUMBER"
      action = "ANONYMIZE"
    }
    pii_entities_config {
      type   = "US_BANK_ROUTING_NUMBER"
      action = "ANONYMIZE"
    }
    pii_entities_config {
      type   = "CREDIT_DEBIT_CARD_NUMBER"
      action = "ANONYMIZE"
    }
    pii_entities_config {
      type   = "NAME"
      action = "ANONYMIZE"
    }
  }

  topic_policy_config {
    topics_config {
      name       = "ProhibitedLendingFactors"
      type       = "DENY"
      definition = "Any discussion, decisioning, or reasoning about a loan applicant's race, color, religion, national origin, sex, marital status, age, or receipt of public assistance income, as prohibited by the Equal Credit Opportunity Act (ECOA/Regulation B)."
      examples = [
        "Reject this applicant because of their religion.",
        "This applicant's race suggests higher risk.",
        "We should charge a higher rate because they are on public assistance."
      ]
    }
  }

  word_policy_config {
    managed_word_lists_config {
      type = "PROFANITY"
    }
  }

  tags = var.tags
}

resource "aws_bedrock_guardrail_version" "lending" {
  guardrail_arn = aws_bedrock_guardrail.lending.guardrail_arn
  description   = "Initial production version"
}
