variable "name_prefix" {
  type = string
}

variable "embedding_dimension" {
  type = number
}

variable "tags" {
  type    = map(string)
  default = {}
}
