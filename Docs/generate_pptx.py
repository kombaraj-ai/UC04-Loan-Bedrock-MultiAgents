"""Generates Docs/SmartLoan_Project_Presentation.pptx.

Regenerate after architecture or status changes - update the content below
and re-run:

    python Docs/generate_pptx.py

Requires: pip install python-pptx
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.oxml.ns import qn
from pptx.oxml import parse_xml

# ---------------------------------------------------------------------------
# Brand palette (matches Docs/generate_report.py)
# ---------------------------------------------------------------------------
NAVY = RGBColor(0x1F, 0x3A, 0x5F)
BLUE = RGBColor(0x2E, 0x74, 0xB5)
LIGHT_BLUE = RGBColor(0xDC, 0xE9, 0xF7)
DARK_GRAY = RGBColor(0x33, 0x33, 0x33)
GRAY = RGBColor(0x55, 0x55, 0x55)
LIGHT_GRAY = RGBColor(0xF2, 0xF4, 0xF7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x2E, 0x8B, 0x57)
AMBER = RGBColor(0xC7, 0x7B, 0x00)
BORDER = RGBColor(0xB9, 0xC7, 0xD6)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

prs = Presentation()
prs.slide_width = SLIDE_W
prs.slide_height = SLIDE_H
BLANK = prs.slide_layouts[6]

SLIDE_NUM = {"n": 0}

# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------

def new_slide():
    s = prs.slides.add_slide(BLANK)
    SLIDE_NUM["n"] += 1
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, SLIDE_H)
    bg.fill.solid()
    bg.fill.fore_color.rgb = WHITE
    bg.line.fill.background()
    bg.shadow.inherit = False
    s.shapes._spTree.remove(bg._element)
    s.shapes._spTree.insert(2, bg._element)
    return s


def add_footer(slide, section):
    box = slide.shapes.add_textbox(Inches(0.4), Inches(7.12), Inches(8), Inches(0.3))
    tf = box.text_frame
    tf.margin_top = 0
    tf.margin_bottom = 0
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = f"SmartLoan Agentic Platform  |  {section}"
    run.font.size = Pt(9)
    run.font.color.rgb = GRAY

    num = slide.shapes.add_textbox(Inches(12.5), Inches(7.12), Inches(0.6), Inches(0.3))
    tf2 = num.text_frame
    tf2.margin_top = 0
    p2 = tf2.paragraphs[0]
    p2.alignment = PP_ALIGN.RIGHT
    r2 = p2.add_run()
    r2.text = str(SLIDE_NUM["n"])
    r2.font.size = Pt(9)
    r2.font.color.rgb = GRAY


def add_title_bar(slide, title, subtitle=None, section="", bar_color=NAVY):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, Inches(1.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = bar_color
    bar.line.fill.background()
    bar.shadow.inherit = False

    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(1.05), SLIDE_W, Pt(3))
    accent.fill.solid()
    accent.fill.fore_color.rgb = BLUE
    accent.line.fill.background()
    accent.shadow.inherit = False

    box = slide.shapes.add_textbox(Inches(0.45), Inches(0.12), Inches(12.4), Inches(0.6))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.size = Pt(26)
    r.font.bold = True
    r.font.color.rgb = WHITE

    if subtitle:
        p2 = tf.add_paragraph()
        r2 = p2.add_run()
        r2.text = subtitle
        r2.font.size = Pt(13)
        r2.font.color.rgb = LIGHT_BLUE

    add_footer(slide, section)


def _set_arrow(connector, head=False, tail=True):
    ln = connector.line._get_or_add_ln()
    if tail:
        el = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
        ln.append(el)
    if head:
        el = ln.makeelement(qn("a:headEnd"), {"type": "triangle", "w": "med", "len": "med"})
        ln.append(el)


def add_arrow(slide, x1, y1, x2, y2, color=BLUE, width_pt=1.5, dashed=False, connector_type=MSO_CONNECTOR.STRAIGHT):
    conn = slide.shapes.add_connector(connector_type, x1, y1, x2, y2)
    conn.line.color.rgb = color
    conn.line.width = Pt(width_pt)
    _set_arrow(conn, tail=True)
    if dashed:
        ln = conn.line._get_or_add_ln()
        d = ln.makeelement(qn("a:prstDash"), {"val": "dash"})
        ln.append(d)
    return conn


def add_box(slide, text, x, y, w, h, fill=WHITE, line=BLUE, font_color=DARK_GRAY,
            size=10, bold=False, shape=MSO_SHAPE.ROUNDED_RECTANGLE, align=PP_ALIGN.CENTER,
            line_width=1.25):
    box = slide.shapes.add_shape(shape, x, y, w, h)
    box.fill.solid()
    box.fill.fore_color.rgb = fill
    box.line.color.rgb = line
    box.line.width = Pt(line_width)
    box.shadow.inherit = False
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(3)
    tf.margin_right = Pt(3)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    lines = text.split("\n")
    for i, line_text in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line_text
        r.font.size = Pt(size if i == 0 else size - 1.5)
        r.font.bold = bold if i == 0 else False
        r.font.color.rgb = font_color
    return box


def add_label(slide, text, x, y, w, h, size=11, color=DARK_GRAY, bold=False,
              align=PP_ALIGN.LEFT, italic=False):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return box


def add_bullets(slide, items, x, y, w, h, size=16, color=DARK_GRAY, bullet_color=BLUE,
                 space_after=10, bold_lead=True):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        if isinstance(item, tuple):
            lead, rest = item
            r1 = p.add_run()
            r1.text = "▪  " + lead
            r1.font.size = Pt(size)
            r1.font.bold = True
            r1.font.color.rgb = bullet_color
            r2 = p.add_run()
            r2.text = "  " + rest
            r2.font.size = Pt(size)
            r2.font.color.rgb = color
        else:
            r1 = p.add_run()
            r1.text = "▪  "
            r1.font.size = Pt(size)
            r1.font.color.rgb = bullet_color
            r2 = p.add_run()
            r2.text = item
            r2.font.size = Pt(size)
            r2.font.color.rgb = color
    return box


def add_table(slide, headers, rows, x, y, w, h, col_widths=None, header_fill=NAVY,
              font_size=11):
    table_shape = slide.shapes.add_table(len(rows) + 1, len(headers), x, y, w, h)
    table = table_shape.table
    if col_widths:
        total = sum(col_widths)
        for i, cw in enumerate(col_widths):
            table.columns[i].width = Emu(int(w * (cw / total)))
    for i, htext in enumerate(headers):
        cell = table.cell(0, i)
        cell.fill.solid()
        cell.fill.fore_color.rgb = header_fill
        cell.margin_top = Pt(3)
        cell.margin_bottom = Pt(3)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = htext
        r.font.bold = True
        r.font.size = Pt(font_size)
        r.font.color.rgb = WHITE
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = table.cell(ri + 1, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = LIGHT_GRAY if ri % 2 == 0 else WHITE
            cell.margin_top = Pt(3)
            cell.margin_bottom = Pt(3)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if ci > 0 else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = str(val)
            r.font.size = Pt(font_size - 1)
            r.font.color.rgb = DARK_GRAY
            r.font.bold = (ci == 0)
    return table


def add_kpi_card(slide, x, y, w, h, value, label, color=BLUE):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    card.fill.solid()
    card.fill.fore_color.rgb = LIGHT_GRAY
    card.line.color.rgb = color
    card.line.width = Pt(1.5)
    card.shadow.inherit = False
    tf = card.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_top = Pt(4)
    tf.margin_bottom = Pt(4)
    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    r1 = p1.add_run()
    r1.text = value
    r1.font.size = Pt(24)
    r1.font.bold = True
    r1.font.color.rgb = color
    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run()
    r2.text = label
    r2.font.size = Pt(10.5)
    r2.font.color.rgb = DARK_GRAY


# ===========================================================================
# Slide 1 - Title
# ===========================================================================
s = new_slide()
band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, SLIDE_H)
band.fill.solid()
band.fill.fore_color.rgb = NAVY
band.line.fill.background()
band.shadow.inherit = False

accent = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(4.55), SLIDE_W, Pt(3))
accent.fill.solid()
accent.fill.fore_color.rgb = BLUE
accent.line.fill.background()
accent.shadow.inherit = False

add_label(s, "SMARTLOAN AGENTIC PLATFORM", Inches(0.8), Inches(2.55), Inches(11.7), Inches(1.1),
          size=40, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
add_label(s, "A Multi-Agent AI System for Small-Business Loan Underwriting Automation",
          Inches(0.8), Inches(3.55), Inches(11.7), Inches(0.6), size=17, color=LIGHT_BLUE,
          align=PP_ALIGN.CENTER)
add_label(s, "Built on Amazon Bedrock Multi-Agent Collaboration  •  Terraform Infrastructure-as-Code",
          Inches(0.8), Inches(4.75), Inches(11.7), Inches(0.5), size=13, color=BORDER,
          align=PP_ALIGN.CENTER, italic=True)
add_label(s, "Project Overview  |  Phase 1 (Build the Agents) Complete  |  July 2026",
          Inches(0.8), Inches(6.6), Inches(11.7), Inches(0.5), size=12, color=WHITE,
          align=PP_ALIGN.CENTER)

# ===========================================================================
# Slide 2 - Executive Summary
# ===========================================================================
s = new_slide()
add_title_bar(s, "Executive Summary", "Replacing a multi-day manual underwriting cycle with a governed AI agent team",
              section="Executive Summary")
add_bullets(s, [
    ("The problem: ", "small-business loan underwriting requires document reading, business/revenue verification, DSCR risk scoring, sanctions/AML screening, and pricing — typically five separate hand-offs across days."),
    ("The solution: ", "a Supervisor agent (“Loan Orchestrator”) natively orchestrates 5 specialist Bedrock agents, grounded in a lending-policy Knowledge Base, producing a policy-cited recommendation in minutes."),
    ("The governance: ", "every consequential number (DSCR, rate, sanctions match) is computed by deterministic Lambda tools, never guessed by the model; a Bedrock Guardrail structurally enforces Fair Lending (ECOA/Reg B) rules."),
    ("The delivery: ", "100% Terraform infrastructure-as-code across storage, Knowledge Base, Guardrails, 6 Bedrock agents, async Step Functions orchestration, and a Cognito-secured API."),
], Inches(0.6), Inches(1.35), Inches(12.1), Inches(4.6), size=17, space_after=16)

add_kpi_card(s, Inches(0.6), Inches(6.15), Inches(2.9), Inches(0.85), "5", "Specialist collaborator agents", BLUE)
add_kpi_card(s, Inches(3.65), Inches(6.15), Inches(2.9), Inches(0.85), "2", "Action Group schema types\n(Function + OpenAPI)", BLUE)
add_kpi_card(s, Inches(6.7), Inches(6.15), Inches(2.9), Inches(0.85), "1-2 min", "Target time to decision", GREEN)
add_kpi_card(s, Inches(9.75), Inches(6.15), Inches(2.95), Inches(0.85), "21/21", "Lambda unit tests passing", GREEN)

# ===========================================================================
# Slide 3 - Business Problem
# ===========================================================================
s = new_slide()
add_title_bar(s, "The Business Problem", "Five specialist steps, one manual, sequential process", section="Business Context")
add_table(s,
    ["Step", "Typical Owner", "Typical Time"],
    [
        ["1. Collect & read applicant documents", "Loan Officer / Analyst", "0.5 – 1.0 hrs"],
        ["2. Verify business registration & revenue", "Underwriting Analyst", "0.5 – 1.0 hrs"],
        ["3. Calculate DSCR & risk tier", "Underwriting Analyst", "0.5 – 1.0 hrs"],
        ["4. Compliance & sanctions screening", "Compliance Officer", "0.5 – 1.0 hrs"],
        ["5. Price the loan & prepare offer", "Loan Officer", "0.5 hrs"],
    ],
    Inches(0.6), Inches(1.4), Inches(9.3), Inches(2.6), col_widths=[3.4, 2.2, 1.6], font_size=13)
add_label(s, "≈ 2.5 – 4.5 person-hours of specialised staff time per application — frequently spread across multiple business days due to hand-offs between roles.",
          Inches(0.6), Inches(4.2), Inches(9.3), Inches(0.7), size=13, color=GRAY, italic=True)
add_bullets(s, [
    "Fintech-speed competitors set the turnaround bar; slow underwriting is a competitive disadvantage.",
    "Fair-lending and AML compliance requirements are tightening, raising the cost of officer-to-officer inconsistency.",
    "Generative AI's bottleneck today is trustworthy orchestration and policy grounding — not language generation.",
], Inches(10.1), Inches(1.4), Inches(2.65), Inches(0), size=11.5, space_after=10)

# ===========================================================================
# Slide 4 - Proposed Solution
# ===========================================================================
s = new_slide()
add_title_bar(s, "The Proposed Solution", "One coordinated AI agent team replaces the five-step manual hand-off", section="Solution Overview")
steps = [
    ("1", "Document Intake\n& OCR", "Extract financial fields from bank statements / tax returns"),
    ("2", "KYB / Financial\nVerification", "Confirm registration status; reconcile revenue vs. deposits"),
    ("3", "Risk &\nUnderwriting", "Compute DSCR and assign risk tier per policy"),
    ("4", "Compliance &\nFraud/AML", "Screen for sanctions matches and fraud risk"),
    ("5", "Loan Pricing\n& Offer", "Price the loan, or withhold pending human review"),
]
x0 = Inches(0.5)
w = Inches(2.28)
gap = Inches(0.18)
y0 = Inches(2.0)
for i, (num, title, desc) in enumerate(steps):
    x = Emu(x0 + i * (w + gap))
    circ = add_box(s, num, x, y0, Inches(0.5), Inches(0.5), fill=BLUE, line=BLUE, font_color=WHITE,
                    size=16, bold=True, shape=MSO_SHAPE.OVAL)
    circ.left = Emu(int(x + (w - Inches(0.5)) / 2))
    add_box(s, title, x, Inches(2.65), w, Inches(0.75), fill=NAVY, line=NAVY, font_color=WHITE,
            size=13, bold=True, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    add_box(s, desc, x, Inches(3.5), w, Inches(1.5), fill=LIGHT_GRAY, line=BORDER, font_color=DARK_GRAY,
            size=11.5, shape=MSO_SHAPE.RECTANGLE)
    if i < 4:
        ax1 = Emu(int(x + w))
        ax2 = Emu(int(ax1 + gap))
        add_arrow(s, ax1, Inches(2.95), ax2, Inches(2.95), color=BLUE, width_pt=2)

add_bullets(s, [
    "Submitted via a Cognito-authenticated REST API; processed asynchronously (30-90+ sec full pass).",
    "Every recommendation cites the specific internal lending policy the Supervisor relied on.",
    "MANUAL_REVIEW / REJECTED tiers explicitly withhold pricing pending human sign-off — never fabricated.",
], Inches(0.5), Inches(5.35), Inches(12.3), Inches(1.5), size=14, space_after=8)

# ===========================================================================
# Slide 5 - Why Agentic AI
# ===========================================================================
s = new_slide()
add_title_bar(s, "Why an Agentic, Multi-Agent Approach", "Not a single chatbot prompt — a governed team of tool-using specialists",
              section="Design Rationale")
add_bullets(s, [
    ("Task decomposition mirrors real underwriting: ", "each agent's instructions are short, unambiguous, and independently testable."),
    ("Grounding eliminates hallucination: ", "every DSCR, rate, and sanctions result comes from a deterministic Lambda tool call, never model memory."),
    ("Deterministic, policy-driven decision points: ", "Risk and Pricing agents return structured values, not free-text opinion."),
    ("Built-in Fair Lending governance: ", "a Bedrock Guardrail structurally denies reasoning on protected characteristics (ECOA/Reg B)."),
    ("Full observability & auditability: ", "every Supervisor trace — each collaborator, each tool call — is persisted to an append-only audit log."),
    ("Safe escalation, never silent failure: ", "pricing is explicitly withheld for MANUAL_REVIEW/REJECTED tiers, by design."),
], Inches(0.6), Inches(1.35), Inches(12.1), Inches(5.5), size=16.5, space_after=14)

# ===========================================================================
# Slide 6 - The Six Agents
# ===========================================================================
s = new_slide()
add_title_bar(s, "The Six-Agent Team", "One Supervisor, five specialist collaborators, native Bedrock multi-agent collaboration",
              section="Agent Roster")
add_table(s,
    ["Agent", "Schema", "Purpose", "Tool"],
    [
        ["Supervisor\n(Loan Orchestrator)", "n/a", "Sequences the 5 collaborators, consults the Knowledge Base, synthesises the final recommendation.", "Bedrock Knowledge Base + Guardrail"],
        ["Document Intake & OCR", "Function", "Extracts structured financial fields from uploaded documents.", "Lambda → Amazon Textract"],
        ["KYB / Financial Verification", "OpenAPI", "Verifies business registration; reconciles stated revenue vs. bank deposits.", "Lambda (mocked registry/bank data)"],
        ["Risk & Underwriting", "Function", "Computes DSCR and assigns risk tier per policy, sector overrides.", "Lambda (deterministic math)"],
        ["Compliance & Fraud/AML", "OpenAPI", "Screens the business against a sanctions/fraud watch-list.", "Lambda (mocked sanctions screening)"],
        ["Loan Pricing & Offer", "Function", "Prices the loan once risk tier is known, or withholds pending review.", "Lambda (pricing engine)"],
    ],
    Inches(0.5), Inches(1.35), Inches(12.35), Inches(4.6), col_widths=[2.1, 1.1, 4.3, 2.6], font_size=12.5)
add_label(s, "Supervisor uses agent_collaboration = SUPERVISOR (full sequencing across all 5), not SUPERVISOR_ROUTER (single best-match routing).",
          Inches(0.5), Inches(6.15), Inches(12.35), Inches(0.5), size=11.5, color=GRAY, italic=True)

# ===========================================================================
# Slide 7 - Architecture Diagram (full AWS resources)
# ===========================================================================
s = new_slide()
add_title_bar(s, "End-to-End AWS Architecture", "All resources provisioned by Terraform — storage → vector store → KB → agents → async orchestration → API",
              section="Architecture")

# --- Row: Client ---
client = add_box(s, "Client / Loan Officer", Inches(5.4), Inches(1.15), Inches(2.5), Inches(0.36),
                  fill=NAVY, line=NAVY, font_color=WHITE, size=10, bold=True)

# --- Row: Cognito + API Gateway ---
cognito = add_box(s, "Amazon Cognito\n(JWT: web + service client)", Inches(3.55), Inches(1.68), Inches(2.6), Inches(0.5),
                   fill=LIGHT_GRAY, line=BLUE, size=9)
apigw = add_box(s, "API Gateway (HTTP API)\nPOST /applications | GET /applications/{id}", Inches(6.35), Inches(1.68), Inches(3.4), Inches(0.5),
                 fill=LIGHT_GRAY, line=BLUE, size=9)
add_arrow(s, Emu(int(client.left + client.width / 2)), client.top + client.height,
          Emu(int(apigw.left + apigw.width / 2)), apigw.top, color=BLUE)
add_arrow(s, Emu(int(cognito.left + cognito.width)), Emu(int(cognito.top + cognito.height / 2)),
          apigw.left, Emu(int(apigw.top + apigw.height / 2)), color=GRAY, width_pt=1, dashed=True)

# --- Row: Submit / Status Lambdas ---
submit = add_box(s, "api_submit Lambda", Inches(5.35), Inches(2.36), Inches(1.9), Inches(0.4), fill=WHITE, line=BLUE, size=9)
status = add_box(s, "api_status Lambda", Inches(7.4), Inches(2.36), Inches(1.9), Inches(0.4), fill=WHITE, line=BLUE, size=9)
add_arrow(s, Emu(int(apigw.left + apigw.width * 0.35)), apigw.top + apigw.height,
          Emu(int(submit.left + submit.width / 2)), submit.top, color=BLUE)
add_arrow(s, Emu(int(apigw.left + apigw.width * 0.75)), apigw.top + apigw.height,
          Emu(int(status.left + status.width / 2)), status.top, color=BLUE)

# --- Row: Step Functions ---
sfn = add_box(s, "AWS Step Functions\n(decouples the 30-90+ sec agent pass from API Gateway's ~30s timeout)",
              Inches(4.4), Inches(2.98), Inches(4.9), Inches(0.52), fill=AMBER, line=AMBER, font_color=WHITE, size=10, bold=True)
add_arrow(s, Emu(int(submit.left + submit.width / 2)), submit.top + submit.height,
          Emu(int(sfn.left + sfn.width * 0.4)), sfn.top, color=BLUE)

# --- Row: agent_invoker Lambda ---
invoker = add_box(s, "agent_invoker Lambda\n(5-min timeout; invoke_agent call + trace assembly)",
                   Inches(4.65), Inches(3.64), Inches(4.4), Inches(0.44), fill=WHITE, line=AMBER, size=9.5)
add_arrow(s, Emu(int(sfn.left + sfn.width / 2)), sfn.top + sfn.height,
          Emu(int(invoker.left + invoker.width / 2)), invoker.top, color=AMBER)

# --- Row: KB / Supervisor / Guardrail ---
kb = add_box(s, "Bedrock Knowledge Base\n(lending policy RAG)", Inches(0.35), Inches(4.2), Inches(2.0), Inches(0.62),
             fill=LIGHT_BLUE, line=NAVY, size=9)
vstore = add_box(s, "Vector Store\nS3 Vectors (default) or\nOpenSearch Serverless", Inches(0.35), Inches(4.95), Inches(2.0), Inches(0.62),
                  fill=LIGHT_GRAY, line=BLUE, size=8.5)
add_arrow(s, Emu(int(kb.left + kb.width / 2)), kb.top + kb.height, Emu(int(vstore.left + vstore.width / 2)), vstore.top, color=BLUE, width_pt=1)

supervisor = add_box(s, "SUPERVISOR AGENT\n(Amazon Nova Lite FM)\nagent_collaboration = SUPERVISOR",
                      Inches(2.6), Inches(4.15), Inches(3.9), Inches(0.72), fill=NAVY, line=NAVY, font_color=WHITE, size=11, bold=True)
add_arrow(s, Emu(int(invoker.left + invoker.width / 2)), invoker.top + invoker.height,
          Emu(int(supervisor.left + supervisor.width / 2)), supervisor.top, color=AMBER)
add_arrow(s, kb.left + kb.width, Emu(int(kb.top + kb.height / 2)), supervisor.left, Emu(int(supervisor.top + supervisor.height / 2)), color=NAVY, width_pt=1)

guardrail = add_box(s, "Bedrock Guardrail\nPII masking + Fair Lending\ndenied-topics policy", Inches(6.75), Inches(4.15), Inches(2.05), Inches(0.72),
                     fill=LIGHT_BLUE, line=NAVY, size=8.5)
add_arrow(s, supervisor.left + supervisor.width, Emu(int(supervisor.top + supervisor.height / 2)),
          guardrail.left, Emu(int(guardrail.top + guardrail.height / 2)), color=NAVY, width_pt=1)

alarm = add_box(s, "CloudWatch + X-Ray\nlogs / dashboard / alarms\nacross the request path", Inches(9.05), Inches(4.15), Inches(1.9), Inches(0.72),
                 fill=LIGHT_GRAY, line=GRAY, size=8.5)
audit = add_box(s, "DynamoDB\nLoanApplications + AuditLog\n(append-only trace)", Inches(11.15), Inches(4.15), Inches(1.85), Inches(0.72),
                 fill=LIGHT_GRAY, line=GRAY, size=8.5)
add_arrow(s, Emu(int(invoker.left + invoker.width)), invoker.top + Emu(int(invoker.height * 0.2)),
          audit.left, Emu(int(audit.top + audit.height * 0.3)), color=GRAY, width_pt=1, dashed=True)

# --- Native collaboration label ---
add_label(s, "▼  Bedrock-native multi-agent collaboration (aws_bedrockagent_agent_collaborator) — no external routing code  ▼",
          Inches(2.6), Inches(4.93), Inches(7.2), Inches(0.3), size=9.5, color=NAVY, bold=True, align=PP_ALIGN.CENTER, italic=True)

# --- Row: 5 collaborator agents ---
agents = [
    ("Document Intake\n& OCR  (Function)", "Lambda → Amazon\nTextract"),
    ("KYB Verification\n(OpenAPI)", "Lambda (mocked\nregistry/bank data)"),
    ("Risk & Underwriting\n(Function)", "Lambda (DSCR /\nrisk-tier calc)"),
    ("Compliance & Fraud/AML\n(OpenAPI)", "Lambda (mocked\nsanctions screening)"),
    ("Loan Pricing & Offer\n(Function)", "Lambda (pricing\nengine)"),
]
ax0 = Inches(0.35)
aw = Inches(2.42)
agap = Inches(0.14)
ay = Inches(5.32)
for i, (title, tool) in enumerate(agents):
    ax = Emu(int(ax0 + i * (aw + agap)))
    abox = add_box(s, title, ax, ay, aw, Inches(0.55), fill=BLUE, line=NAVY, font_color=WHITE, size=9.5, bold=True)
    add_arrow(s, Emu(int(supervisor.left + supervisor.width / 2)), supervisor.top + supervisor.height,
              Emu(int(ax + aw / 2)), abox.top, color=NAVY, width_pt=1)
    tbox = add_box(s, tool, ax, Inches(6.0), aw, Inches(0.55), fill=WHITE, line=BLUE, size=8.5)
    add_arrow(s, Emu(int(ax + aw / 2)), abox.top + abox.height, Emu(int(ax + aw / 2)), tbox.top, color=BLUE, width_pt=1)

# --- Bottom supporting-services band ---
support = [
    "Amazon S3\napplicant-docs + policy-docs\n(KMS-encrypted, CMK)",
    "EventBridge\nS3 upload → auto-sync\nKB ingestion Lambda",
    "Cognito User Pool\nweb client (human) +\nservice client (M2M)",
    "GitHub Actions CI/CD\nfmt/validate/tflint/checkov\n+ pytest → OIDC apply",
]
bx0 = Inches(0.35)
bw = Inches(3.0)
bgap = Inches(0.15)
by = Inches(6.68)
for i, text in enumerate(support):
    bx = Emu(int(bx0 + i * (bw + bgap)))
    add_box(s, text, bx, by, bw, Inches(0.62), fill=LIGHT_GRAY, line=BORDER, font_color=DARK_GRAY, size=8)

# ===========================================================================
# Slide 8 - Async Request Flow
# ===========================================================================
s = new_slide()
add_title_bar(s, "Async Request Flow", "Why Step Functions exists: decoupling a 30-90+ sec agent pass from a ~30s API Gateway timeout",
              section="Reliability Engineering")
add_bullets(s, [
    ("POST /applications", " (Cognito-authenticated) writes a RECEIVED DynamoDB record and starts a Step Functions execution, returning 202 immediately with an applicationId."),
    ("agent_invoker Lambda", " (5-minute timeout) performs the actual bedrock-agent-runtime.invoke_agent call, streams the completion, and assembles the full multi-agent trace."),
    ("Result persistence", " writes DECISIONED status, the synthesised decision, and a per-tool-call audit trail back to DynamoDB."),
    ("GET /applications/{id}", " is polled by the client until the decision is ready — Bedrock's invoke_agent is never called synchronously through API Gateway."),
    ("Retry/Catch", " in the state machine retries a failed invocation once before marking it FAILED, rather than leaving it ambiguous; CloudWatch alarms watch orchestration failures, Lambda errors, and the API's 5xx rate."),
], Inches(0.6), Inches(1.4), Inches(12.1), Inches(4.6), size=16, space_after=16)
add_label(s, "Important: Bedrock's native multi-agent collaboration already handles the Supervisor → collaborator fan-out internally on a single invoke_agent call. Step Functions does not reimplement that orchestration — it exists purely for API-timeout decoupling.",
          Inches(0.6), Inches(6.1), Inches(12.1), Inches(0.9), size=12.5, color=GRAY, italic=True)

# ===========================================================================
# Slide 9 - Knowledge Base & Dual Vector Store
# ===========================================================================
s = new_slide()
add_title_bar(s, "Grounded Policy Layer & Dual Vector Store", "Lending policy lives in a Knowledge Base, not in a prompt",
              section="Knowledge Base")
add_bullets(s, [
    "DSCR tier thresholds, high-volatility sector overrides, revenue variance tolerance, and exposure caps live in versioned S3 policy documents, not embedded in any agent's instructions.",
    "EventBridge triggers an auto-sync Lambda on every new/updated policy document upload — a policy change is a document edit, not a code or prompt change.",
    "The Supervisor retrieves from the Knowledge Base and cites the specific policy behind its final recommendation.",
], Inches(0.6), Inches(1.4), Inches(12.1), Inches(2.2), size=15.5, space_after=12)

card_y = Inches(3.7)
c1 = add_box(s, "S3_VECTORS  (default)", Inches(0.8), card_y, Inches(5.6), Inches(0.5), fill=GREEN, line=GREEN, font_color=WHITE, size=14, bold=True)
add_bullets(s, [
    "Serverless, pay-per-use — no idle compute cost",
    "Best fit for a cost-sensitive pilot deployment",
    "Correct Terraform attrs: vector_bucket_arn, index_arn",
], Inches(0.8), Inches(4.3), Inches(5.6), Inches(2.0), size=13, space_after=8)

c2 = add_box(s, "OPENSEARCH_SERVERLESS  (alternative)", Inches(6.9), card_y, Inches(5.6), Inches(0.5), fill=AMBER, line=AMBER, font_color=WHITE, size=14, bold=True)
add_bullets(s, [
    "Always-on OCUs — higher baseline / idle cost",
    "Broader query capability for higher-throughput production",
    "Needs a second Terraform provider (opensearch-project/opensearch) to create the vector index",
], Inches(6.9), Inches(4.3), Inches(5.6), Inches(2.0), size=13, space_after=8)

add_label(s, "Selected by a single Terraform variable: var.vector_store_type  —  same codebase serves both a pilot and a production deployment.",
          Inches(0.8), Inches(6.5), Inches(11.7), Inches(0.5), size=12.5, color=GRAY, italic=True, align=PP_ALIGN.CENTER)

# ===========================================================================
# Slide 10 - Security & Compliance Governance
# ===========================================================================
s = new_slide()
add_title_bar(s, "Security & Compliance Governance", "Enforced structurally, not by policy memo", section="Governance")
add_bullets(s, [
    ("Fair Lending enforcement: ", "a Bedrock Guardrail denies reasoning based on race, religion, national origin, sex, marital status, age, or public-assistance income (ECOA / Regulation B)."),
    ("PII protection: ", "applicant data is encrypted at rest with a dedicated customer-managed KMS key; the Guardrail masks SSNs, bank account/routing numbers, and names in both directions."),
    ("Least-privilege IAM: ", "each agent has its own IAM role scoped to only its foundation model and required permissions; each tool Lambda's resource policy is scoped to its one owning agent's ARN — no wildcards."),
    ("Bounded, observable escalation: ", "MANUAL_REVIEW and REJECTED tiers explicitly withhold pricing pending human underwriter review."),
    ("Full audit trail: ", "every agent's tool call and result is captured in an append-only DynamoDB audit log."),
    ("Authenticated access only: ", "the public API is Cognito-JWT-authenticated end to end — no unauthenticated endpoint exists anywhere in the stack."),
], Inches(0.6), Inches(1.35), Inches(12.1), Inches(5.6), size=16, space_after=14)

# ===========================================================================
# Slide 11 - Technology Stack
# ===========================================================================
s = new_slide()
add_title_bar(s, "Technology Stack", "100% Terraform infrastructure-as-code, environment-promotable by tfvars alone", section="Technical Implementation")
add_table(s,
    ["Layer", "Choice"],
    [
        ["Infrastructure as Code", "Terraform ≥ 1.15.7; hashicorp/aws provider ≥ 6.27, < 7.0"],
        ["Agent platform", "Amazon Bedrock Multi-Agent Collaboration (Agents, Action Groups, Knowledge Base, Guardrails)"],
        ["Foundation model", "Amazon Nova Lite (cross-region inference profile) — configurable, swappable to Claude"],
        ["Embedding model", "Amazon Titan Embed Text v2"],
        ["Vector store", "Amazon S3 Vectors (default) or Amazon OpenSearch Serverless — single Terraform variable"],
        ["Application/tool language", "Python 3.12 (AWS Lambda runtime)"],
        ["Application data store", "Amazon DynamoDB — LoanApplications (state) + AuditLog (append-only trace)"],
        ["Async orchestration", "AWS Step Functions"],
        ["Public API & auth", "Amazon API Gateway (HTTP API) + Amazon Cognito (JWT authorizer)"],
        ["Observability", "Amazon CloudWatch (logs/dashboard/alarms) + AWS X-Ray tracing"],
        ["CI/CD", "GitHub Actions (fmt/validate/tflint/checkov/pytest on PR; environment-gated OIDC apply)"],
    ],
    Inches(0.6), Inches(1.35), Inches(12.1), Inches(5.6), col_widths=[2.6, 6.0], font_size=12.5)

# ===========================================================================
# Slide 12 - Worked Example
# ===========================================================================
s = new_slide()
add_title_bar(s, "Worked Example", "Riverbend Family Dental LLC — output of the platform's actual Lambda business logic",
              section="Illustrative Walkthrough")
add_table(s,
    ["Step", "Agent", "Tool Output"],
    [
        ["1", "KYB Verification", "Registration ACTIVE (2007-08-24). Revenue variance 3.61% — within 15% policy tolerance."],
        ["2", "Risk & Underwriting", "DSCR = 1.76 (Professional Services, min. required 1.00). Risk tier: PREMIUM."],
        ["3", "Compliance & Fraud/AML", "No sanctions match. Fraud risk score 9/99 (low). No manual review required."],
        ["4", "Loan Pricing & Offer", "PREMIUM → base rate. Approved $180,000, rate 6.5%, term 84 mo., payment $2,672.90/mo."],
    ],
    Inches(0.5), Inches(1.35), Inches(7.1), Inches(2.6), col_widths=[0.5, 2.0, 4.6], font_size=11.5)

add_label(s, "Application inputs", Inches(8.0), Inches(1.35), Inches(4.7), Inches(0.35), size=13, bold=True, color=NAVY)
add_table(s,
    ["Field", "Value"],
    [
        ["Requested amount", "$180,000"],
        ["Net operating income", "$220,000"],
        ["Annual debt obligations", "$125,000"],
        ["Industry sector", "Professional Services"],
        ["Returning borrower", "Yes"],
    ],
    Inches(8.0), Inches(1.75), Inches(4.7), Inches(2.2), col_widths=[2.2, 2.5], font_size=11)

add_kpi_card(s, Inches(0.5), Inches(4.3), Inches(3.9), Inches(0.95), "1.76 / PREMIUM", "DSCR / Risk tier", GREEN)
add_kpi_card(s, Inches(4.6), Inches(4.3), Inches(3.9), Inches(0.95), "$180,000", "Approved amount", BLUE)
add_kpi_card(s, Inches(8.7), Inches(4.3), Inches(4.0), Inches(0.95), "6.5% / 84 mo.", "Rate / term", BLUE)

add_label(s, "Policy-enforcement check: re-running the same walkthrough with a mock-INACTIVE registration status makes the business ineligible for funding regardless of an otherwise-qualifying PREMIUM DSCR — the final recommendation depends on every agent's finding, not risk score alone.",
          Inches(0.5), Inches(5.55), Inches(12.1), Inches(1.2), size=13, color=GRAY, italic=True)

# ===========================================================================
# Slide 13 - Business Value
# ===========================================================================
s = new_slide()
add_title_bar(s, "Business Value", "Illustrative decision-support model — not an audited financial projection", section="Business Value")
add_table(s,
    ["Metric", "Illustrative Value"],
    [
        ["Assumed application volume", "80 / month (960 / year)"],
        ["Assumed blended loaded staff cost", "$65 / hour"],
        ["Manual process — hours/application (midpoint)", "~3.5 hours"],
        ["Automated process — hours/application (midpoint)", "~0.2 hours"],
        ["Hours saved per application", "~3.3 hours"],
        ["Illustrative annual cost saving", "~$205,920"],
    ],
    Inches(0.5), Inches(1.35), Inches(6.9), Inches(3.4), col_widths=[3.6, 2.4], font_size=12.5)

add_kpi_card(s, Inches(7.7), Inches(1.35), Inches(4.9), Inches(0.95), "90–95%", "Reduction in specialised staff time per application", GREEN)
add_kpi_card(s, Inches(7.7), Inches(2.5), Inches(4.9), Inches(0.95), "Days → Minutes", "Time-to-decision compression", GREEN)
add_kpi_card(s, Inches(7.7), Inches(3.65), Inches(4.9), Inches(0.95), "100%", "Knowledge-Base-sourced policy consistency", BLUE)

add_bullets(s, [
    "Figures scale linearly with actual application volume; validate against a specific lender's real workload.",
    "Qualitative benefits: faster turnaround as a competitive differentiator, consistent policy application, and freed analyst/compliance capacity redirected to higher-judgement work.",
], Inches(0.5), Inches(5.05), Inches(12.1), Inches(1.6), size=14, space_after=10)

# ===========================================================================
# Slide 14 - Status & Roadmap
# ===========================================================================
s = new_slide()
add_title_bar(s, "Current Status & Roadmap", "Phase 1 complete — statically validated, not yet applied to a live AWS account",
              section="Status & Roadmap")

p1 = add_box(s, "PHASE 1 — Build the Agents\nCOMPLETE", Inches(0.5), Inches(1.4), Inches(3.9), Inches(0.85),
             fill=GREEN, line=GREEN, font_color=WHITE, size=14, bold=True)
add_bullets(s, [
    "All Terraform modules authored; terraform validate passes",
    "21/21 Lambda unit tests passing",
    "CI/CD workflows authored (GitHub Actions)",
    "Not yet applied to a live AWS account",
], Inches(0.5), Inches(2.35), Inches(3.9), Inches(2.4), size=11.5, space_after=8)

p2 = add_box(s, "PHASE 2 — Cloud Deployment\n& Live Verification\nPLANNED", Inches(4.65), Inches(1.4), Inches(3.9), Inches(0.85),
             fill=AMBER, line=AMBER, font_color=WHITE, size=13, bold=True)
add_bullets(s, [
    "Bootstrap remote state; apply dev environment",
    "Load Knowledge Base policy documents",
    "Live-verify all 5 collaborators reach ASSOCIATED",
    "Run end-to-end smoke tests",
], Inches(4.65), Inches(2.35), Inches(3.9), Inches(2.4), size=11.5, space_after=8)

p3 = add_box(s, "PHASE 3 — CI/CD Execution &\nReal Vendor Integration\nPLANNED", Inches(8.8), Inches(1.4), Inches(3.9), Inches(0.85),
             fill=GRAY, line=GRAY, font_color=WHITE, size=13, bold=True)
add_bullets(s, [
    "Execute GitHub Actions pipelines via OIDC",
    "Optional: real KYB/registry, bank, OFAC vendors",
    "Zero change to agent/Action Group config required",
], Inches(8.8), Inches(2.35), Inches(3.9), Inches(2.4), size=11.5, space_after=8)

for i in range(2):
    x1 = Inches(4.4) + Inches(4.15) * i
    add_arrow(s, x1, Inches(1.82), Emu(int(x1) + Inches(0.25)), Inches(1.82), color=NAVY, width_pt=2.5)

add_label(s, "Recommended next steps", Inches(0.5), Inches(5.0), Inches(6), Inches(0.35), size=14, bold=True, color=NAVY)
add_bullets(s, [
    "Run terraform/bootstrap once per target AWS account",
    "Apply dev; confirm all 6 agents + Knowledge Base reach a healthy state",
    "Upload kb_documents/*.txt and confirm auto-sync ingestion",
    "Run tests/smoke/run_smoke_test.py and inspect a full Bedrock trace",
], Inches(0.5), Inches(5.4), Inches(12.1), Inches(1.9), size=13, space_after=6)

# ===========================================================================
# Slide 15 - Conclusion
# ===========================================================================
s = new_slide()
add_title_bar(s, "Conclusion", "A foundation already built to work — what remains is deployment, not redesign", section="Conclusion")
add_bullets(s, [
    "Decomposes underwriting across five specialised agents, mirroring how a real credit team actually works.",
    "Grounds every consequential figure in deterministic Lambda logic — never model memory — eliminating hallucination risk on the numbers that matter.",
    "Makes Fair Lending compliance a structural property of the Guardrail and agent instructions, not a manual checklist.",
    "Targets minutes instead of days, with a more consistent and auditable underwriting trail than the manual process it replaces.",
    "Phase 1 is complete: the full six-agent Bedrock system, dual vector-store Knowledge Base, async API, and test suite are authored and statically validated.",
], Inches(0.6), Inches(1.4), Inches(12.1), Inches(4.3), size=17, space_after=16)

closing = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(6.15), SLIDE_W, Inches(0.95))
closing.fill.solid()
closing.fill.fore_color.rgb = NAVY
closing.line.fill.background()
closing.shadow.inherit = False
add_label(s, "Next: apply to a live AWS account, live-verify agent collaboration, execute CI/CD for real.",
          Inches(0.6), Inches(6.45), Inches(12.1), Inches(0.5), size=15, color=WHITE, align=PP_ALIGN.CENTER, bold=True)

prs.save("Docs/SmartLoan_Project_Presentation.pptx")
print("Saved Docs/SmartLoan_Project_Presentation.pptx")
