# SmartLoan Agentic Platform

A production-shaped **Amazon Bedrock Multi-Agent Collaboration** system for a
small-business loan lender: one Supervisor agent orchestrates 5 specialist
collaborator agents (Document Intake/OCR, KYB Verification, Risk &
Underwriting, Compliance & Fraud/AML, Loan Pricing & Offer) using both
**Function Schema** and **OpenAPI Schema** Action Groups. All infrastructure
is provisioned with Terraform (v1.15.7+).

See `Archieve/LOAN-PROJECT-IDEA.md` for the original idea this project
replaces/expands on, and the plan this was built from for the full
architecture rationale.

## Architecture

```
Client --(Cognito JWT)--> API Gateway (HTTP) --> Submit/Status Lambdas
                                                       |
                                                 Step Functions
                                                       |
                                          agent_invoker Lambda
                                                       |
                                        SUPERVISOR AGENT (Nova Lite)
                                        + Knowledge Base + Guardrail
                                                       |
        +---------------+---------------+---------------+---------------+
        |               |               |               |               |
  Document Intake   KYB Verify     Risk & Underwriting  Compliance/AML  Pricing & Offer
   (Function)        (OpenAPI)         (Function)         (OpenAPI)      (Function)
```

Full design detail (dual vector store, IAM, security posture, async
workflow) is documented inline as comments across `terraform/modules/*`.

## Prerequisites

- AWS CLI v2, configured with credentials that can create IAM roles, Bedrock
  Agents/Knowledge Bases/Guardrails, Lambda, DynamoDB, Step Functions, API
  Gateway, Cognito, S3, and (if selected) OpenSearch Serverless.
- Terraform >= 1.15.7.
- Python 3.12 (matches the Lambda runtime; needed to run tests locally).
- Bedrock model access enabled in your target region for:
  - `amazon.nova-lite-v1:0` (via its cross-region inference profile, default)
  - `amazon.titan-embed-text-v2:0` (embeddings)
- If you plan to use `vector_store_type = "OPENSEARCH_SERVERLESS"`: no extra
  account setup needed, but expect materially higher idle cost than
  `S3_VECTORS` (the default), since OpenSearch Serverless bills for OCUs even
  at rest.

## 1. Bootstrap remote state (once per AWS account)

```bash
cd terraform/bootstrap
terraform init
terraform apply -var="project_name=smartloan"
```

Copy the printed `state_bucket` value into
`terraform/environments/dev.backend.hcl` (and `prod.backend.hcl` if you'll
use that environment). State locking uses S3's native lockfile support
(Terraform >= 1.10), so no DynamoDB lock table is needed.

## 2. Deploy

```bash
cd terraform
terraform init -backend-config=environments/dev.backend.hcl
terraform plan -var-file=environments/dev.tfvars
terraform apply -var-file=environments/dev.tfvars
```

This provisions ~90+ resources: S3 buckets, KMS key, DynamoDB tables, the
Knowledge Base + vector store (S3 Vectors by default), the Guardrail, 5
collaborator agents + the Supervisor with native multi-agent collaboration
wiring, Step Functions, Cognito, and the HTTP API.

To use OpenSearch Serverless instead of S3 Vectors, override the variable:

```bash
terraform apply -var-file=environments/dev.tfvars -var="vector_store_type=OPENSEARCH_SERVERLESS"
```

Capture the outputs - you'll need `api_endpoint`, `cognito_user_pool_domain`,
`cognito_service_client_id`, and `cognito_service_client_secret` (sensitive -
run `terraform output cognito_service_client_secret` explicitly).

## 3. Load the Knowledge Base

Upload the sample lending-policy documents (`kb_documents/*.txt`) to the
policy-docs bucket - this triggers the EventBridge -> Lambda auto-sync
automatically:

```bash
terraform output -raw policy_docs_bucket_name
aws s3 cp ../kb_documents/underwriting_guidelines.txt s3://<bucket-name>/
aws s3 cp ../kb_documents/risk_classification_matrix.txt s3://<bucket-name>/
```

## 4. Get a Cognito access token

The service client uses the OAuth2 client-credentials flow:

```bash
DOMAIN=$(terraform output -raw cognito_user_pool_domain)
CLIENT_ID=$(terraform output -raw cognito_service_client_id)
CLIENT_SECRET=$(terraform output -raw cognito_service_client_secret)

TOKEN=$(curl -s -X POST \
  "https://${DOMAIN}.auth.us-east-1.amazoncognito.com/oauth2/token" \
  -u "${CLIENT_ID}:${CLIENT_SECRET}" \
  -d "grant_type=client_credentials&scope=loan-api/applications.readwrite" \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])")
```

## 5. Submit a loan application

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

Poll for the decision (a full 5-agent pass can take 30-90+ seconds):

```bash
curl "${API}/applications/<applicationId>" -H "Authorization: Bearer ${TOKEN}"
```

### More sample queries

- **Clear reject**: `netOperatingIncome=50000, annualDebtObligations=100000` (DSCR 0.5).
- **Manual-review boundary**: `netOperatingIncome=110000, annualDebtObligations=100000, industrySector=Hospitality` (DSCR 1.1, below the 1.40 high-volatility floor).
- **Document-driven intake**: upload a bank statement to the applicant-docs bucket first (`applications/<applicationId>/bank-statement.pdf`) and include `"documentKeys": ["applications/<applicationId>/bank-statement.pdf"]` in the submission so the Document Intake agent has something to OCR.

## Testing

```bash
# Unit tests (deterministic Lambda business logic - no AWS calls)
pip install -r tests/lambda/requirements-test.txt
pytest tests/lambda -v

# End-to-end smoke test against a deployed environment
pip install -r tests/smoke/requirements-smoke.txt
python tests/smoke/run_smoke_test.py \
  --api-endpoint "$(terraform -chdir=terraform output -raw api_endpoint)" \
  --cognito-domain "$(terraform -chdir=terraform output -raw cognito_user_pool_domain)" \
  --client-id "$(terraform -chdir=terraform output -raw cognito_service_client_id)" \
  --client-secret "$(terraform -chdir=terraform output -raw cognito_service_client_secret)"
```

## Troubleshooting

- **Supervisor answers without delegating**: check the Supervisor's
  instruction in `terraform/main.tf` (`module.agent_supervisor`) and confirm
  all 5 `aws_bedrockagent_agent_collaborator` resources show `ASSOCIATED` via
  `aws bedrock-agent list-agent-collaborators --agent-id <id> --agent-version DRAFT`.
- **Supervisor fails to prepare**: this is expected transiently during
  `terraform apply` - a SUPERVISOR agent can't be prepared before it has
  collaborators, which is why `prepare_agent = false` is set on its initial
  create; each collaborator association subsequently prepares it.
- **Provider version errors on S3 Vectors / OpenSearch resources**: this
  project pins genuinely new AWS provider surface (see comments in
  `terraform/modules/vectorstore-*`). Run `terraform init` and check the
  resolved provider version against the AWS provider changelog if a
  resource/argument name has drifted.
- **OpenSearch Serverless index creation fails (403)**: confirm the identity
  running `terraform apply` is included in the OpenSearch Serverless data
  access policy (`modules/vectorstore-opensearch` grants this automatically
  via `additional_data_access_principals`, but cached credentials / assumed
  roles can differ from `aws_caller_identity.current.arn` - re-run
  `aws sts get-caller-identity` to confirm).
- **504 / timeout calling the API directly**: don't call
  `bedrock-agent-runtime.invoke_agent` synchronously through API Gateway -
  that's exactly why this project is async (Step Functions). Always poll
  `GET /applications/{id}`.

## Cleanup

```bash
cd terraform
terraform destroy -var-file=environments/dev.tfvars
# then, only if you're done with the project entirely:
cd bootstrap && terraform destroy
```
