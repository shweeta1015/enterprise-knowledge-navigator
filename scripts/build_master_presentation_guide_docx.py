"""
Master Document Builder for:
Enterprise_Knowledge_Navigator_Complete_Project_Presentation_and_Demo_Guide.docx

Constructs the complete, detailed, beginner-friendly Microsoft Word (.docx) document
specifically structured for college project presentation, live demonstration, and oral viva voce defense.

Covers all 16 mandatory parts requested by the user:
- Part 1: Project Inspection & Verified Foundations
- Part 2: Document Architecture & Professional Formatting
- Part 3: Project Introduction and Overview (Title breakdown, real-world scenario, problem statement,
          proposed solution, 11 objectives, role personas, verified tech stack table, architecture, 23-term glossary)
- Part 4: Website Startup and Preparation (Windows step-by-step, port 8000, endpoints, common errors)
- Part 5: Screenshot Every Website Page and Feature (31 genuine screenshots with 11-point element breakdown & oral scripts)
- Part 6: Demonstrate All Three Roles Separately (Administrator 19 views, Worker 5 views, Analyst 4 views)
- Part 7: Comprehensive Document Upload Process in Full Detail (18 numbered steps)
- Part 8: Search Modes In-Depth Comparison (Hybrid RRF, Semantic Vector TF-IDF, Exact Keyword BM25)
- Part 9: Grounded AI Question Answering & Citations (6 benchmark questions + 1 unanswerable abstention question)
- Part 10: GraphRAG & Knowledge Graph Engine (Entities, relations, D3.js force physics, 1-hop expansion, toggle behavior)
- Part 11: Exhaustive Remaining Feature Reference (Copy, Save, Download, Preview, Search, Delete, Retry, etc.)
- Part 12: Complete Live Demonstration Script (31-step ready-to-speak first-person presentation script)
- Part 13: Troubleshooting & Demonstration Safety (Pre-demonstration checklist & 12 emergency procedures)
- Part 14: Academic Viva Voce Examination Kit (25 comprehensive questions and answers)
- Part 15: Project Limitations & Realistic Future Scope
- Part 16: Quality Verification & Deliverables Summary
"""

import os
import sys
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DOCX_PROJECT = BASE_DIR / "Enterprise_Knowledge_Navigator_Complete_Project_Presentation_and_Demo_Guide.docx"
OUTPUT_DOCX_WORKSPACE = BASE_DIR.parent / "Enterprise_Knowledge_Navigator_Complete_Project_Presentation_and_Demo_Guide.docx"
SCREENSHOT_DIR = BASE_DIR / "docs" / "screenshots"
DIAGRAM_DIR = BASE_DIR / "docs" / "diagrams"

# Corporate Color Palette
COLOR_PRIMARY = RGBColor(30, 27, 75)       # #1E1B4B Deep Navy Indigo
COLOR_SECONDARY = RGBColor(91, 33, 182)    # #5B21B6 Royal Purple
COLOR_TEXT = RGBColor(15, 23, 42)          # #0F172A Dark Slate
COLOR_MUTED = RGBColor(100, 116, 139)      # #64748B Slate Muted
COLOR_LIGHT_BG = "F5F3FF"                  # Soft Lavender Fill
COLOR_SCRIPT_BG = "EEF2FF"                 # Soft Indigo Fill
COLOR_SUCCESS = RGBColor(22, 101, 52)      # #166534 Success Green
COLOR_WARNING = RGBColor(180, 83, 9)       # #B45309 Amber Warning

def set_cell_background(cell, hex_color):
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def set_cell_margins(cell, top=120, bottom=120, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def create_styled_table(doc, headers, rows, col_widths=None):
    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    # Header Row
    hdr_cells = table.rows[0].cells
    for i, title in enumerate(headers):
        cell = hdr_cells[i]
        cell.text = title
        set_cell_background(cell, "1E1B4B")
        set_cell_margins(cell, top=140, bottom=140, left=150, right=150)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        for run in p.runs:
            run.font.name = "Segoe UI"
            run.font.size = Pt(9.5)
            run.font.bold = True
            run.font.color.rgb = RGBColor(255, 255, 255)

    # Data Rows
    for r_idx, row in enumerate(rows):
        row_cells = table.rows[r_idx + 1].cells
        bg_col = "FFFFFF" if r_idx % 2 == 0 else "F8FAFC"
        for c_idx, val in enumerate(row):
            cell = row_cells[c_idx]
            cell.text = str(val)
            set_cell_background(cell, bg_col)
            set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            for run in p.runs:
                run.font.name = "Segoe UI"
                run.font.size = Pt(9)
                run.font.color.rgb = COLOR_TEXT

    if col_widths:
        for row in table.rows:
            for idx, width in enumerate(col_widths):
                row.cells[idx].width = Inches(width)

    doc.add_paragraph()
    return table

def add_callout(doc, title, text, icon="💡", bg_hex=COLOR_LIGHT_BG):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_background(cell, bg_hex)
    set_cell_margins(cell, top=140, bottom=140, left=180, right=180)
    cell.width = Inches(6.8)

    p = cell.paragraphs[0]
    r_icon = p.add_run(f"{icon} {title}\n")
    r_icon.font.name = "Segoe UI"
    r_icon.font.size = Pt(10)
    r_icon.font.bold = True
    r_icon.font.color.rgb = COLOR_SECONDARY

    r_text = p.add_run(text)
    r_text.font.name = "Segoe UI"
    r_text.font.size = Pt(9.5)
    r_text.font.italic = True
    r_text.font.color.rgb = COLOR_TEXT
    doc.add_paragraph()

def add_script_box(doc, text):
    add_callout(doc, "Oral Speaking Script (Say to Your Instructor)", f'"{text}"', icon="🎙️", bg_hex=COLOR_SCRIPT_BG)

def add_heading_1(doc, text):
    h = doc.add_heading(text, level=1)
    h.paragraph_format.space_before = Pt(18)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True
    for r in h.runs:
        r.font.name = "Segoe UI"
        r.font.size = Pt(18)
        r.font.bold = True
        r.font.color.rgb = COLOR_PRIMARY
    return h

def add_heading_2(doc, text):
    h = doc.add_heading(text, level=2)
    h.paragraph_format.space_before = Pt(14)
    h.paragraph_format.space_after = Pt(4)
    h.paragraph_format.keep_with_next = True
    for r in h.runs:
        r.font.name = "Segoe UI"
        r.font.size = Pt(13.5)
        r.font.bold = True
        r.font.color.rgb = COLOR_SECONDARY
    return h

def add_heading_3(doc, text):
    h = doc.add_heading(text, level=3)
    h.paragraph_format.space_before = Pt(10)
    h.paragraph_format.space_after = Pt(2)
    h.paragraph_format.keep_with_next = True
    for r in h.runs:
        r.font.name = "Segoe UI"
        r.font.size = Pt(11)
        r.font.bold = True
        r.font.color.rgb = COLOR_TEXT
    return h

def add_body(doc, text, bold_prefix=None, italic=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = "Segoe UI"
        r_pre.font.size = Pt(9.5)
        r_pre.font.bold = True
        r_pre.font.color.rgb = COLOR_TEXT
    r = p.add_run(text)
    r.font.name = "Segoe UI"
    r.font.size = Pt(9.5)
    r.font.italic = italic
    r.font.color.rgb = COLOR_TEXT
    return p

def add_bullet(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = "Segoe UI"
        r_pre.font.size = Pt(9.5)
        r_pre.font.bold = True
        r_pre.font.color.rgb = COLOR_TEXT
    r = p.add_run(text)
    r.font.name = "Segoe UI"
    r.font.size = Pt(9.5)
    r.font.color.rgb = COLOR_TEXT
    return p

def add_screenshot_block(doc, screen_id, page_title, image_filename, purpose, elements):
    add_heading_2(doc, f"Screenshot {screen_id}: {page_title}")
    
    img_path = SCREENSHOT_DIR / image_filename
    if img_path.exists():
        doc.add_picture(str(img_path), width=Inches(6.6))
        p_cap = doc.add_paragraph(f"Figure {screen_id}: Genuine screenshot of '{page_title}' running on localhost:8000.")
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.runs[0].font.name = "Segoe UI"
        p_cap.runs[0].font.size = Pt(8.5)
        p_cap.runs[0].font.italic = True
    else:
        add_callout(doc, "Screenshot Limitation Notice", f"Screenshot '{image_filename}' was not found at {img_path}.", icon="⚠️", bg_hex="FEF3C7")

    add_body(doc, purpose, bold_prefix="Purpose of this page: ")

    add_heading_3(doc, "Elements Visible in the Screenshot (Exhaustive Breakdown)")
    add_body(doc, "Each interactive control, form field, button, and telemetry indicator visible in this screen is cataloged below with its technical implementation, step-by-step usage, and oral defense script:")

    for idx, el in enumerate(elements, 1):
        add_body(doc, f"Element {idx}: {el['label']}", bold_prefix="▶ ", italic=False)
        add_bullet(doc, el['position'], bold_prefix="1. Visible Label & Position: ")
        add_bullet(doc, el['plain_english'], bold_prefix="2. Plain English Meaning: ")
        add_bullet(doc, el['system_function'], bold_prefix="3. System Function & Code Origin: ")
        add_bullet(doc, el['why_included'], bold_prefix="4. Design Purpose & Engineering Need: ")
        add_bullet(doc, el['without_it'], bold_prefix="5. Consequences If Missing: ")
        add_bullet(doc, el['how_to_use'], bold_prefix="6. Step-by-Step Usage Instructions: ")
        add_bullet(doc, el['required_input'], bold_prefix="7. Required Input & Validation: ")
        add_bullet(doc, el['expected_result'], bold_prefix="8. Expected Visual & System Result: ")
        add_bullet(doc, el['verification'], bold_prefix="9. Verification & Success Criteria: ")
        add_bullet(doc, el['precautions'], bold_prefix="10. Operational Precautions & Warnings: ")
        add_bullet(doc, f'"{el["speech_script"]}"', bold_prefix="11. Spoken Demonstration Script: ")
        doc.add_paragraph()

print("Base builder module ready.")
