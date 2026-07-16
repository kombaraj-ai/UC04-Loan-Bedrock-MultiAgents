variable "name_prefix" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "aws_account_id" {
  type = string
}

variable "policy_docs_bucket_arn" {
  type = string
}

variable "embedding_model_id" {
  type = string
}

variable "tags" {
  type    = map(string)
  default = {}
}
