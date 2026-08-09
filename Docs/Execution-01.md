# SmartLoan Execution Guide — 01: Phase 1 (Build the Agents)

This is a step-by-step operator guide for running the SmartLoan Agentic
Platform. It covers **Phase 1 only** — provisioning the Bedrock
multi-agent system with Terraform and exercising it end-to-end. Later
phases (real vendor integrations, a frontend, additional environments)
are not yet scoped; this guide will get a "Phase 02" section once that
work starts.

> Commands below are written for a POSIX-style shell (Git Bash/WSL/macOS/
> Linux), matching the project's `README.md`. If you're in native
> PowerShell, the only syntax that differs is capturing command output into
> a variable (`$VAR=$(cmd)` → `$VAR = (cmd)`) and setting env vars
> (`$env:VAR = "value"`); everything else (`terraform`, `aws`, `pytest`)
> runs identically.

---

## 0. Prerequisites

Install and verify these **before** touching Terraform:

| Tool | Version | Check |
|---|---|---|
| AWS CLI | v2 | `aws --version` |
| Terraform | >= 1.15.7 | `terraform version` |
| Python | 3.12 (matches the Lambda runtime) | `python --version` |
| Git | any recent | `git --version` |

AWS account requirements:

- An IAM identity (user or role) with permissions to create: IAM roles,
  Bedrock Agents/Knowledge Bases/Guardrails, Lambda, DynamoDB, Step
  Functions, API Gateway, Cognito, S3, KMS, and (only if you choose it)
  OpenSearch Serverless.
- **Bedrock model access enabled** in your target region (default
  `us-east-1`) for:
  - `amazon.nova-lite-v1:0` (via its cross-region inference profile —
    this is what `foundation_model_id = "us.amazon.nova-lite-v1:0"` uses)
  - `amazon.titan-embed-text-v2:0` (embeddings)

  Enable these in the AWS Console under **Bedrock → Model access** if you
  haven't already — Terraform cannot grant model access for you, and
  agent creation will fail without it.
- Decide your vector store backend up front: the default `S3_VECTORS` is
  materially cheaper at idle than `OPENSEARCH_SERVERLESS` (which bills for
  OCUs even when idle). Stick with the default unless you specifically
  need OpenSearch Serverless.

Configure AWS credentials for the CLI/Terraform session:

```bash
aws configure
# or, if you use SSO / a named profile:
aws sso login --profile <your-profile>
export AWS_PROFILE=<your-profile>

aws sts get-caller-identity   # sanity check: confirms the identity Terraform will use
```

Clone the repo (if you don't already have it locally) and confirm you're
on `main`:

```bash
git clone <repo-url>
cd "Use Case - 04 - LOAN - Bedrock Multi-Agents"
git status
```

---

## 1. Bootstrap remote Terraform state (once per AWS account)

This creates the S3 bucket that the main root module uses as its backend.
It keeps its own **local** state (a backend can't store the state that
defines itself), and only needs to run once per AWS account/region — not
once per environment.

State locking uses S3's native lockfile support (`use_lockfile = true` on
the `backend "s3"` block, Terraform >= 1.10 — this project requires >=
1.15.7), so there's no separate DynamoDB lock table to provision.

```bash
cd terraform/bootstrap
terraform init
terraform apply -var="project_name=smartloan"
```

Confirm the plan before typing `yes` — this creates a real, billed AWS
resource (the S3 state bucket). Note the printed `state_bucket` output.

---

## 2. Configure the backend and environment variables

Copy the `state_bucket` bootstrap output into
`terraform/environments/dev.backend.hcl`:

```hcl
# terraform/environments/dev.backend.hcl
bucket = "smartloan-tfstate-XXXXXXXX"   # <- state_bucket output
key    = "dev/smartloan.tfstate"
region = "us-east-1"
```

Review `terraform/environments/dev.tfvars` — every Terraform variable has
a sensible default, so this file is already deployable as-is:

```hcl
project_name        = "smartloan"
environment         = "dev"
aws_region          = "us-east-1"
vector_store_type   = "S3_VECTORS"
foundation_model_id = "us.amazon.nova-lite-v1:0"
embedding_model_id  = "amazon.titan-embed-text-v2:0"
embedding_dimension = 1024
log_retention_days  = 14
alert_email         = ""
cognito_callback_urls = ["https://localhost:3000/callback"]
```

Set `alert_email` if you want operational alerts (SNS subscription), and
adjust `cognito_callback_urls` if you have a real frontend callback URL.
Otherwise no edits are required for a first deployment.

---

## 3. Validate before you apply

From `terraform/`:

```bash
cd ../../terraform    # if you're still in terraform/bootstrap
terraform fmt -recursive
```

`terraform validate` needs an initialized working directory, but you can
run it **without** a live backend/credentials for a quick syntax check —
temporarily move `backend.tf` aside so `init` falls back to local state,
then restore it afterward (don't leave a stray `terraform.tfstate` behind):

```bash
mv backend.tf backend.tf.bak
terraform init
terraform validate
mv backend.tf.bak backend.tf
rm -f terraform.tfstate terraform.tfstate.backup
rm -rf .terraform
```

This is optional if you're going straight to a real deploy in the next
step (real `init` runs `validate` implicitly as part of `plan`/`apply`),
but it's the fastest way to catch schema drift — this project pins some
genuinely new AWS provider surface (S3 Vectors, Bedrock multi-agent
collaborator resources, OpenSearch Serverless index creation).

---

## 4. Initialize against the real backend and deploy

```bash
cd terraform
terraform init -backend-config=environments/dev.backend.hcl
terraform plan -var-file=environments/dev.tfvars
```

Read the plan. It provisions **~90+ resources**: S3 buckets, a KMS key,
DynamoDB tables, the Knowledge Base + vector store, the Guardrail, the 5
collaborator agents plus the Supervisor (with native Bedrock multi-agent
collaboration wiring), Step Functions, Cognito, and the HTTP API.

```bash
terraform apply -var-file=environments/dev.tfvars
```

Type `yes` to confirm. This is your first real AWS deployment of this
project — expect it to take several minutes (Bedrock agent preparation
and OpenSearch/S3 Vectors provisioning are the slow steps).

To use OpenSearch Serverless instead of the default S3 Vectors backend,
add the override to **both** `plan` and `apply`:

```bash
terraform apply -var-file=environments/dev.tfvars -var="vector_store_type=OPENSEARCH_SERVERLESS"
```

**Expected transient behavior:** you may see the Supervisor agent fail to
prepare mid-apply. This is normal — a Bedrock SUPERVISOR agent cannot be
prepared before it has at least one collaborator attached, so it's created
with `prepare_agent = false` and only becomes fully prepared once the 5
`aws_bedrockagent_agent_collaborator` associations run. Let `apply` run to
completion rather than intervening.

Capture the outputs you'll need next:

```bash
terraform output                                    # full list
terraform output -raw api_endpoint
terraform output -raw cognito_user_pool_domain
terraform output -raw cognito_service_client_id
terraform output cognito_service_client_secret       # sensitive — no -raw needed to see it locally
terraform output -raw policy_docs_bucket_name
```

---

## 5. Load the Knowledge Base

Upload the sample lending-policy documents — this triggers the
EventBridge → Lambda auto-sync automatically, no manual "start ingestion
job" step needed:

```bash
BUCKET=$(terraform output -raw policy_docs_bucket_name)
aws s3 cp ../kb_documents/underwriting_guidelines.txt "s3://${BUCKET}/"
aws s3 cp ../kb_documents/risk_classification_matrix.txt "s3://${BUCKET}/"
```

---

## 6. Verify the agents are wired up correctly

Confirm all 5 collaborators show `ASSOCIATED` against the Supervisor:

```bash
SUPERVISOR_ID=$(terraform output -raw supervisor_agent_id)
aws bedrock-agent list-agent-collaborators \
  --agent-id "$SUPERVISOR_ID" --agent-version DRAFT
```

If the Supervisor answers user questions directly instead of delegating to
collaborators, this is the first thing to check (see Troubleshooting
below).

---

## 7. Run the Lambda unit tests

These are pure business-logic tests with no AWS calls, and run in under a
second — a good sanity check independent of the live deployment:

```bash
cd ..    # repo root
pip install -r tests/lambda/requirements-test.txt
pytest tests/lambda -v
```

To run a single test:

```bash
pytest tests/lambda/test_risk_underwriting.py::test_high_volatility_sector_requires_higher_dscr -v
```

---

## 8. Get a Cognito access token

The service client uses the OAuth2 client-credentials flow:

```bash
cd terraform
DOMAIN=$(terraform output -raw cognito_user_pool_domain)
CLIENT_ID=$(terraform output -raw cognito_service_client_id)
CLIENT_SECRET=$(terraform output -raw cognito_service_client_secret)

TOKEN=$(curl -s -X POST \
  "https://${DOMAIN}.auth.us-east-1.amazoncognito.com/oauth2/token" \
  -u "${CLIENT_ID}:${CLIENT_SECRET}" \
  -d "grant_type=client_credentials&scope=loan-api/applications.readwrite" \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])")
```

---

## 9. Submit a test loan application

```bash
API=$(terraform output -raw api_endpoint)

curl -X POST "${API}/applications" \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "businessName": "Acme Professional Services LLC",
    "applicantName": "Jordan Smith",
    "tin": "12-3456789",
    "requestedAmount": 150000,
    "netOperatingIncome": 300000,
    "annualDebtObligations": 100000,
    "industrySector": "Professional Services",
    "isReturningBorrower": true
  }'
# -> {"applicationId": "...", "status": "RECEIVED"}
```

Poll for the decision — a full 5-agent Supervisor pass through Step
Functions can take 30–90+ seconds, so **don't** expect a synchronous
result:

```bash
curl "${API}/applications/<applicationId>" -H "Authorization: Bearer ${TOKEN}"
```

### Other sample scenarios to try

- **Clear reject**: `netOperatingIncome=50000, annualDebtObligations=100000` (DSCR 0.5).
- **Manual-review boundary**: `netOperatingIncome=110000, annualDebtObligations=100000, industrySector=Hospitality` (DSCR 1.1, below the 1.40 high-volatility floor).
- **Document-driven intake**: upload a bank statement to the applicant-docs bucket first (`applications/<applicationId>/bank-statement.pdf`), then include `"documentKeys": ["applications/<applicationId>/bank-statement.pdf"]` in the submission so the Document Intake agent has something to OCR.

---

## 10. Run the end-to-end smoke test (optional but recommended)

Automates steps 8–9 against a live deployment:

```bash
pip install -r tests/smoke/requirements-smoke.txt
python tests/smoke/run_smoke_test.py \
  --api-endpoint "$(terraform -chdir=terraform output -raw api_endpoint)" \
  --cognito-domain "$(terraform -chdir=terraform output -raw cognito_user_pool_domain)" \
  --client-id "$(terraform -chdir=terraform output -raw cognito_service_client_id)" \
  --client-secret "$(terraform -chdir=terraform output -raw cognito_service_client_secret)"
```

---

## Troubleshooting

- **Supervisor answers without delegating**: check the Supervisor's
  instruction in `terraform/main.tf` (`module.agent_supervisor`) and
  re-confirm all 5 collaborators show `ASSOCIATED` (step 6 above).
- **Supervisor fails to prepare mid-apply**: expected transient behavior —
  see the note in step 4.
- **Provider version errors on S3 Vectors / OpenSearch resources**: run
  `terraform init` again and check the resolved AWS provider version
  against the AWS provider changelog; this project pins genuinely new
  provider surface (see comments in `terraform/modules/vectorstore-*`).
- **OpenSearch Serverless index creation fails (403)**: confirm the
  identity running `terraform apply` matches what's in the OpenSearch
  Serverless data access policy — `aws sts get-caller-identity` should
  match what `modules/vectorstore-opensearch` granted via
  `additional_data_access_principals` (cached credentials / assumed roles
  can drift from what Terraform saw at apply time).
- **504 / timeout calling the API directly**: never call
  `bedrock-agent-runtime.invoke_agent` synchronously through API Gateway —
  that's exactly why this project is async. Always `POST /applications`
  then poll `GET /applications/{id}`.

---

## 11. Cleanup

To tear down everything provisioned in this phase:

```bash
cd terraform
terraform destroy -var-file=environments/dev.tfvars
```

Only if you're finished with the project entirely (this deletes the
remote state bucket itself — you will lose the ability to manage any
state that still references it):

```bash
cd bootstrap
terraform destroy
```

---

## What's next

Phase 1 (this guide) delivers the full agent infrastructure, mocked tool
Lambdas, async API layer, and CI/CD — but nothing beyond the sample
`kb_documents/*.txt` policy docs and mocked KYB/Compliance logic. Later
phases (real vendor integrations, a frontend, additional environments)
are not yet scoped. This guide will gain an `Execution-02.md` once that
work starts — don't assume it exists yet.
