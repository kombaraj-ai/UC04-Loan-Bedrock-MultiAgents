"""Generates Docs/SmartLoan_Project_Report.docx.

Regenerate after Phase 2 (cloud deployment/live verification) or Phase 3
(CI/CD execution, real vendor integration) status changes - update the
content below and re-run:

    python Docs/generate_report.py

Requires: pip install python-docx
"""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
BLUE = RGBColor(0x2E, 0x74, 0xB5)
DARK_GRAY = RGBColor(0x33, 0x33, 0x33)
GRAY = RGBColor(0x55, 0x55, 0x55)
HEADER_FILL = "1F3A5F"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def add_centered(doc, text, size, color, bold=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    return p


def shade_cell(cell, color_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color_hex)
    tcPr.append(shd)


def set_cell(cell, text, size=10, bold=False, color=None, align=None):
    cell.text = ""
    p = cell.paragraphs[0]
    if align:
        p.alignment = align
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = color
    return p


def add_data_table(doc, headers, rows, col_widths=None, first_col_bold=False):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        shade_cell(cell, HEADER_FILL)
        set_cell(cell, h, size=10, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            bold = first_col_bold and i == 0
            set_cell(cells[i], str(val), size=10, bold=bold)
    if col_widths:
        for i, w in enumerate(col_widths):
            for row in table.rows:
                row.cells[i].width = Inches(w)
    return table


def add_metadata_table(doc, rows):
    table = doc.add_table(rows=0, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for label, value in rows:
        cells = table.add_row().cells
        set_cell(cells[0], label, size=10, bold=True)
        set_cell(cells[1], value, size=10)
        cells[0].width = Inches(1.6)
        cells[1].width = Inches(4.6)
    return table


def add_mono_block(doc, text, size=8.5):
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    cell = table.rows[0].cells[0]
    cell.text = ""
    lines = text.strip("\n").split("\n")
    p = cell.paragraphs[0]
    for i, line in enumerate(lines):
        if i > 0:
            p.add_run().add_break()
        run = p.add_run(line if line else " ")
        run.font.name = "Consolas"
        run.font.size = Pt(size)
    return table


def add_toc(doc):
    paragraph = doc.add_paragraph()
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-2" \\h \\z \\u'
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = 'Right-click here and choose "Update Field" (or press F9) to generate the table of contents.'
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r = run._r
    r.append(fld_begin)
    r.append(instr)
    r.append(fld_sep)
    r.append(placeholder)
    r.append(fld_end)


def bullets(doc, items):
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def para(doc, text):
    doc.add_paragraph(text)


def h1(doc, text):
    doc.add_heading(text, level=1)


def h2(doc, text):
    doc.add_heading(text, level=2)


# ---------------------------------------------------------------------------
# Document
# ---------------------------------------------------------------------------

doc = Document()
section = doc.sections[0]
section.left_margin = Inches(1.25)
section.right_margin = Inches(1.25)
section.top_margin = Inches(1.0)
section.bottom_margin = Inches(1.0)

style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(11)

# --- Cover page ---
for _ in range(4):
    doc.add_paragraph()
add_centered(doc, "SMARTLOAN AGENTIC PLATFORM", 30, NAVY, bold=True)
add_centered(doc, "A Multi-Agent Agentic AI System for Small-Business\nLoan Underwriting Automation", 15, BLUE)
doc.add_paragraph()
doc.add_paragraph()
add_centered(doc, "Project Report", 16, DARK_GRAY, bold=True)
add_centered(doc, "Built on Amazon Bedrock Multi-Agent Collaboration", 12, GRAY)
for _ in range(6):
    doc.add_paragraph()

add_metadata_table(doc, [
    ("Prepared for", "Small-Business Lending Operations & Compliance Stakeholders"),
    ("Domain", "Small-Business Loan Underwriting Automation"),
    ("Delivery Phase", "Phase 1 (Build the Agents) — Complete; Phase 2 (Cloud Deployment) & Phase 3 (CI/CD Execution) — Planned"),
    ("Status", "Infrastructure authored and statically validated (terraform validate, 21/21 unit tests passing); not yet applied to a live AWS account"),
    ("Document Date", "July 2026"),
])

doc.add_page_break()

# --- Table of contents ---
h1(doc, "Table of Contents")
add_toc(doc)
doc.add_page_break()

# --- 1. Executive Summary ---
h1(doc, "1. Executive Summary")
para(doc, "Small-scale business lenders routinely lose days per loan application to a manual, sequential workflow: reading applicant financial documents, verifying business registration and revenue, calculating a Debt Service Coverage Ratio (DSCR) and risk tier against internal policy, screening for sanctions and fraud, and only then pricing the loan — typically with each step touched by a different person or system.")
para(doc, "The SmartLoan Agentic Platform automates this entire workflow using a coordinated team of specialised AI agents built on Amazon Bedrock's native Multi-Agent Collaboration capability. Rather than a single large-language-model prompt attempting the whole underwriting judgement at once — an approach that is opaque, hard to govern, and prone to compliance mistakes — the system decomposes the work the way a real credit team would: a Document Intake & OCR agent, a KYB / Financial Verification agent, a Risk & Underwriting agent, a Compliance & Fraud/AML agent, and a Loan Pricing & Offer agent, each with a single clear responsibility, coordinated by a Supervisor agent (the “Loan Orchestrator”) that also consults a governed lending-policy Knowledge Base.")
para(doc, "The system's defining governance feature is that every consequential number — the DSCR, the risk tier, the interest rate, the sanctions match — is computed by deterministic, independently testable Lambda code invoked as an agent tool, never guessed by the language model; and a Bedrock Guardrail structurally prevents any reasoning based on legally protected characteristics, consistent with the Equal Credit Opportunity Act (ECOA) / Regulation B.")
para(doc, "This report covers the business rationale, the technical architecture, why an agentic multi-agent approach was chosen over a single-prompt chatbot, the reasoning behind Amazon Bedrock's native multi-agent collaboration and its two Action Group schema types, a worked example computed directly from the platform's own business logic, and the current delivery status: Phase 1 — Build the Agents is complete (infrastructure authored and statically validated; no live AWS deployment yet), with cloud deployment and live verification planned as Phase 2, and CI/CD execution plus real vendor integration planned as Phase 3.")

# --- 2. Business Context ---
h1(doc, "2. Business Context & Problem Statement")
h2(doc, "2.1 The Operational Bottleneck")
para(doc, "Small-scale lenders must synthesise several categories of information that almost always require separate systems or separate specialist review:")
bullets(doc, [
    "Applicant financial documents — bank statements and tax returns, typically requiring manual reading or basic OCR before the figures are usable.",
    "Business identity & revenue verification — confirming the business is legally registered and active, and that stated revenue is consistent with actual bank deposit activity.",
    "Risk & underwriting calculations — the Debt Service Coverage Ratio (DSCR) and a resulting risk tier, computed against the lender's own credit policy, with different thresholds for higher-volatility industries.",
    "Compliance & fraud/AML screening — checking the business against sanctions lists and internal fraud heuristics.",
    "Pricing — once risk is known, computing an interest rate, term, and monthly payment consistent with the lender's rate sheet and exposure limits.",
])
para(doc, "Today, assembling these five inputs into one compliant, underwriting-ready recommendation is a manual, sequential, multi-person process. It does not scale with application volume, is inconsistent from officer to officer, and carries real regulatory risk if any step is rushed under deadline pressure.")
h2(doc, "2.2 Why This Matters Now")
bullets(doc, [
    "Small-business borrowers increasingly expect fintech-speed turnaround; slow underwriting is a competitive disadvantage against alternative lenders.",
    "Fair-lending and AML compliance requirements are tightening, raising the cost of any inconsistency in how different loan officers apply the same policy.",
    "Generative AI has matured to the point where language generation is no longer the bottleneck — the bottleneck is trustworthy orchestration, grounding in real data, and enforceable policy governance, which is precisely what this system is built to solve.",
])

# --- 3. Proposed Solution ---
h1(doc, "3. Proposed Solution")
para(doc, "The SmartLoan Agentic Platform is a multi-agent system that ingests a single loan application — applicant/business details, requested amount, and optionally uploaded financial documents — and produces a policy-grounded underwriting recommendation automatically, with no manual assembly step required before a human loan officer's final sign-off.")
h2(doc, "3.1 What It Does, End to End")
bullets(doc, [
    "Accepts a loan application via a Cognito-authenticated REST API.",
    "Extracts structured financial fields from any uploaded bank statements or tax returns via OCR.",
    "Verifies the business's registration status and reconciles stated revenue against bank deposits.",
    "Computes the Debt Service Coverage Ratio and assigns a risk tier per the lender's own policy, with sector-specific overrides for higher-volatility industries.",
    "Screens the business against a sanctions/fraud watch-list.",
    "Prices the loan once a risk tier is known — or explicitly withholds pricing pending human review, by policy, for MANUAL_REVIEW or REJECTED tiers.",
    "Delivers the final recommendation asynchronously via a status-polling endpoint, citing the specific lending policy the recommendation relied on.",
])
h2(doc, "3.2 What Makes It Different From a Simple Chatbot")
para(doc, "A single chat-style LLM call could technically “answer” a loan question, but it would have no reliable way to guarantee the DSCR is actually calculated correctly (versus hallucinated), no systematic compliance/sanctions check, no enforced separation between an approved recommendation and one that must be held for human review, and no audit trail of how the recommendation was produced. This system is architected specifically to close those four gaps — the core justification for a multi-agent, tool-using design covered in Section 4.")

# --- 4. Why Agentic ---
h1(doc, "4. Why an Agentic AI Approach")
para(doc, "“Agentic AI” refers to systems where one or more AI agents autonomously plan, call tools, and take multi-step action toward a goal, rather than a single prompt-and-response call. This project deliberately uses Amazon Bedrock's native multi-agent collaboration, tool-calling, and policy-grounded architecture for concrete engineering and governance reasons:")
h2(doc, "4.1 Task Decomposition Mirrors How Underwriting Actually Works")
para(doc, "A real small-business loan decision is produced by several specialists, not one generalist. Mirroring that division of labour — an Intake agent that only extracts fields, a Verification agent that only checks registration/revenue, a Risk agent that only computes DSCR, a Compliance agent that only screens for sanctions/fraud, a Pricing agent that only prices — means each agent's instructions are short, unambiguous, and independently testable, producing materially more reliable output than asking one model to juggle extraction, verification, risk math, compliance, and pricing simultaneously.")
h2(doc, "4.2 Grounding Eliminates Hallucination Risk")
para(doc, "Every consequential number in the final recommendation — the DSCR, the risk tier, the interest rate, the sanctions match, the fraud score — is computed by a deterministic Lambda function invoked as an agent tool, never recalled from the model's memory. This is only possible because the system is built around tool-calling agents with access to real (in this deployment, intentionally mocked but structurally real) data systems, not a single free-text generation step.")
h2(doc, "4.3 Deterministic, Policy-Driven Decision Points")
para(doc, "The Risk & Underwriting and Loan Pricing & Offer agents do not return free-text opinion on the applicant's creditworthiness — their tools return structured, deterministic values (dscr, riskTier, interestRatePct, termMonths) that the Supervisor agent's synthesis, and any downstream system logic, can rely on, rather than trying to parse a lending decision out of prose.")
h2(doc, "4.4 Built-In Fair Lending Governance")
para(doc, "A Bedrock Guardrail is attached to the Supervisor and to the two agents that generate consumer-facing language (Compliance & Fraud/AML, Loan Pricing & Offer) that denies any reasoning based on race, religion, national origin, sex, marital status, age, or receipt of public assistance income — consistent with ECOA / Regulation B — and every agent's own instructions repeat this constraint explicitly. This is a structural property of the system, not a policy memo asking analysts to remember it.")
h2(doc, "4.5 Full Observability and Auditability")
para(doc, "Every Supervisor invocation captures the full Bedrock trace — each collaborator agent invoked, each tool call, each tool's result — and persists it to an append-only DynamoDB audit log keyed by application ID, alongside CloudWatch metrics, alarms, and X-Ray tracing across the request path. This gives compliance and engineering teams a complete, timestamped record of exactly which data was retrieved, what each agent concluded, and why a recommendation was reached.")
h2(doc, "4.6 Safe Escalation, Never Silent Failure")
para(doc, "The Loan Pricing & Offer agent has exactly two outcomes: a priced offer, or an explicit statement that pricing is withheld pending human underwriter review (for MANUAL_REVIEW or REJECTED risk tiers). Pricing is never fabricated for a tier that policy says requires a human — the pricing Lambda simply returns offerAvailable: false with a reason, rather than a number, when the tier isn't PREMIUM or STANDARD.")

# --- 5. Architecture ---
h1(doc, "5. System Architecture & Agent Collaboration")
para(doc, "The system is a Supervisor agent natively collaborating with five specialised collaborator agents via Amazon Bedrock's Multi-Agent Collaboration primitive (agent_collaboration = SUPERVISOR), each associated through a Bedrock-managed agent-collaborator relationship rather than a hand-rolled routing prompt. The diagram below shows the flow as implemented in Terraform.")
add_mono_block(doc, r"""
                          [ Client ]  --(Cognito JWT)-->
                                |
                     API Gateway (HTTP) --> Submit / Status Lambdas
                                |
                          Step Functions
                                |
                       agent_invoker Lambda
                                |
                    SUPERVISOR AGENT (Nova Lite)
                    + Knowledge Base + Guardrail
                                |
      +-----------+-------------+-------------+-----------+
      |           |             |             |           |
 Document      KYB Verify   Risk & Under-  Compliance/  Pricing &
 Intake/OCR   (OpenAPI)     writing        AML          Offer
 (Function)                (Function)     (OpenAPI)     (Function)
""")
h2(doc, "5.1 The Six Agents")
add_data_table(doc,
    ["Agent", "Schema", "Purpose", "Tool"],
    [
        ["Supervisor\n(Loan Orchestrator)", "n/a", "Sequences the five collaborators, consults the lending-policy Knowledge Base, and synthesises the final recommendation.", "Bedrock Knowledge Base"],
        ["Document Intake & OCR", "Function", "Extracts structured financial fields from uploaded bank statements / tax returns.", "Lambda → Amazon Textract"],
        ["KYB / Financial Verification", "OpenAPI", "Verifies business registration status and reconciles stated revenue against bank deposits.", "Lambda (mocked registry/bank data)"],
        ["Risk & Underwriting", "Function", "Computes DSCR and assigns a risk tier per policy, with sector-specific overrides.", "Lambda (deterministic math)"],
        ["Compliance & Fraud/AML", "OpenAPI", "Screens the business against a sanctions/fraud watch-list.", "Lambda (mocked sanctions screening)"],
        ["Loan Pricing & Offer", "Function", "Prices the loan once a risk tier is known, or withholds pricing pending review.", "Lambda (pricing engine)"],
    ],
    col_widths=[1.3, 0.9, 2.6, 1.6],
)
h2(doc, "5.2 The Sequenced Underwriting Workflow")
para(doc, "The Supervisor's instruction sequences the five collaborators in the order a real underwriting decision is actually built: intake → verification → risk → compliance → pricing, consulting the Knowledge Base for the specific policy threshold relevant at each step, and only pricing the loan once a risk tier exists. Because the collaboration is native to Bedrock — not orchestrated by external application code — the Supervisor can also adapt this sequence, for example skipping document intake entirely if the applicant supplied no documents, based on its own reasoning about what a given request actually needs.")
h2(doc, "5.3 Grounded Policy Layer")
para(doc, "The lending policy — DSCR tier thresholds, high-volatility sector overrides, revenue variance tolerance, sanctions/fraud escalation thresholds, exposure caps — is not embedded in any agent's prompt. It lives in a Bedrock Knowledge Base backed by a Terraform-selectable vector store (Amazon S3 Vectors by default, for near-zero idle cost; Amazon OpenSearch Serverless as an alternative for higher query throughput), auto-synced from a versioned S3 document corpus whenever a policy document is added or updated — so a policy change is a document edit, not a code or prompt change.")

# --- 6. Why Bedrock ---
h1(doc, "6. Why Amazon Bedrock Multi-Agent Collaboration")
para(doc, "Amazon Bedrock's Multi-Agent Collaboration was selected for this project for five concrete reasons.")
h2(doc, "6.1 Native Multi-Agent Orchestration, Not a Hand-Rolled Router")
para(doc, "Bedrock provides a first-class supervisor/collaborator primitive where the orchestrating agent sees the full conversation, decides which collaborators to invoke and in what order, and synthesises their outputs, without the project needing to write and maintain its own routing logic. Bedrock offers two collaboration modes — SUPERVISOR (full multi-step orchestration across collaborators) and SUPERVISOR_ROUTER (routes to exactly one best-suited collaborator) — and this system deliberately uses SUPERVISOR, because the workflow requires sequencing five specialists per application, not routing to a single one.")
h2(doc, "6.2 Two Action Group Schema Types for Two Integration Patterns")
para(doc, "Bedrock Action Groups support both a Function Schema (parameters defined directly against a Lambda, ideal for internal, deterministic tools) and an OpenAPI Schema (a REST contract, ideal for describing an external-style verification service). This project deliberately uses three Function Schema agents (Document Intake, Risk & Underwriting, Loan Pricing & Offer) and two OpenAPI Schema agents (KYB Verification, Compliance & Fraud/AML) to demonstrate both integration patterns across a realistic five-domain pipeline, and to keep a clean seam for swapping the OpenAPI agents' mocked logic for a real external vendor later without touching the agent configuration itself.")
h2(doc, "6.3 Model-Agnostic Foundation Model Choice")
para(doc, "Every agent's foundation model is a single Terraform variable (foundation_model_id), defaulting to Amazon Nova Lite via its cross-region inference profile. Swapping to a Claude model on Bedrock later is a one-line configuration change, not a re-architecture, because the agent, action-group, and IAM configuration are all model-agnostic by design.")
h2(doc, "6.4 Built-In Guardrails for Regulated Content")
para(doc, "Bedrock Guardrails are a native, versioned resource attachable to any agent, giving this system PII masking and Fair Lending denied-topic enforcement as infrastructure, not application code, with independently testable and versionable guardrail configuration.")
h2(doc, "6.5 Production-Ready, Infrastructure-as-Code Path to Scale")
para(doc, "Because every agent, Action Group, Knowledge Base, Guardrail, and piece of supporting infrastructure (DynamoDB, Step Functions, API Gateway, Cognito) is defined once as Terraform and instantiated per environment, the same code promotes cleanly from a dev environment to prod by variable file alone — see Section 7.2.")

# --- 7. Technical Implementation ---
h1(doc, "7. Technical Implementation Details")
h2(doc, "7.1 Technology Stack")
add_data_table(doc, ["Layer", "Choice"], [
    ["Infrastructure as Code", "Terraform ≥ 1.15.7; hashicorp/aws provider ≥ 6.27, < 7.0"],
    ["Agent platform", "Amazon Bedrock Multi-Agent Collaboration (Agents, Action Groups, Knowledge Base, Guardrails)"],
    ["Foundation model", "Amazon Nova Lite (us.amazon.nova-lite-v1:0 inference profile) — configurable, swappable to a Claude model"],
    ["Embedding model", "Amazon Titan Embed Text v2"],
    ["Vector store", "Amazon S3 Vectors (default, lowest idle cost) or Amazon OpenSearch Serverless — selected by a single Terraform variable"],
    ["Application/tool language", "Python 3.12 (AWS Lambda runtime)"],
    ["Application data store", "Amazon DynamoDB — LoanApplications (current state) and AuditLog (append-only per-agent trace)"],
    ["Async orchestration", "AWS Step Functions (decouples the API from Bedrock's multi-agent invocation latency)"],
    ["Public API & auth", "Amazon API Gateway (HTTP API) + Amazon Cognito (JWT authorizer; web and machine-to-machine clients)"],
    ["Observability", "Amazon CloudWatch (logs, dashboard, alarms) + AWS X-Ray tracing"],
    ["CI/CD", "GitHub Actions (fmt/validate/tflint/checkov/pytest on PR; environment-gated apply on merge)"],
], col_widths=[1.8, 4.4])
h2(doc, "7.2 Environment Strategy")
para(doc, "The system is designed for a clean promotion path across environments (dev, prod), differentiated purely by a Terraform variable file (environments/<env>.tfvars) and a separate remote-state key (environments/<env>.backend.hcl), never by code. A one-time bootstrap module (terraform/bootstrap) provisions the remote state bucket and lock table per AWS account before any environment is deployed.")
h2(doc, "7.3 API Surface")
bullets(doc, [
    "POST /applications — submit a loan application; returns 202 and an applicationId immediately (asynchronous by design — see Section 7.4).",
    "GET /applications/{id} — poll for the current status and, once ready, the synthesised recommendation and underlying decision data.",
])
h2(doc, "7.4 Reliability Engineering")
para(doc, "A full five-collaborator Bedrock invocation can take well beyond API Gateway's roughly 30-second integration timeout, so the public API is asynchronous by construction: the submit Lambda writes an initial DynamoDB record and starts a Step Functions execution, returning immediately; a dedicated agent_invoker Lambda (five-minute timeout) performs the actual Bedrock invoke_agent call, assembles the streamed completion and trace, and persists the result. The state machine's Retry/Catch behaviour ensures a failed invocation is retried once before being marked FAILED rather than left in an ambiguous state, and CloudWatch alarms watch orchestration failures, Lambda errors, and the API's 5xx rate.")
h2(doc, "7.5 Quality Assurance")
para(doc, "The deterministic business logic (DSCR/risk-tier calculation, the pricing engine, the mocked KYB and sanctions-screening logic) is covered by 21 passing pytest unit tests requiring no live AWS call. Every Terraform module passes terraform validate against the resolved provider version, and CI additionally runs tflint and Checkov static analysis. An end-to-end smoke-test script (tests/smoke/run_smoke_test.py) is authored and ready to exercise three representative scenarios — a clear approval, a clear rejection, and a manual-review boundary case — against a live, Cognito-authenticated deployment, pending Phase 2 (Section 12.2).")

# --- 8. Worked example ---
h1(doc, "8. Illustrative Underwriting Walkthrough — Worked Example")
para(doc, "The figures in this section were produced by executing the platform's actual Lambda business-logic functions (calculate_dscr, generate_loan_offer, verify_registration, verify_revenue, sanctions_screening) directly against the representative application below — they are genuine output of the shipped code, not invented numbers. They are not a live Bedrock agent invocation trace, since Phase 1 has not yet been applied to a live AWS account (Section 12); once deployed, the Supervisor agent will synthesise these same deterministic tool outputs into its final natural-language recommendation.")
h2(doc, "8.1 The Application")
add_metadata_table(doc, [
    ("Business name", "Riverbend Family Dental LLC"),
    ("Tax ID (TIN)", "56-4433221"),
    ("Requested amount", "$180,000"),
    ("Stated net operating income", "$220,000"),
    ("Stated annual debt obligations", "$125,000"),
    ("Industry sector", "Professional Services"),
    ("Stated annual revenue", "$610,000"),
    ("Verified trailing-12-month bank deposits", "$588,000"),
    ("Returning borrower", "Yes"),
])
h2(doc, "8.2 What Happens, Step by Step")
add_data_table(doc, ["Step", "Agent", "Tool Output"], [
    ["1", "KYB / Financial Verification", "Registration: ACTIVE, incorporated 2007-08-24 (mock registry output — a real vendor integration would return the applicant's actual registered legal name). Revenue variance: 3.61% (within the 15% policy tolerance — verified)."],
    ["2", "Risk & Underwriting", "DSCR = 1.76 (Professional Services is a standard, not high-volatility, sector — minimum required DSCR 1.00). Risk tier: PREMIUM."],
    ["3", "Compliance & Fraud/AML", "No sanctions list match. Fraud risk score: 9/99 (low). No manual review required."],
    ["4", "Loan Pricing & Offer", "PREMIUM tier → base rate, no risk premium. Approved amount $180,000 (within the $1,000,000 returning-borrower exposure cap). Rate 6.5%, term 84 months, estimated monthly payment $2,672.90."],
], col_widths=[0.6, 1.9, 4.1])
h2(doc, "8.3 Result")
add_data_table(doc, ["Metric", "Value"], [
    ["Registration status", "ACTIVE"],
    ["Revenue variance", "3.61% (verified)"],
    ["DSCR / Risk tier", "1.76 / PREMIUM"],
    ["Sanctions match / fraud score", "No match / 9 (low)"],
    ["Approved amount", "$180,000"],
    ["Interest rate / term", "6.5% / 84 months"],
    ["Estimated monthly payment", "$2,672.90"],
    ["Manual review required?", "No"],
], col_widths=[2.6, 3.0])
para(doc, "As a policy-enforcement check, the same walkthrough was re-run against a different TIN whose mock registration status resolves to INACTIVE: the KYB agent's finding alone — independent of an otherwise-qualifying PREMIUM-tier DSCR — is sufficient under company policy (Section 4 of kb_documents/underwriting_guidelines.txt) to make the business ineligible for funding, demonstrating that the pipeline's final recommendation depends on every agent's finding, not on risk score alone.")

# --- 9. Business Value ---
h1(doc, "9. Business Value — Cost & Turnaround Savings")
para(doc, "The figures below are an illustrative decision-support model built on reasonable, clearly stated assumptions about a small-scale lender's application workload. They are not an audited financial projection — actual savings should be validated against the specific lender's real application volume, staff allocation, and loaded labour cost.")
h2(doc, "9.1 Baseline: Manual Process (Today)")
add_data_table(doc, ["Activity", "Typical Time", "Typical Owner"], [
    ["Collect & read applicant documents", "0.5 – 1.0 hrs", "Loan Officer / Analyst"],
    ["Verify business registration & revenue", "0.5 – 1.0 hrs", "Underwriting Analyst"],
    ["Calculate DSCR & risk tier", "0.5 – 1.0 hrs", "Underwriting Analyst"],
    ["Compliance & sanctions screening", "0.5 – 1.0 hrs", "Compliance Officer"],
    ["Price the loan & prepare offer", "0.5 hrs", "Loan Officer"],
], col_widths=[2.6, 1.5, 2.0])
para(doc, "Illustrative total: roughly 2.5 – 4.5 person-hours of specialised staff time per application, frequently spread across multiple business days due to hand-offs between roles.")
h2(doc, "9.2 With the SmartLoan Agentic Platform")
add_data_table(doc, ["Activity", "Typical Time", "Typical Owner"], [
    ["Automated intake, verification, risk scoring, compliance screening, and pricing", "Seconds to 1–2 minutes", "The system (unattended)"],
    ["Human review & sign-off of an already-recommended decision", "5 – 15 minutes", "Loan Officer (spot-check, not first-draft assembly)"],
], col_widths=[3.4, 1.6, 2.0])
para(doc, "Illustrative total: roughly 0.1 – 0.3 person-hours of human time per application — a reduction of approximately 90–95% in specialised staff time per request.")
h2(doc, "9.3 Illustrative Annualised Impact")
add_data_table(doc, ["Metric", "Illustrative Value"], [
    ["Assumed application volume", "80 applications / month (960 / year)"],
    ["Assumed blended loaded staff cost", "$65 / hour"],
    ["Manual process — hours per application (midpoint)", "~3.5 hours"],
    ["Automated process — hours per application (midpoint)", "~0.2 hours"],
    ["Hours saved per application", "~3.3 hours"],
    ["Hours saved per year (at assumed volume)", "~3,168 hours"],
    ["Illustrative annual cost saving", "~$205,920"],
], col_widths=[3.6, 2.4])
para(doc, "These figures scale linearly with actual application volume. Beyond direct cost, the qualitative benefits are significant: faster turnaround as a competitive differentiator against fintech lenders, consistent policy application across every application regardless of which officer originally worked it, and freed-up analyst and compliance capacity redirected to higher-judgement work instead of manual assembly and cross-checking.")

# --- 10. Compliance ---
h1(doc, "10. Compliance, Risk & Governance")
para(doc, "Given the regulated nature of consumer and small-business lending, governance was treated as a first-class design requirement rather than an add-on, and is enforced structurally rather than by policy alone.")
bullets(doc, [
    "Fair Lending enforcement — a Bedrock Guardrail denies any reasoning based on race, religion, national origin, sex, marital status, age, or receipt of public assistance income, consistent with ECOA / Regulation B, reinforced by every agent's own instructions.",
    "PII protection — applicant documents and structured data are encrypted at rest with a dedicated customer-managed KMS key; the Guardrail masks SSNs, bank account/routing numbers, and names in both directions at inference time.",
    "Least-privilege IAM — each agent has its own IAM role scoped to only the foundation model / inference profile in use, plus only the permissions its role actually needs; each tool Lambda's resource policy is scoped to its one owning agent's ARN, not a wildcard.",
    "Bounded, observable escalation — MANUAL_REVIEW and REJECTED risk tiers explicitly withhold pricing pending human underwriter review rather than guessing.",
    "Full audit trail — every agent's tool call and result is captured in an append-only DynamoDB audit log, enabling after-the-fact review of exactly how any given recommendation was produced.",
    "Authenticated access only — the public API is Cognito-JWT-authenticated end to end; no unauthenticated endpoint exists anywhere in the stack.",
])

# --- 11. Advantages ---
h1(doc, "11. Advantages of This Agentic AI System")
bullets(doc, [
    "Speed at scale — recommendations that took hours to days can be produced in seconds to low minutes once deployed.",
    "Consistency — every application is evaluated against the same Knowledge-Base-sourced policy thresholds.",
    "Built-in governance — Fair Lending and PII protections are enforced automatically and cannot be bypassed or blended with unapproved content.",
    "Zero hallucination on the numbers — every figure is tool-retrieved from deterministic Lambda logic, not model memory.",
    "Full auditability — structured, correlated logs of every agent and tool decision support compliance review.",
    "Provider & model flexibility — the foundation model is a single configuration variable, not a re-architecture.",
    "Schema flexibility — both Function Schema (internal tools) and OpenAPI Schema (external-style services) are demonstrated, with a clean seam to swap mocked logic for real vendors.",
    "Extensibility — new agents (e.g. a portfolio-monitoring agent, a document-forgery-detection agent) can be added to the collaboration without altering existing agents' logic.",
    "Production-ready foundation — built entirely as modular, environment-promotable Terraform with no manual console steps.",
])

# --- 12. Status & Roadmap ---
h1(doc, "12. Current Status & Roadmap")
h2(doc, "12.1 Phase 1 (Build the Agents) — Complete")
para(doc, "All infrastructure and application code for the six-agent system has been authored and statically validated:")
bullets(doc, [
    "Modular Terraform (≥ 1.15.7) covering storage, DynamoDB, the dual vector-store switch, the Knowledge Base, Guardrails, IAM, all six Bedrock Agents with native multi-agent collaboration wiring, Step Functions, API Gateway + Cognito, and observability.",
    "All five tool Lambdas implemented and unit-tested (21/21 tests passing) — document intake/OCR, KYB verification, risk & underwriting, compliance/AML, and pricing.",
    "terraform validate passes cleanly against both vector-store variable values; two real provider-schema errors were found and fixed during this validation (see Section 13.3) before any AWS deployment was attempted.",
    "CI/CD workflows authored (GitHub Actions) for validation-on-PR and environment-gated apply.",
    "Not yet done: applying this infrastructure to a live AWS account, running a live Bedrock agent invocation, and executing the end-to-end smoke test against a real deployment.",
])
h2(doc, "12.2 Phase 2 (Cloud Deployment & Live Verification) — Planned")
para(doc, "Bootstrap remote state, apply the dev environment, load the lending-policy Knowledge Base documents, and live-verify that all five collaborator agents reach PREPARED status with ASSOCIATED collaborator relationships to the Supervisor, followed by a real end-to-end smoke-test run. See Section 13 for the detailed plan.")
h2(doc, "12.3 Phase 3 (CI/CD Execution & Real Vendor Integration) — Planned")
para(doc, "Execute the authored GitHub Actions pipelines against real AWS via OIDC, and — as an optional follow-on, not required for the core architecture — replace the KYB Verification and Compliance/AML agents' mocked Lambda logic with real vendor integrations (a business registry API, a bank-data aggregator, an OFAC/sanctions screening service) behind AWS Secrets Manager, with zero change to the agent or Action Group configuration itself.")
h2(doc, "12.4 Recommended Next Steps")
bullets(doc, [
    "Run terraform/bootstrap once per target AWS account to provision remote state.",
    "Apply the dev environment and confirm all six agents and the Knowledge Base reach a healthy state.",
    "Upload the sample kb_documents/*.txt policy files and confirm the auto-sync ingestion pipeline runs.",
    "Execute tests/smoke/run_smoke_test.py against the live deployment and inspect at least one full Bedrock trace to confirm the Supervisor genuinely delegates to all five collaborators.",
    "Wire the GitHub Actions AWS_GITHUB_OIDC_ROLE_ARN repo variable and exercise both CI workflows for real.",
    "Only after the above: evaluate real vendor integrations for the KYB and Compliance/AML agents.",
])

# --- 13. Planned Phase 2 ---
h1(doc, "13. Planned Phase 2: Cloud Deployment & Live Verification")
h2(doc, "13.1 Objective and Scope")
para(doc, "The objective of Phase 2 is to prove the system runs — for real, not just as validated Terraform — against a live AWS account, while preserving every governance property established in Phase 1 (grounded tool outputs, Fair Lending guardrails, bounded escalation). Scope is deliberately staged: bootstrap remote state first, apply infrastructure, load the policy corpus, then live-verify behaviour end-to-end — not assumed to work from a successful terraform plan alone.")
h2(doc, "13.2 Planned Deployment Steps")
bullets(doc, [
    "One-time: terraform/bootstrap creates the remote state S3 bucket and DynamoDB lock table.",
    "terraform init -backend-config=environments/dev.backend.hcl && terraform apply -var-file=environments/dev.tfvars.",
    "Upload kb_documents/underwriting_guidelines.txt and risk_classification_matrix.txt to the policy-docs bucket; confirm the EventBridge-triggered auto-sync Lambda starts a Knowledge Base ingestion job.",
    "Obtain a Cognito service-client access token and submit a test application via POST /applications.",
    "Poll GET /applications/{id} until DECISIONED, and inspect the Bedrock trace and DynamoDB audit log for that application.",
    "Run tests/smoke/run_smoke_test.py's three scenarios (clear approve, clear reject, manual-review boundary) end-to-end.",
])
h2(doc, "13.3 Risk Areas Already Found and Fixed Pre-Deployment")
para(doc, "Consistent with a verify-don't-guess discipline, terraform validate was run against the full configuration before any AWS credentials were involved, and caught two real defects that would otherwise have surfaced only during a live apply:")
bullets(doc, [
    "Two incorrect attribute references on the S3 Vectors resources (aws_s3vectors_vector_bucket.arn and aws_s3vectors_index.arn do not exist — the correct attributes are vector_bucket_arn and index_arn), found by inspecting the actual resolved provider schema rather than assumed from documentation examples.",
    "A missing required_providers declaration for the community OpenSearch provider inside the vectorstore-opensearch child module, without which terraform init fails as soon as that vector-store option is selected.",
])
para(doc, "Both were corrected and re-validated; terraform validate now passes cleanly against both vector-store variable values, and the resolved provider (hashicorp/aws v6.55.0 at validation time) is comfortably above the ≥ 6.27 floor this project requires.")
h2(doc, "13.4 What Remains Unverified Until First Apply")
bullets(doc, [
    "The Bedrock multi-agent collaborator prepare-agent ordering behaviour (Supervisor created with prepare_agent=false, then incrementally prepared by each collaborator association) has been designed against documented provider behaviour but not yet exercised against a live account.",
    "OpenSearch Serverless vector-index creation via the community opensearch provider has not yet been exercised against a live collection endpoint (relevant only if OPENSEARCH_SERVERLESS is selected instead of the default S3_VECTORS).",
    "No real Bedrock agent trace has yet been inspected to confirm the Supervisor genuinely delegates to all five collaborators end-to-end, as opposed to answering from its own reasoning.",
])

# --- 14. Conclusion ---
h1(doc, "14. Conclusion")
para(doc, "The SmartLoan Agentic Platform demonstrates that agentic AI, applied with the same engineering discipline as any other production financial-services system, can automate one of a small-business lender's most labour-intensive and compliance-sensitive workflows without compromising on governance. By decomposing the work across five specialised agents, grounding every figure in deterministic Lambda logic rather than model memory, and making Fair Lending compliance a structural property of the Guardrail and agent instructions rather than a manual checklist, the design targets response times measured in minutes instead of days, while producing a more consistent and auditable underwriting trail than the manual process it replaces. Phase 1 — Build the Agents — is complete: the full six-agent Bedrock Multi-Agent Collaboration system, its dual vector-store Knowledge Base, its async API, and its test suite are authored and statically validated. What remains is not a redesign, but a continuation of a foundation already built to work: applying this infrastructure to a live AWS account, live-verifying the agent collaboration end-to-end, executing the CI/CD pipelines for real, and — only as an optional follow-on — replacing the intentionally mocked verification services with real vendor integrations.")

# --- Appendix A ---
h1(doc, "Appendix A — Glossary")
add_data_table(doc, ["Term", "Definition"], [
    ["DSCR", "Debt Service Coverage Ratio — net operating income divided by annual debt obligations; the primary underwriting risk metric used by this system."],
    ["KYB", "Know Your Business — verifying a business's legal registration status and identity, analogous to KYC (Know Your Customer) for individuals."],
    ["AML / OFAC", "Anti-Money Laundering / Office of Foreign Assets Control — sanctions-list screening required before extending credit."],
    ["ECOA / Regulation B", "The Equal Credit Opportunity Act and its implementing regulation — prohibits credit decisions based on protected characteristics such as race, religion, or national origin."],
    ["Agentic AI", "AI systems in which one or more autonomous agents plan, use tools, and take multi-step action toward a goal, rather than producing a single one-shot response."],
    ["Bedrock Agent", "An Amazon Bedrock resource that pairs a foundation model with instructions and callable tools (Action Groups)."],
    ["Multi-Agent Collaboration", "Amazon Bedrock's native capability for one Supervisor agent to orchestrate multiple Collaborator agents without external routing code."],
    ["Action Group", "The mechanism by which a Bedrock Agent calls a tool (an AWS Lambda function), described via either a Function Schema or an OpenAPI Schema."],
    ["Function Schema", "An Action Group schema type where parameters are defined directly against the Lambda, ideal for internal, deterministic tools."],
    ["OpenAPI Schema", "An Action Group schema type describing a REST contract, ideal for external-style verification services."],
    ["Guardrail", "A versioned Amazon Bedrock resource enforcing content policy (PII masking, denied topics) at inference time, attachable to any agent."],
    ["Knowledge Base", "An Amazon Bedrock resource providing Retrieval-Augmented Generation (RAG) over a document corpus — here, the lender's internal policy documents."],
    ["Amazon S3 Vectors", "A serverless, pay-per-use vector store option for a Bedrock Knowledge Base, used as this project's default for near-zero idle cost."],
    ["Amazon OpenSearch Serverless", "An always-on, higher-throughput vector store alternative for a Bedrock Knowledge Base, selectable via a single Terraform variable."],
    ["Terraform", "The infrastructure-as-code tool used to define and provision every AWS resource this system needs in a version-controlled, reproducible way."],
    ["IAM", "AWS Identity and Access Management — controls exactly which AWS resource can access which other AWS resource; used here for least-privilege, per-agent scoping."],
    ["Step Functions", "The AWS service used to decouple the public API from Bedrock's multi-agent invocation latency, providing durable async execution and status tracking."],
    ["Cognito", "The AWS service providing JWT-based authentication for the public API, via both a human-login client and a machine-to-machine client."],
], col_widths=[1.6, 4.6])

# --- Appendix B ---
h1(doc, "Appendix B — Reference Documentation")
para(doc, "This report summarises the system for a business and governance audience. The following companion documents, maintained alongside the codebase, provide full technical depth for engineering teams:")
bullets(doc, [
    "README.md — prerequisites, deployment walkthrough, sample queries, and troubleshooting.",
    "PROJECT_REPORT.md — the original engineering-oriented project report covering architecture and business rationale.",
    "CLAUDE.md — codebase guidance for AI coding assistants: commands, module build order, and the non-obvious architectural decisions.",
    "terraform/modules/*/main.tf — inline comments document the reasoning behind each module's design, including known provider gotchas.",
    "kb_documents/*.txt — the exact lending policy documents enforced by the Risk & Underwriting and Compliance agents.",
    "tests/lambda/*.py and tests/smoke/run_smoke_test.py — the automated test suite referenced in Section 7.5.",
])

doc.add_paragraph()
add_centered(doc, "— End of Report —", 11, GRAY)

doc.save("Docs/SmartLoan_Project_Report.docx")
print("Saved Docs/SmartLoan_Project_Report.docx")
