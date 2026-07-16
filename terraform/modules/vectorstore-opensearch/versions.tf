# Modules using a non-default-namespace provider must declare their own
# required_providers block, or Terraform assumes the legacy hashicorp/*
# shorthand and fails to resolve it.
terraform {
  required_providers {
    opensearch = {
      source  = "opensearch-project/opensearch"
      version = ">= 2.2.0"
    }
  }
}
