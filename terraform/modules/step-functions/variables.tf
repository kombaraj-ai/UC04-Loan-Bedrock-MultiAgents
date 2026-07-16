variable "name_prefix" {
  type = string
}

variable "supervisor_agent_id" {
  type = string
}

variable "supervisor_agent_alias_id" {
  type = string
}

variable "supervisor_agent_arn" {
  type = string
}

variable "loan_applications_table_name" {
  type = string
}

variable "loan_applications_table_arn" {
  type = string
}

variable "audit_log_table_name" {
  type = string
}

variable "audit_log_table_arn" {
  type = string
}

variable "alert_email" {
  type    = string
  default = ""
}

variable "log_retention_days" {
  type = number
}

variable "tags" {
  type    = map(string)
  default = {}
}
