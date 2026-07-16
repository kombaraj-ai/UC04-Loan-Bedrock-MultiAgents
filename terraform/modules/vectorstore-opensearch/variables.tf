variable "name_prefix" {
  type = string
}

variable "embedding_dimension" {
  type = number
}

variable "kb_service_role_arn" {
  description = "Bedrock Knowledge Base service role ARN - granted data-plane access to the collection/index."
  type        = string
}

variable "additional_data_access_principals" {
  description = "Extra principal ARNs (e.g. the identity running `terraform apply`) that need data-plane access so the opensearch provider can create the index."
  type        = list(string)
  default     = []
}

variable "tags" {
  type    = map(string)
  default = {}
}
