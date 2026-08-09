# Partial backend configuration - bucket/region/key are supplied per
# environment at `terraform init` time:
#
#   terraform init -backend-config=environments/dev.backend.hcl
#
# The state bucket itself is bootstrapped once (outside this root module, see
# terraform/bootstrap/) since it must exist before this backend block can be
# used. State locking uses S3's native lockfile support (`use_lockfile`,
# Terraform >= 1.10) instead of a DynamoDB lock table.
terraform {
  backend "s3" {
    encrypt      = true
    use_lockfile = true
  }
}
