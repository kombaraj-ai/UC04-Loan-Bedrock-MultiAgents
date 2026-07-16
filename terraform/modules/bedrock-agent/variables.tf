variable "name" {
  description = "Short agent identifier, e.g. risk-underwriting, supervisor."
  type        = string
}

variable "name_prefix" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "aws_account_id" {
  type = string
}

variable "instruction" {
  type = string
}

variable "foundation_model_id" {
  type = string
}

variable "agent_collaboration" {
  description = "DISABLED for collaborators, SUPERVISOR for the orchestrator."
  type        = string
  default     = "DISABLED"
}

variable "prepare_agent" {
  description = "Set false for the supervisor's initial create - the Bedrock API rejects preparing a SUPERVISOR agent before it has any collaborators attached."
  type        = bool
  default     = true
}

variable "create_alias" {
  description = "Set false for the supervisor - its alias is created in the root module only after all agent_collaborator associations exist."
  type        = bool
  default     = true
}

variable "alias_name" {
  type    = string
  default = "prod"
}

variable "idle_session_ttl_seconds" {
  type    = number
  default = 1800
}

# --- Action group (omit all three for the supervisor, which has none) ---
variable "action_group_name" {
  type    = string
  default = null
}

variable "action_group_type" {
  description = "FUNCTION, OPENAPI, or null (no action group)."
  type        = string
  default     = null

  validation {
    condition     = var.action_group_type == null || contains(["FUNCTION", "OPENAPI"], var.action_group_type)
    error_message = "action_group_type must be FUNCTION, OPENAPI, or null."
  }
}

variable "lambda_arn" {
  type    = string
  default = null
}

variable "lambda_function_name" {
  type    = string
  default = null
}

variable "functions" {
  description = "Used when action_group_type = FUNCTION. List of { name, description, parameters = [{ name, type, description, required }] }."
  type = list(object({
    name        = string
    description = string
    parameters = list(object({
      name        = string
      type        = string
      description = string
      required    = bool
    }))
  }))
  default = []
}

variable "openapi_schema_json" {
  description = "Used when action_group_type = OPENAPI. Raw OpenAPI 3.0 JSON payload."
  type        = string
  default     = null
}

# --- Knowledge base (supervisor only) ---
variable "knowledge_base_id" {
  type    = string
  default = null
}

variable "knowledge_base_arn" {
  type    = string
  default = null
}

variable "knowledge_base_description" {
  type    = string
  default = "Internal lending policy and underwriting guidelines."
}

# --- Multi-agent collaboration (supervisor only) ---
variable "collaborator_agent_alias_arns" {
  description = "Alias ARNs of collaborator agents this (supervisor) agent's role needs bedrock:InvokeAgent permission on."
  type        = list(string)
  default     = []
}

# --- Guardrail ---
variable "guardrail_id" {
  type    = string
  default = null
}

variable "guardrail_version" {
  type    = string
  default = null
}

variable "tags" {
  type    = map(string)
  default = {}
}
