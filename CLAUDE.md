# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project status

**Phase 1 - Build the Agents is complete.** This phase delivered the full
Terraform-provisioned Bedrock multi-agent system (supervisor + 5
collaborators), the mocked tool Lambdas, async API/Step Functions layer, and
CI/CD. `terraform validate` passes and all Lambda unit tests pass, but
**nothing has been applied to a real AWS account yet** - treat the newer
provider surface (S3 Vectors, Bedrock multi-agent collaborator resources,
OpenSearch Serverless index creation) as unverified against a live account
until a first `terraform apply` confirms it. Later phases (real vendor
integrations, a frontend, additional environments, etc.) are not yet scoped -
don't assume they exist.

## What this project is

SmartLoan Agentic Platform: an AWS Bedrock **Multi-Agent Collaboration**
system for small-business loan underwriting. One Supervisor agent
orchestrates 5 specialist collaborator agents using both Function Schema and
OpenAPI Schema Action Groups. All infrastructure is Terraform (>= 1.15.7).
See `README.md` for the full architecture diagram, deployment walkthrough,
and sample queries, and `PROJECT_REPORT.md` for the business/architecture
rationale. `Archieve/LOAN-PROJECT-IDEA.md` is a prior, unsatisfactory draft
kept only for historical reference - do not treat it as current design.

## Commands

### Terraform (run from `terraform/`)

```bash
# One-time per AWS account: creates the remote state bucket (locking is via S3 use_lockfile, no DynamoDB table)
cd terraform/bootstrap && terraform init && terraform apply -var="project_name=smartloan"
# copy the printed outputs into terraform/environments/<env>.backend.hcl

cd terraform
terraform init -backend-config=environments/dev.backend.hcl
terraform fmt -recursive              # auto-format before committing
terraform validate                    # catches schema drift fast (see gotchas below)
terraform plan -var-file=environments/dev.tfvars
terraform apply -var-file=environments/dev.tfvars
# switch vector store backend:
terraform apply -var-file=environments/dev.tfvars -var="vector_store_type=OPENSEARCH_SERVERLESS"
```

To run `terraform validate`/`plan` without a real backend or AWS credentials
(e.g. for a quick syntax check), temporarily rename `backend.tf` out of the
way so `init` falls back to local state, then restore it - don't leave a
`terraform.tfstate` file behind afterward.

### Python (Lambdas + tests)

```bash
# Unit tests (pure business logic, no AWS calls, run in <1s)
pip install -r tests/lambda/requirements-test.txt
pytest tests/lambda -v

# End-to-end smoke test against a deployed environment (needs Cognito service-client creds)
pip install -r tests/smoke/requirements-smoke.txt
python tests/smoke/run_smoke_test.py --api-endpoint ... --cognito-domain ... --client-id ... --client-secret ...

# Run a single test
pytest tests/lambda/test_risk_underwriting.py::test_high_volatility_sector_requires_higher_dscr -v
```

### CI

`.github/workflows/terraform-ci.yml` runs `fmt -check`, `validate`, `tflint`,
`checkov` (soft-fail), and `pytest tests/lambda` on every PR; `terraform
plan` only runs if the `AWS_GITHUB_OIDC_ROLE_ARN` repo variable is set.
`.github/workflows/terraform-apply.yml` applies to `dev` on merge to `main`,
or `prod` via manual `workflow_dispatch` - environment protection/manual
approval is configured in GitHub repo Settings, not in the workflow YAML.

## Architecture

### Module build/dependency order

Root `terraform/main.tf` wires modules in this order (later modules consume
earlier modules' outputs): `storage` -> `dynamodb` -> `iam` (Bedrock KB
service role) -> `vectorstore-s3vectors` **or** `vectorstore-opensearch`
(count-gated by `var.vector_store_type`, mutually exclusive) -> `guardrails`
-> `knowledge-base` (single resource, conditional `storage_configuration`
sourced from whichever vectorstore module is active) -> `lambda-functions`
(the 5 tool Lambdas) -> 5x `bedrock-agent` module instantiations
(collaborators) -> `agent_supervisor` (also the `bedrock-agent` module, but
`agent_collaboration = "SUPERVISOR"`, `prepare_agent = false`,
`create_alias = false`) -> 5x `aws_bedrockagent_agent_collaborator`
resources (root-level, not inside the module) -> the supervisor's
`aws_bedrockagent_agent_alias` (root-level, `depends_on` all 5
collaborator associations) -> `step-functions` -> `api` -> `observability`.

### Why the supervisor's alias isn't created inside `modules/bedrock-agent`

A Bedrock SUPERVISOR agent **cannot be prepared before it has at least one
collaborator attached** (the AWS API rejects it). So the supervisor is
created with `prepare_agent = false`, each `aws_bedrockagent_agent_collaborator`
association (default `prepare_agent = true`) incrementally prepares it, and
only then is the supervisor's alias created - which is why that alias lives
in root `main.tf` with an explicit `depends_on` on all 5 associations,
instead of inside the reusable module like every collaborator's alias.
Don't "simplify" this by moving it back into the module.

### The `modules/bedrock-agent` module is reused 6x

One module handles both collaborators and the supervisor via variables:
`action_group_type` (`FUNCTION` / `OPENAPI` / `null` for the supervisor),
`agent_collaboration`, `prepare_agent`, `create_alias`,
`collaborator_agent_alias_arns` (grants the supervisor's IAM role
`bedrock:InvokeAgent` on its collaborators), `knowledge_base_id` /
`guardrail_id` (supervisor only, but also attached to Compliance/AML and
Pricing/Offer per the Guardrail-scope design decision - see
`PROJECT_REPORT.md` section 5). When changing agent config, prefer changing
the module's variables/call sites over forking the module.

### IAM is colocated with the resource that needs it, not centralized

`modules/iam` only holds the Bedrock Knowledge Base's service role (created
early to break a circular dependency: OpenSearch Serverless's data-access
policy needs the KB role ARN, but the KB resource needs the vectorstore's
output ARNs). Every other IAM role/policy (agent roles, Lambda execution
roles, Lambda resource policies) is defined inside the module that owns the
resource it's for (`modules/bedrock-agent`, `modules/lambda-functions`,
`modules/step-functions`, `modules/api`). Each tool Lambda's
`aws_lambda_permission` is scoped to its **specific owning agent's ARN**, not
a wildcard - one agent's tool cannot be invoked by another agent.

### Async request flow (why there's a Step Functions layer at all)

Bedrock's native multi-agent collaboration means the Supervisor's single
`invoke_agent` call already handles the full supervisor -> collaborator
fan-out internally - Step Functions does **not** reimplement that
orchestration. It exists purely because a full 5-collaborator pass can take
30-90+ seconds, well beyond API Gateway's ~30s integration timeout: `POST
/applications` (Cognito-authenticated) writes a `RECEIVED` DynamoDB record
and starts a Step Functions execution, returning `202` immediately;
`agent_invoker` Lambda (5 min timeout) does the actual `invoke_agent` call,
assembles the streamed completion + trace events, and writes
`DECISIONED`/decision/audit-trail back to DynamoDB; clients poll `GET
/applications/{id}`.

### Dual vector store switch

`var.vector_store_type` (`S3_VECTORS` default, or `OPENSEARCH_SERVERLESS`)
count-gates exactly one of `modules/vectorstore-s3vectors` /
`modules/vectorstore-opensearch`, and `modules/knowledge-base` builds its
single `storage_configuration` block from whichever one is active via
`try(module.vectorstore_x[0].output, null)`. The OpenSearch path needs a
second Terraform provider (`opensearch-project/opensearch`, declared in that
module's own `versions.tf` - child modules using a non-`hashicorp/*`
provider must declare `required_providers` themselves or `init` fails)
because the native AWS provider can create the collection but not the
vector index itself.

### Bedrock Action Group Lambda conventions

All 5 tool Lambdas live under `lambda_src/<name>/handler.py`, each exporting
`lambda_handler` plus small pure functions (e.g. `calculate_dscr`,
`generate_loan_offer`) that the pytest suite imports directly. Every
`handler.py` is named identically, so **tests must load them via
`tests/lambda/_load_handler.py`'s `importlib`-based loader, never a bare
`sys.path` + `import handler`** - the latter causes Python to silently reuse
whichever handler module was imported first across test files. Function
Schema Lambdas parse `event["parameters"]`; OpenAPI Schema Lambdas parse both
`event["parameters"]` (path/query) and `event["requestBody"]["content"]["application/json"]["properties"]`
(body) - see the `parse_function_params`/`parse_openapi_params` helpers
duplicated at the top of each relevant handler (intentionally not shared via
a Lambda layer, to keep each deployment package independent).

### Mocked external services

The KYB Verification and Compliance/AML agents' Lambdas (`kyb_verification`,
`compliance_aml`) implement deterministic, hash-seeded mock logic directly -
there is no real Plaid/credit-bureau/OFAC integration and no internal API
Gateway hop between the action-group Lambda and a separate mock service
(Bedrock action groups always invoke a Lambda directly regardless of
Function vs. OpenAPI schema; OpenAPI schema only shapes how the model
formats the call). Swapping in a real vendor is a Lambda-body change only.

### Known-fragile provider surface

`terraform validate` already caught and fixed two real errors during Phase
1: wrong `.arn` attribute names on `aws_s3vectors_*` resources (correct:
`vector_bucket_arn`, `index_arn`) and a missing `required_providers` block
for the community OpenSearch provider. Because S3 Vectors, Bedrock
multi-agent collaborator resources, and OpenSearch Serverless index creation
are all recent provider additions, re-run `terraform validate` after any AWS
provider version bump before assuming a change is correct.
