variable "name_prefix" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "cognito_callback_urls" {
  type = list(string)
}

variable "loan_applications_table_name" {
  type = string
}

variable "loan_applications_table_arn" {
  type = string
}

variable "state_machine_arn" {
  type = string
}

variable "log_retention_days" {
  type = number
}

variable "tags" {
  type    = map(string)
  default = {}
}
