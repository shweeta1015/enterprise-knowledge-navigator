"""
Generate a professional, elegant, 7-slide PowerPoint presentation (.pptx)
for the Enterprise Knowledge Navigator project.

Theme: Sober, light, and fresh theme (soft light blue-grey background, crisp white cards,
subtle slate/teal accents, perfectly aligned, academic presentation standard).
"""

import sys
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# Ensure UTF-8 output
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# ==========================================
# COLOR PALETTE (Sober, Light, Fresh Theme)
# ==========================================
BG_COLOR      = RGBColor(246, 248, 251)  # Soft light blue-grey (#F6F8FB)
CARD_BG       = RGBColor(255, 255, 255)  # Pure white (#FFFFFF)
CARD_BORDER   = RGBColor(226, 232, 240)  # Subtle light border (#E2E8F0)
BORDER_TEAL   = RGBColor(204, 251, 241)  # Soft teal border (#CCFBF1)

PRIMARY_NAVY  = RGBColor(30, 41, 59)    # Deep slate navy (#1E293B)
SECONDARY_SLATE = RGBColor(71, 85, 105)  # Slate grey (#475569)
MUTED_GREY    = RGBColor(148, 163, 184)  # Muted grey (#94A3B8)

TEAL_ACCENT   = RGBColor(13, 148, 136)   # Refined teal (#0D9488)
TEAL_DARK     = RGBColor(15, 118, 110)   # Deep teal (#0F766E)
BLUE_ACCENT   = RGBColor(2, 132, 199)    # Calm sky blue (#0284C7)

PILL_BG_TEAL  = RGBColor(240, 253, 250)  # Very pale teal (#F0FDFA)
PILL_BORDER_TEAL = RGBColor(153, 246, 228) # (#99F6E4)

PILL_BG_BLUE  = RGBColor(240, 249, 255)  # Very pale blue (#F0F9FF)
PILL_BORDER_BLUE = RGBColor(186, 230, 253) # (#BAE6FD)

FONT_HEADING  = "Segoe UI"
FONT_BODY     = "Calibri"

def set_slide_background(slide, prs):
    """Draw a full slide subtle pastel background rectangle."""
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = BG_COLOR
    bg.line.fill.background()
    return bg

def add_header(slide, kicker, title, subtitle, slide_num):
    """Adds a consistent, beautifully aligned header to slides 2-7."""
    # Kicker / Category tag
    kicker_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.42), Inches(9.0), Inches(0.3))
    tf_k = kicker_box.text_frame
    tf_k.word_wrap = True
    tf_k.margin_left = tf_k.margin_right = tf_k.margin_top = tf_k.margin_bottom = 0
    p_k = tf_k.paragraphs[0]
    p_k.text = kicker.upper()
    p_k.font.name = FONT_HEADING
    p_k.font.size = Pt(10)
    p_k.font.bold = True
    p_k.font.color.rgb = TEAL_ACCENT

    # Main Slide Title
    title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.70), Inches(9.5), Inches(0.48))
    tf_t = title_box.text_frame
    tf_t.word_wrap = True
    tf_t.margin_left = tf_t.margin_right = tf_t.margin_top = tf_t.margin_bottom = 0
    p_t = tf_t.paragraphs[0]
    p_t.text = title
    p_t.font.name = FONT_HEADING
    p_t.font.size = Pt(22)
    p_t.font.bold = True
    p_t.font.color.rgb = PRIMARY_NAVY

    # Subtitle
    sub_box = slide.shapes.add_textbox(Inches(0.8), Inches(1.22), Inches(10.0), Inches(0.35))
    tf_s = sub_box.text_frame
    tf_s.word_wrap = True
    tf_s.margin_left = tf_s.margin_right = tf_s.margin_top = tf_s.margin_bottom = 0
    p_s = tf_s.paragraphs[0]
    p_s.text = subtitle
    p_s.font.name = FONT_BODY
    p_s.font.size = Pt(12)
    p_s.font.color.rgb = SECONDARY_SLATE

    # Slide Number Badge on Top Right
    badge = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(11.2), Inches(0.55), Inches(1.33), Inches(0.38)
    )
    badge.fill.solid()
    badge.fill.fore_color.rgb = CARD_BG
    badge.line.color.rgb = CARD_BORDER
    badge.line.width = Pt(1)
    tf_b = badge.text_frame
    tf_b.margin_left = tf_b.margin_right = tf_b.margin_top = tf_b.margin_bottom = 0
    p_b = tf_b.paragraphs[0]
    p_b.alignment = PP_ALIGN.CENTER
    p_b.text = f"Slide {slide_num:02d} / 07"
    p_b.font.name = FONT_HEADING
    p_b.font.size = Pt(9.5)
    p_b.font.bold = True
    p_b.font.color.rgb = SECONDARY_SLATE

def add_footer(slide):
    """Adds a clean, subtle academic footer on slides 2-7."""
    foot_left = slide.shapes.add_textbox(Inches(0.8), Inches(7.05), Inches(6.0), Inches(0.3))
    tf_fl = foot_left.text_frame
    tf_fl.margin_left = tf_fl.margin_right = tf_fl.margin_top = tf_fl.margin_bottom = 0
    p_fl = tf_fl.paragraphs[0]
    p_fl.text = "Enterprise Knowledge Navigator  •  College Academic Presentation"
    p_fl.font.name = FONT_BODY
    p_fl.font.size = Pt(9)
    p_fl.font.color.rgb = MUTED_GREY

    foot_right = slide.shapes.add_textbox(Inches(7.5), Inches(7.05), Inches(5.0), Inches(0.3))
    tf_fr = foot_right.text_frame
    tf_fr.margin_left = tf_fr.margin_right = tf_fr.margin_top = tf_fr.margin_bottom = 0
    p_fr = tf_fr.paragraphs[0]
    p_fr.alignment = PP_ALIGN.RIGHT
    p_fr.text = "Hybrid Retrieval (RRF)  •  Grounded RAG  •  Knowledge Graph (D3.js)  •  RBAC"
    p_fr.font.name = FONT_BODY
    p_fr.font.size = Pt(9)
    p_fr.font.color.rgb = MUTED_GREY

def create_card(slide, left, top, width, height, bg_color=CARD_BG, border_color=CARD_BORDER, border_width=1):
    """Draws a clean rounded rectangle container with subtle border."""
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    card.fill.solid()
    card.fill.fore_color.rgb = bg_color
    card.line.color.rgb = border_color
    card.line.width = Pt(border_width)
    return card

# ==============================================================================
# SLIDE BUILDERS
# ==============================================================================

def build_slide_1(prs):
    """Slide 1: Project Title, Tagline, Purpose, and Metadata."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide, prs)

    # Top Pill Badge
    badge = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(4.166), Inches(0.85), Inches(5.0), Inches(0.38)
    )
    badge.fill.solid()
    badge.fill.fore_color.rgb = PILL_BG_TEAL
    badge.line.color.rgb = PILL_BORDER_TEAL
    badge.line.width = Pt(1)
    tf_b = badge.text_frame
    tf_b.margin_left = tf_b.margin_right = tf_b.margin_top = tf_b.margin_bottom = 0
    p_b = tf_b.paragraphs[0]
    p_b.alignment = PP_ALIGN.CENTER
    p_b.text = "COLLEGE ACADEMIC PROJECT PRESENTATION • 2025–2026"
    p_b.font.name = FONT_HEADING
    p_b.font.size = Pt(9.5)
    p_b.font.bold = True
    p_b.font.color.rgb = TEAL_DARK

    # Main Project Title
    title_box = slide.shapes.add_textbox(Inches(1.0), Inches(1.35), Inches(11.333), Inches(0.9))
    tf_t = title_box.text_frame
    tf_t.word_wrap = True
    tf_t.margin_left = tf_t.margin_right = tf_t.margin_top = tf_t.margin_bottom = 0
    p_t = tf_t.paragraphs[0]
    p_t.alignment = PP_ALIGN.CENTER
    p_t.text = "Enterprise Knowledge Navigator"
    p_t.font.name = FONT_HEADING
    p_t.font.size = Pt(36)
    p_t.font.bold = True
    p_t.font.color.rgb = PRIMARY_NAVY

    # Project Tagline
    tag_box = slide.shapes.add_textbox(Inches(1.0), Inches(2.28), Inches(11.333), Inches(0.45))
    tf_tg = tag_box.text_frame
    tf_tg.word_wrap = True
    tf_tg.margin_left = tf_tg.margin_right = tf_tg.margin_top = tf_tg.margin_bottom = 0
    p_tg = tf_tg.paragraphs[0]
    p_tg.alignment = PP_ALIGN.CENTER
    p_tg.text = "Enterprise Semantic Retrieval, GraphRAG & Institutional Intelligence Platform"
    p_tg.font.name = FONT_BODY
    p_tg.font.size = Pt(16)
    p_tg.font.bold = True
    p_tg.font.color.rgb = TEAL_ACCENT

    # Thin decorative accent line
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(5.666), Inches(2.85), Inches(2.0), Inches(0.03)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = TEAL_ACCENT
    line.line.fill.background()

    # Center Card: Project Purpose (2-3 concise lines)
    create_card(slide, Inches(1.8), Inches(3.1), Inches(9.733), Inches(2.1), bg_color=CARD_BG, border_color=CARD_BORDER)
    
    # Purpose Header inside Card
    ph_box = slide.shapes.add_textbox(Inches(2.1), Inches(3.25), Inches(9.133), Inches(0.3))
    tf_ph = ph_box.text_frame
    tf_ph.margin_left = tf_ph.margin_right = tf_ph.margin_top = tf_ph.margin_bottom = 0
    p_ph = tf_ph.paragraphs[0]
    p_ph.alignment = PP_ALIGN.CENTER
    p_ph.text = "PROJECT PURPOSE"
    p_ph.font.name = FONT_HEADING
    p_ph.font.size = Pt(11)
    p_ph.font.bold = True
    p_ph.font.color.rgb = SECONDARY_SLATE

    # Purpose Text
    p_box = slide.shapes.add_textbox(Inches(2.2), Inches(3.65), Inches(8.933), Inches(1.3))
    tf_p = p_box.text_frame
    tf_p.word_wrap = True
    tf_p.margin_left = tf_p.margin_right = tf_p.margin_top = tf_p.margin_bottom = 0
    p_text = tf_p.paragraphs[0]
    p_text.alignment = PP_ALIGN.CENTER
    p_text.text = (
        "Enterprise Knowledge Navigator is a unified enterprise intelligence system designed to index complex "
        "organizational documents, provide hallucination-free answers with exact source citations, "
        "map multi-hop relationships via Knowledge Graphs, and enforce strict role-based access control."
    )
    p_text.font.name = FONT_BODY
    p_text.font.size = Pt(14)
    p_text.font.color.rgb = PRIMARY_NAVY

    # Bottom 3 Architecture Highlight Cards
    card_w = Inches(3.64)
    card_h = Inches(1.3)
    card_y = Inches(5.5)

    highlights = [
        ("Hybrid Retrieval Engine", "Combines BM25 lexical search with dense vector embeddings via Reciprocal Rank Fusion.", BLUE_ACCENT),
        ("GraphRAG Intelligence", "Extracts entity triples and expands relational context across connected documents.", TEAL_ACCENT),
        ("Role-Based Security", "Enforces strict RBAC, departmental data isolation, and immutable audit trails.", PRIMARY_NAVY),
    ]

    for i, (h_title, h_desc, color) in enumerate(highlights):
        c_x = Inches(0.8) + i * (card_w + Inches(0.4))
        create_card(slide, c_x, card_y, card_w, card_h)

        # Card Title
        tb_t = slide.shapes.add_textbox(c_x + Inches(0.2), card_y + Inches(0.18), card_w - Inches(0.4), Inches(0.3))
        tf_tt = tb_t.text_frame
        tf_tt.word_wrap = True
        tf_tt.margin_left = tf_tt.margin_right = tf_tt.margin_top = tf_tt.margin_bottom = 0
        p_tt = tf_tt.paragraphs[0]
        p_tt.text = h_title
        p_tt.font.name = FONT_HEADING
        p_tt.font.size = Pt(12)
        p_tt.font.bold = True
        p_tt.font.color.rgb = color

        # Card Description
        tb_d = slide.shapes.add_textbox(c_x + Inches(0.2), card_y + Inches(0.52), card_w - Inches(0.4), Inches(0.65))
        tf_td = tb_d.text_frame
        tf_td.word_wrap = True
        tf_td.margin_left = tf_td.margin_right = tf_td.margin_top = tf_td.margin_bottom = 0
        p_td = tf_td.paragraphs[0]
        p_td.text = h_desc
        p_td.font.name = FONT_BODY
        p_td.font.size = Pt(11)
        p_td.font.color.rgb = SECONDARY_SLATE

def build_slide_2(prs):
    """Slide 2: Problem Statement and Objective."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide, prs)
    add_header(
        slide,
        kicker="Challenges & Objectives",
        title="Problem Statement & Project Objective",
        subtitle="Addressing information fragmentation, keyword search limitations, and AI hallucinations",
        slide_num=2
    )

    card_y = Inches(1.65)
    card_w = Inches(5.7)
    card_h = Inches(5.15)

    # LEFT CARD: The Problem in Traditional Systems
    create_card(slide, Inches(0.8), card_y, card_w, card_h)

    # Left Header Strip
    h_box_l = slide.shapes.add_textbox(Inches(1.1), card_y + Inches(0.25), card_w - Inches(0.6), Inches(0.35))
    tf_hl = h_box_l.text_frame
    tf_hl.margin_left = tf_hl.margin_right = tf_hl.margin_top = tf_hl.margin_bottom = 0
    p_hl = tf_hl.paragraphs[0]
    p_hl.text = "The Enterprise Information Problem"
    p_hl.font.name = FONT_HEADING
    p_hl.font.size = Pt(15)
    p_hl.font.bold = True
    p_hl.font.color.rgb = PRIMARY_NAVY

    # Left Content Items
    items_left = [
        ("Document Fragmentation: ", "Critical institutional knowledge is scattered across hundreds of PDFs, policy manuals, and technical reports without a unified index."),
        ("Keyword Search Deficiencies: ", "Standard Ctrl+F or lexical search fails when employees search for conceptual terms, synonyms, or natural-language phrases."),
        ("Generative AI Hallucinations: ", "Conventional generative models invent plausible-sounding but false answers with zero factual evidence or source citations."),
    ]

    tb_left = slide.shapes.add_textbox(Inches(1.1), card_y + Inches(0.75), card_w - Inches(0.6), Inches(2.6))
    tf_l = tb_left.text_frame
    tf_l.word_wrap = True
    tf_l.margin_left = tf_l.margin_right = tf_l.margin_top = tf_l.margin_bottom = 0

    for i, (bold_txt, norm_txt) in enumerate(items_left):
        p = tf_l.paragraphs[0] if i == 0 else tf_l.add_paragraph()
        if i > 0:
            p.space_before = Pt(10)
        r1 = p.add_run()
        r1.text = "• " + bold_txt
        r1.font.name = FONT_HEADING
        r1.font.bold = True
        r1.font.size = Pt(11.5)
        r1.font.color.rgb = PRIMARY_NAVY
        r2 = p.add_run()
        r2.text = norm_txt
        r2.font.name = FONT_BODY
        r2.font.size = Pt(11.5)
        r2.font.color.rgb = SECONDARY_SLATE

    # Real-world Example Callout Box at bottom of left card
    callout_y = card_y + Inches(3.55)
    callout = create_card(slide, Inches(1.05), callout_y, card_w - Inches(0.5), Inches(1.3), bg_color=PILL_BG_BLUE, border_color=PILL_BORDER_BLUE)
    
    tb_ex = slide.shapes.add_textbox(Inches(1.2), callout_y + Inches(0.12), card_w - Inches(0.8), Inches(1.05))
    tf_ex = tb_ex.text_frame
    tf_ex.word_wrap = True
    tf_ex.margin_left = tf_ex.margin_right = tf_ex.margin_top = tf_ex.margin_bottom = 0
    p_ex_title = tf_ex.paragraphs[0]
    p_ex_title.text = "Real-World Example:"
    p_ex_title.font.name = FONT_HEADING
    p_ex_title.font.bold = True
    p_ex_title.font.size = Pt(11)
    p_ex_title.font.color.rgb = BLUE_ACCENT

    p_ex_desc = tf_ex.add_paragraph()
    p_ex_desc.space_before = Pt(3)
    p_ex_desc.text = (
        "An IT engineer searching for 'mandatory encryption standard' must manually browse dozens of security PDFs. "
        "If they miss a single policy update, the organization risks security vulnerabilities and compliance audit failure."
    )
    p_ex_desc.font.name = FONT_BODY
    p_ex_desc.font.size = Pt(10.5)
    p_ex_desc.font.color.rgb = PRIMARY_NAVY

    # RIGHT CARD: Project Objective & Solution
    create_card(slide, Inches(6.833), card_y, card_w, card_h)

    # Right Header Strip
    h_box_r = slide.shapes.add_textbox(Inches(7.133), card_y + Inches(0.25), card_w - Inches(0.6), Inches(0.35))
    tf_hr = h_box_r.text_frame
    tf_hr.margin_left = tf_hr.margin_right = tf_hr.margin_top = tf_hr.margin_bottom = 0
    p_hr = tf_hr.paragraphs[0]
    p_hr.text = "Project Objectives & Solution"
    p_hr.font.name = FONT_HEADING
    p_hr.font.size = Pt(15)
    p_hr.font.bold = True
    p_hr.font.color.rgb = TEAL_DARK

    items_right = [
        ("Hybrid Retrieval Engine: ", "Combine BM25 keyword matching with dense vector semantics via Reciprocal Rank Fusion to ensure both exact term and conceptual precision."),
        ("Grounded Answers with Citations: ", "Generate answers constrained strictly to verified enterprise chunks, providing clickable source document titles and exact page numbers."),
        ("Knowledge Graph Intelligence: ", "Extract entity-relationship triples (GraphRAG) to reveal multi-hop connections between policies, systems, and organizational units."),
        ("Department-Scoped RBAC: ", "Enforce strict role-based access control and confidentiality levels, guaranteeing that sensitive documents remain isolated by department."),
    ]

    tb_right = slide.shapes.add_textbox(Inches(7.133), card_y + Inches(0.75), card_w - Inches(0.6), Inches(4.1))
    tf_r = tb_right.text_frame
    tf_r.word_wrap = True
    tf_r.margin_left = tf_r.margin_right = tf_r.margin_top = tf_r.margin_bottom = 0

    for i, (bold_txt, norm_txt) in enumerate(items_right):
        p = tf_r.paragraphs[0] if i == 0 else tf_r.add_paragraph()
        if i > 0:
            p.space_before = Pt(12)
        r1 = p.add_run()
        r1.text = "✔ " + bold_txt
        r1.font.name = FONT_HEADING
        r1.font.bold = True
        r1.font.size = Pt(11.5)
        r1.font.color.rgb = TEAL_DARK
        r2 = p.add_run()
        r2.text = norm_txt
        r2.font.name = FONT_BODY
        r2.font.size = Pt(11.5)
        r2.font.color.rgb = SECONDARY_SLATE

    add_footer(slide)

def build_slide_3(prs):
    """Slide 3: Project Overview and User Roles."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide, prs)
    add_header(
        slide,
        kicker="System Architecture & Access Separation",
        title="Project Overview & User Roles",
        subtitle="Multi-tiered architecture and distinct organizational responsibilities across roles",
        slide_num=3
    )

    # Top Banner: High-Level System Architecture Summary
    banner_y = Inches(1.65)
    banner_w = Inches(11.733)
    banner_h = Inches(1.15)
    create_card(slide, Inches(0.8), banner_y, banner_w, banner_h, bg_color=CARD_BG, border_color=CARD_BORDER)

    tb_b_title = slide.shapes.add_textbox(Inches(1.05), banner_y + Inches(0.12), banner_w - Inches(0.5), Inches(0.28))
    tf_bt = tb_b_title.text_frame
    tf_bt.margin_left = tf_bt.margin_right = tf_bt.margin_top = tf_bt.margin_bottom = 0
    p_bt = tf_bt.paragraphs[0]
    p_bt.text = "High-Level Architecture Overview"
    p_bt.font.name = FONT_HEADING
    p_bt.font.size = Pt(12)
    p_bt.font.bold = True
    p_bt.font.color.rgb = TEAL_ACCENT

    tb_b_desc = slide.shapes.add_textbox(Inches(1.05), banner_y + Inches(0.42), banner_w - Inches(0.5), Inches(0.65))
    tf_bd = tb_b_desc.text_frame
    tf_bd.word_wrap = True
    tf_bd.margin_left = tf_bd.margin_right = tf_bd.margin_top = tf_bd.margin_bottom = 0
    p_bd = tf_bd.paragraphs[0]
    p_bd.text = (
        "Enterprise Knowledge Navigator connects users to institutional knowledge through a three-tier architecture: "
        "(1) a modern Vanilla JavaScript Single Page Interface, (2) an asynchronous Python FastAPI backend orchestrating "
        "Hybrid Search and GraphRAG, and (3) an ACID-compliant SQLite/SQLAlchemy database enforcing strict Role-Based Access Control."
    )
    p_bd.font.name = FONT_BODY
    p_bd.font.size = Pt(11)
    p_bd.font.color.rgb = PRIMARY_NAVY

    # Bottom 3 Role Cards (Equal Width & Spacing)
    role_y = Inches(3.0)
    role_w = Inches(3.64)
    role_h = Inches(3.8)

    roles = [
        (
            "Administrator",
            "Full System Governance & Security",
            TEAL_ACCENT,
            PILL_BG_TEAL,
            PILL_BORDER_TEAL,
            "Primary Responsibility: Manage global system health, user access permissions, and security compliance.",
            [
                "User provisioning & custom role creation",
                "Full RBAC permission matrix configuration",
                "Immutable security audit trail inspection",
                "System diagnostics & index rebuild triggers",
            ]
        ),
        (
            "Knowledge Worker",
            "Document Ingestion & Grounded Q&A",
            BLUE_ACCENT,
            PILL_BG_BLUE,
            PILL_BORDER_BLUE,
            "Primary Responsibility: Ingest organizational documents and retrieve grounded answers for day-to-day work.",
            [
                "Multi-format document ingestion (PDF, TXT, MD)",
                "Natural-language querying of Grounded AI",
                "Instant verification via page-level citations",
                "Personal & departmental Collection curation",
            ]
        ),
        (
            "Intelligence Analyst",
            "Knowledge Graph & IR Evaluation",
            PRIMARY_NAVY,
            RGBColor(248, 250, 252),
            CARD_BORDER,
            "Primary Responsibility: Analyze cross-repository relationships and audit information retrieval quality.",
            [
                "Interactive D3.js Knowledge Graph exploration",
                "Multi-hop entity relationship discovery",
                "IR benchmark evaluation (MRR, Precision@K)",
                "Regulatory compliance & forensic data exports",
            ]
        ),
    ]

    for i, (r_name, r_badge, color, bg_pill, border_pill, r_resp, r_points) in enumerate(roles):
        rx = Inches(0.8) + i * (role_w + Inches(0.4))
        create_card(slide, rx, role_y, role_w, role_h)

        # Role Name
        tb_rn = slide.shapes.add_textbox(rx + Inches(0.25), role_y + Inches(0.2), role_w - Inches(0.5), Inches(0.35))
        tf_rn = tb_rn.text_frame
        tf_rn.margin_left = tf_rn.margin_right = tf_rn.margin_top = tf_rn.margin_bottom = 0
        p_rn = tf_rn.paragraphs[0]
        p_rn.text = r_name
        p_rn.font.name = FONT_HEADING
        p_rn.font.size = Pt(16)
        p_rn.font.bold = True
        p_rn.font.color.rgb = color

        # Role Subtitle Badge
        badge = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            rx + Inches(0.25), role_y + Inches(0.6), role_w - Inches(0.5), Inches(0.32)
        )
        badge.fill.solid()
        badge.fill.fore_color.rgb = bg_pill
        badge.line.color.rgb = border_pill
        badge.line.width = Pt(1)
        tf_rb = badge.text_frame
        tf_rb.margin_left = tf_rb.margin_right = tf_rb.margin_top = tf_rb.margin_bottom = 0
        p_rb = tf_rb.paragraphs[0]
        p_rb.alignment = PP_ALIGN.CENTER
        p_rb.text = r_badge
        p_rb.font.name = FONT_HEADING
        p_rb.font.size = Pt(9.5)
        p_rb.font.bold = True
        p_rb.font.color.rgb = color

        # Role Responsibility
        tb_rr = slide.shapes.add_textbox(rx + Inches(0.25), role_y + Inches(1.05), role_w - Inches(0.5), Inches(0.7))
        tf_rr = tb_rr.text_frame
        tf_rr.word_wrap = True
        tf_rr.margin_left = tf_rr.margin_right = tf_rr.margin_top = tf_rr.margin_bottom = 0
        p_rr = tf_rr.paragraphs[0]
        p_rr.text = r_resp
        p_rr.font.name = FONT_BODY
        p_rr.font.size = Pt(10.5)
        p_rr.font.color.rgb = PRIMARY_NAVY

        # Key Points
        tb_rp = slide.shapes.add_textbox(rx + Inches(0.25), role_y + Inches(1.85), role_w - Inches(0.5), Inches(1.8))
        tf_rp = tb_rp.text_frame
        tf_rp.word_wrap = True
        tf_rp.margin_left = tf_rp.margin_right = tf_rp.margin_top = tf_rp.margin_bottom = 0

        for j, pt in enumerate(r_points):
            p = tf_rp.paragraphs[0] if j == 0 else tf_rp.add_paragraph()
            if j > 0:
                p.space_before = Pt(6)
            r = p.add_run()
            r.text = "• " + pt
            r.font.name = FONT_BODY
            r.font.size = Pt(10.5)
            r.font.color.rgb = SECONDARY_SLATE

    add_footer(slide)

def build_slide_4(prs):
    """Slide 4: System Workflow (Clean Flowchart)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide, prs)
    add_header(
        slide,
        kicker="Execution Pipeline",
        title="End-to-End System Workflow",
        subtitle="A clean six-stage pipeline from document ingestion to source-cited answers",
        slide_num=4
    )

    # 6-Step Workflow arranged in 2 rows of 3 connected cards
    card_w = Inches(3.45)
    card_h = Inches(2.25)
    gap_x  = Inches(0.69)
    row1_y = Inches(1.75)
    row2_y = Inches(4.45)

    steps = [
        # Row 1: Steps 1, 2, 3
        (
            1, "User Authentication",
            "Secure Login & RBAC Enforcement",
            "User logs in with credentials. System verifies role (Admin, Worker, Analyst), generates JWT session, and establishes department clearance boundaries.",
            Inches(0.8), row1_y
        ),
        (
            2, "Document Processing",
            "Text Extraction & Semantic Chunking",
            "User uploads PDF, TXT, or MD files. Backend extracts raw text, cleans formatting, tags metadata, and splits content into overlapping semantic passages.",
            Inches(0.8) + card_w + gap_x, row1_y
        ),
        (
            3, "Dual Indexing Engine",
            "Lexical BM25 & Semantic Vectors",
            "The system constructs a dual index: an inverted BM25 index for exact terminology and dense vector embeddings for conceptual semantic similarity.",
            Inches(0.8) + 2 * (card_w + gap_x), row1_y
        ),
        # Row 2: Steps 4, 5, 6
        (
            4, "Hybrid Search & GraphRAG",
            "Reciprocal Rank Fusion (RRF)",
            "Query executes parallel BM25 and vector searches fused via RRF (k=60). Knowledge Graph performs relational expansion to pull connected entities.",
            Inches(0.8), row2_y
        ),
        (
            5, "Grounded Answer Synthesis",
            "RAG Generation & Heuristic Abstention",
            "Retrieved chunks are formatted into a constrained prompt. If context is insufficient, the system abstains rather than hallucinating false claims.",
            Inches(0.8) + card_w + gap_x, row2_y
        ),
        (
            6, "Cited Output & Audit Log",
            "Exact Citations & Forensic Trail",
            "The assistant presents a concise answer with clickable source document names and page numbers, while logging the query in the immutable audit trail.",
            Inches(0.8) + 2 * (card_w + gap_x), row2_y
        ),
    ]

    for step_num, title, subtitle, desc, sx, sy in steps:
        create_card(slide, sx, sy, card_w, card_h)

        # Step Number Badge
        step_badge = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            sx + Inches(0.18), sy + Inches(0.16), Inches(0.9), Inches(0.3)
        )
        step_badge.fill.solid()
        step_badge.fill.fore_color.rgb = PILL_BG_TEAL
        step_badge.line.color.rgb = PILL_BORDER_TEAL
        step_badge.line.width = Pt(1)
        tf_sb = step_badge.text_frame
        tf_sb.margin_left = tf_sb.margin_right = tf_sb.margin_top = tf_sb.margin_bottom = 0
        p_sb = tf_sb.paragraphs[0]
        p_sb.alignment = PP_ALIGN.CENTER
        p_sb.text = f"STEP {step_num}"
        p_sb.font.name = FONT_HEADING
        p_sb.font.size = Pt(9.5)
        p_sb.font.bold = True
        p_sb.font.color.rgb = TEAL_DARK

        # Step Title
        tb_st = slide.shapes.add_textbox(sx + Inches(0.18), sy + Inches(0.55), card_w - Inches(0.36), Inches(0.3))
        tf_st = tb_st.text_frame
        tf_st.word_wrap = True
        tf_st.margin_left = tf_st.margin_right = tf_st.margin_top = tf_st.margin_bottom = 0
        p_st = tf_st.paragraphs[0]
        p_st.text = title
        p_st.font.name = FONT_HEADING
        p_st.font.size = Pt(13)
        p_st.font.bold = True
        p_st.font.color.rgb = PRIMARY_NAVY

        # Step Subtitle
        tb_ss = slide.shapes.add_textbox(sx + Inches(0.18), sy + Inches(0.86), card_w - Inches(0.36), Inches(0.25))
        tf_ss = tb_ss.text_frame
        tf_ss.word_wrap = True
        tf_ss.margin_left = tf_ss.margin_right = tf_ss.margin_top = tf_ss.margin_bottom = 0
        p_ss = tf_ss.paragraphs[0]
        p_ss.text = subtitle
        p_ss.font.name = FONT_HEADING
        p_ss.font.size = Pt(10)
        p_ss.font.bold = True
        p_ss.font.color.rgb = TEAL_ACCENT

        # Step Description
        tb_sd = slide.shapes.add_textbox(sx + Inches(0.18), sy + Inches(1.15), card_w - Inches(0.36), Inches(1.0))
        tf_sd = tb_sd.text_frame
        tf_sd.word_wrap = True
        tf_sd.margin_left = tf_sd.margin_right = tf_sd.margin_top = tf_sd.margin_bottom = 0
        p_sd = tf_sd.paragraphs[0]
        p_sd.text = desc
        p_sd.font.name = FONT_BODY
        p_sd.font.size = Pt(10)
        p_sd.font.color.rgb = SECONDARY_SLATE

    # Flowchart Connector Arrows (Horizontal)
    # Between Step 1 & 2
    arr1 = slide.shapes.add_textbox(Inches(0.8) + card_w, row1_y + Inches(0.9), gap_x, Inches(0.4))
    tf_a1 = arr1.text_frame
    p_a1 = tf_a1.paragraphs[0]
    p_a1.alignment = PP_ALIGN.CENTER
    p_a1.text = "→"
    p_a1.font.name = FONT_HEADING
    p_a1.font.size = Pt(20)
    p_a1.font.bold = True
    p_a1.font.color.rgb = TEAL_ACCENT

    # Between Step 2 & 3
    arr2 = slide.shapes.add_textbox(Inches(0.8) + 2 * card_w + gap_x, row1_y + Inches(0.9), gap_x, Inches(0.4))
    tf_a2 = arr2.text_frame
    p_a2 = tf_a2.paragraphs[0]
    p_a2.alignment = PP_ALIGN.CENTER
    p_a2.text = "→"
    p_a2.font.name = FONT_HEADING
    p_a2.font.size = Pt(20)
    p_a2.font.bold = True
    p_a2.font.color.rgb = TEAL_ACCENT

    # Between Step 4 & 5
    arr4 = slide.shapes.add_textbox(Inches(0.8) + card_w, row2_y + Inches(0.9), gap_x, Inches(0.4))
    tf_a4 = arr4.text_frame
    p_a4 = tf_a4.paragraphs[0]
    p_a4.alignment = PP_ALIGN.CENTER
    p_a4.text = "→"
    p_a4.font.name = FONT_HEADING
    p_a4.font.size = Pt(20)
    p_a4.font.bold = True
    p_a4.font.color.rgb = TEAL_ACCENT

    # Between Step 5 & 6
    arr5 = slide.shapes.add_textbox(Inches(0.8) + 2 * card_w + gap_x, row2_y + Inches(0.9), gap_x, Inches(0.4))
    tf_a5 = arr5.text_frame
    p_a5 = tf_a5.paragraphs[0]
    p_a5.alignment = PP_ALIGN.CENTER
    p_a5.text = "→"
    p_a5.font.name = FONT_HEADING
    p_a5.font.size = Pt(20)
    p_a5.font.bold = True
    p_a5.font.color.rgb = TEAL_ACCENT

    add_footer(slide)

def build_slide_5(prs):
    """Slide 5: Main Technologies and Concepts."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide, prs)
    add_header(
        slide,
        kicker="Technology Stack & Algorithmic Foundations",
        title="Main Technologies & Core Concepts",
        subtitle="Production frameworks, algorithms, and models implemented in the codebase",
        slide_num=5
    )

    card_w = Inches(3.64)
    card_h = Inches(2.35)
    row1_y = Inches(1.75)
    row2_y = Inches(4.35)

    techs = [
        # Row 1
        (
            "Python 3.11 & FastAPI",
            "High-Throughput Asynchronous Backend",
            BLUE_ACCENT,
            [
                "Asynchronous REST endpoints with Pydantic data schemas",
                "Strict request validation, typing, and dependency injection",
                "Decoupled service architecture for retrieval & inference",
            ],
            Inches(0.8), row1_y
        ),
        (
            "Frontend (HTML5, CSS3, JS)",
            "Responsive Vanilla Single-Page App",
            TEAL_ACCENT,
            [
                "Fast, lightweight SPA with zero heavy node framework bloat",
                "Dynamic view router with real-time UI state management",
                "D3.js force-directed graph for interactive entity visualizer",
            ],
            Inches(0.8) + card_w + Inches(0.4), row1_y
        ),
        (
            "SQLite & SQLAlchemy ORM",
            "ACID-Compliant Relational Persistence",
            PRIMARY_NAVY,
            [
                "Stores users, roles, documents, chunks, and audit records",
                "Zero-configuration database with migration capabilities",
                "Optimized SQL indexing for sub-millisecond metadata filters",
            ],
            Inches(0.8) + 2 * (card_w + Inches(0.4)), row1_y
        ),
        # Row 2
        (
            "Hybrid Search & RRF",
            "Lexical BM25 + Semantic Vector Fusion",
            BLUE_ACCENT,
            [
                "BM25 handles exact codes, acronyms, and specialized terms",
                "Dense vector embeddings capture conceptual synonyms",
                "Reciprocal Rank Fusion (k=60) merges disparate score scales",
            ],
            Inches(0.8), row2_y
        ),
        (
            "Retrieval-Augmented Generation",
            "Constrained Grounding & Abstention",
            TEAL_ACCENT,
            [
                "Generates responses strictly from verified document chunks",
                "Built-in Heuristic Abstention rejects out-of-domain questions",
                "Attaches exact document names and page numbers to claims",
            ],
            Inches(0.8) + card_w + Inches(0.4), row2_y
        ),
        (
            "Knowledge Graph / GraphRAG",
            "Multi-Hop Relational Knowledge Mining",
            PRIMARY_NAVY,
            [
                "Extracts Subject-Predicate-Object entity relationship triples",
                "Performs 1-hop and 2-hop relational query expansion",
                "Surfaces cross-document connections hidden in isolated files",
            ],
            Inches(0.8) + 2 * (card_w + Inches(0.4)), row2_y
        ),
    ]

    for title, subtitle, color, bullets, sx, sy in techs:
        create_card(slide, sx, sy, card_w, card_h)

        # Title
        tb_t = slide.shapes.add_textbox(sx + Inches(0.2), sy + Inches(0.18), card_w - Inches(0.4), Inches(0.3))
        tf_t = tb_t.text_frame
        tf_t.word_wrap = True
        tf_t.margin_left = tf_t.margin_right = tf_t.margin_top = tf_t.margin_bottom = 0
        p_t = tf_t.paragraphs[0]
        p_t.text = title
        p_t.font.name = FONT_HEADING
        p_t.font.size = Pt(13)
        p_t.font.bold = True
        p_t.font.color.rgb = color

        # Subtitle
        tb_s = slide.shapes.add_textbox(sx + Inches(0.2), sy + Inches(0.48), card_w - Inches(0.4), Inches(0.25))
        tf_s = tb_s.text_frame
        tf_s.word_wrap = True
        tf_s.margin_left = tf_s.margin_right = tf_s.margin_top = tf_s.margin_bottom = 0
        p_s = tf_s.paragraphs[0]
        p_s.text = subtitle
        p_s.font.name = FONT_HEADING
        p_s.font.size = Pt(10)
        p_s.font.bold = True
        p_s.font.color.rgb = SECONDARY_SLATE

        # Bullets
        tb_b = slide.shapes.add_textbox(sx + Inches(0.2), sy + Inches(0.8), card_w - Inches(0.4), Inches(1.4))
        tf_b = tb_b.text_frame
        tf_b.word_wrap = True
        tf_b.margin_left = tf_b.margin_right = tf_b.margin_top = tf_b.margin_bottom = 0

        for j, b_text in enumerate(bullets):
            p = tf_b.paragraphs[0] if j == 0 else tf_b.add_paragraph()
            if j > 0:
                p.space_before = Pt(5)
            r = p.add_run()
            r.text = "• " + b_text
            r.font.name = FONT_BODY
            r.font.size = Pt(10)
            r.font.color.rgb = PRIMARY_NAVY

    add_footer(slide)

def build_slide_6(prs):
    """Slide 6: Important Features and Security."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide, prs)
    add_header(
        slide,
        kicker="Capabilities & Security Controls",
        title="Important Features & Enterprise Security",
        subtitle="Operational capabilities and multi-layered defense mechanisms safeguarding organizational data",
        slide_num=6
    )

    card_w = Inches(5.7)
    card_h = Inches(1.55)
    row_gap = Inches(0.2)
    start_y = Inches(1.7)

    features = [
        # Left Column: Operational Features
        (
            Inches(0.8), start_y,
            "Document Ingestion & Management",
            "Multi-Format Extraction & Chunking",
            TEAL_ACCENT,
            "Supports PDF, TXT, and Markdown files with automated text extraction, noise filtering, and semantic chunking with page and section metadata preservation."
        ),
        (
            Inches(0.8), start_y + card_h + row_gap,
            "Grounded Q&A with Citations",
            "Source-Verified AI Assistant",
            BLUE_ACCENT,
            "Delivers direct, natural-language answers where every single factual claim is linked to the exact source document name and verified page number."
        ),
        (
            Inches(0.8), start_y + 2 * (card_h + row_gap),
            "Interactive Knowledge Graph",
            "D3.js Relational Graph Explorer",
            PRIMARY_NAVY,
            "Visualizes enterprise entity relationships (people, policies, servers) with interactive zoom, node dragging, and cross-document relational exploration."
        ),
        # Right Column: Enterprise Security
        (
            Inches(6.833), start_y,
            "Role-Based Access Control (RBAC)",
            "Granular Least-Privilege Permissions",
            TEAL_ACCENT,
            "Enforces strict role separation across Administrator, Knowledge Worker, and Analyst roles, governing view access and API execution rights."
        ),
        (
            Inches(6.833), start_y + card_h + row_gap,
            "Department Clearance & Data Isolation",
            "Zero Unauthorized Data Leakage",
            BLUE_ACCENT,
            "Restricts document retrieval to authorized departments (e.g. HR, Engineering, Legal) preventing confidential files from surfacing in unauthorized searches."
        ),
        (
            Inches(6.833), start_y + 2 * (card_h + row_gap),
            "Immutable Audit Trail & Evaluation",
            "Forensic Logging & IR Benchmarks",
            PRIMARY_NAVY,
            "Logs every login, document upload, and query with timestamps and IP addresses, alongside built-in IR benchmark suites measuring MRR and Precision@K."
        ),
    ]

    for fx, fy, f_title, f_sub, color, f_desc in features:
        create_card(slide, fx, fy, card_w, card_h)

        # Title Box
        tb_t = slide.shapes.add_textbox(fx + Inches(0.25), fy + Inches(0.16), card_w - Inches(0.5), Inches(0.3))
        tf_t = tb_t.text_frame
        tf_t.word_wrap = True
        tf_t.margin_left = tf_t.margin_right = tf_t.margin_top = tf_t.margin_bottom = 0
        p_t = tf_t.paragraphs[0]
        p_t.text = f_title
        p_t.font.name = FONT_HEADING
        p_t.font.size = Pt(13)
        p_t.font.bold = True
        p_t.font.color.rgb = color

        # Subtitle
        tb_s = slide.shapes.add_textbox(fx + Inches(0.25), fy + Inches(0.46), card_w - Inches(0.5), Inches(0.22))
        tf_s = tb_s.text_frame
        tf_s.word_wrap = True
        tf_s.margin_left = tf_s.margin_right = tf_s.margin_top = tf_s.margin_bottom = 0
        p_s = tf_s.paragraphs[0]
        p_s.text = f_sub
        p_s.font.name = FONT_HEADING
        p_s.font.size = Pt(9.5)
        p_s.font.bold = True
        p_s.font.color.rgb = SECONDARY_SLATE

        # Description
        tb_d = slide.shapes.add_textbox(fx + Inches(0.25), fy + Inches(0.72), card_w - Inches(0.5), Inches(0.75))
        tf_d = tb_d.text_frame
        tf_d.word_wrap = True
        tf_d.margin_left = tf_d.margin_right = tf_d.margin_top = tf_d.margin_bottom = 0
        p_d = tf_d.paragraphs[0]
        p_d.text = f_desc
        p_d.font.name = FONT_BODY
        p_d.font.size = Pt(10.5)
        p_d.font.color.rgb = PRIMARY_NAVY

    add_footer(slide)

def build_slide_7(prs):
    """Slide 7: Conclusion and Practical Demonstration Flow."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide, prs)
    add_header(
        slide,
        kicker="Summary & Demonstration Plan",
        title="Conclusion & Practical Demonstration",
        subtitle="Project impact summary and structured walkthrough for academic evaluation",
        slide_num=7
    )

    card_y = Inches(1.65)
    card_w = Inches(5.7)
    card_h = Inches(5.15)

    # LEFT CARD: Project Impact & Summary
    create_card(slide, Inches(0.8), card_y, card_w, card_h)

    # Left Header
    tb_lh = slide.shapes.add_textbox(Inches(1.1), card_y + Inches(0.25), card_w - Inches(0.6), Inches(0.35))
    tf_lh = tb_lh.text_frame
    tf_lh.margin_left = tf_lh.margin_right = tf_lh.margin_top = tf_lh.margin_bottom = 0
    p_lh = tf_lh.paragraphs[0]
    p_lh.text = "Project Summary & Value Delivered"
    p_lh.font.name = FONT_HEADING
    p_lh.font.size = Pt(15)
    p_lh.font.bold = True
    p_lh.font.color.rgb = PRIMARY_NAVY

    impact_items = [
        ("Eliminates Information Silos: ", "Transforms passive, scattered organizational documents into an active, easily searchable knowledge repository."),
        ("Solves Hallucinations: ", "Grounded RAG constraints guarantee that every assertion is anchored to verified text with explicit page citations."),
        ("Bridges Lexical & Semantic Retrieval: ", "Hybrid RRF architecture ensures both exact technical codes and conceptual questions return optimal results."),
        ("Enterprise-Grade Security: ", "Multi-role RBAC, department-scoped isolation, and audit logging meet real-world institutional compliance standards."),
    ]

    tb_lb = slide.shapes.add_textbox(Inches(1.1), card_y + Inches(0.72), card_w - Inches(0.6), Inches(2.7))
    tf_lb = tb_lb.text_frame
    tf_lb.word_wrap = True
    tf_lb.margin_left = tf_lb.margin_right = tf_lb.margin_top = tf_lb.margin_bottom = 0

    for i, (b_txt, n_txt) in enumerate(impact_items):
        p = tf_lb.paragraphs[0] if i == 0 else tf_lb.add_paragraph()
        if i > 0:
            p.space_before = Pt(8)
        r1 = p.add_run()
        r1.text = "✔ " + b_txt
        r1.font.name = FONT_HEADING
        r1.font.bold = True
        r1.font.size = Pt(11)
        r1.font.color.rgb = TEAL_DARK
        r2 = p.add_run()
        r2.text = n_txt
        r2.font.name = FONT_BODY
        r2.font.size = Pt(11)
        r2.font.color.rgb = SECONDARY_SLATE

    # Academic Verification Callout at bottom of left card
    call_y = card_y + Inches(3.65)
    call_card = create_card(slide, Inches(1.05), call_y, card_w - Inches(0.5), Inches(1.2), bg_color=PILL_BG_TEAL, border_color=PILL_BORDER_TEAL)

    tb_av = slide.shapes.add_textbox(Inches(1.2), call_y + Inches(0.12), card_w - Inches(0.8), Inches(0.95))
    tf_av = tb_av.text_frame
    tf_av.word_wrap = True
    tf_av.margin_left = tf_av.margin_right = tf_av.margin_top = tf_av.margin_bottom = 0
    p_av_t = tf_av.paragraphs[0]
    p_av_t.text = "Academic & Engineering Verification:"
    p_av_t.font.name = FONT_HEADING
    p_av_t.font.bold = True
    p_av_t.font.size = Pt(11)
    p_av_t.font.color.rgb = TEAL_DARK

    p_av_d = tf_av.add_paragraph()
    p_av_d.space_before = Pt(3)
    p_av_d.text = (
        "Verified with 159 automated unit and integration tests covering document ingestion, "
        "hybrid search scoring, Knowledge Graph expansion, and role-based security isolation."
    )
    p_av_d.font.name = FONT_BODY
    p_av_d.font.size = Pt(10)
    p_av_d.font.color.rgb = PRIMARY_NAVY

    # RIGHT CARD: Live Demonstration Sequence
    create_card(slide, Inches(6.833), card_y, card_w, card_h)

    # Right Header
    tb_rh = slide.shapes.add_textbox(Inches(7.133), card_y + Inches(0.25), card_w - Inches(0.6), Inches(0.35))
    tf_rh = tb_rh.text_frame
    tf_rh.margin_left = tf_rh.margin_right = tf_rh.margin_top = tf_rh.margin_bottom = 0
    p_rh = tf_rh.paragraphs[0]
    p_rh.text = "Live Demonstration Sequence"
    p_rh.font.name = FONT_HEADING
    p_rh.font.size = Pt(15)
    p_rh.font.bold = True
    p_rh.font.color.rgb = TEAL_DARK

    demo_steps = [
        ("Step 1: Role Authentication", "Sign in via segmented role selector (Admin, Worker, Analyst); show session state and assigned department clearance."),
        ("Step 2: Document Ingestion", "Upload an enterprise policy PDF; demonstrate automated text extraction, chunking, and dual index generation."),
        ("Step 3: Search & Grounded Q&A", "Ask a question in natural language; toggle GraphRAG relational expansion to observe entity graph enrichment."),
        ("Step 4: View Answer & Exact Citation", "Inspect the concise, grounded response; verify the clickable source document title and verified page number."),
        ("Step 5: Demonstrate Access Control", "Switch to a restricted user profile; demonstrate that confidential departmental documents remain completely inaccessible."),
    ]

    tb_rb = slide.shapes.add_textbox(Inches(7.133), card_y + Inches(0.72), card_w - Inches(0.6), Inches(4.2))
    tf_rb = tb_rb.text_frame
    tf_rb.word_wrap = True
    tf_rb.margin_left = tf_rb.margin_right = tf_rb.margin_top = tf_rb.margin_bottom = 0

    for i, (s_title, s_desc) in enumerate(demo_steps):
        p = tf_rb.paragraphs[0] if i == 0 else tf_rb.add_paragraph()
        if i > 0:
            p.space_before = Pt(8)
        r1 = p.add_run()
        r1.text = f"{s_title}: "
        r1.font.name = FONT_HEADING
        r1.font.bold = True
        r1.font.size = Pt(11)
        r1.font.color.rgb = TEAL_DARK
        r2 = p.add_run()
        r2.text = s_desc
        r2.font.name = FONT_BODY
        r2.font.size = Pt(10.5)
        r2.font.color.rgb = SECONDARY_SLATE

    add_footer(slide)

def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    print("Building Slide 1: Project Title...")
    build_slide_1(prs)

    print("Building Slide 2: Problem Statement and Objective...")
    build_slide_2(prs)

    print("Building Slide 3: Project Overview and User Roles...")
    build_slide_3(prs)

    print("Building Slide 4: System Workflow...")
    build_slide_4(prs)

    print("Building Slide 5: Main Technologies and Concepts...")
    build_slide_5(prs)

    print("Building Slide 6: Important Features and Security...")
    build_slide_6(prs)

    print("Building Slide 7: Conclusion and Practical Demonstration...")
    build_slide_7(prs)

    # Save destinations
    local_path = "Enterprise_Knowledge_Navigator_Presentation.pptx"
    prs.save(local_path)
    print(f"[SUCCESS] Saved local presentation to: {os.path.abspath(local_path)}")

    workspace_path = os.path.abspath(os.path.join("..", "Enterprise_Knowledge_Navigator_Presentation.pptx"))
    prs.save(workspace_path)
    print(f"[SUCCESS] Saved workspace copy to: {workspace_path}")

if __name__ == "__main__":
    main()
