output "supervisor_agent_id" {
  value = module.agent_supervisor.agent_id
}

output "supervisor_agent_alias_id" {
  value = aws_bedrockagent_agent_alias.supervisor.agent_alias_id
}

output "knowledge_base_id" {
  value = module.knowledge_base.knowledge_base_id
}

output "vector_store_type_in_use" {
  value = var.vector_store_type
}

output "api_endpoint" {
  value = module.api.api_endpoint
}

output "cognito_user_pool_id" {
  value = module.api.user_pool_id
}

output "cognito_user_pool_domain" {
  value = module.api.user_pool_domain
}

output "cognito_web_client_id" {
  value = module.api.web_client_id
}

output "cognito_service_client_id" {
  value = module.api.service_client_id
}

output "cognito_service_client_secret" {
  value     = module.api.service_client_secret
  sensitive = true
}

output "applicant_docs_bucket_name" {
  value = module.storage.applicant_docs_bucket_name
}

output "policy_docs_bucket_name" {
  value = module.storage.policy_docs_bucket_name
}
