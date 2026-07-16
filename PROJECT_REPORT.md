# Project Report: SmartLoan Agentic Platform

## 1. Executive Summary

The **SmartLoan Agentic Platform** is a production-shaped, multi-agent AI
system for small-business loan underwriting, built on **Amazon Bedrock
Multi-Agent Collaboration**. It replaces manual, sequential loan review
(document collection, external verification, risk calculation, compliance
screening, and pricing, each typically handled by a different person or
system) with a coordinated team of five specialist AI agents supervised by a
single orchestrator, running end-to-end in minutes rather than days.

The platform demonstrates both Bedrock Action Group schema types across a
realistic five-domain pipeline (not a toy two-agent demo): **Function
Schema** for internal, deterministic Lambda tools, and **OpenAPI Schema**
for external-style REST verification services. It is provisioned entirely
through modular Terraform, with a Terraform-variable-driven choice between
two vector store backends for its Knowledge Base.

## 2. Detailed Project Description

A loan officer (or an automated intake channel) submits an application
through a Cognito-authenticated HTTP API. The request is queued
asynchronously (Step Functions) and handed to the **Supervisor Agent**
("Loan Orchestrator"), which sequences work across its five collaborators:

1. **Document Intake & OCR Agent** (Function Schema) - runs Amazon Textract
   against any uploaded bank statements or tax returns to extract structured
   financial fields.
2. **KYB / Financial Verification Agent** (OpenAPI Schema) - verifies
   business registration status and reconciles stated revenue against bank
   deposits (mocked internally - no third-party credentials required for
   this deployment).
3. **Risk & Underwriting Agent** (Function Schema) - computes the Debt
   Service Coverage Ratio (DSCR) and assigns a risk tier per company policy,
   with sector-specific overrides (e.g. higher minimum DSCR for
   high-volatility industries).
4. **Compliance & Fraud/AML Agent** (OpenAPI Schema) - screens the applicant
   against a sanctions/OFAC-style list and a fraud heuristic (also mocked
   internally).
5. **Loan Pricing & Offer Agent** (Function Schema) - once a risk tier is
   known, computes the approved amount, interest rate, term, and estimated
   monthly payment - or explicitly withholds pricing pending human review.

The Supervisor consults a **Bedrock Knowledge Base** of internal lending
policy documents throughout, citing the specific policy behind its final
recommendation, and operates under a **Bedrock Guardrail** that masks PII
(SSNs, bank account/routing numbers) and denies any reasoning based on
legally protected characteristics (ECOA/Regulation B).

## 3. Agentic Architecture & Native Multi-Agent Collaboration

Unlike a design that merely prompts one large model to "act like" several
roles, this platform uses Bedrock's **native multi-agent collaboration**
primitive: the Supervisor agent (`agent_collaboration = SUPERVISOR`) is
associated with each collaborator's specific, aliased agent version via
`aws_bedrockagent_agent_collaborator`, and Bedrock itself handles the
routing, sub-invocation, and conversation-history relay between them at
inference time - this project's Step Functions layer exists purely to
decouple that (potentially 30-90+ second) multi-agent exchange from the
public API's synchronous request/response timeout, not to reimplement the
orchestration logic.

| Agent | Schema | Tool |
|---|---|---|
| Document Intake & OCR | Function | Lambda -> Amazon Textract |
| KYB / Financial Verification | OpenAPI | Lambda (mocked registry/bank data) |
| Risk & Underwriting | Function | Lambda (deterministic DSCR/tier calc) |
| Compliance & Fraud/AML | OpenAPI | Lambda (mocked sanctions screening) |
| Loan Pricing & Offer | Function | Lambda (pricing engine) |

## 4. Business & Technical Benefits

**Business benefits**

- **Turnaround compression**: a full underwriting pass (document parsing,
  external verification, risk scoring, compliance screening, and pricing)
  completes in roughly one to two minutes of agent processing time, versus
  a multi-day manual cycle.
- **Consistent policy application**: every application is evaluated against
  the same Knowledge-Base-sourced policy thresholds, removing officer-to-
  officer variance in DSCR interpretation or exposure-cap application.
- **Auditable decisioning**: each agent's tool call and result is written to
  an append-only DynamoDB audit log, giving compliance and QA teams a
  step-by-step trace of *why* a decision was reached - not just the final
  answer.

**Technical benefits**

- **Schema flexibility without re-platforming**: Function Schema action
  groups let engineering wire up new internal Lambda tools with zero
  external contract overhead; OpenAPI Schema action groups let the same
  agent framework front real external REST vendors (Plaid, a credit bureau,
  a sanctions API) later by swapping the mock Lambda logic for a real HTTP
  call, without touching the agent or Supervisor configuration.
- **Cost-flexible vector storage**: the Knowledge Base's backing store is a
  single Terraform variable (`vector_store_type`) away from either
  **S3 Vectors** (serverless, pay-per-use, no idle compute cost) or
  **OpenSearch Serverless** (always-on OCUs, higher baseline cost, broader
  query capability) - letting the same codebase serve a cost-sensitive
  pilot and a higher-throughput production deployment.
- **State handled natively**: Bedrock's multi-agent collaboration manages
  conversation history and hand-off context between the Supervisor and its
  collaborators without an external cache layer.

## 5. Production Deployment & Security Governance

- **Infrastructure as Code**: 100% Terraform (>= 1.15.7), organized into
  purpose-scoped modules (`storage`, `dynamodb`, two `vectorstore-*`
  backends, `knowledge-base`, `guardrails`, `iam`, `lambda-functions`,
  `bedrock-agent` (reused for all 6 agents), `step-functions`, `api`,
  `observability`), with separate `dev`/`prod` tfvars and remote state keys.
- **Least-privilege IAM**: each agent has its own IAM role, scoped to
  `bedrock:InvokeModel*` on only the foundation model / inference profile in
  use, plus narrowly the permissions its role actually needs (Knowledge Base
  retrieve for the Supervisor only, collaborator invoke for the Supervisor
  only). Each tool Lambda's resource policy (`aws_lambda_permission`) is
  scoped to the ARN of its one owning agent, not a blanket wildcard - one
  agent cannot invoke another's tool.
- **PII protection**: applicant documents and structured data are encrypted
  at rest with a dedicated customer-managed KMS key; the Guardrail masks
  SSNs, bank account/routing numbers, and names in both directions
  (input/output) at inference time.
- **Authentication**: the public API is Cognito-JWT-authenticated end to
  end (a human-login "web" client and a machine-to-machine "service"
  client) - no unauthenticated endpoint exists anywhere in the stack.
- **Fair Lending alignment**: the Guardrail's denied-topics policy and every
  agent's instruction text explicitly exclude race, religion, national
  origin, sex, marital status, age, and receipt of public assistance income
  from consideration, consistent with ECOA / Regulation B.

## 6. Operational KPIs

| Metric | Manual baseline | SmartLoan target |
|---|---|---|
| Time to decision | Multiple business days | 1-2 minutes of agent processing |
| Policy consistency | Officer-dependent | 100% Knowledge-Base-sourced |
| Audit trail granularity | Case-note dependent | Per-tool-call, timestamped |
| Vector store cost (pilot scale) | N/A | Near-zero idle cost (S3 Vectors) |

## 7. What This Project Deliberately Does Not Do

- It does not call real third-party vendors (Plaid, a credit bureau, OFAC) -
  the KYB and Compliance agents use deterministic mock logic. Swapping in
  real vendors is a Lambda-body change, not an architecture change.
  This is a scope decision from the current build, not the only workable option.
- It does not make the final lending decision autonomously in every case -
  MANUAL_REVIEW and REJECTED risk tiers explicitly withhold pricing pending
  a human underwriter, by design, for regulatory and risk-management reasons.
