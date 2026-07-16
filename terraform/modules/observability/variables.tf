variable "name_prefix" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "state_machine_arn" {
  type = string
}

variable "agent_invoker_function_name" {
  type = string
}

variable "api_submit_function_name" {
  type = string
}

variable "api_status_function_name" {
  type = string
}

variable "http_api_id" {
  type = string
}

variable "alarm_topic_arn" {
  type = string
}

variable "tags" {
  type    = map(string)
  default = {}
}
