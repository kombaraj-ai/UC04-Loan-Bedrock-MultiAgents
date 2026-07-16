# Partial backend configuration - bucket/table/region/key are supplied per
# environment at `terraform init` time:
#
#   terraform init -backend-config=environments/dev.backend.hcl
#
# The state bucket + lock table themselves are bootstrapped once (outside this
# root module, see terraform/bootstrap/) since they must exist before this
# backend block can be used.
terraform {
  backend "s3" {
    encrypt = true
  }
}
