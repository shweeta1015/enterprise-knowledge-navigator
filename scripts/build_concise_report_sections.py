"""
Complete generator for the revised Enterprise_Knowledge_Navigator_Project_Report.docx.
Builds the formal college project report as a concise, practical live demonstration guide.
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
OUTPUT_DOCX_PROJECT = BASE_DIR / "Enterprise_Knowledge_Navigator_Project_Report.docx"
OUTPUT_DOCX_WORKSPACE = BASE_DIR.parent / "Enterprise_Knowledge_Navigator_Project_Report.docx"
SCREENSHOT_DIR = BASE_DIR / "docs" / "screenshots"
DIAGRAM_DIR = BASE_DIR / "docs" / "diagrams"

COLOR_PRIMARY = RGBColor(30, 27, 75)       # #1E1B4B Deep Navy Indigo
COLOR_SECONDARY = RGBColor(91, 33, 182)    # #5B21B6 Royal Purple
COLOR_TEXT = RGBColor(15, 23, 42)          # #0F172A Dark Slate
COLOR_MUTED = RGBColor(100, 116, 139)      # #64748B Slate Muted
COLOR_LIGHT_BG = "F5F3FF"                  # Soft Lavender Fill
COLOR_SCRIPT_BG = "EEF2FF"                 # Soft Indigo Fill
COLOR_BOX_BG = "F8FAFC"                    # Neutral Soft Slate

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

def add_callout(doc, title, text, icon="💡", bg_hex=COLOR_BOX_BG):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_background(cell, bg_hex)
    set_cell_margins(cell, top=130, bottom=130, left=170, right=170)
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
    add_callout(doc, "Say to Your Sir (Live Demonstration Script)", f'"{text}"', icon="🎙️", bg_hex=COLOR_SCRIPT_BG)

def add_heading_1(doc, text):
    h = doc.add_heading(text, level=1)
    h.paragraph_format.space_before = Pt(18)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True
    for r in h.runs:
        r.font.name = "Segoe UI"
        r.font.size = Pt(16)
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
        r.font.size = Pt(12.5)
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
        r.font.size = Pt(10.5)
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

def add_numbered(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style='List Number')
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

def add_page_walkthrough(doc, screen_id, page_title, image_filename, purpose_text, step_action_text, elements):
    add_heading_2(doc, f"Page {screen_id}: {page_title}")

    img_path = SCREENSHOT_DIR / image_filename
    if img_path.exists():
        doc.add_picture(str(img_path), width=Inches(6.4))
        p_cap = doc.add_paragraph(f"Figure {screen_id}: Actual website screenshot of '{page_title}' running on localhost:8000.")
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_before = Pt(3)
        p_cap.paragraph_format.space_after = Pt(8)
        p_cap.runs[0].font.name = "Segoe UI"
        p_cap.runs[0].font.size = Pt(8.5)
        p_cap.runs[0].font.italic = True
    else:
        add_callout(doc, "Screenshot Notice", f"Image artifact '{image_filename}' not found at {img_path}.", icon="⚠️")

    add_body(doc, purpose_text, bold_prefix="Purpose of this Page: ")
    add_body(doc, step_action_text, bold_prefix="How to Demonstrate this Page: ")

    add_heading_3(doc, "Key Visible Elements & What to Say to Sir")
    for el in elements:
        p_desc = f"{el['desc']} When you click or use it, {el['works']}, and {el['next_step']}"
        add_body(doc, p_desc, bold_prefix=f"▶ {el['name']}: ")
        add_script_box(doc, el['speech_script'])
        doc.add_paragraph()

print("[OK] Walkthrough generator helper loaded.")
