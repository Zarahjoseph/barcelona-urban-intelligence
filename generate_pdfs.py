"""
Generate two project-management PDFs for IN014 Final Project.
Run: python generate_pdfs.py
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether
)
from reportlab.platypus.flowables import BalancedColumns
import os

BASE = r"C:\Users\zarah\Downloads\Spring2026\Advanced Data\Final Project"

# ─────────────────────────────────────────────────────────────────────────────
# COLOUR PALETTE
# ─────────────────────────────────────────────────────────────────────────────
C_NAVY     = colors.HexColor("#1B2A4A")   # headings, borders
C_TEAL     = colors.HexColor("#0D7377")   # section headers
C_MINT     = colors.HexColor("#E8F5F5")   # light background
C_AMBER    = colors.HexColor("#F59E0B")   # warnings
C_AMBER_LT = colors.HexColor("#FFFBEB")
C_GREEN    = colors.HexColor("#059669")   # done / pass
C_GREEN_LT = colors.HexColor("#ECFDF5")
C_RED      = colors.HexColor("#DC2626")   # blocker / fail
C_RED_LT   = colors.HexColor("#FEF2F2")
C_BLUE_LT  = colors.HexColor("#EFF6FF")
C_GRAY     = colors.HexColor("#6B7280")
C_GRAY_LT  = colors.HexColor("#F9FAFB")
C_PURPLE   = colors.HexColor("#7C3AED")
C_PURPLE_LT= colors.HexColor("#F5F3FF")
C_WHITE    = colors.white
W, H       = A4

# ─────────────────────────────────────────────────────────────────────────────
# SHARED STYLE FACTORY
# ─────────────────────────────────────────────────────────────────────────────
def make_styles():
    base = getSampleStyleSheet()

    styles = {}

    styles["cover_title"] = ParagraphStyle("cover_title",
        fontName="Helvetica-Bold", fontSize=26, leading=32,
        textColor=C_WHITE, alignment=TA_CENTER, spaceAfter=6)

    styles["cover_sub"] = ParagraphStyle("cover_sub",
        fontName="Helvetica", fontSize=13, leading=18,
        textColor=colors.HexColor("#CBD5E1"), alignment=TA_CENTER, spaceAfter=4)

    styles["cover_meta"] = ParagraphStyle("cover_meta",
        fontName="Helvetica", fontSize=10, leading=14,
        textColor=colors.HexColor("#94A3B8"), alignment=TA_CENTER)

    styles["h1"] = ParagraphStyle("h1",
        fontName="Helvetica-Bold", fontSize=15, leading=20,
        textColor=C_WHITE, spaceBefore=18, spaceAfter=6,
        leftIndent=0, borderPad=6)

    styles["h2"] = ParagraphStyle("h2",
        fontName="Helvetica-Bold", fontSize=11, leading=15,
        textColor=C_NAVY, spaceBefore=14, spaceAfter=4)

    styles["h3"] = ParagraphStyle("h3",
        fontName="Helvetica-Bold", fontSize=10, leading=13,
        textColor=C_TEAL, spaceBefore=10, spaceAfter=3)

    styles["body"] = ParagraphStyle("body",
        fontName="Helvetica", fontSize=9, leading=13,
        textColor=colors.HexColor("#374151"), spaceAfter=3,
        alignment=TA_JUSTIFY)

    styles["body_small"] = ParagraphStyle("body_small",
        fontName="Helvetica", fontSize=8, leading=11,
        textColor=colors.HexColor("#374151"), spaceAfter=2)

    styles["bullet"] = ParagraphStyle("bullet",
        fontName="Helvetica", fontSize=9, leading=13,
        textColor=colors.HexColor("#374151"), spaceAfter=2,
        leftIndent=14, bulletIndent=4)

    styles["bullet_bold"] = ParagraphStyle("bullet_bold",
        fontName="Helvetica-Bold", fontSize=9, leading=13,
        textColor=C_NAVY, spaceAfter=2, leftIndent=14, bulletIndent=4)

    styles["code"] = ParagraphStyle("code",
        fontName="Courier", fontSize=8, leading=11,
        textColor=colors.HexColor("#1E3A5F"), spaceAfter=2,
        leftIndent=12, backColor=colors.HexColor("#F0F4F8"))

    styles["tag_done"] = ParagraphStyle("tag_done",
        fontName="Helvetica-Bold", fontSize=8, leading=10,
        textColor=C_GREEN, alignment=TA_CENTER)

    styles["tag_warn"] = ParagraphStyle("tag_warn",
        fontName="Helvetica-Bold", fontSize=8, leading=10,
        textColor=colors.HexColor("#92400E"), alignment=TA_CENTER)

    styles["tag_block"] = ParagraphStyle("tag_block",
        fontName="Helvetica-Bold", fontSize=8, leading=10,
        textColor=C_RED, alignment=TA_CENTER)

    styles["caption"] = ParagraphStyle("caption",
        fontName="Helvetica-Oblique", fontSize=8, leading=11,
        textColor=C_GRAY, alignment=TA_CENTER, spaceBefore=2, spaceAfter=8)

    styles["footer"] = ParagraphStyle("footer",
        fontName="Helvetica", fontSize=7.5, leading=10,
        textColor=C_GRAY, alignment=TA_CENTER)

    return styles


# ─────────────────────────────────────────────────────────────────────────────
# REUSABLE COMPONENTS
# ─────────────────────────────────────────────────────────────────────────────
def section_banner(text, styles, color=C_TEAL):
    """Dark banner acting as a visual section header."""
    data = [[Paragraph(text, styles["h1"])]]
    t = Table(data, colWidths=[W - 4*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), color),
        ("TOPPADDING",    (0,0), (-1,-1), 8),
        ("BOTTOMPADDING", (0,0), (-1,-1), 8),
        ("LEFTPADDING",   (0,0), (-1,-1), 14),
        ("RIGHTPADDING",  (0,0), (-1,-1), 14),
        ("ROUNDEDCORNERS", [4]),
    ]))
    return t


def info_box(title, paragraphs, styles, bg=C_MINT, border=C_TEAL):
    """Coloured callout box with title and body paragraphs."""
    content = [Paragraph(title, styles["h3"])]
    for p in paragraphs:
        content.append(Paragraph(p, styles["body"]))
    data = [[content]]
    t = Table(data, colWidths=[W - 4*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), bg),
        ("LINEAFTER",     (0,0), (0,-1), 3, border),
        ("TOPPADDING",    (0,0), (-1,-1), 8),
        ("BOTTOMPADDING", (0,0), (-1,-1), 8),
        ("LEFTPADDING",   (0,0), (-1,-1), 12),
        ("RIGHTPADDING",  (0,0), (-1,-1), 12),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
    ]))
    return t


def checklist_table(rows, styles, colwidths=None):
    """
    rows = list of (status_emoji, task_text, badge_text, badge_color, detail_text)
    badge_text / badge_color can be None.
    """
    if colwidths is None:
        colwidths = [1.1*cm, 9.8*cm, 2.2*cm, 2.9*cm]

    table_rows = []
    # header
    header = [
        Paragraph("<b>Status</b>", styles["body_small"]),
        Paragraph("<b>Task</b>", styles["body_small"]),
        Paragraph("<b>Priority</b>", styles["body_small"]),
        Paragraph("<b>Difficulty</b>", styles["body_small"]),
    ]
    table_rows.append(header)

    style_cmds = [
        ("BACKGROUND",    (0,0), (-1,0), C_NAVY),
        ("TEXTCOLOR",     (0,0), (-1,0), C_WHITE),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,0), 8),
        ("TOPPADDING",    (0,0), (-1,0), 5),
        ("BOTTOMPADDING", (0,0), (-1,0), 5),
        ("LINEBELOW",     (0,0), (-1,0), 0.5, C_TEAL),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [C_WHITE, C_GRAY_LT]),
        ("ALIGN",         (0,0), (-1,-1), "LEFT"),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
        ("TOPPADDING",    (0,1), (-1,-1), 5),
        ("BOTTOMPADDING", (0,1), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 5),
        ("RIGHTPADDING",  (0,0), (-1,-1), 5),
        ("GRID",          (0,0), (-1,-1), 0.3, colors.HexColor("#E5E7EB")),
    ]

    for i, (status, task, priority, difficulty) in enumerate(rows, 1):
        row = [
            Paragraph(status, styles["body_small"]),
            Paragraph(task,   styles["body_small"]),
            Paragraph(priority, styles["body_small"]),
            Paragraph(difficulty, styles["body_small"]),
        ]
        table_rows.append(row)

    t = Table(table_rows, colWidths=colwidths, repeatRows=1)
    t.setStyle(TableStyle(style_cmds))
    return t


def kv_table(rows, styles, colwidths=None):
    """Two-column key/value display table."""
    if colwidths is None:
        colwidths = [4.5*cm, 11.5*cm]
    table_rows = []
    for k, v in rows:
        table_rows.append([
            Paragraph(f"<b>{k}</b>", styles["body_small"]),
            Paragraph(v, styles["body_small"]),
        ])
    t = Table(table_rows, colWidths=colwidths)
    t.setStyle(TableStyle([
        ("ROWBACKGROUNDS", (0,0), (-1,-1), [C_MINT, C_WHITE]),
        ("TOPPADDING",     (0,0), (-1,-1), 5),
        ("BOTTOMPADDING",  (0,0), (-1,-1), 5),
        ("LEFTPADDING",    (0,0), (-1,-1), 6),
        ("RIGHTPADDING",   (0,0), (-1,-1), 6),
        ("VALIGN",         (0,0), (-1,-1), "TOP"),
        ("GRID",           (0,0), (-1,-1), 0.3, colors.HexColor("#D1FAE5")),
    ]))
    return t


def person_card(name, role, color, tasks_done, tasks_todo, styles):
    """Compact person summary card."""
    header_data = [[
        Paragraph(f"<b>{name}</b>", ParagraphStyle("pc_name",
            fontName="Helvetica-Bold", fontSize=12, textColor=C_WHITE)),
        Paragraph(role, ParagraphStyle("pc_role",
            fontName="Helvetica-Oblique", fontSize=9, textColor=colors.HexColor("#CBD5E1"),
            alignment=TA_RIGHT)),
    ]]
    ht = Table(header_data, colWidths=[6*cm, 10*cm])
    ht.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), color),
        ("TOPPADDING",    (0,0), (-1,-1), 8),
        ("BOTTOMPADDING", (0,0), (-1,-1), 8),
        ("LEFTPADDING",   (0,0), (-1,-1), 12),
        ("RIGHTPADDING",  (0,0), (-1,-1), 12),
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
    ]))
    return ht


def two_col_table(left_items, right_items, left_title, right_title, styles, bg_l=C_GREEN_LT, bg_r=C_AMBER_LT):
    left_content = [Paragraph(f"<b>{left_title}</b>", styles["h3"])]
    for item in left_items:
        left_content.append(Paragraph(f"&#x2713;  {item}", styles["bullet"]))

    right_content = [Paragraph(f"<b>{right_title}</b>", styles["h3"])]
    for item in right_items:
        right_content.append(Paragraph(f"&#x25B6;  {item}", styles["bullet"]))

    data = [[left_content, right_content]]
    t = Table(data, colWidths=[(W-4*cm)/2, (W-4*cm)/2])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (0,-1), bg_l),
        ("BACKGROUND", (1,0), (1,-1), bg_r),
        ("TOPPADDING",    (0,0), (-1,-1), 8),
        ("BOTTOMPADDING", (0,0), (-1,-1), 8),
        ("LEFTPADDING",   (0,0), (-1,-1), 10),
        ("RIGHTPADDING",  (0,0), (-1,-1), 10),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
        ("LINEAFTER",     (0,0), (0,-1), 1, C_GRAY),
    ]))
    return t


# ─────────────────────────────────────────────────────────────────────────────
# PDF 1 — ZARAH PERSONAL TASK PLAN
# ─────────────────────────────────────────────────────────────────────────────
def build_pdf1(path, styles):
    doc = SimpleDocTemplate(
        path, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2.2*cm,
        title="IN014 Final Project — Zarah Task Plan",
        author="IN014 Barcelona Urban Intelligence Assistant"
    )
    story = []
    S = styles

    # ── COVER PAGE ────────────────────────────────────────────────────────────
    cover_bg = Table(
        [[Paragraph("IN014 — Advanced Data Processing and Analysis", S["cover_meta"])]],
        colWidths=[W - 4*cm]
    )
    cover_bg.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), C_NAVY),
        ("TOPPADDING",    (0,0), (-1,-1), 60),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING",   (0,0), (-1,-1), 20),
        ("RIGHTPADDING",  (0,0), (-1,-1), 20),
    ]))
    story.append(cover_bg)

    cover_body = Table([[
        Paragraph("Barcelona Urban Intelligence Assistant", S["cover_title"]),
    ]], colWidths=[W - 4*cm])
    cover_body.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), C_NAVY),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("LEFTPADDING", (0,0), (-1,-1), 20),
        ("RIGHTPADDING", (0,0), (-1,-1), 20),
    ]))
    story.append(cover_body)

    cover_doc = Table([[
        Paragraph("PERSONAL TASK PLAN — ZARAH", S["cover_sub"]),
    ]], colWidths=[W - 4*cm])
    cover_doc.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), C_NAVY),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING", (0,0), (-1,-1), 20),
        ("RIGHTPADDING", (0,0), (-1,-1), 20),
    ]))
    story.append(cover_doc)

    cover_meta2 = Table([[
        Paragraph("Data Engineering Lead  |  Session 14–18 Alignment  |  May 2026", S["cover_meta"]),
    ]], colWidths=[W - 4*cm])
    cover_meta2.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), C_NAVY),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 60),
        ("LEFTPADDING", (0,0), (-1,-1), 20),
        ("RIGHTPADDING", (0,0), (-1,-1), 20),
    ]))
    story.append(cover_meta2)
    story.append(Spacer(1, 0.6*cm))

    # Role summary box
    story.append(info_box(
        "Your Role in This Project",
        [
            "You are the Data Engineering Lead. Every other team member depends on your work. "
            "Silvia cannot run ML until your Gold layer is complete. Claudia cannot fill the data "
            "catalogue until she can see your bronze SUMMARIZE outputs. Mireia cannot build charts "
            "until gold.district_profiles exists. The RAG assistant requires PDFs that you embed.",
            "This plan tells you exactly what is done, what needs finishing, and what order to do it in. "
            "Treat the CRITICAL BLOCKER items as your first priority every session.",
        ],
        S, bg=C_BLUE_LT, border=C_NAVY
    ))
    story.append(Spacer(1, 0.4*cm))

    # ── CURRENT STATE SNAPSHOT ─────────────────────────────────────────────
    story.append(section_banner("1.  Current State Snapshot", S))
    story.append(Spacer(1, 0.3*cm))

    story.append(two_col_table(
        left_items=[
            "01_bronze.ipynb — all 6 tables loaded",
            "02_silver.ipynb — district names standardised",
            "PII masking applied to complaint free-text",
            "Date reconstruction (YYYY-MM-DD ISO format)",
            "EV charging district assignment (bounding boxes)",
            "Vehicle motorization imputation (4 districts)",
            "03_gold.ipynb — district_profiles built",
            "PM10 city-mean imputation CTE added",
            "ev_transition_gap_score NULL bug fixed",
            "Gold assertions cell — all 6 checks defined",
            "04_rag_index.ipynb — framework ready",
            "README.md written with team connection guide",
            "create_notebooks.py fully documented",
        ],
        right_items=[
            "RAG index NOT yet built (no PDFs placed yet)",
            "barcelona_urban.db NOT yet shared with teammates",
            "GitHub repository NOT yet created/pushed",
            "Gold assertions NOT yet run against live DB",
            "Report sections 3, 4, 5 not yet written",
            "DQ-07 notebook markdown cell not yet added",
            "Presentation slides not yet started",
        ],
        left_title="COMPLETED",
        right_title="STILL TO DO",
        styles=S
    ))
    story.append(Spacer(1, 0.4*cm))

    # ── DQ-07 CONFIRMED FINDING ────────────────────────────────────────────
    story.append(section_banner("2.  DQ-07 — Confirmed Data Quality Finding", S, color=C_AMBER))
    story.append(Spacer(1, 0.3*cm))

    story.append(info_box(
        "What DQ-07 Means (and Why It Matters for Your Report)",
        [
            "You confirmed that CIUTAT VELLA, GRACIA, and SANTS MONTJUIC have active NO2 "
            "monitoring stations in the Barcelona 2025 portal, but NO PM10 sensor deployed. "
            "This is a real-world infrastructure gap — the Catalan regional government installs "
            "PM10 sensors only where traffic congestion models predict the highest particulate risk. "
            "It is NOT a code error and NOT a join problem.",
            "For your report: the city-mean PM10 imputation already in the Gold layer CTE is the "
            "correct statistical handling. You must document it clearly in Section 2.3 (Data Quality "
            "Rules) and acknowledge the analytical limitation in Section 5 (ML interpretation).",
        ],
        S, bg=C_AMBER_LT, border=C_AMBER
    ))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("How to Document DQ-07 — Exact Steps", S["h2"]))

    dq07_steps = [
        ("Step 1", "Notebook markdown cell — add to 03_gold.ipynb above the pm10_city_mean CTE",
         "DONE IN CODE", "Low"),
        ("Step 2", "Data catalogue table — add row: Rule ID=DQ-07, Dataset=airquality, "
         "Column=annual_avg_pm10, Rule=PM10 sensor present for all districts, "
         "Result=FAIL (3 districts imputed), Dimension=Completeness",
         "Claudia writes", "Low"),
        ("Step 3", "Report Section 2.3 — one sentence: 'Three districts (Ciutat Vella, Gracia, "
         "Sants-Montjuic) have NO2 but no PM10 station; annual_avg_pm10 is imputed with the "
         "Barcelona city mean (DQ-07) and should be interpreted with caution.'",
         "You write", "Low"),
        ("Step 4", "Report Section 5.2 ML — acknowledge PM10 imputation as a feature-quality "
         "limitation in the clustering interpretation paragraph",
         "Silvia mentions", "Low"),
        ("Step 5", "gold.district_profiles — add column pm10_is_imputed (1/0) so downstream "
         "users can filter out imputed rows for sensitivity analysis",
         "NICE TO HAVE", "Medium"),
    ]
    story.append(checklist_table(
        [(s, t, p, d) for s, t, p, d in dq07_steps],
        S, colwidths=[1.5*cm, 9.2*cm, 2.3*cm, 2.0*cm]
    ))
    story.append(Spacer(1, 0.4*cm))

    # ── ORDERED TASK PLAN ─────────────────────────────────────────────────
    story.append(section_banner("3.  Ordered Task Plan — Do These in This Sequence", S))
    story.append(Spacer(1, 0.3*cm))

    story.append(info_box(
        "Critical Rule",
        ["Do tasks in the order shown. Each group depends on the previous one completing "
         "successfully. Do not start Group B until Group A assertions pass."],
        S, bg=C_RED_LT, border=C_RED
    ))
    story.append(Spacer(1, 0.25*cm))

    # GROUP A
    story.append(Paragraph("GROUP A — Pipeline Verification  (Do First — 1 session)", S["h2"]))
    group_a = [
        ("DONE", "Shut down all VS Code kernels (prevents DuckDB lock errors)", "CRITICAL", "Trivial"),
        ("DONE", "Run 01_bronze.ipynb top-to-bottom. Verify last cell shows 'Connection closed'.", "CRITICAL", "Trivial"),
        ("DONE", "Run 02_silver.ipynb top-to-bottom. Check PM10 audit output: 3 districts flagged as DQ-07.", "CRITICAL", "Low"),
        ("DONE", "Run 03_gold.ipynb. Check assertions cell — all 6 checks must show green tick.", "CRITICAL", "Low"),
        ("TODO", "If any assertion fails: stop. Fix the failing check before continuing.", "CRITICAL", "Medium"),
        ("TODO", "Verify gold.district_profiles has exactly 10 rows and no NULL pm10 values.", "CRITICAL", "Trivial"),
    ]
    story.append(checklist_table(
        [(("&#x2713;" if s=="DONE" else "&#x25B6;"), t, p, d) for s,t,p,d in group_a], S))
    story.append(Spacer(1, 0.3*cm))

    # GROUP B
    story.append(Paragraph("GROUP B — RAG Index  (Do Second — 1 session)", S["h2"]))
    group_b = [
        ("TODO", "Download PDF 1: Barcelona Urban Mobility Plan 2024-2030 (PMU). "
         "Source: ajuntament.barcelona.cat/mobilitat/en — search 'Pla de Mobilitat Urbana'.", "HIGH", "Low"),
        ("TODO", "Download PDF 2: EU Smart and Sustainable Mobility Strategy (European Commission, 2020). "
         "Free at transport.ec.europa.eu/transport-themes/mobility-strategy_en", "HIGH", "Low"),
        ("TODO", "Place both PDFs in the Final Project folder. Update PDF_FILES list in 04_rag_index.ipynb.", "HIGH", "Trivial"),
        ("TODO", "Install dependencies: pip install sentence-transformers faiss-cpu pypdf", "HIGH", "Trivial"),
        ("TODO", "Run 04_rag_index.ipynb. Verify output: 'FAISS index saved: N vectors'.", "HIGH", "Low"),
        ("TODO", "Run the 5 demo questions. Confirm each returns a non-empty excerpt from the PDFs.", "HIGH", "Low"),
        ("NICE", "Add a third PDF (e.g. Barcelona SDG Voluntary Local Review) for richer retrieval.", "NICE", "Low"),
    ]
    story.append(checklist_table(
        [(("&#x25B6;" if s in ("TODO","NICE") else s), t, p, d) for s,t,p,d in group_b], S))
    story.append(Spacer(1, 0.3*cm))

    # GROUP C
    story.append(Paragraph("GROUP C — GitHub Repository  (Do Third — 30 minutes)", S["h2"]))
    group_c = [
        ("TODO", "Create GitHub repo: barcelona-urban-intelligence (public or private per professor's rules).", "HIGH", "Trivial"),
        ("TODO", "Create .gitignore: exclude *.db (too large), rag/embeddings/*.index, rag/embeddings/*.pkl. "
         "Commit: notebooks, create_notebooks.py, README.md, generate_pdfs.py.", "HIGH", "Low"),
        ("TODO", "Add teammates as collaborators (Silvia, Claudia, Mireia).", "HIGH", "Trivial"),
        ("TODO", "Share barcelona_urban.db separately via Google Drive / university OneDrive "
         "(DuckDB file can be 50-200 MB — too large for GitHub). Post link in team chat.", "CRITICAL", "Low"),
        ("TODO", "Send teammates the README connection snippet so they can start their notebooks.", "CRITICAL", "Trivial"),
        ("NICE", "Set up GitHub Actions CI that runs python create_notebooks.py on every push.", "NICE", "Medium"),
    ]
    story.append(checklist_table(
        [(("&#x25B6;" if s in ("TODO","NICE") else s), t, p, d) for s,t,p,d in group_c], S))
    story.append(Spacer(1, 0.3*cm))

    # GROUP D
    story.append(Paragraph("GROUP D — Report Writing: Your Sections  (Do Fourth)", S["h2"]))
    group_d = [
        ("TODO", "Section 4.1 — Architecture diagram. Copy the ASCII pipeline from 03_gold.ipynb "
         "markdown into the report and redraw as a proper Figure using draw.io or PowerPoint. "
         "Export as PNG. Insert as Figure 4.1.", "HIGH", "Medium"),
        ("TODO", "Section 4.2 — Bronze Layer table. Exact row counts from SUMMARIZE output. "
         "Fill in the table already drafted in 03_gold.ipynb Section 4 markdown.", "HIGH", "Low"),
        ("TODO", "Section 4.3 — Silver transformations. Describe clean_district(), date reconstruction, "
         "PII masking, EV bounding boxes, vehicle imputation in plain English.", "HIGH", "Low"),
        ("TODO", "Section 4.4 — Gold star schema. Describe all 4 fact tables and dim_district/dim_date. "
         "Include the district_profiles column list from the notebook markdown.", "HIGH", "Low"),
        ("TODO", "Section 4.5 — SDG metric definitions. Three metrics already defined in notebook "
         "markdown — copy and expand with one paragraph each.", "HIGH", "Low"),
        ("TODO", "Section 2.3 insert — add DQ-07 row to the data quality rules table.", "MEDIUM", "Trivial"),
        ("NICE", "Section 4.6 — Limitations paragraph. Acknowledge: 10-district granularity, "
         "bounding-box coordinate approximation, May 2025 air quality gap, DQ-07 PM10.", "NICE", "Low"),
    ]
    story.append(checklist_table(
        [(("&#x25B6;" if s in ("TODO","NICE") else s), t, p, d) for s,t,p,d in group_d], S))
    story.append(Spacer(1, 0.3*cm))

    # GROUP E
    story.append(Paragraph("GROUP E — Presentation and Demo Prep  (Do Last)", S["h2"]))
    group_e = [
        ("TODO", "Slide 1-2: Problem statement + three research questions. "
         "Use the SDG 3/11/13 framework alignment as your opening hook.", "MEDIUM", "Low"),
        ("TODO", "Slide 3: Data architecture diagram (reuse the draw.io from Section 4.1).", "MEDIUM", "Low"),
        ("TODO", "Slide 4-5: Pipeline results — show district_profiles table, highlight Eixample "
         "(high NO2, high accidents) and Sarria-Sant Gervasi (high cars, few chargers) as cases.", "HIGH", "Medium"),
        ("TODO", "Slide 6: Live RAG demo — run search_rag() live in Jupyter for one question. "
         "Print the retrieved excerpt on screen. This is the 'wow' moment.", "HIGH", "Low"),
        ("TODO", "Slide 7-8: Hand to Silvia for ML results (clustering + sentiment).", "MEDIUM", "Low"),
        ("TODO", "Slide 9: Limitations and DQ-07. Shows the professor you understand data quality.", "HIGH", "Low"),
        ("NICE", "Record a 2-minute screen recording of the full pipeline running as backup.", "NICE", "Medium"),
    ]
    story.append(checklist_table(
        [(("&#x25B6;" if s in ("TODO","NICE") else s), t, p, d) for s,t,p,d in group_e], S))
    story.append(Spacer(1, 0.4*cm))

    # ── BLOCKERS & NICE-TO-HAVE ────────────────────────────────────────────
    story.append(PageBreak())
    story.append(section_banner("4.  Critical Blockers vs. Nice-to-Have", S, color=C_RED))
    story.append(Spacer(1, 0.3*cm))

    blockers_data = [
        [Paragraph("<b>Blocker</b>", S["body_small"]),
         Paragraph("<b>Impact If Not Fixed</b>", S["body_small"]),
         Paragraph("<b>How to Fix</b>", S["body_small"])],

        [Paragraph("barcelona_urban.db not shared", S["body_small"]),
         Paragraph("Silvia, Claudia, Mireia cannot start. Project stalls.", S["body_small"]),
         Paragraph("Upload to Google Drive now. Takes 5 minutes.", S["body_small"])],

        [Paragraph("Gold assertions not run", S["body_small"]),
         Paragraph("ML results may be built on incorrect data (false 0.0 gap scores, wrong PM10).", S["body_small"]),
         Paragraph("Run 01-03 in order, check assertions cell output.", S["body_small"])],

        [Paragraph("No PDFs for RAG index", S["body_small"]),
         Paragraph("Section 5.3 RAG demo is empty. Claudia has nothing to test for the report.", S["body_small"]),
         Paragraph("Download the 2 PDFs listed in Group B above. 15 minutes.", S["body_small"])],

        [Paragraph("GitHub repo not created", S["body_small"]),
         Paragraph("No version control. Team cannot collaborate. Professor cannot review code.", S["body_small"]),
         Paragraph("Create repo, push notebooks, share link. 20 minutes.", S["body_small"])],
    ]
    bt = Table(blockers_data, colWidths=[4.5*cm, 5.5*cm, 6*cm])
    bt.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), C_RED),
        ("TEXTCOLOR",     (0,0), (-1,0), C_WHITE),
        ("BACKGROUND",    (0,1), (-1,-1), C_RED_LT),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [C_RED_LT, C_WHITE]),
        ("GRID",          (0,0), (-1,-1), 0.3, C_RED),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
        ("RIGHTPADDING",  (0,0), (-1,-1), 6),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 8),
    ]))
    story.append(bt)
    story.append(Spacer(1, 0.4*cm))

    nice_data = [
        [Paragraph("<b>Nice-to-Have</b>", S["body_small"]),
         Paragraph("<b>Value If Added</b>", S["body_small"]),
         Paragraph("<b>Effort</b>", S["body_small"])],
        [Paragraph("pm10_is_imputed flag column in Gold", S["body_small"]),
         Paragraph("Allows Silvia to run sensitivity analysis excluding imputed rows.", S["body_small"]),
         Paragraph("30 min", S["body_small"])],
        [Paragraph("Third PDF for RAG (SDG Voluntary Local Review)", S["body_small"]),
         Paragraph("Richer retrieval. Better answers to SDG questions.", S["body_small"]),
         Paragraph("15 min", S["body_small"])],
        [Paragraph("Point-in-polygon EV district assignment (Shapefile)", S["body_small"]),
         Paragraph("More accurate than bounding boxes. Acknowledges limitation in report.", S["body_small"]),
         Paragraph("2-3 hrs", S["body_small"])],
        [Paragraph("GitHub Actions CI pipeline", S["body_small"]),
         Paragraph("Shows pipeline reproducibility — impressive to professor.", S["body_small"]),
         Paragraph("1-2 hrs", S["body_small"])],
    ]
    nt = Table(nice_data, colWidths=[4.5*cm, 9*cm, 2.5*cm])
    nt.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), C_TEAL),
        ("TEXTCOLOR",     (0,0), (-1,0), C_WHITE),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [C_MINT, C_WHITE]),
        ("GRID",          (0,0), (-1,-1), 0.3, C_TEAL),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
        ("RIGHTPADDING",  (0,0), (-1,-1), 6),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 8),
    ]))
    story.append(nt)
    story.append(Spacer(1, 0.4*cm))

    # ── NOTEBOOK MARKDOWN TO ADD ──────────────────────────────────────────
    story.append(section_banner("5.  Notebook Markdown to Add for the Report", S))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("Add this markdown cell directly above the pm10_city_mean CTE in 03_gold.ipynb:", S["h3"]))
    md_text = [
        "## Data Quality Note — DQ-07: PM10 Sensor Coverage Gap",
        "",
        "**Finding confirmed:** Three districts have NO2 monitoring stations but no PM10 sensor",
        "in the 2025 Barcelona Open Data portal export:",
        "- Ciutat Vella (station registered for NO2 / code 8 only)",
        "- Gracia (station registered for NO2 / code 8 only)",
        "- Sants-Montjuic (station registered for NO2 / code 8 only)",
        "",
        "**This is a real-world infrastructure gap, not a code error.** The Catalan Air Quality",
        "Network deploys PM10 sensors selectively based on traffic congestion modelling.",
        "",
        "**Imputation strategy applied here:** Barcelona city mean PM10 (computed from the",
        "pm10_city_mean CTE below). This is the most defensible approach for an advisory tool.",
        "See data catalogue entry DQ-07 (Completeness dimension, Session 14).",
        "",
        "**Limitation for ML:** Silvia should note that PM10 features for these 3 districts",
        "are imputed — clustering results should be interpreted with this caveat.",
    ]
    for line in md_text:
        if line == "":
            story.append(Spacer(1, 0.1*cm))
        elif line.startswith("##"):
            story.append(Paragraph(line[3:], S["h3"]))
        elif line.startswith("**") and line.endswith("**"):
            story.append(Paragraph(line[2:-2], S["bullet_bold"]))
        else:
            story.append(Paragraph(line, S["code"]))
    story.append(Spacer(1, 0.4*cm))

    # ── BRONZE/SILVER/GOLD EXPLANATION FOR REPORT ────────────────────────
    story.append(section_banner("6.  How to Explain Bronze / Silver / Gold in the Report", S))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("Section 4 framework — copy-adapt these descriptions:", S["h3"]))

    bsg_data = [
        [Paragraph("<b>Layer</b>", S["body_small"]),
         Paragraph("<b>One-sentence definition</b>", S["body_small"]),
         Paragraph("<b>Key transformation</b>", S["body_small"]),
         Paragraph("<b>Who uses it</b>", S["body_small"])],

        [Paragraph("BRONZE", ParagraphStyle("b1", fontName="Helvetica-Bold",
            fontSize=9, textColor=colors.HexColor("#92400E"))),
         Paragraph("Exact copy of every source file as downloaded from the Barcelona Open Data "
                   "portal. No values changed, no columns renamed.", S["body_small"]),
         Paragraph("Quote stripping for IRIS CSV; concat for air quality monthly files; "
                   "JSON normalisation for EV charging.", S["body_small"]),
         Paragraph("Audit trail only. Never analysed directly.", S["body_small"])],

        [Paragraph("SILVER", ParagraphStyle("b2", fontName="Helvetica-Bold",
            fontSize=9, textColor=C_GRAY)),
         Paragraph("One clean, consistently named version of each dataset. The district name "
                   "is identical across all five sources so Gold joins work.", S["body_small"]),
         Paragraph("clean_district() UDF; ISO date reconstruction; PII masking; "
                   "Catalan-to-English translation; EV bounding-box assignment; "
                   "vehicle motorization imputation.", S["body_small"]),
         Paragraph("Silvia (ML features), Claudia (data catalogue), Mireia (charts).", S["body_small"])],

        [Paragraph("GOLD", ParagraphStyle("b3", fontName="Helvetica-Bold",
            fontSize=9, textColor=C_TEAL)),
         Paragraph("Business-ready analytical tables. One row per district. All SDG "
                   "scores computed. City-mean PM10 imputation applied.", S["body_small"]),
         Paragraph("Star schema (dim_district, dim_date, dim_complaint_type, 4 fact tables); "
                   "district_profiles with 3 SDG metrics; regression_ready for Silvia; "
                   "ev_advisory for the RAG assistant.", S["body_small"]),
         Paragraph("Everyone. This is the layer all ML, visualisations, and RAG queries read from.", S["body_small"])],
    ]
    bsgt = Table(bsg_data, colWidths=[1.8*cm, 4.8*cm, 5.2*cm, 4.2*cm])
    bsgt.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), C_NAVY),
        ("TEXTCOLOR",     (0,0), (-1,0), C_WHITE),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 8),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [colors.HexColor("#FFFBEB"),
                                           colors.HexColor("#F9FAFB"),
                                           colors.HexColor("#ECFDF5")]),
        ("GRID",          (0,0), (-1,-1), 0.3, colors.HexColor("#E5E7EB")),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 5),
        ("RIGHTPADDING",  (0,0), (-1,-1), 5),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
    ]))
    story.append(bsgt)
    story.append(Spacer(1, 0.4*cm))

    # ── DEPENDENCIES MAP ─────────────────────────────────────────────────
    story.append(section_banner("7.  Task Dependency Map", S))
    story.append(Spacer(1, 0.3*cm))

    dep_items = [
        ("Zarah: Bronze ✓", "No dependency", "Zarah: Silver"),
        ("Zarah: Silver ✓", "Bronze complete", "Zarah: Gold"),
        ("Zarah: Gold ✓", "Silver complete", "All teammates can start"),
        ("Zarah: RAG index", "Gold complete + 2 PDFs downloaded", "Claudia: Section 5.3 demo"),
        ("Zarah: GitHub push", "Gold + RAG complete", "Silvia / Claudia / Mireia: clone"),
        ("Silvia: ML notebooks", "gold.regression_ready + district_profiles", "Silvia: report Section 5.2"),
        ("Claudia: data catalogue", "Bronze SUMMARIZE output + Silver schema", "Claudia: Section 2"),
        ("Mireia: charts", "gold.fct_complaints_daily + district_profiles", "Mireia: Section 5.1"),
        ("Mireia: RAG demo", "04_rag_index.ipynb built", "Mireia: Section 5.3"),
        ("All: report sections", "All notebooks complete", "Final report submission"),
    ]
    dep_data = [[Paragraph("<b>Task</b>", S["body_small"]),
                 Paragraph("<b>Depends On</b>", S["body_small"]),
                 Paragraph("<b>Unblocks</b>", S["body_small"])]]
    for t, d, u in dep_items:
        dep_data.append([
            Paragraph(t, S["body_small"]),
            Paragraph(d, S["body_small"]),
            Paragraph(u, S["body_small"]),
        ])
    dt = Table(dep_data, colWidths=[5.5*cm, 5.5*cm, 5*cm])
    dt.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), C_NAVY),
        ("TEXTCOLOR",     (0,0), (-1,0), C_WHITE),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 8),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [C_BLUE_LT, C_WHITE]),
        ("GRID",          (0,0), (-1,-1), 0.3, colors.HexColor("#BFDBFE")),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
        ("RIGHTPADDING",  (0,0), (-1,-1), 6),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
    ]))
    story.append(dt)

    story.append(Spacer(1, 0.6*cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=C_GRAY))
    story.append(Paragraph(
        "IN014 Final Project — Barcelona Urban Intelligence Assistant  |  "
        "Zarah Personal Task Plan  |  Generated May 2026",
        S["footer"]))

    doc.build(story)
    print(f"  PDF 1 written: {path}")


# ─────────────────────────────────────────────────────────────────────────────
# PDF 2 — TEAM RESPONSIBILITIES + FEASIBILITY ASSESSMENT
# ─────────────────────────────────────────────────────────────────────────────
def build_pdf2(path, styles):
    doc = SimpleDocTemplate(
        path, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2.2*cm,
        title="IN014 Final Project — Team Responsibilities & Feasibility",
        author="IN014 Barcelona Urban Intelligence Assistant"
    )
    story = []
    S = styles

    # Cover
    cover = Table([[
        Paragraph("IN014 — Advanced Data Processing and Analysis", S["cover_meta"]),
    ]], colWidths=[W-4*cm])
    cover.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),C_NAVY),
        ("TOPPADDING",(0,0),(-1,-1),50),("BOTTOMPADDING",(0,0),(-1,-1),4),
        ("LEFTPADDING",(0,0),(-1,-1),20),("RIGHTPADDING",(0,0),(-1,-1),20)]))
    story.append(cover)

    for text, style_key in [
        ("Team Responsibilities + Research Feasibility", "cover_title"),
        ("Claudia  |  Silvia  |  Mireia", "cover_sub"),
        ("Data Engineering Lead: Zarah  |  Project: Barcelona Urban Intelligence Assistant  |  May 2026", "cover_meta"),
    ]:
        row = Table([[Paragraph(text, S[style_key])]], colWidths=[W-4*cm])
        row.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),C_NAVY),
            ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5),
            ("LEFTPADDING",(0,0),(-1,-1),20),("RIGHTPADDING",(0,0),(-1,-1),20)]))
        story.append(row)

    final_cover = Table([[Paragraph("", S["cover_meta"])]], colWidths=[W-4*cm])
    final_cover.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),C_NAVY),
        ("TOPPADDING",(0,0),(-1,-1),40),("BOTTOMPADDING",(0,0),(-1,-1),40),
        ("LEFTPADDING",(0,0),(-1,-1),20),("RIGHTPADDING",(0,0),(-1,-1),20)]))
    story.append(final_cover)
    story.append(Spacer(1, 0.5*cm))

    story.append(info_box(
        "How This Document Is Structured",
        ["Section 1 covers Claudia's responsibilities (governance + introduction). "
         "Section 2 covers Silvia's ML tasks. Section 3 covers Mireia's visualisations and RAG demo. "
         "Section 4 is the full research feasibility assessment — read this before writing your report "
         "conclusions, because it tells you which research questions are strong and which need caveating."],
        S
    ))
    story.append(Spacer(1, 0.3*cm))

    # ── CLAUDIA ──────────────────────────────────────────────────────────────
    story.append(section_banner("1.  Claudia — Data Governance + Introduction", S, color=C_PURPLE))
    story.append(Spacer(1, 0.3*cm))

    story.append(kv_table([
        ("Starts when",    "Zarah shares barcelona_urban.db AND has run the Bronze SUMMARIZE cells"),
        ("Owns",           "Report Sections 1 and 2 entirely. No one else touches these."),
        ("Notebooks",      "Read-only access to all four notebooks. Does NOT run create_notebooks.py."),
        ("Outputs",        "Section 1 (Introduction), Section 2 (Governance), draw.io lineage diagram, "
                           "data catalogue table, DQ rules table, access control paragraph"),
        ("Deadline",       "Section 2 (catalogue + DQ rules) before Silvia finishes ML — "
                           "professor expects governance to precede analysis in the report"),
    ], S))
    story.append(Spacer(1, 0.25*cm))

    story.append(Paragraph("Exact Task List — Claudia", S["h2"]))
    claudia_tasks = [
        ("DATA CATALOGUE TABLE",
         "For each of the 4 datasets (IRIS, Air Quality, EV Charging, Vehicles): fill in dataset name, "
         "source URL from the portal, license (CC BY 4.0 for all), row count from Bronze SUMMARIZE output "
         "(ask Zarah to screenshot it), update frequency, columns with PII risk, missing value rate. "
         "Format as a table in Section 2.1. One row per dataset.",
         "HIGH", "Medium"),
        ("PII AND PRIVACY SECTION (2.2)",
         "Explain: what PII was found (emails, phone numbers, names in IRIS free-text complaints), "
         "what masking was applied (regex pattern matching replacing matches with [REDACTED]), "
         "why it matters (GDPR Article 5 — data minimisation principle, used in Europe). "
         "State: district name kept (not PII), exact address not stored, complaint text masked. "
         "No code needed — describe what Zarah's notebook does in plain language.",
         "HIGH", "Low"),
        ("DATA QUALITY RULES TABLE (2.3)",
         "List all rules from the pipeline as a table: Rule ID, Dataset, Column, Rule, Result, "
         "Dimension (Completeness / Accuracy / Consistency / Timeliness / Validity from Session 14). "
         "Include DQ-01 through DQ-07. DQ-07 = PM10 sensor gap (3 districts, Completeness, FAIL). "
         "Zarah's create_notebooks.py and this PDF contain all DQ rule definitions.",
         "HIGH", "Low"),
        ("DATA LINEAGE DIAGRAM (2.4)",
         "Draw in draw.io (free at app.diagrams.net) or PowerPoint. "
         "Flow: 4 CSV/JSON source files → Bronze layer → Silver layer → Gold layer → "
         "two outputs: (1) ML clustering model, (2) RAG assistant. "
         "Label each arrow with the key transformation (e.g. 'clean_district() / PII mask'). "
         "Export as PNG at 150 DPI. Insert as Figure 2.1 in the report.",
         "HIGH", "Medium"),
        ("ACCESS CONTROL PARAGRAPH (2.5)",
         "Write one paragraph: Bronze = restricted (raw PII). Silver = analysts (PII masked). "
         "Gold = full team (clean, aggregated). RAG assistant = only queries Gold + PDFs. "
         "Reference: role-based access control principle from Session 14.",
         "MEDIUM", "Low"),
        ("SECTION 1 — INTRODUCTION",
         "What is the IRIS complaint system and why it matters for city governance. "
         "What problem we solve: no unified intelligence layer to understand urban service patterns. "
         "Three research questions (copy from RQ section of this PDF). "
         "Where data comes from (point to Section 2 catalogue). "
         "One sentence per report section as a roadmap paragraph.",
         "HIGH", "Medium"),
        ("SCHEMA INTROSPECTION CHECK",
         "Before writing any SQL in your own analysis cells: always run "
         "con.execute('DESCRIBE gold.district_profiles').df() first. "
         "The column is 'district_name' in dim_district (NOT 'district'). "
         "This prevents BinderException errors. Use the show_schema() helper in Silver.",
         "CRITICAL", "Trivial"),
    ]
    story.append(checklist_table(
        [("&#x25B6;", t, p, d) for _, t, p, d in claudia_tasks],
        S, colwidths=[1.1*cm, 10.2*cm, 2.0*cm, 2.7*cm]
    ))
    story.append(Spacer(1, 0.3*cm))

    story.append(info_box(
        "Claudia — Key Session References",
        ["Session 14: data catalogue purpose and format, GDPR data minimisation, "
         "data quality dimensions (Completeness, Accuracy, Consistency, Timeliness, Validity), "
         "data lineage concept, governance motivation. "
         "Session 15: quality dimension definitions used in the DQ rules table."],
        S, bg=C_PURPLE_LT, border=C_PURPLE
    ))
    story.append(Spacer(1, 0.4*cm))

    # ── SILVIA ────────────────────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(section_banner("2.  Silvia — Machine Learning Analysis", S, color=C_GREEN))
    story.append(Spacer(1, 0.3*cm))

    story.append(kv_table([
        ("Starts when",    "Zarah shares barcelona_urban.db with gold.regression_ready and gold.district_profiles populated"),
        ("Owns",           "Report Section 5.2 entirely. The ML results, charts, and interpretation."),
        ("Notebooks",      "Create new notebook: 05_ml_analysis.ipynb. Connect to DB with read_only=True."),
        ("Outputs",        "Linear regression results table, K-Means elbow + silhouette charts, "
                           "cluster description table, sentiment output table, Section 5.2 text"),
        ("Deadline",       "ML notebooks before Mireia finishes charts — cluster labels needed for scatter plot annotations"),
        ("IMPORTANT",      "Use read_only=True when connecting to DuckDB. Zarah owns the writer connection."),
    ], S))
    story.append(Spacer(1, 0.25*cm))

    story.append(Paragraph("Part A — Linear Regression Baseline  (Reference: Class Assignment + Session 15)", S["h2"]))
    silvia_a = [
        ("CONNECT",
         "import duckdb; con = duckdb.connect('barcelona_urban.db', read_only=True). "
         "Load: df = con.execute('SELECT * FROM gold.regression_ready').df(). "
         "Verify shape: df.shape should be (N rows, ~14 columns). Print df.dtypes.",
         "FIRST", "Trivial"),
        ("BASELINE MODEL",
         "from sklearn.linear_model import LinearRegression; from sklearn.model_selection import train_test_split. "
         "Features: pd.get_dummies(df[['channel','complaint_type','district','weekday']]). "
         "Target: df['target_resolution_days']. Split 80/20. Fit. Compute R-squared and MAE. "
         "LABEL THIS THE BASELINE — explain in Session 15 terms why you start simple.",
         "HIGH", "Low"),
        ("COEFFICIENTS TABLE",
         "Build a DataFrame: feature name vs coefficient value. Sort descending. "
         "Table in report: top 5 features that INCREASE resolution time, top 5 that DECREASE it. "
         "Answer: which complaint types take longest? Which channels are fastest?",
         "HIGH", "Low"),
        ("INTERPRETATION PARAGRAPH",
         "Write 3-4 sentences: what does the regression tell us about Barcelona's service quality? "
         "Which district coefficient is highest? Is web channel faster than phone? "
         "This is the most important paragraph in Section 5.2 for the professor.",
         "HIGH", "Medium"),
    ]
    story.append(checklist_table(
        [("&#x25B6;", t, p, d) for _, t, p, d in silvia_a],
        S, colwidths=[1.5*cm, 9.8*cm, 1.8*cm, 3.0*cm]
    ))
    story.append(Spacer(1, 0.2*cm))

    story.append(Paragraph("Part B — K-Means Clustering  (Reference: Session 15 slides + exercise)", S["h2"]))
    silvia_b = [
        ("FEATURE TABLE",
         "Query: SELECT district, total_complaints, avg_resolution_days, total_accidents, "
         "annual_avg_no2, ev_charging_points, car_motorization_index FROM gold.district_profiles. "
         "This is your clustering input. 10 rows, 6-7 features (excluding imputed PM10 or flag it).",
         "HIGH", "Low"),
        ("SCALE",
         "from sklearn.preprocessing import StandardScaler. scaler.fit_transform(feature_matrix). "
         "This is mandatory — K-Means is distance-based and unscaled NO2 values would dominate.",
         "CRITICAL", "Trivial"),
        ("ELBOW + SILHOUETTE",
         "Loop k=2 to k=8. For each: fit KMeans(k, random_state=42). Store SSE (inertia_) and "
         "silhouette_score. Plot both charts — exactly like Session 15 slide 12. "
         "Choose k based on elbow inflection AND silhouette maximum (they may disagree — explain why).",
         "HIGH", "Low"),
        ("CLUSTER LABELS",
         "For your chosen k, produce the 'describe cluster' table from Session 15 slide 13: "
         "cluster number | districts in cluster | avg NO2 | avg resolution days | avg accidents | "
         "avg EV gap score | label (e.g. 'High-pollution slow-response' or 'Clean efficient'). "
         "The label is your original contribution — make it meaningful.",
         "HIGH", "Medium"),
        ("PM10 CAVEAT",
         "Note in the clustering interpretation: PM10 was excluded or imputed for 3 districts "
         "(DQ-07). If PM10 is a key feature for any cluster, state this limitation explicitly.",
         "MEDIUM", "Low"),
    ]
    story.append(checklist_table(
        [("&#x25B6;", t, p, d) for _, t, p, d in silvia_b],
        S, colwidths=[1.5*cm, 9.8*cm, 1.8*cm, 3.0*cm]
    ))
    story.append(Spacer(1, 0.2*cm))

    story.append(Paragraph("Part C — HuggingFace Sentiment Pipeline  (Reference: Session 16 + Homework 2)", S["h2"]))
    silvia_c = [
        ("LOAD SAMPLE",
         "sample = con.execute('SELECT district, complaint_type, channel, "
         "detail FROM silver.complaints WHERE detail != ''Unknown'' "
         "ORDER BY RANDOM() LIMIT 200').df(). "
         "Use the 'detail' column (complaint free-text after PII masking). Not too long — 200 rows.",
         "HIGH", "Low"),
        ("MODEL CHOICE + JUSTIFICATION",
         "Recommended: 'nlptown/bert-base-multilingual-uncased-sentiment' — handles Catalan/Spanish. "
         "OR: 'cardiffnlp/twitter-xlm-roberta-base-sentiment'. "
         "Justify your choice (like Homework 2 required): why this model over the default English pipeline? "
         "The complaints are in Catalan — multilingual is the right choice.",
         "HIGH", "Medium"),
        ("RUN PIPELINE",
         "from transformers import pipeline. "
         "pipe = pipeline('sentiment-analysis', model='nlptown/bert-base-multilingual-uncased-sentiment'). "
         "results = pipe(sample['detail'].tolist(), truncation=True, max_length=512). "
         "Add label and score columns to sample DataFrame.",
         "HIGH", "Low"),
        ("OUTPUT TABLE",
         "Table in report: 10 rows. Columns: district, complaint_type, sentiment_label, "
         "sentiment_score. Choose the 5 most negative and 5 most positive for contrast.",
         "HIGH", "Low"),
        ("AGGREGATION INSIGHT",
         "GROUP BY district: which has the highest proportion of NEGATIVE sentiment? "
         "Cross-reference: does that district also have the highest avg_resolution_days in Part A? "
         "This correlation (slow resolution = more negative complaints) is your key finding.",
         "HIGH", "Medium"),
    ]
    story.append(checklist_table(
        [("&#x25B6;", t, p, d) for _, t, p, d in silvia_c],
        S, colwidths=[1.5*cm, 9.8*cm, 1.8*cm, 3.0*cm]
    ))
    story.append(Spacer(1, 0.3*cm))

    story.append(info_box(
        "Silvia — Key Session References",
        ["Session 15: K-Means algorithm, elbow method, silhouette score, why baselines matter "
         "(justifies starting with linear regression before clustering). "
         "Session 16: pipeline() function, model cards, transformer architectures. "
         "Homework 2: model justification format and output table format (copy that structure). "
         "Class Assignment: regression code structure (get_dummies, train_test_split, LinearRegression)."],
        S, bg=C_GREEN_LT, border=C_GREEN
    ))
    story.append(Spacer(1, 0.4*cm))

    # ── MIREIA ────────────────────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(section_banner("3.  Mireia — Visualisations + RAG Demo", S, color=colors.HexColor("#7C3AED")))
    story.append(Spacer(1, 0.3*cm))

    story.append(kv_table([
        ("Starts when",    "Zarah shares barcelona_urban.db with Gold layer complete"),
        ("Owns",           "Report Section 5.1 (charts) and Section 5.3 (RAG demo). "
                           "Also owns Section 6 (Conclusions and Recommendations)."),
        ("Notebooks",      "Create new notebook: 06_visualisations.ipynb. Connect with read_only=True."),
        ("Outputs",        "3 publication-quality charts as PNG files, RAG demo output table (5 questions), "
                           "Section 5.1 text, Section 5.3 text, Section 6 text"),
        ("Deadline",       "Charts can start once Gold is complete. RAG demo requires Zarah to finish "
                           "04_rag_index.ipynb first."),
        ("IMPORTANT",      "Every chart must have: axis labels with units, title, source note ('Source: "
                           "Barcelona Open Data 2025'), and 3-4 sentences of interpretation in the report."),
    ], S))
    story.append(Spacer(1, 0.25*cm))

    story.append(Paragraph("Three Required Charts", S["h2"]))
    mireia_charts = [
        ("CHART 1\nComplaint\nTrend",
         "LINE CHART — Complaint volume over time by district. "
         "Query: SELECT complaint_date, district, complaint_count FROM gold.fct_complaints_daily "
         "WHERE complaint_date >= '2025-01-01'. Pivot so each district is a line. "
         "X = date, Y = complaint count (7-day rolling average for readability). "
         "Highlight peak complaint periods with a vertical dashed line. "
         "Save as fig_complaints_over_time.png. "
         "Interpretation: which district spikes when? Seasonal patterns?",
         "HIGH", "Medium"),
        ("CHART 2\nResolution\nHeatmap",
         "HEATMAP — District (rows) vs Complaint Type (columns), cells = avg resolution days. "
         "Query: SELECT district, complaint_type, avg_resolution_days FROM gold.fct_resolution_times. "
         "Pivot with df.pivot(index='district', columns='complaint_type', values='avg_resolution_days'). "
         "Use seaborn.heatmap(annot=True, fmt='.0f', cmap='YlOrRd'). "
         "Save as fig_resolution_heatmap.png. "
         "Interpretation: which complaint type + district combination is slowest?",
         "HIGH", "Medium"),
        ("CHART 3\nComplaint\nvs Time",
         "SCATTER PLOT — Total complaints (x) vs avg resolution days (y) per district. "
         "Query: SELECT district, total_complaints, avg_resolution_days FROM gold.district_profiles. "
         "Label each point with the district name (ax.annotate). "
         "Add a linear regression trendline (np.polyfit). "
         "Save as fig_complaints_vs_resolution.png. "
         "Interpretation: are busy districts also slow? If not, what explains the variation?",
         "HIGH", "Low"),
    ]
    story.append(checklist_table(
        [("&#x25B6;", t, p, d) for _, t, p, d in mireia_charts],
        S, colwidths=[1.8*cm, 9.5*cm, 1.8*cm, 3.0*cm]
    ))
    story.append(Spacer(1, 0.25*cm))

    story.append(Paragraph("RAG Demo — Section 5.3  (requires Zarah's 04_rag_index.ipynb to be complete)", S["h2"]))
    mireia_rag = [
        ("SETUP",
         "Copy the search_rag() function from 04_rag_index.ipynb into your notebook. "
         "Load the FAISS index from rag/embeddings/barcelona_docs.index. "
         "If the index does not exist yet: wait for Zarah to share it via the same Google Drive folder.",
         "CRITICAL", "Low"),
        ("5 DEMO QUESTIONS",
         "Run these exact questions and record the output for the report: "
         "(1) What is the governance policy for releasing mobility data publicly? "
         "(2) What environmental or safety conditions does Barcelona monitor? "
         "(3) How long does it typically take to resolve a formal written complaint? "
         "(4) Which districts appear most frequently in mobility concerns? "
         "(5) What data quality or licensing standards apply to Barcelona open datasets?",
         "HIGH", "Low"),
        ("TABLE FOR REPORT",
         "Create Table 5.3.1: columns = Question, Top Retrieved Excerpt (first 200 chars), "
         "Source Document, Relevance Score. One row per question. "
         "Add a short commentary paragraph: were the retrievals accurate? "
         "What would a citizen get from asking this question?",
         "HIGH", "Medium"),
        ("SECTION 6 — CONCLUSIONS",
         "Answer each research question in 3-4 sentences based on the ML + chart evidence. "
         "Recommend 3 concrete actions for the Barcelona city council (one per RQ). "
         "Close with: limitations of this analysis, what better data would enable, "
         "and which framework (Vision Zero / Paris / SDG) is most supported by the evidence.",
         "HIGH", "High"),
    ]
    story.append(checklist_table(
        [("&#x25B6;", t, p, d) for _, t, p, d in mireia_rag],
        S, colwidths=[1.5*cm, 10.0*cm, 1.8*cm, 2.8*cm]
    ))
    story.append(Spacer(1, 0.4*cm))

    # ── FEASIBILITY ASSESSMENT ────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(section_banner("4.  Research Feasibility Assessment", S, color=C_NAVY))
    story.append(Spacer(1, 0.3*cm))

    story.append(info_box(
        "What This Section Is For",
        ["This section evaluates whether your three research questions are actually answerable "
         "with the data you have. Read it before writing your conclusions — it tells you "
         "which findings are strong (supported by direct measurements) and which need caveats "
         "(based on partial data or proxies). The professor will ask about this."],
        S
    ))
    story.append(Spacer(1, 0.3*cm))

    # RQ1
    story.append(Paragraph(
        "RQ1: Which districts face the greatest risk from the 2035 EU ICE ban?",
        S["h2"]))

    rq1_data = [
        [Paragraph("<b>Dimension</b>", S["body_small"]),
         Paragraph("<b>Assessment</b>", S["body_small"])],
        [Paragraph("Feasibility", S["body_small"]),
         Paragraph("HIGH — Directly answerable. ev_transition_gap_score (car_motorization_index / "
                   "ev_charging_points) is purpose-built for this question. "
                   "All 10 districts have a gap score.", S["body_small"])],
        [Paragraph("Data strength", S["body_small"]),
         Paragraph("STRONG. EV charging from 4 quarterly snapshots (good temporal coverage). "
                   "Vehicle motorization from official Barcelona census (well-established source). "
                   "4 districts imputed but flagged.", S["body_small"])],
        [Paragraph("Key limitation", S["body_small"]),
         Paragraph("The motorization index is per 1,000 residents, not an absolute car count. "
                   "The gap score is a relative risk proxy, not a literal 'cars per charger' ratio. "
                   "State this in the report: 'higher score = higher relative exposure to the ban'.", S["body_small"])],
        [Paragraph("Recommended conclusion", S["body_small"]),
         Paragraph("Name the top 3 districts by gap score. Rank them. "
                   "Sarria-Sant Gervasi typically has high motorization — check if it also has "
                   "low charging coverage. If so, that is your strongest individual finding.", S["body_small"])],
        [Paragraph("Validity", S["body_small"]),
         Paragraph("VALID for academic purposes. Acknowledge the proxy nature of the metric. "
                   "Real analysis would use absolute car counts + charger capacity (kW), "
                   "not available in the open portal.", S["body_small"])],
    ]
    rq1t = Table(rq1_data, colWidths=[3.5*cm, 12.5*cm])
    rq1t.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), C_NAVY),
        ("TEXTCOLOR",     (0,0), (-1,0), C_WHITE),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 8),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [C_GREEN_LT, C_WHITE]),
        ("GRID",          (0,0), (-1,-1), 0.3, colors.HexColor("#A7F3D0")),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
        ("RIGHTPADDING",  (0,0), (-1,-1), 6),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
    ]))
    story.append(rq1t)
    story.append(Spacer(1, 0.3*cm))

    # RQ2
    story.append(Paragraph(
        "RQ2: Do high-pollution districts also have the weakest EV infrastructure?",
        S["h2"]))

    rq2_data = [
        [Paragraph("<b>Dimension</b>", S["body_small"]),
         Paragraph("<b>Assessment</b>", S["body_small"])],
        [Paragraph("Feasibility", S["body_small"]),
         Paragraph("PARTIAL — Answerable only for 5 of 10 districts for PM10. "
                   "For NO2 (the Paris Agreement metric), answerable for 8 districts. "
                   "2 districts (Nou Barris, Sant Andreu) are EXCLUDED from the air quality analysis "
                   "entirely due to no monitoring station.", S["body_small"])],
        [Paragraph("PM10 bias (DQ-07)", S["body_small"]),
         Paragraph("CRITICAL CAVEAT: Ciutat Vella, Gracia, Sants-Montjuic have imputed PM10. "
                   "If your conclusion involves PM10 for these 3 districts, it is based on the "
                   "Barcelona city mean — not on actual measurements. "
                   "This must be stated in every chart and paragraph involving PM10.", S["body_small"])],
        [Paragraph("NO2 analysis", S["body_small"]),
         Paragraph("STRONG for the 8 districts with NO2 data. Eixample typically shows the highest "
                   "NO2 (dense traffic, narrow streets). Cross-referencing NO2 with ev_charging_points "
                   "from silver.ev_charging is a valid, direct comparison.", S["body_small"])],
        [Paragraph("Recommended approach", S["body_small"]),
         Paragraph("Focus RQ2 on NO2 (not PM10) as the primary pollution metric. "
                   "State: 'For the 8 districts with direct NO2 monitoring...' "
                   "Move PM10 to a secondary analysis with explicit imputation caveat.", S["body_small"])],
        [Paragraph("Missing data impact", S["body_small"]),
         Paragraph("Nou Barris and Sant Andreu — ironically the districts with historically "
                   "the highest traffic exposure in Barcelona — have NO air quality data. "
                   "This is a selection bias in the monitoring network that should be named.", S["body_small"])],
        [Paragraph("Validity verdict", S["body_small"]),
         Paragraph("CONDITIONALLY VALID. Narrow the claim: 'Among the 8 monitored districts, "
                   "we find [X].' Do not claim city-wide conclusions without this qualifier.", S["body_small"])],
    ]
    rq2t = Table(rq2_data, colWidths=[3.5*cm, 12.5*cm])
    rq2t.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), C_AMBER),
        ("TEXTCOLOR",     (0,0), (-1,0), C_WHITE),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 8),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [C_AMBER_LT, C_WHITE]),
        ("GRID",          (0,0), (-1,-1), 0.3, colors.HexColor("#FDE68A")),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
        ("RIGHTPADDING",  (0,0), (-1,-1), 6),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
    ]))
    story.append(rq2t)
    story.append(Spacer(1, 0.3*cm))

    # RQ3
    story.append(Paragraph(
        "RQ3: What do citizen complaints reveal about urban service quality by district?",
        S["h2"]))

    rq3_data = [
        [Paragraph("<b>Dimension</b>", S["body_small"]),
         Paragraph("<b>Assessment</b>", S["body_small"])],
        [Paragraph("Feasibility", S["body_small"]),
         Paragraph("HIGH — Your strongest research question. IRIS data has 200,000+ rows, "
                   "covers all 10 districts, has complaint dates, resolution dates, channel, "
                   "type, and free text. This gives multiple angles of analysis.", S["body_small"])],
        [Paragraph("Resolution time analysis", S["body_small"]),
         Paragraph("EXCELLENT. avg_resolution_days varies by district, complaint type, and channel. "
                   "The regression baseline (Silvia's Part A) directly answers this. "
                   "The heatmap chart (Mireia's Chart 2) visualises it. Strong finding expected.", S["body_small"])],
        [Paragraph("Sentiment analysis", S["body_small"]),
         Paragraph("GOOD. The free-text complaint detail column has been PII-masked but still "
                   "contains sentiment-bearing language. Multilingual HuggingFace model handles "
                   "Catalan/Spanish. 200-row sample is sufficient for demonstration purposes.", S["body_small"])],
        [Paragraph("Limitation", S["body_small"]),
         Paragraph("89,000 rows map to UNKNOWN district (from IRIS data quality issue DQ-01). "
                   "These are excluded from district-level analysis. "
                   "If the UNKNOWN rows skew toward a particular complaint type, "
                   "district-level type rates may be biased. Note this in the report.", S["body_small"])],
        [Paragraph("Validity verdict", S["body_small"]),
         Paragraph("STRONGLY VALID. This RQ is fully supported by the data. "
                   "The correlation between resolution speed and citizen sentiment "
                   "is the most impactful finding of the entire project.", S["body_small"])],
    ]
    rq3t = Table(rq3_data, colWidths=[3.5*cm, 12.5*cm])
    rq3t.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), C_GREEN),
        ("TEXTCOLOR",     (0,0), (-1,0), C_WHITE),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 8),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [C_GREEN_LT, C_WHITE]),
        ("GRID",          (0,0), (-1,-1), 0.3, colors.HexColor("#A7F3D0")),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
        ("RIGHTPADDING",  (0,0), (-1,-1), 6),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
    ]))
    story.append(rq3t)
    story.append(Spacer(1, 0.35*cm))

    # Overall Gold Assessment
    story.append(section_banner("5.  Is the Gold Layer Analytically Strong Enough?", S))
    story.append(Spacer(1, 0.3*cm))

    gold_assessment = [
        [Paragraph("<b>Gold Feature</b>", S["body_small"]),
         Paragraph("<b>Coverage</b>", S["body_small"]),
         Paragraph("<b>Quality</b>", S["body_small"]),
         Paragraph("<b>Suitable for ML?</b>", S["body_small"])],

        [Paragraph("total_complaints", S["body_small"]),
         Paragraph("10/10 districts", S["body_small"]),
         Paragraph("Direct count. High.", S["body_small"]),
         Paragraph("YES", S["body_small"])],
        [Paragraph("avg_resolution_days", S["body_small"]),
         Paragraph("10/10 districts", S["body_small"]),
         Paragraph("Excludes 89K UNKNOWN rows. Medium.", S["body_small"]),
         Paragraph("YES with caveat", S["body_small"])],
        [Paragraph("total_accidents", S["body_small"]),
         Paragraph("10/10 districts", S["body_small"]),
         Paragraph("Direct count. High.", S["body_small"]),
         Paragraph("YES", S["body_small"])],
        [Paragraph("annual_avg_no2", S["body_small"]),
         Paragraph("8/10 districts", S["body_small"]),
         Paragraph("NULL for 2 (no station). Measured.", S["body_small"]),
         Paragraph("YES — with NULL handling", S["body_small"])],
        [Paragraph("annual_avg_pm10", S["body_small"]),
         Paragraph("5 measured + 3 imputed = 8/10", S["body_small"]),
         Paragraph("City-mean imputed for 3. Medium.", S["body_small"]),
         Paragraph("CAUTIOUS — flag imputed rows", S["body_small"])],
        [Paragraph("ev_charging_points", S["body_small"]),
         Paragraph("All districts (0 if none)", S["body_small"]),
         Paragraph("Bounding-box assignment, approximate.", S["body_small"]),
         Paragraph("YES — acknowledge approximation", S["body_small"])],
        [Paragraph("car_motorization_index", S["body_small"]),
         Paragraph("10/10 (4 imputed)", S["body_small"]),
         Paragraph("4 districts use city avg. Medium.", S["body_small"]),
         Paragraph("YES — flag imputed rows", S["body_small"])],
        [Paragraph("vision_zero_risk_score", S["body_small"]),
         Paragraph("10/10 districts", S["body_small"]),
         Paragraph("Derived from accidents. Reliable.", S["body_small"]),
         Paragraph("YES", S["body_small"])],
        [Paragraph("ev_transition_gap_score", S["body_small"]),
         Paragraph("10/10 (some NULL/999)", S["body_small"]),
         Paragraph("Proxy metric, well-defined.", S["body_small"]),
         Paragraph("YES — explain proxy nature", S["body_small"])],
    ]
    gat = Table(gold_assessment, colWidths=[4.5*cm, 3.5*cm, 4.5*cm, 3.5*cm])
    gat.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), C_NAVY),
        ("TEXTCOLOR",     (0,0), (-1,0), C_WHITE),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 8),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [C_MINT, C_WHITE]),
        ("GRID",          (0,0), (-1,-1), 0.3, colors.HexColor("#E5E7EB")),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 5),
        ("RIGHTPADDING",  (0,0), (-1,-1), 5),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
    ]))
    story.append(gat)
    story.append(Spacer(1, 0.3*cm))

    story.append(info_box(
        "Overall Verdict: Gold Layer is Analytically Sufficient",
        ["The Gold layer is strong enough for K-Means clustering, linear regression, and the RAG advisory. "
         "With 10 districts and 8-10 features per district (after imputation), the dataset is small "
         "but analytically meaningful. The professor will not penalise for 10 districts — Barcelona "
         "has exactly 10, and district-level is the standard granularity for city analytics.",
         "The most important thing is that you ACKNOWLEDGE every imputation and coverage gap. "
         "A well-documented limitation is a sign of analytical maturity. A hidden imputation is a sign "
         "of poor data governance. Professor Jonas Viklund specifically cares about this distinction."],
        S, bg=C_GREEN_LT, border=C_GREEN
    ))
    story.append(Spacer(1, 0.3*cm))

    # Recommendation to simplify RQs
    story.append(section_banner("6.  Recommended RQ Refinements", S, color=C_TEAL))
    story.append(Spacer(1, 0.3*cm))

    rq_table = [
        [Paragraph("<b>Original RQ</b>", S["body_small"]),
         Paragraph("<b>Recommended Refined Version</b>", S["body_small"]),
         Paragraph("<b>Why</b>", S["body_small"])],
        [Paragraph("Which districts face the greatest risk from the 2035 ICE ban?",
                   S["body_small"]),
         Paragraph("Among Barcelona's 10 districts, which have the highest EV transition gap score "
                   "(car motorization index relative to public charging coverage) as of 2025?",
                   S["body_small"]),
         Paragraph("More precise. Defines the metric explicitly. Acknowledges proxy nature.", S["body_small"])],
        [Paragraph("Do high-pollution districts also have the weakest EV infrastructure?",
                   S["body_small"]),
         Paragraph("Among the 8 districts with direct NO2 monitoring, is there a correlation "
                   "between annual average NO2 and public EV charging point density?",
                   S["body_small"]),
         Paragraph("Scopes to 8 (not 10) districts. Avoids DQ-07 imputation bias. "
                   "Makes the correlation claim testable.", S["body_small"])],
        [Paragraph("What do citizen complaints reveal about urban service quality?",
                   S["body_small"]),
         Paragraph("KEEP AS IS — this RQ is already well-scoped and directly supported by the data.",
                   S["body_small"]),
         Paragraph("Strongest of the three. No changes needed.", S["body_small"])],
    ]
    rqt = Table(rq_table, colWidths=[4.5*cm, 6*cm, 5.5*cm])
    rqt.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), C_TEAL),
        ("TEXTCOLOR",     (0,0), (-1,0), C_WHITE),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 8),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [C_MINT, C_WHITE]),
        ("GRID",          (0,0), (-1,-1), 0.3, colors.HexColor("#A7F3D0")),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
        ("RIGHTPADDING",  (0,0), (-1,-1), 6),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
    ]))
    story.append(rqt)
    story.append(Spacer(1, 0.5*cm))

    story.append(HRFlowable(width="100%", thickness=0.5, color=C_GRAY))
    story.append(Paragraph(
        "IN014 Final Project — Barcelona Urban Intelligence Assistant  |  "
        "Team Responsibilities and Research Feasibility  |  Generated May 2026",
        S["footer"]))

    doc.build(story)
    print(f"  PDF 2 written: {path}")


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    styles = make_styles()

    pdf1 = os.path.join(BASE, "Zarah_TaskPlan.pdf")
    pdf2 = os.path.join(BASE, "Team_Responsibilities.pdf")

    print("Generating PDFs...")
    build_pdf1(pdf1, styles)
    build_pdf2(pdf2, styles)
    print("\nDone. Files saved to Final Project folder.")
    print(f"  {pdf1}")
    print(f"  {pdf2}")
