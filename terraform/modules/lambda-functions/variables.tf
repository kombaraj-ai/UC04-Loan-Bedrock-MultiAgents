variable "name_prefix" {
  type = string
}

variable "applicant_docs_bucket_name" {
  type = string
}

variable "applicant_docs_bucket_arn" {
  type = string
}

variable "log_retention_days" {
  type = number
}

variable "tags" {
  type    = map(string)
  default = {}
}
