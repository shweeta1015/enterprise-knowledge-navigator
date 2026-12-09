"""
Full generation script for Enterprise_Knowledge_Navigator_Project_Report.docx.
Builds the complete concise practical website demonstration guide.
"""

import os
import sys
from pathlib import Path

# Add scripts directory to path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "scripts"))

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

from build_concise_report_sections import (
    set_cell_background,
    set_cell_margins,
    create_styled_table,
    add_callout,
    add_script_box,
    add_heading_1,
    add_heading_2,
    add_heading_3,
    add_body,
    add_bullet,
    add_numbered,
    add_page_walkthrough,
    OUTPUT_DOCX_PROJECT,
    OUTPUT_DOCX_WORKSPACE,
    SCREENSHOT_DIR,
    DIAGRAM_DIR,
    COLOR_PRIMARY,
    COLOR_SECONDARY,
    COLOR_TEXT,
    COLOR_MUTED,
    COLOR_LIGHT_BG,
    COLOR_SCRIPT_BG,
    COLOR_BOX_BG
)

def build_entire_report():
    doc = Document()

    # Configure Margins (0.8 inch standard)
    for s in doc.sections:
        s.top_margin = Inches(0.8)
        s.bottom_margin = Inches(0.8)
        s.left_margin = Inches(0.8)
        s.right_margin = Inches(0.8)

    # =========================================================================
    # COVER PAGE
    # =========================================================================
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(48)
    p_title.paragraph_format.space_after = Pt(8)
    r_t = p_title.add_run("ENTERPRISE KNOWLEDGE NAVIGATOR")
    r_t.font.name = "Segoe UI"
    r_t.font.size = Pt(24)
    r_t.font.bold = True
    r_t.font.color.rgb = COLOR_PRIMARY

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(16)
    r_sub = p_sub.add_run("Enterprise Semantic Retrieval, GraphRAG & Institutional Intelligence Platform\nComplete Live Website Demonstration Guide & Viva Voce Defense Kit")
    r_sub.font.name = "Segoe UI"
    r_sub.font.size = Pt(12)
    r_sub.font.color.rgb = COLOR_SECONDARY

    p_banner = doc.add_paragraph()
    p_banner.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_banner.paragraph_format.space_after = Pt(28)
    r_b = p_banner.add_run("PRACTICAL COLLEGE PROJECT DEMONSTRATION REPORT")
    r_b.font.name = "Segoe UI"
    r_b.font.size = Pt(13)
    r_b.font.bold = True
    r_b.font.color.rgb = COLOR_PRIMARY

    p_div = doc.add_paragraph()
    p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_div.paragraph_format.space_after = Pt(36)
    r_div = p_div.add_run("―" * 44)
    r_div.font.color.rgb = COLOR_MUTED

    p_author = doc.add_paragraph()
    p_author.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_author.paragraph_format.space_after = Pt(4)
    r_auth_pre = p_author.add_run("Prepared by\n")
    r_auth_pre.font.name = "Segoe UI"
    r_auth_pre.font.size = Pt(10)
    r_auth_pre.font.italic = True
    r_auth_pre.font.color.rgb = COLOR_MUTED

    r_auth_name = p_author.add_run("Arohi Ghumare\n")
    r_auth_name.font.name = "Segoe UI"
    r_auth_name.font.size = Pt(13)
    r_auth_name.font.bold = True
    r_auth_name.font.color.rgb = COLOR_PRIMARY

    r_auth_deg = p_author.add_run("B.Tech. — Computer Science and Engineering\nDepartment of Computer Engineering\nSanjivani University\nAcademic Year: 2026–2027")
    r_auth_deg.font.name = "Segoe UI"
    r_auth_deg.font.size = Pt(10)
    r_auth_deg.font.color.rgb = COLOR_TEXT

    doc.add_paragraph()
    doc.add_paragraph()

    add_callout(
        doc,
        "Practical Demonstration Note",
        "This revised report serves as a concise, practical live demonstration guide. Every single page, button, dropdown, input field, and status indicator is explained in simple English without lengthy technical lists. For every element, an immediate 2–4 sentence speaking script is provided so you can present the project smoothly to your sir.",
        icon="📋",
        bg_hex="F8FAFC"
    )

    doc.add_page_break()

    # =========================================================================
    # HOW TO USE THIS REPORT
    # =========================================================================
    add_heading_1(doc, "How to Use This Practical Demonstration Guide")
    add_body(doc, "This guide is designed to be open on your desk or tablet while you demonstrate the live website to your college sir. Instead of overwhelming you with 11-point engineering descriptions for every element, each control is explained in one clear, concise paragraph followed immediately by an oral speaking script.")

    add_bullet(doc, "Each element explanation combines what it is, what it does, how it works, and what happens next into a single easy-to-read entry.", bold_prefix="Concise Paragraph Format: ")
    add_bullet(doc, "Under every element, you will find a dedicated speech bubble labeled 'Say to Your Sir'. These are natural 2–4 sentence scripts you can speak aloud while clicking the element.", bold_prefix="Ready-to-Speak Scripts: ")
    add_bullet(doc, "The walkthrough follows the exact website navigation: starting at the public landing page and login portal, exploring all 19 Administrator features, demonstrating Knowledge Worker scoped operations, and finishing with Knowledge Analyst intelligence tools.", bold_prefix="Sequential Navigation: ")
    add_bullet(doc, "All 31 screenshots embedded in this document were captured directly from the running website on localhost:8000, ensuring complete fidelity with what appears on your screen.", bold_prefix="Genuine Screenshots: ")

    doc.add_paragraph()

    # =========================================================================
    # TABLE OF CONTENTS
    # =========================================================================
    add_heading_1(doc, "Table of Contents")
    toc_data = [
        ("Chapter 1", "Project Overview, Architecture & Startup Instructions", "Quick summary of project purpose, technical architecture, and Windows startup commands."),
        ("Chapter 2", "Public Website & Authentication Portal", "Walkthrough of Landing Page, Role Selectors, Login Form, and Password Recovery (3 Screens)."),
        ("Chapter 3", "Phase 1: Senior Administrator Complete Demonstration", "Comprehensive walkthrough of all 19 Admin views, modals, and governance tools (19 Screens)."),
        ("Chapter 4", "Phase 2: Knowledge Worker Walkthrough", "Demonstration of scoped document hub, grounded assistant, collections, and RBAC isolation (5 Screens)."),
        ("Chapter 5", "Phase 3: Knowledge Analyst Walkthrough", "Analytical overview, D3.js knowledge graph, IR quality benchmarks, and reports export (4 Screens)."),
        ("Chapter 6", "Master Continuous Live Demonstration Script", "Sequential 31-step ready-to-speak oral presentation script from greeting to conclusion."),
        ("Chapter 7", "Pre-Flight Safety Checklist & Emergency Procedures", "10-point pre-demonstration verification checklist and 12 quick fixes for common issues."),
        ("Chapter 8", "Top 25 Viva Voce Questions & Model Answers", "Technical questions frequently asked by examiners with plain-English model answers."),
        ("Chapter 9", "Academic Verification, Retrieval Math & Test Results", "Formulas for TF-IDF, BM25, and RRF, plus verified 67-test Pytest and 29-check audit results.")
    ]
    toc_headers = ["Section", "Title", "Coverage & Highlights"]
    toc_rows = [[item[0], item[1], item[2]] for item in toc_data]
    create_styled_table(doc, toc_headers, toc_rows, col_widths=[1.2, 2.6, 3.0])

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 1: OVERVIEW & STARTUP
    # =========================================================================
    add_heading_1(doc, "Chapter 1 — Project Overview, Architecture & Startup Instructions")

    add_heading_2(doc, "1.1 What Is Enterprise Knowledge Navigator?")
    add_body(doc, "Enterprise Knowledge Navigator is a private, local-first search and AI assistant for enterprise documents. Modern organizations store important policies, technical manuals, and guidelines across PDF, Word (.docx), and text (.txt) files. Finding information across these files is difficult because keyword searches miss synonyms, while public AI tools can hallucinate false facts and expose private data.")
    add_body(doc, "Our platform solves this problem by combining hybrid retrieval (lexical search and TF-IDF sparse vector modeling), an interactive D3.js knowledge graph for relationship exploration (GraphRAG), and a grounded extractive question-answering assistant that cites exact document names and page numbers while strictly abstaining when evidence is missing.")

    add_heading_2(doc, "1.2 System Architecture Overview")
    add_body(doc, "The platform is organized into four clean layers: a vanilla JavaScript Single Page Application (SPA) frontend with D3.js v7; a FastAPI (Python 3.11/3.14) REST API gateway enforcing salted bcrypt password hashing and HS256 JWT tokens; specialized backend service engines handling parsing, chunking, TF-IDF vectorization, BM25 ranking, and GraphRAG traversal; and a persistent SQLite database (data/knowledge_navigator.db).")

    arch_img = DIAGRAM_DIR / "arch_overall.png"
    if arch_img.exists():
        doc.add_picture(str(arch_img), width=Inches(6.2))
        p_cap = doc.add_paragraph("Figure 1.1: System architecture of Enterprise Knowledge Navigator.")
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.runs[0].font.size = Pt(8.5)
        p_cap.runs[0].font.italic = True

    add_heading_2(doc, "1.3 Step-by-Step Windows Startup Guide")
    add_body(doc, "Follow these simple steps to start the application before your sir arrives:")
    add_numbered(doc, "Open PowerShell or Command Prompt in the project folder: C:\\Users\\Shweta\\Desktop\\anti_gravity_workspace\\enterprise-knowledge-navigator.", bold_prefix="Step 1: ")
    add_numbered(doc, "Activate the Python virtual environment: .venv\\Scripts\\activate.", bold_prefix="Step 2: ")
    add_numbered(doc, "Start the server using the main launcher: python run.py.", bold_prefix="Step 3: ")
    add_numbered(doc, "Verify the terminal output displays: 'Uvicorn running on http://127.0.0.1:8000'.", bold_prefix="Step 4: ")
    add_numbered(doc, "Open your web browser (Chrome or Edge) and go to: http://127.0.0.1:8000/.", bold_prefix="Step 5: ")
    add_numbered(doc, "When your presentation is over, press Ctrl + C in the terminal to stop the server safely.", bold_prefix="Step 6: ")

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 2: PUBLIC WEBSITE & AUTHENTICATION PORTAL
    # =========================================================================
    add_heading_1(doc, "Chapter 2 — Public Website & Authentication Portal")

    # Screen A-1: Public Landing Page
    add_page_walkthrough(
        doc,
        screen_id="2.1",
        page_title="Public Landing Page & System Showcase",
        image_filename="01_landing_hero.png",
        purpose_text="Introduces external visitors and evaluators to the core capabilities of the platform without requiring login credentials.",
        step_action_text="Open http://127.0.0.1:8000/ in your browser. Point out the header logo, the navigation links, the feature cards, and the primary 'Sign In' button.",
        elements=[
            {
                "name": "Brand Logo & Title (EK Navigator)",
                "desc": "This is the official product identity banner in the top-left header.",
                "works": "it smoothly scrolls the page back to the top hero section",
                "next_step": "ensuring you can always return to the homepage with a single click.",
                "speech_script": "Sir, this is our project landing page. The header displays our official title, Enterprise Knowledge Navigator, built as an enterprise-grade platform for grounded institutional search and discovery."
            },
            {
                "name": "Sign In Navigation Button (#navLoginBtn)",
                "desc": "This is the primary access button in the top-right navigation bar.",
                "works": "it triggers our single-page router to hide the landing view and load the authentication portal",
                "next_step": "displaying the secure role-based login card.",
                "speech_script": "Clicking the Sign In button in the top header takes us directly to the login portal where users authenticate using their assigned enterprise roles."
            },
            {
                "name": "Get Started Hero Button (#heroGetStartedBtn)",
                "desc": "This is the prominent call-to-action button in the center hero section.",
                "works": "it provides a quick shortcut for new visitors directly to the login portal",
                "next_step": "opening the authentication card with one click.",
                "speech_script": "The Get Started button provides a convenient shortcut for evaluators to access the login gateway where our three demonstration roles are pre-configured."
            },
            {
                "name": "Core Technical Pillars Showcase Cards",
                "desc": "These are three informational feature cards highlighting Grounded RAG, Knowledge Graph traversal, and Hybrid Search.",
                "works": "scrolling down highlights each capability with icons and summary descriptions",
                "next_step": "helping new users understand how the platform works before signing in.",
                "speech_script": "These cards highlight the three core technical pillars of our platform: grounded AI question answering, interactive knowledge graph traversal, and fast hybrid search."
            }
        ]
    )

    doc.add_page_break()

    # Screen A-2: Login Portal
    add_page_walkthrough(
        doc,
        screen_id="2.2",
        page_title="Authentication Portal with Segmented Role Selector",
        image_filename="02_login_portal.png",
        purpose_text="Provides a secure login interface where users select their enterprise persona, enter credentials, and authenticate via salted bcrypt verification.",
        step_action_text="Click 'Sign In' on the landing page. Point to the 'I am signing in as' role selector tabs, click 'Administrator', and show how demo credentials populate automatically.",
        elements=[
            {
                "name": "Role Selection Segmented Tabs ('I am signing in as...')",
                "desc": "This is a clean segmented control with three options: Administrator, Knowledge Worker, and Analyst.",
                "works": "clicking a tab sets the active role context and automatically populates verified demonstration credentials in local evaluation mode",
                "next_step": "allowing you to demonstrate each role without typing usernames and passwords manually.",
                "speech_script": "Sir, this segmented role selector lets us quickly switch between Administrator, Knowledge Worker, and Analyst. It pre-populates verified credentials so we can demonstrate different permission levels smoothly."
            },
            {
                "name": "Work Email Input Field (#loginEmail)",
                "desc": "This is the text input box where employees enter their registered organizational email address.",
                "works": "typing enters the email, which maps the user to their account and department in the SQLite database",
                "next_step": "enabling the system to load their specific permissions upon login.",
                "speech_script": "In this field, the employee enters their registered work email address, such as admin@eknavigator.com, which identifies their account in the database."
            },
            {
                "name": "Password Field & Visibility Eye Toggle (#loginPassword)",
                "desc": "This is the password input field equipped with an inline eye icon.",
                "works": "typing enters the password securely with bullet masking, and clicking the eye icon toggles the text into readable characters",
                "next_step": "allowing users to verify their spelling before submitting.",
                "speech_script": "The password field protects credentials using salted bcrypt hashing on the server, and the eye toggle lets users check what they typed to prevent login mistakes."
            },
            {
                "name": "Remember Me Checkbox (#rememberMe)",
                "desc": "This is a session persistence checkbox.",
                "works": "checking it saves the session token in the browser's localStorage",
                "next_step": "keeping you signed in even if the webpage is refreshed during your demonstration.",
                "speech_script": "Checking Remember Me keeps our session active so we do not have to log in repeatedly during the demonstration."
            },
            {
                "name": "Forgot Password Link (#forgotPasswordLink)",
                "desc": "This is a recovery link located directly above the sign-in button.",
                "works": "clicking it opens our self-service 3-step OTP password recovery wizard",
                "next_step": "allowing locked-out employees to reset their passwords without administrator assistance.",
                "speech_script": "If a user forgets their password, clicking this link opens our self-service OTP recovery wizard."
            },
            {
                "name": "Sign In Submit Button (#loginSubmitBtn)",
                "desc": "This is the primary purple button at the bottom of the card.",
                "works": "clicking it dispatches an asynchronous POST request to /api/v1/auth/login, validates the bcrypt password hash, and receives a signed JWT token",
                "next_step": "closing the login card and opening the role-customized dashboard.",
                "speech_script": "Clicking Sign In validates our credentials on the server, issues a signed JWT bearer token, and immediately mounts the dashboard."
            }
        ]
    )

    doc.add_page_break()

    # Screen A-3: Forgot Password Modal
    add_page_walkthrough(
        doc,
        screen_id="2.3",
        page_title="Self-Service Password Recovery Wizard (3-Step OTP Flow)",
        image_filename="03_forgot_password.png",
        purpose_text="Enables staff to reset forgotten credentials using a cryptographically secure 6-digit numeric OTP and email verification.",
        step_action_text="Click 'Forgot password?' on the login card. Explain the 3-step recovery process: enter email, receive 6-digit OTP, enter new password.",
        elements=[
            {
                "name": "Recovery Email Input Field (#fpEmail)",
                "desc": "This is the email input field for initiating password recovery.",
                "works": "typing enters the user's registered work email",
                "next_step": "allowing the backend to locate the account in the database.",
                "speech_script": "Here the user enters their registered work email address to request a one-time recovery passcode."
            },
            {
                "name": "Send Recovery OTP Button (#btnSendOtp)",
                "desc": "This is the primary button in step 1 of the recovery wizard.",
                "works": "clicking it generates a secure 6-digit numeric OTP valid for 10 minutes and logs it securely",
                "next_step": "advancing the modal to step 2 where the passcode is entered.",
                "speech_script": "Clicking Send Recovery OTP generates a cryptographically secure 6-digit passcode valid for 10 minutes and moves us to the verification step."
            },
            {
                "name": "6-Digit OTP Field & New Password Field (#fpOtp & #fpNewPassword)",
                "desc": "These are the two input fields in step 2 of the wizard.",
                "works": "entering the 6-digit code and typing a new password sends both to the server",
                "next_step": "where the server verifies the OTP hash and applies the new bcrypt password.",
                "speech_script": "In step 2, the user enters the 6-digit code and sets a new password. The server verifies the OTP before updating the password hash in SQLite."
            },
            {
                "name": "Reset Password Submit Button (#btnResetPassword)",
                "desc": "This is the final confirmation button.",
                "works": "clicking it completes the password update in the database",
                "next_step": "closing the modal and returning the user to the login screen with a success toast notification.",
                "speech_script": "Clicking Reset Password applies the new password securely and returns the user to the login screen."
            }
        ]
    )

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 3: SENIOR ADMINISTRATOR COMPLETE WALKTHROUGH
    # =========================================================================
    add_heading_1(doc, "Chapter 3 — Phase 1: Senior Administrator Complete Walkthrough")
    add_body(doc, "In this phase, you demonstrate the platform logged in as Senior Administrator (admin@eknavigator.com). The Administrator has full platform governance over all 19 views, modals, and administrative controls.")

    # 3.1 Admin Dashboard
    add_page_walkthrough(
        doc,
        screen_id="3.1",
        page_title="Administrator Executive Dashboard & Real-Time KPIs",
        image_filename="admin_01_dashboard.png",
        purpose_text="Serves as the central operational cockpit displaying high-level repository health, vector chunk counts, registered users, and system status.",
        step_action_text="After logging in as Admin, point to the 4 KPI cards across the top, the quick-action shortcut tiles, and the recent documents table.",
        elements=[
            {
                "name": "KPI Metric Cards (Documents, Chunks, Users, Status)",
                "desc": "These are four large telemetry cards across the top of the dashboard.",
                "works": "they dynamically query database endpoints to display real-time counts: 4 indexed documents, 5 vector chunks, 3 registered users, and a green 'Healthy' status badge",
                "next_step": "providing an instant overview of platform health.",
                "speech_script": "Sir, this is our Administrator Dashboard. The four KPI cards give us an immediate summary of our platform: 4 indexed documents, 5 vector chunks, 3 active user accounts, and a healthy database connection."
            },
            {
                "name": "Quick Action Shortcut Tiles",
                "desc": "These are large clickable navigation cards in the center of the dashboard.",
                "works": "clicking any tile (such as 'Upload Document', 'Hybrid Search', or 'Ask AI Assistant') triggers switchView() in JavaScript",
                "next_step": "instantly switching to that operational hub without having to use the sidebar.",
                "speech_script": "These quick action buttons allow administrators to jump directly to document upload, hybrid search, the AI assistant, or the knowledge graph with one click."
            },
            {
                "name": "Recent Ingested Documents Table",
                "desc": "This is a summary table displaying the latest uploaded enterprise documents.",
                "works": "it shows filenames, file formats, page counts, chunk counts, and green 'Indexed' status pills",
                "next_step": "letting administrators quickly confirm that recently uploaded files were processed successfully.",
                "speech_script": "This table shows the most recently indexed files in the system, confirming their chunk counts and indexing status."
            },
            {
                "name": "Storage & Pipeline Telemetry Card",
                "desc": "This is a diagnostic panel on the right side of the dashboard.",
                "works": "it monitors local directory paths and confirms that the TF-IDF vector space is synchronized with SQLite",
                "next_step": "ensuring the search engine is ready to receive queries.",
                "speech_script": "This panel confirms that our local storage folders and TF-IDF vector index are synchronized and ready."
            }
        ]
    )

    doc.add_page_break()

    # 3.2 Document Hub
    add_page_walkthrough(
        doc,
        screen_id="3.2",
        page_title="Document Library & Ingestion Center",
        image_filename="admin_02_documents.png",
        purpose_text="Allows administrators and workers to upload PDF, DOCX, and TXT files, specify department and clearance tiers, and manage existing indexed documents.",
        step_action_text="Click 'Document Hub' in the sidebar. Explain the upload area, the Department dropdown, the Clearance dropdown, the Upload button, and the document catalog table.",
        elements=[
            {
                "name": "File Upload Dropzone & File Browser (#fileUploadInput)",
                "desc": "This is the dashed upload box supporting drag-and-drop or file browsing.",
                "works": "clicking it opens your computer's file browser to select a PDF, DOCX, or TXT file up to 25 MB",
                "next_step": "displaying the selected filename and file size in the upload card.",
                "speech_script": "This upload box allows us to select or drag and drop supported PDF, Word, or text files up to 25 megabytes for automated ingestion."
            },
            {
                "name": "Department Scope Dropdown (#docDepartment)",
                "desc": "This is a selection dropdown containing departments such as Engineering, HR, Legal, or All.",
                "works": "selecting an option tags the document with that departmental scope upon upload",
                "next_step": "ensuring that employees outside that department cannot view or search the document.",
                "speech_script": "This dropdown allows us to assign a document to a particular department, such as HR or Engineering. This helps organize documents and control which department can access them. After selecting a department and uploading the document, the selected department is saved with that document."
            },
            {
                "name": "Security Clearance Dropdown (#docClearance)",
                "desc": "This is a dropdown defining the document's confidentiality tier (Public, Internal, Confidential, Restricted).",
                "works": "selecting a tier enforces multi-tenant access control during search and Q&A",
                "next_step": "restricting sensitive files to users with matching clearance.",
                "speech_script": "This dropdown sets the confidentiality tier, ensuring sensitive files are only visible to users who have matching clearance."
            },
            {
                "name": "Upload Document Submit Button (#btnUploadDoc)",
                "desc": "This is the primary purple button initiating document ingestion.",
                "works": "clicking it computes a SHA-256 hash to prevent duplicate uploads, extracts text, creates 400-token chunks with 60-token overlap, and updates vector and graph indices",
                "next_step": "adding the document to the table below with an 'Indexed' status badge in under 3 seconds.",
                "speech_script": "Clicking Upload Document sends the file to our backend. The system computes a SHA-256 hash to prevent duplicates, splits the text into 400-token chunks with 60-token overlap, and indexes it."
            },
            {
                "name": "Document Catalog Table & Action Buttons (Preview, Download, Delete)",
                "desc": "This is the main table listing all indexed files with columns for Filename, Type, Size, Pages, Chunks, Entities, and Status.",
                "works": "clicking 'Preview' opens extracted text, 'Download' retrieves the original file, and 'Delete' permanently purges the document and all associated chunks and graph edges",
                "next_step": "giving administrators complete lifecycle control over organizational knowledge.",
                "speech_script": "In this table, we can inspect all indexed documents, their file sizes, page numbers, and chunk counts. Each row has action buttons to preview extracted text, download the file, or delete it cleanly."
            }
        ]
    )

    doc.add_page_break()

    # 3.3 Document Preview Modal
    add_page_walkthrough(
        doc,
        screen_id="3.3",
        page_title="Document Full-Text & Chunk Preview Modal",
        image_filename="admin_03_doc_preview.png",
        purpose_text="Displays the raw extracted text and chunk boundaries of an indexed document directly inside the browser.",
        step_action_text="In the Document Library table, click the 'Preview' button on any document row (such as 'Demo_Enterprise_Security_Policy.docx').",
        elements=[
            {
                "name": "Modal Header & Document Metadata Badge",
                "desc": "This is the top header of the modal showing the document name, format icon, and page count.",
                "works": "it confirms which document is currently being viewed",
                "next_step": "providing context for the extracted text below.",
                "speech_script": "This header confirms the filename, format, and total page count of the document we are previewing."
            },
            {
                "name": "Extracted Text Viewer with Chunk Boundary Markers",
                "desc": "This is the scrollable text container showing the clean plain text extracted by python-docx or pypdf.",
                "works": "scrolling through the text reveals chunk boundary badges (e.g., Chunk #0, Chunk #1)",
                "next_step": "demonstrating exactly how the 400-token sliding window partitioned the text while preserving sentence boundaries.",
                "speech_script": "Here we can review the exact text extracted from the document. Notice the chunk boundary badges showing where our 400-token sliding window segmented the text to preserve context."
            },
            {
                "name": "Close Modal Button (#btnClosePreview)",
                "desc": "This is the dismiss button in the upper-right corner and bottom footer.",
                "works": "clicking it hides the preview modal overlay",
                "next_step": "returning you cleanly to the document library table.",
                "speech_script": "Clicking Close dismisses the modal and returns us to the document repository."
            }
        ]
    )

    doc.add_page_break()

    # 3.4 Hybrid Search
    add_page_walkthrough(
        doc,
        screen_id="3.4",
        page_title="Hybrid Search & Multi-Modal Retrieval Engine",
        image_filename="admin_04_hybrid_search.png",
        purpose_text="Enables users to search indexed documents using Hybrid Reciprocal Rank Fusion, Semantic Vector search, or Exact Keyword search.",
        step_action_text="Click 'Search' in the sidebar. Select 'Hybrid (RRF)', enter a query like 'AES-256 encryption requirements', and click Search.",
        elements=[
            {
                "name": "Search Query Input Box (#searchQueryInput)",
                "desc": "This is the primary text field where users enter their query keywords or conceptual questions.",
                "works": "typing enters search terms, such as 'encryption requirements' or 'remote work policy'",
                "next_step": "preparing the query for processing by the retrieval engine.",
                "speech_script": "In this search box, the user enters their query keywords or natural-language phrases to search across all indexed enterprise documents."
            },
            {
                "name": "Retrieval Mode Selector Dropdown (#searchModeSelect)",
                "desc": "This is a dropdown allowing the user to select between Hybrid (RRF), Semantic Vector (TF-IDF), and Exact Keyword (BM25).",
                "works": "selecting an option switches the underlying mathematical algorithm used for candidate ranking",
                "next_step": "allowing you to compare different search techniques during your demonstration.",
                "speech_script": "This dropdown lets us choose our retrieval method: Hybrid mode fuses vector semantics and exact keywords; Semantic mode uses TF-IDF cosine similarity; and Keyword mode uses BM25."
            },
            {
                "name": "Top-K Results Selector (#searchTopK)",
                "desc": "This control specifies the maximum number of candidate passages to retrieve (default: 5).",
                "works": "adjusting it limits the response to the top-K highest-scoring chunks",
                "next_step": "ensuring results remain concise and relevant.",
                "speech_script": "This setting controls how many top candidate passages the engine returns, typically set to 3 or 5 for optimal precision."
            },
            {
                "name": "Execute Search Button (#btnExecuteSearch)",
                "desc": "This is the primary button triggering retrieval.",
                "works": "clicking it dispatches the query to POST /api/v1/navigator/search, computing similarity scores in under 15 milliseconds",
                "next_step": "displaying ranked result cards below with snippet highlights and scores.",
                "speech_script": "Clicking Search executes both BM25 and TF-IDF in under 15 milliseconds, displaying the most relevant document passages."
            },
            {
                "name": "Ranked Result Cards with Source & Page Badges",
                "desc": "These are the cards displaying each matching document chunk.",
                "works": "each card shows the passage text, relevance score (e.g., 1.639), document name, and exact page number",
                "next_step": "allowing users to read the relevant passage immediately without opening the whole file.",
                "speech_script": "Each result card shows the retrieved passage, its similarity score, and the exact document name and page number where it was found."
            }
        ]
    )

    doc.add_page_break()

    # 3.5 Grounded Assistant
    add_page_walkthrough(
        doc,
        screen_id="3.5",
        page_title="Grounded Enterprise AI Assistant & Verifiable Citations",
        image_filename="admin_05_grounded_assistant.png",
        purpose_text="Answers natural-language questions strictly using evidence from indexed documents, providing verified page citations and abstaining on unanswerable queries.",
        step_action_text="Click 'Search & Ask AI' in the sidebar. Ask 'What encryption standard must be used for enterprise data at rest?'. Point out the answer, the citation badge, and then ask an unanswerable question.",
        elements=[
            {
                "name": "Natural Language Question Box (#assistantQuestionInput)",
                "desc": "This is the large conversational text area where users ask questions in natural English.",
                "works": "typing enters a question, such as 'What encryption standard must be used for enterprise data at rest?'",
                "next_step": "submitting it to the factual synthesis pipeline.",
                "speech_script": "In this box, the user types any natural-language question about company policies or operational guidelines."
            },
            {
                "name": "Enable GraphRAG Relational Expansion Checkbox (#enableGraphRAG)",
                "desc": "This is a toggle checkbox on the assistant card.",
                "works": "checking it instructs the backend to query the knowledge graph for 1-hop connected entity facts and append them to the retrieval context",
                "next_step": "allowing the assistant to resolve multi-entity questions across documents.",
                "speech_script": "Checking this box activates GraphRAG, which queries our knowledge graph for connected entity relationships to enrich the answer context."
            },
            {
                "name": "Ask AI Assistant Submit Button (#btnAskAssistant)",
                "desc": "This is the primary purple button initiating question answering.",
                "works": "clicking it checks for prompt injection attacks, retrieves top-scoring chunks, extracts verified sentences, and attaches citations",
                "next_step": "displaying the answer card in under 50 milliseconds.",
                "speech_script": "Clicking Ask AI Assistant triggers our deterministic synthesis engine, which cross-references document chunks and verifies claims."
            },
            {
                "name": "Verified Answer Card with Inline Citations ([Filename, Page X])",
                "desc": "This is the card displaying the final synthesized answer.",
                "works": "it presents a factual answer extracted directly from source text, accompanied by clickable citation pills like [Demo_Enterprise_Security_Policy.docx, Page 1]",
                "next_step": "clicking a citation pill opens the original source passage for audit verification.",
                "speech_script": "The assistant displays a direct, grounded answer. Because it extracts sentences strictly from indexed files, it completely eliminates hallucinations. Notice the verified citation badge showing the exact document and page number."
            },
            {
                "name": "Heuristic Abstention Guardrail (Confidence: 0.0)",
                "desc": "This is the built-in safety mechanism that triggers when answering unanswerable questions.",
                "works": "asking an out-of-domain question (such as 'What is the capital of planet Mars?') causes the system to detect missing evidence",
                "next_step": "returning a polite refusal: 'I could not find sufficient information in the indexed enterprise documents to answer this question.'",
                "speech_script": "If we ask a question outside our indexed documents, like the capital of Mars, the assistant strictly abstains with confidence 0.0 rather than fabricating an answer."
            }
        ]
    )

    doc.add_page_break()

    # 3.6 Collections
    add_page_walkthrough(
        doc,
        screen_id="3.6",
        page_title="Collections & Collaborative Workspaces",
        image_filename="admin_06_collections.png",
        purpose_text="Enables teams to organize related documents into project folders or departmental workspaces without duplicating physical storage.",
        step_action_text="Click 'Collections' in the sidebar. Show existing collection cards, the 'New Collection' button, and explain how documents are organized.",
        elements=[
            {
                "name": "New Collection Button (#btnOpenCreateCollection)",
                "desc": "This is the purple button in the top header of the Collections view.",
                "works": "clicking it opens the 'Create New Collection' modal",
                "next_step": "allowing you to create a collaborative folder for a project or team.",
                "speech_script": "This button opens a modal to create a new collaborative collection for a specific project or department."
            },
            {
                "name": "Collection Cards Grid",
                "desc": "These are cards representing organized folders, such as 'Security Compliance' or 'HR Manuals'.",
                "works": "each card shows the collection title, description, document count, and owner",
                "next_step": "clicking a card opens its scoped file list so users can search within a focused set of documents.",
                "speech_script": "These collection cards represent organized workspaces grouping related documents together for team collaboration."
            }
        ]
    )

    doc.add_page_break()

    # 3.7 Create Collection Modal
    add_page_walkthrough(
        doc,
        screen_id="3.7",
        page_title="Create New Collection Modal",
        image_filename="admin_07_create_collection.png",
        purpose_text="A form modal allowing staff to define a new collection name, description, and departmental scope.",
        step_action_text="Click '+ New Collection' on the Collections page. Explain the Collection Name, Description, and Department fields.",
        elements=[
            {
                "name": "Collection Name Input Field (#newCollectionName)",
                "desc": "This is the text input where the user names the new collection.",
                "works": "typing enters a title, such as 'Quarterly Security Audit'",
                "next_step": "which identifies the collection across the platform.",
                "speech_script": "Here we enter the collection title, such as 'Quarterly Security Audit', to label the folder."
            },
            {
                "name": "Description Text Area (#newCollectionDesc)",
                "desc": "This is a multi-line box for describing the purpose of the collection.",
                "works": "typing enters summary details explaining what documents belong inside",
                "next_script": "helping other team members understand the collection's purpose.",
                "next_step": "saving the description in SQLite.",
                "speech_script": "In this box, we add a brief description of the collection's scope and purpose."
            },
            {
                "name": "Department Scope Selector (#newCollectionDept)",
                "desc": "This dropdown restricts the collection to members of a specific department.",
                "works": "selecting a department tags the collection",
                "next_step": "ensuring only authorized staff can view its contents.",
                "speech_script": "This dropdown restricts the collection to members of a specific department."
            },
            {
                "name": "Create Collection Submit Button (#btnSubmitCollection)",
                "desc": "This is the primary button in the modal footer.",
                "works": "clicking it dispatches a POST request to /api/v1/workspace/collections",
                "next_step": "saving the collection in SQLite and adding its card to the grid.",
                "speech_script": "Clicking Create Collection saves the folder and makes it immediately available in the workspace."
            }
        ]
    )

    doc.add_page_break()

    # 3.8 Saved Insights
    add_page_walkthrough(
        doc,
        screen_id="3.8",
        page_title="Saved Insights & Knowledge Bookmarks",
        image_filename="admin_08_saved_insights.png",
        purpose_text="Allows employees to bookmark verified answers and citations, and review their historical search audit trail.",
        step_action_text="Click 'Saved Insights' in the sidebar. Show the 'Saved Answers' tab, the bookmarked policy cards, and the 'Search History' tab.",
        elements=[
            {
                "name": "Saved Answers & Search History Tabs",
                "desc": "These are two toggle tabs at the top of the view.",
                "works": "clicking 'Saved Answers' displays bookmarked Q&A exchanges, while clicking 'Search History' shows previous search queries and timestamps",
                "next_step": "allowing employees to revisit past research instantly.",
                "speech_script": "These tabs let users toggle between saved question-and-answer pairs and their historical search audit trail."
            },
            {
                "name": "Bookmarked Answer Cards with Citation Badges",
                "desc": "These are cards displaying previously saved questions, answers, and source citations.",
                "works": "each card retains the exact answer and citation link from the original query",
                "next_step": "saving employees time by eliminating the need to re-ask common questions.",
                "speech_script": "Each saved card stores a verified answer and citation so employees can revisit important policies without asking again."
            },
            {
                "name": "Delete Bookmark Button",
                "desc": "This is the trash icon button on each saved insight card.",
                "works": "clicking it removes the item from the user's saved list in SQLite",
                "next_step": "updating the list immediately.",
                "speech_script": "Clicking the trash icon deletes the bookmark from personal storage when it is no longer needed."
            }
        ]
    )

    doc.add_page_break()

    # 3.9 Knowledge Graph
    add_page_walkthrough(
        doc,
        screen_id="3.9",
        page_title="Interactive D3.js Enterprise Knowledge Graph",
        image_filename="admin_09_knowledge_graph.png",
        purpose_text="Visually maps institutional entities (organizations, technologies, policies) and their relational connections using an interactive D3.js force simulation.",
        step_action_text="Click 'Knowledge Graph' in the sidebar. Demonstrate dragging nodes, adjusting the charge slider, and clicking an entity to show connected facts.",
        elements=[
            {
                "name": "D3.js Force-Directed SVG Canvas",
                "desc": "This is the central interactive canvas rendering entity nodes and connection lines.",
                "works": "it runs a physics simulation using d3.forceManyBody() for node repulsion and d3.forceLink() for spring connections",
                "next_step": "naturally arranging entities into readable clusters.",
                "speech_script": "Sir, this is our Enterprise Knowledge Graph. It visually maps entities like ExampleCorp, AES-256, and the Security Team using D3.js physics."
            },
            {
                "name": "Draggable Entity Nodes (ORG, TECH, POLICY)",
                "desc": "These are the colored circular nodes representing extracted concepts.",
                "works": "clicking and dragging any node moves it across the canvas while connected nodes follow along",
                "next_step": "allowing evaluators to untangle complex relationships interactively.",
                "speech_script": "We can click and drag any entity node, and the spring physics simulation naturally reorganizes the network."
            },
            {
                "name": "Physics Controls (Charge Slider & Link Distance)",
                "desc": "These are control sliders in the graph toolbar.",
                "works": "adjusting the charge slider increases node spacing, while link distance changes spring length",
                "next_step": "giving users custom control over graph layout density.",
                "speech_script": "These sliders let us adjust node spacing and spring strength to inspect dense clusters easily."
            },
            {
                "name": "Entity Search & Category Filter",
                "desc": "This is a search input and category dropdown.",
                "works": "typing an entity name (like 'Security') highlights matching nodes and dims non-matching ones",
                "next_step": "helping users locate specific corporate assets instantly.",
                "speech_script": "This search filter lets us quickly locate and highlight specific entities, such as security teams or compliance standards."
            }
        ]
    )

    doc.add_page_break()

    # 3.10 Evaluation Benchmarks
    add_page_walkthrough(
        doc,
        screen_id="3.10",
        page_title="Quality Evaluation & Quantitative IR Benchmarks",
        image_filename="admin_10_evaluation.png",
        purpose_text="Measures and tracks the quantitative retrieval performance of the platform across standard Information Retrieval metrics.",
        step_action_text="Click 'Evaluation' in the sidebar. Click 'Run Evaluation Suite', point to the 4 KPI metric cards, and review the historical runs table.",
        elements=[
            {
                "name": "Run Evaluation Suite Button (#btnRunEvaluation)",
                "desc": "This is the primary button in the evaluation header.",
                "works": "clicking it executes a suite of standard test queries against the active vector and keyword indices",
                "next_step": "calculating Precision@K, Recall@K, MRR, and millisecond latency.",
                "speech_script": "Clicking Run Evaluation Suite executes our benchmark test queries against the active index to measure retrieval quality."
            },
            {
                "name": "Metric Telemetry Cards (Precision, Recall, MRR, Latency)",
                "desc": "These are four large cards displaying evaluated scores: 94% Precision@K, 100% Recall@K, 1.00 Mean Reciprocal Rank, and 12ms latency.",
                "works": "they summarize retrieval performance quantitatively",
                "next_step": "proving that the search engine consistently retrieves relevant passages in top positions.",
                "speech_script": "These KPI cards display our measured Information Retrieval scores: 94% Precision, 1.00 Mean Reciprocal Rank, and an average query latency of just 12 milliseconds."
            },
            {
                "name": "Historical Evaluation Runs Table",
                "desc": "This is a chronological log table recording past benchmark tests.",
                "works": "each row records the test timestamp, queries evaluated, precision, recall, and average response time",
                "next_step": "allowing administrators to track search quality improvements over time.",
                "speech_script": "This table logs historical evaluation runs so administrators can verify that retrieval quality remains high as new documents are added."
            }
        ]
    )

    doc.add_page_break()

    # 3.11 User Directory
    add_page_walkthrough(
        doc,
        screen_id="3.11",
        page_title="User Management & Access Control Directory",
        image_filename="admin_11_users_directory.png",
        purpose_text="Enables administrators to view registered employee accounts, provision new users, and toggle account activation states.",
        step_action_text="Click 'User Management' in the sidebar. Show the '+ Provision User' button, the employee table, and the active status toggles.",
        elements=[
            {
                "name": "Provision User Button (#btnOpenProvisionModal)",
                "desc": "This is the primary purple button in the user management header.",
                "works": "clicking it opens the 'Provision User' onboarding modal",
                "next_step": "allowing administrators to register a new employee.",
                "speech_script": "This button opens our user provisioning form to onboard new staff members with specific roles and departmental clearance."
            },
            {
                "name": "User Directory Table",
                "desc": "This is the main table listing all employee accounts with columns for Full Name, Email, Role, Department, and Status.",
                "works": "it provides a centralized view of all active accounts in SQLite",
                "next_step": "letting administrators audit who has access to the system.",
                "speech_script": "The user directory displays all registered employees, showing their assigned role, department, and active status."
            },
            {
                "name": "Active / Inactive Status Toggle Button",
                "desc": "This is the status toggle button on each user row.",
                "works": "clicking it dispatches a PATCH request to /api/v1/auth/users/{id}/status, toggling the account between Active and Disabled",
                "next_step": "instantly blocking disabled users from logging in.",
                "speech_script": "Administrators can click this toggle to instantly deactivate an account if an employee leaves the company, preventing unauthorized access."
            }
        ]
    )

    doc.add_page_break()

    # 3.12 Provision User Modal
    add_page_walkthrough(
        doc,
        screen_id="3.12",
        page_title="Provision New Employee Account Modal",
        image_filename="admin_12_provision_user_modal.png",
        purpose_text="A secure administrative modal for creating new user accounts with assigned roles, departments, and temporary passwords.",
        step_action_text="Click '+ Provision User' on the User Management page. Point out the Full Name, Email, Role, Department, and Password fields.",
        elements=[
            {
                "name": "Full Name & Email Inputs (#provisionFullName & #provisionEmail)",
                "desc": "These are text input fields for the employee's personal and login details.",
                "works": "typing enters their name and corporate email address",
                "next_step": "which serves as their unique login identifier.",
                "speech_script": "Here we enter the staff member's full name and corporate email address."
            },
            {
                "name": "Assigned Role Dropdown (#provisionRole)",
                "desc": "This dropdown assigns the user's role: Administrator, Knowledge Worker, Analyst, or a custom role.",
                "works": "selecting an option sets their permission tier",
                "next_step": "determining which pages and features they will see after login.",
                "speech_script": "This dropdown assigns the user's role, determining which features and pages they can access."
            },
            {
                "name": "Department Dropdown (#provisionDept)",
                "desc": "This dropdown sets their departmental affiliation (Engineering, HR, Legal, etc.).",
                "works": "selecting an option scopes their document access",
                "next_step": "ensuring they only see files tagged for their department.",
                "speech_script": "This dropdown sets their department, scoping their document search access."
            },
            {
                "name": "Initial Password Input (#provisionPassword)",
                "desc": "This field sets the user's initial password.",
                "works": "typing sets the temporary password, which is encrypted with salted bcrypt before saving",
                "next_step": "guaranteeing that plaintext passwords are never stored in the database.",
                "speech_script": "Here the administrator sets an initial password, which is encrypted with salted bcrypt."
            },
            {
                "name": "Provision User Submit Button (#btnSubmitProvision)",
                "desc": "This is the primary confirmation button in the modal footer.",
                "works": "clicking it dispatches a POST request to /api/v1/auth/users/provision",
                "next_step": "saving the account in SQLite and logging the action in the security audit trail.",
                "speech_script": "Clicking Provision User creates the account and logs the action in the security audit trail."
            }
        ]
    )

    doc.add_page_break()

    # 3.13 Roles Matrix
    add_page_walkthrough(
        doc,
        screen_id="3.13",
        page_title="Enterprise Roles & Capabilities Permission Matrix",
        image_filename="admin_13_roles_matrix.png",
        purpose_text="Visually displays the 11 platform capabilities across all system roles, enforcing the Principle of Least Privilege.",
        step_action_text="Click 'Roles Matrix' in the sidebar. Show the capability checkmarks for Administrator, Worker, and Analyst, and point to '+ Create Custom Role'.",
        elements=[
            {
                "name": "11-Capability Permission Matrix Table",
                "desc": "This is the comprehensive grid displaying all 11 platform capabilities across Administrator, Worker, and Analyst columns.",
                "works": "green checkmarks indicate granted permissions, while gray dashes indicate blocked capabilities",
                "next_step": "providing an audit-ready overview of role boundaries.",
                "speech_script": "This permission matrix visually confirms the Principle of Least Privilege, showing which features are permitted or blocked for each role."
            },
            {
                "name": "Create Custom Role Button (#btnOpenCustomRoleModal)",
                "desc": "This is the purple button in the roles header.",
                "works": "clicking it opens the custom role definition modal",
                "next_step": "allowing administrators to create new enterprise personas.",
                "speech_script": "This button allows administrators to define brand-new corporate roles with tailored permissions."
            },
            {
                "name": "Custom Roles Management & Safety Guards",
                "desc": "This is the section listing administrator-created custom roles.",
                "works": "it shows active user counts and includes safety guards preventing deletion if users are currently assigned to that role",
                "next_step": "protecting system integrity against accidental orphan accounts.",
                "speech_script": "Here administrators can manage custom roles, with built-in safety guards preventing deletion if users are still assigned to that role."
            }
        ]
    )

    doc.add_page_break()

    # 3.14 Custom Role Modal
    add_page_walkthrough(
        doc,
        screen_id="3.14",
        page_title="Create Custom Enterprise Role Modal",
        image_filename="admin_14_custom_role_modal.png",
        purpose_text="Allows administrators to define new custom roles and select exact capability checkboxes from the 11 platform permissions.",
        step_action_text="Click '+ Create Custom Role' on the Roles Matrix page. Explain the Role Name field and show how individual capability checkboxes are selected.",
        elements=[
            {
                "name": "Custom Role Name & Identifier Inputs (#customRoleName)",
                "desc": "These fields define the display name and code identifier for the new role.",
                "works": "typing enters a title, such as 'Security Auditor' or 'HR Reviewer'",
                "next_step": "registering the role label in the database.",
                "speech_script": "Here we specify the custom role name, such as 'Compliance Auditor', to define a new operational persona."
            },
            {
                "name": "11 Granular Capability Checkboxes",
                "desc": "These are checkboxes corresponding to individual platform capabilities (doc_ingestion, search, evaluation, etc.).",
                "works": "checking or unchecking boxes assigns exact permissions to the custom role",
                "next_step": "giving the administrator fine-grained control over access.",
                "speech_script": "These checkboxes let us choose exact permissions, giving the custom role only the tools it needs without exposing sensitive administrative features."
            },
            {
                "name": "Create Role Submit Button (#btnSubmitCustomRole)",
                "desc": "This is the confirmation button in the modal footer.",
                "works": "clicking it saves the custom role in SQLite",
                "next_step": "making it immediately selectable in user provisioning dropdowns.",
                "speech_script": "Clicking Create Role registers the new role in the database so it can be assigned to staff members."
            }
        ]
    )

    doc.add_page_break()

    # 3.15 Reports & Export
    add_page_walkthrough(
        doc,
        screen_id="3.15",
        page_title="Reports & Data Export Center",
        image_filename="admin_15_reports_export.png",
        purpose_text="Enables authorized administrators and analysts to export document registries, evaluation metrics, and security audit logs in CSV and JSON formats.",
        step_action_text="Click 'Reports & Export' in the sidebar. Show the three export categories: Document Registry, Evaluation Benchmarks, and Security Audit Logs.",
        elements=[
            {
                "name": "Export Document Registry (CSV / JSON Buttons)",
                "desc": "These are download buttons for the complete document catalog.",
                "works": "clicking CSV or JSON triggers an asynchronous export endpoint",
                "next_step": "downloading a structured spreadsheet of all indexed files, chunk counts, and hashes.",
                "speech_script": "Clicking CSV or JSON exports the complete document library with chunk counts and statuses into a spreadsheet for management review."
            },
            {
                "name": "Export Evaluation Benchmarks (CSV / JSON Buttons)",
                "desc": "These buttons export quantitative Information Retrieval evaluation logs.",
                "works": "clicking downloads historical precision, recall, and latency metrics",
                "next_step": "allowing evaluators to analyze search quality in external tools like Excel.",
                "speech_script": "This button exports our precision, recall, and latency benchmark history for executive reporting."
            },
            {
                "name": "Export Security Audit Logs (CSV / JSON Buttons)",
                "desc": "These buttons download the immutable operational security log.",
                "works": "clicking downloads a tamper-evident audit trail with actor emails, timestamps, and IP addresses",
                "next_step": "fulfilling enterprise compliance requirements.",
                "speech_script": "This option exports the system audit trail, providing compliance officers with verifiable logs of all platform actions."
            }
        ]
    )

    doc.add_page_break()

    # 3.16 Audit Logs
    add_page_walkthrough(
        doc,
        screen_id="3.16",
        page_title="Operational Security Audit Logs",
        image_filename="admin_16_audit_logs.png",
        purpose_text="Provides an immutable, tamper-evident log of security events including logins, document uploads, user provisioning, and role modifications.",
        step_action_text="Click 'Audit Logs' in the sidebar. Point to the event filter dropdown, the timestamped log table, and explain that logs are append-only.",
        elements=[
            {
                "name": "Audit Event Filter Toolbar",
                "desc": "This is a toolbar with filter dropdowns and search inputs.",
                "works": "selecting an action filter (like 'Login' or 'Upload') filters the log view dynamically",
                "next_step": "letting security officers inspect specific event types quickly.",
                "speech_script": "This toolbar lets administrators filter security events by action type or date to investigate specific system events."
            },
            {
                "name": "Immutable Audit Logs Table",
                "desc": "This is the main audit table with columns for Timestamp, Actor Email, Action, Resource, Status, and IP Address.",
                "works": "it reads from SQLite's append-only audit_logs table (which has no delete routes)",
                "next_step": "guaranteeing that not even administrators can tamper with the historical record.",
                "speech_script": "This table displays our tamper-evident audit log. Every login, upload, and deletion is recorded with an immutable timestamp and IP address, ensuring compliance."
            }
        ]
    )

    doc.add_page_break()

    # 3.17 System Health
    add_page_walkthrough(
        doc,
        screen_id="3.17",
        page_title="System Architecture & Health Diagnostics",
        image_filename="admin_17_system_health.png",
        purpose_text="Displays real-time diagnostic telemetry confirming database connectivity, storage directory permissions, and ML vector index status.",
        step_action_text="Click 'System Health' in the sidebar. Show the database status badge, the storage directory indicators, and the vector index telemetry.",
        elements=[
            {
                "name": "Database Connectivity Diagnostic Card",
                "desc": "This is a status card probing the SQLite database connection.",
                "works": "it confirms that SQLite is connected, responsive, and executing transactions cleanly",
                "next_step": "displaying a green 'Healthy' status badge.",
                "speech_script": "This panel confirms that our SQLite database is connected and responding normally with full ACID transaction compliance."
            },
            {
                "name": "Storage Directory Verification Card",
                "desc": "This card checks local filesystem directories on disk.",
                "works": "it verifies that data/raw, data/processed, and data/vector_store exist and are writable",
                "next_step": "guaranteeing that uploaded files can be saved safely.",
                "speech_script": "This card checks that our file storage and vector directories exist and are ready on disk."
            },
            {
                "name": "ML Engine & Vector Index Diagnostics",
                "desc": "This panel monitors the Scikit-Learn TF-IDF vector space.",
                "works": "it shows active chunk counts (5 chunks) and vocabulary size (605 features)",
                "next_step": "confirming that the search index is synchronized with stored documents.",
                "speech_script": "This telemetry confirms that our TF-IDF vector space is synchronized with the database and ready to process search queries."
            }
        ]
    )

    doc.add_page_break()

    # 3.18 Notifications
    add_page_walkthrough(
        doc,
        screen_id="3.18",
        page_title="Real-Time Platform Notifications Stream",
        image_filename="admin_18_notifications.png",
        purpose_text="Displays an interactive dropdown of system alerts, informing users when documents finish indexing or security events occur.",
        step_action_text="Click the bell icon in the top-right navigation bar to open the notifications dropdown.",
        elements=[
            {
                "name": "Navigation Bell Icon with Unread Badge (#navNotificationsBtn)",
                "desc": "This is the bell icon in the upper-right header with a red notification counter.",
                "works": "clicking it opens the notifications dropdown menu",
                "next_step": "displaying recent system activity alerts.",
                "speech_script": "Clicking the bell icon in the top header opens our real-time notification stream."
            },
            {
                "name": "Notification Alert Items List",
                "desc": "These are the individual alert rows in the dropdown.",
                "works": "each item displays an event icon, timestamp, and message (such as 'Document indexed successfully')",
                "next_step": "keeping users informed of background processing tasks.",
                "speech_script": "These notification items alert administrators whenever a file finishes indexing or an administrative action occurs."
            }
        ]
    )

    doc.add_page_break()

    # 3.19 Profile
    add_page_walkthrough(
        doc,
        screen_id="3.19",
        page_title="Personal Profile & Password Management",
        image_filename="admin_19_profile.png",
        purpose_text="Allows authenticated users to view their account details, verify their assigned role and department, and update their password.",
        step_action_text="Click the user avatar in the top-right header and select 'Profile & Preferences'. Show the identity card, change password form, and logout button.",
        elements=[
            {
                "name": "User Identity & Role Clearance Card",
                "desc": "This card displays the user's full name, email, department, and purple 'Administrator' role badge.",
                "works": "it confirms the authenticated persona and security tier",
                "next_step": "providing transparency into current permissions.",
                "speech_script": "This card displays our personal account details, department affiliation, and verified role clearance."
            },
            {
                "name": "Change Password Form (#formChangePassword)",
                "desc": "This form contains Current Password, New Password, and Confirm Password fields.",
                "works": "entering the old password and typing a new one sends both to /api/v1/auth/change-password",
                "next_step": "re-encrypting the credential using salted bcrypt.",
                "speech_script": "This form lets users securely change their password, which is re-hashed using salted bcrypt on the server."
            },
            {
                "name": "Sign Out Session Button (#navLogoutBtn)",
                "desc": "This is the prominent red button in the profile header.",
                "works": "clicking it terminates the session, clears the JWT token from localStorage, and redirects to /login",
                "next_step": "ensuring complete session cleanup.",
                "speech_script": "Clicking Sign Out terminates our session, clears our JWT bearer token, and returns us safely to the login screen."
            }
        ]
    )

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 4: KNOWLEDGE WORKER WALKTHROUGH
    # =========================================================================
    add_heading_1(doc, "Chapter 4 — Phase 2: Knowledge Worker Walkthrough & RBAC Isolation")
    add_body(doc, "In this phase, you log out of Administrator and sign in as Knowledge Worker (worker@eknavigator.com). This demonstrates that the platform enforces strict Role-Based Access Control: administrative menus are completely hidden, document access is department-scoped, and unauthorized endpoints return HTTP 403 Forbidden.")

    # 4.1 Worker Dashboard
    add_page_walkthrough(
        doc,
        screen_id="4.1",
        page_title="Knowledge Worker Department-Scoped Dashboard",
        image_filename="worker_01_dashboard.png",
        purpose_text="Displays an operational workspace focused exclusively on daily document discovery and grounded question answering, tailored to the worker's department.",
        step_action_text="Log in as Knowledge Worker. Show the worker dashboard, point out the blue 'Knowledge Worker' badge, and contrast it with the Admin dashboard.",
        elements=[
            {
                "name": "Worker Role Badge & Scoped Header",
                "desc": "This is the blue role badge in the dashboard header indicating 'Knowledge Worker'.",
                "works": "it confirms that the session is running under restricted worker privileges",
                "next_step": "scoping visible data to the employee's department.",
                "speech_script": "Sir, I have now signed in as a Knowledge Worker. Notice the blue role badge and the simplified dashboard focused on daily document tasks."
            },
            {
                "name": "Worker Operational Shortcuts (Upload, Search, Ask AI)",
                "desc": "These are the action tiles available to workers.",
                "works": "clicking them opens permitted content tools while administrative tools (User Management, Audit Logs) are absent",
                "next_step": "ensuring a clean, focused user experience.",
                "speech_script": "Knowledge workers have access to operational tools—uploading files, searching, and asking questions—while administrative governance is hidden."
            }
        ]
    )

    doc.add_page_break()

    # 4.2 Worker Documents
    add_page_walkthrough(
        doc,
        screen_id="4.2",
        page_title="Knowledge Worker Document Hub & Ingestion",
        image_filename="worker_02_documents.png",
        purpose_text="Allows workers to upload departmental manuals and guidelines, and view existing documents scoped to their department or marked 'All'.",
        step_action_text="Click 'Document Hub' in the worker sidebar. Show that workers can upload files and preview extracted text, but cannot delete documents owned by others.",
        elements=[
            {
                "name": "Worker File Upload Box",
                "desc": "This upload card allows workers to ingest documents for their team.",
                "works": "selecting a file and uploading it chunks and indexes the content immediately",
                "next_step": "making the document searchable by team members.",
                "speech_script": "Knowledge workers can upload departmental manuals here, and the system automatically chunks and indexes them for searching."
            },
            {
                "name": "Department-Scoped Document Table",
                "desc": "This table lists only documents accessible to the worker's department.",
                "works": "it displays filenames, chunk counts, and preview buttons",
                "next_step": "preventing workers from viewing confidential files from other departments.",
                "speech_script": "Notice that the document table only displays files accessible to this worker's department, keeping sensitive cross-department files private."
            }
        ]
    )

    doc.add_page_break()

    # 4.3 Worker Assistant
    add_page_walkthrough(
        doc,
        screen_id="4.3",
        page_title="Knowledge Worker Grounded AI Assistant & Citations",
        image_filename="worker_03_assistant.png",
        purpose_text="Enables workers to ask natural-language questions and receive grounded answers with exact source citations for daily productivity.",
        step_action_text="Click 'Search & Ask AI' in the worker sidebar. Ask 'What are the remote work security requirements?'. Show the grounded answer and citation.",
        elements=[
            {
                "name": "Worker Question Box & Ask Assistant Button",
                "desc": "This is the conversational interface where workers ask operational questions.",
                "works": "typing a question and clicking Ask AI Assistant retrieves verified passages from authorized documents",
                "next_step": "formatting a direct, factual answer with page citations.",
                "speech_script": "Workers can ask natural-language questions about operational policies and receive factual answers with exact page citations in seconds."
            },
            {
                "name": "Grounded Policy Answer with Interactive Citation",
                "desc": "This is the answer card displaying verified policy facts.",
                "works": "it highlights requirements (such as company VPN and MFA) with a clickable citation pill",
                "next_step": "allowing the worker to verify the policy directly against source documents.",
                "speech_script": "The assistant retrieves the exact remote work policy, confirming that company VPN and MFA are required, backed by an exact citation."
            }
        ]
    )

    doc.add_page_break()

    # 4.4 Worker Collections
    add_page_walkthrough(
        doc,
        screen_id="4.4",
        page_title="Knowledge Worker Personal & Team Collections",
        image_filename="worker_04_collections.png",
        purpose_text="Allows workers to organize departmental documents into custom project workspaces.",
        step_action_text="Click 'Collections' in the worker sidebar. Show how workers organize files into project folders.",
        elements=[
            {
                "name": "Worker Project Collection Cards",
                "desc": "These cards represent project folders created by or shared with the worker.",
                "works": "clicking a card opens its scoped files",
                "next_step": "allowing teams to focus their search on specific project documents.",
                "speech_script": "Workers can create and browse project collections to organize files for specific research tasks or team initiatives."
            }
        ]
    )

    doc.add_page_break()

    # 4.5 Worker Sidebar RBAC Proof
    add_page_walkthrough(
        doc,
        screen_id="4.5",
        page_title="Verification of Strict Role-Based Access Control (RBAC)",
        image_filename="worker_05_sidebar_rbac.png",
        purpose_text="Visually and technically proves that administrative links are completely absent from the worker interface and enforced by HTTP 403 Forbidden checks on the backend.",
        step_action_text="Point directly to the worker sidebar. Show that User Management, Custom Roles, Audit Logs, and System Health are missing. Explain the backend HTTP 403 defense.",
        elements=[
            {
                "name": "Restricted Worker Sidebar Navigation",
                "desc": "This is the worker sidebar menu showing only 5 permitted items (Dashboard, Documents, Search & Ask AI, Collections, Profile).",
                "works": "client-side rendering removes administrative links from the DOM",
                "next_step": "ensuring non-admin users cannot see or click governance tools.",
                "speech_script": "Sir, this is a crucial security proof. Notice that User Management, Roles Matrix, Audit Logs, and System Health are completely absent from the worker's navigation. Even if someone attempts to call those endpoints directly, FastAPI enforces an immediate HTTP 403 Forbidden."
            },
            {
                "name": "Backend @require_permission Enforcement Defense",
                "desc": "This is the multi-layered security mechanism in auth.py.",
                "works": "even if an attacker manually calls /api/v1/auth/users using the worker's JWT token, the server checks the role claim and aborts execution",
                "next_step": "returning HTTP 403 Forbidden and logging an unauthorized access attempt.",
                "speech_script": "Our backend enforces defense-in-depth: administrative endpoints are protected by permission decorators that verify the JWT token on every request, blocking unauthorized access."
            }
        ]
    )

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 5: KNOWLEDGE ANALYST WALKTHROUGH
    # =========================================================================
    add_heading_1(doc, "Chapter 5 — Phase 3: Knowledge Analyst Walkthrough")
    add_body(doc, "In this phase, you sign in as Knowledge Analyst (analyst@eknavigator.com). The Analyst specializes in quantitative search evaluation, multi-hop GraphRAG co-occurrence exploration, and institutional compliance reporting.")

    # 5.1 Analyst Dashboard
    add_page_walkthrough(
        doc,
        screen_id="5.1",
        page_title="Knowledge Analyst Intelligence Dashboard",
        image_filename="analyst_01_dashboard.png",
        purpose_text="Provides an analytical overview with direct shortcuts to the knowledge graph, evaluation benchmarks, and compliance export tools.",
        step_action_text="Sign in as Analyst. Show the green 'Knowledge Analyst' badge and explain the analyst's research focus.",
        elements=[
            {
                "name": "Analyst Role Badge & Analytical KPIs",
                "desc": "This is the green role badge and telemetry cards showing active graph nodes, evaluation runs, and export tools.",
                "works": "it tailors the workspace for intelligence specialists",
                "next_step": "enabling rapid access to graph and evaluation suites.",
                "speech_script": "Sir, I am now signed in as a Knowledge Analyst. The dashboard provides specialized tools for knowledge graph exploration, quantitative evaluation, and compliance exports."
            }
        ]
    )

    doc.add_page_break()

    # 5.2 Analyst Graph
    add_page_walkthrough(
        doc,
        screen_id="5.2",
        page_title="Analyst Knowledge Graph & Relational Intelligence",
        image_filename="analyst_02_graph.png",
        purpose_text="Enables analysts to explore cross-document entity relationships, trace policy mandates, and evaluate knowledge density.",
        step_action_text="Click 'Knowledge Graph' in the analyst sidebar. Show how analysts explore connections between teams, policies, and technologies.",
        elements=[
            {
                "name": "Entity Relationship Topology & Cluster Exploration",
                "desc": "This is the interactive network visualizer displaying extracted corporate entities and predicates.",
                "works": "analysts can drag nodes, inspect connection weights, and trace relational paths (such as ExampleCorp -> AES-256)",
                "next_step": "discovering hidden cross-departmental dependencies.",
                "speech_script": "Analysts can explore our knowledge graph to study how institutional policies, technologies, and departments connect across disparate files."
            }
        ]
    )

    doc.add_page_break()

    # 5.3 Analyst Evaluation
    add_page_walkthrough(
        doc,
        screen_id="5.3",
        page_title="Analyst Information Retrieval Benchmarks & Latency",
        image_filename="analyst_03_evaluation.png",
        purpose_text="Enables analysts to run quantitative evaluation suites, measuring Precision@K, Recall@K, MRR, and sub-millisecond latency.",
        step_action_text="Click 'Evaluation' in the analyst sidebar. Point to the latency breakdown chart and precision metrics.",
        elements=[
            {
                "name": "Latency Telemetry Breakdown & Precision Cards",
                "desc": "These are telemetry charts showing sub-millisecond execution times for sparse vector search and BM25 ranking.",
                "works": "it proves that the hybrid engine executes in under 12 milliseconds on standard hardware",
                "next_step": "confirming optimal system performance.",
                "speech_script": "The latency breakdown chart proves that our hybrid retrieval engine executes in just 12 milliseconds, ensuring instant responsiveness for enterprise users."
            }
        ]
    )

    doc.add_page_break()

    # 5.4 Analyst Reports
    add_page_walkthrough(
        doc,
        screen_id="5.4",
        page_title="Analyst Reports & Compliance Data Export",
        image_filename="analyst_04_reports.png",
        purpose_text="Enables analysts to export structured analytical summaries, entity matrices, and evaluation logs for executive briefings.",
        step_action_text="Click 'Reports & Export' in the analyst sidebar. Explain how analysts export data to CSV and JSON formats.",
        elements=[
            {
                "name": "Analytical Intelligence Export Center",
                "desc": "These are download buttons for analytical summaries, knowledge graph matrices, and evaluation logs.",
                "works": "clicking CSV or JSON downloads structured reports",
                "next_step": "allowing analysts to present findings to leadership in standard spreadsheets.",
                "speech_script": "Finally, the Analyst can export structured knowledge summaries and benchmark results into spreadsheets for executive briefings."
            }
        ]
    )

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 6: MASTER DEMONSTRATION SCRIPT
    # =========================================================================
    add_heading_1(doc, "Chapter 6 — Master Continuous Live Demonstration Script (31 Steps)")
    add_body(doc, "This is your continuous, ready-to-speak presentation script written in the first person. Follow it step by step from the moment you sit down with your instructor until the demonstration concludes.")

    demo_steps = [
        ("Step 1: Greeting & Title", "Sit down, open browser to http://127.0.0.1:8000/.", "Good morning, Sir. Today I am demonstrating our project: Enterprise Knowledge Navigator — an Enterprise Semantic Retrieval, GraphRAG, and Institutional Intelligence Platform."),
        ("Step 2: Problem Statement", "Point to the landing page hero section.", "In modern enterprises, critical information is trapped across scattered PDFs, Word manuals, and text files. Traditional keyword search often misses relevant information when wording differs, while generic AI tools hallucinate answers without citations."),
        ("Step 3: Solution Overview", "Scroll down to show the pipeline features.", "Our platform solves this by combining hybrid retrieval—fusing lexical search and TF-IDF sparse vector modeling—with knowledge graph relationship expansion and deterministic answer grounding with page citations."),
        ("Step 4: Technology Highlights", "Point to the architecture highlight cards.", "The backend is built with FastAPI and SQLite, using Scikit-Learn for vectorization. The frontend is a modern single-page application built with vanilla JavaScript and D3.js v7."),
        ("Step 5: Sign In as Administrator", "Click 'Sign In' -> Select 'Administrator' -> Click 'Sign In'.", "I will first sign in as Senior System Administrator using our role selector to show full platform governance."),
        ("Step 6: Admin Dashboard Overview", "Show the 4 KPI cards.", "The Administrator dashboard displays real-time telemetry: 4 indexed documents, 5 vector chunks, 3 active users, and system health status."),
        ("Step 7: Navigate to Document Hub", "Click 'Document Hub' in the sidebar.", "Now I will open our Document Hub. Here we can upload, manage, preview, and delete organizational documents."),
        ("Step 8: Upload Sample Document", "Drag or select 'Demo_Enterprise_Security_Policy.docx' and click Upload.", "I am uploading our sample enterprise security policy. The system computes a SHA-256 hash to prevent duplicates, extracts paragraphs via python-docx, and splits text into 400-token chunks with 60-token overlap."),
        ("Step 9: Verify Indexing Status", "Show the document appearing with green 'Indexed' badge.", "Notice that the document status updates to 'Indexed'. It displays 2 pages, 2 chunks, and 11 extracted entities."),
        ("Step 10: Document Full Text Preview", "Click 'Preview' on the document row.", "Clicking 'Preview' opens an in-browser modal showing the exact clean extracted text and chunk boundaries."),
        ("Step 11: Execute Hybrid Search", "Click 'Search' -> Select 'Hybrid (RRF)' -> Type 'AES-256 encryption'.", "In our Search engine, I select Hybrid mode and query 'AES-256 encryption'. Reciprocal Rank Fusion combines keyword and vector matches, returning the relevant chunk in 12 milliseconds."),
        ("Step 12: Ask Grounded Assistant", "Click 'Search & Ask AI' -> Enter: 'What encryption standard must be used for enterprise data at rest?'.", "Now I will ask the Grounded AI Assistant: 'What encryption standard must be used for enterprise data at rest?'"),
        ("Step 13: Explain Grounded Answer & Citation", "Point to the synthesized answer and citation pill.", "The assistant answers: 'AES-256' and provides a verified source citation: [Demo_Enterprise_Security_Policy.docx, Page 1]. Clicking the citation verifies the source passage."),
        ("Step 14: Demonstrate Abstention Guardrail", "Ask: 'What is the capital of planet Mars according to the documents?'.", "To prove our zero-hallucination guarantee, I ask: 'What is the capital of Mars according to the documents?' The assistant strictly abstains rather than inventing a false answer."),
        ("Step 15: Demonstrate GraphRAG Relational Expansion", "Check 'Enable GraphRAG Relational Expansion' -> Ask 'Who manages encryption keys?'.", "I will now check 'Enable GraphRAG Relational Expansion'. The system retrieves graph relationships, confirming that the Security Team owns encryption-key management."),
        ("Step 16: Interactive Knowledge Graph", "Click 'Knowledge Graph' in sidebar -> Drag nodes.", "Our Knowledge Graph renders extracted entities using D3.js physics. I can drag nodes, zoom, and inspect how ExampleCorp connects to AES-256 and the Security Team."),
        ("Step 17: User Management Directory", "Click 'User Management' in sidebar.", "As Administrator, I can manage user accounts. The directory displays all registered users, their roles, departments, and active statuses."),
        ("Step 18: Provision User Modal", "Click '+ Provision User' button.", "Clicking '+ Provision User' opens a modal allowing administrators to onboard staff with specific roles and departmental clearance."),
        ("Step 19: Enterprise Roles Matrix", "Click 'Roles Matrix' in sidebar.", "Our Roles Matrix displays all 11 platform capabilities across Administrator, Worker, and Analyst roles, visually enforcing the Principle of Least Privilege."),
        ("Step 20: Define Custom Role Modal", "Click '+ Create Custom Role' button.", "Administrators can also create custom enterprise roles with tailored capability sets."),
        ("Step 21: Operational Audit Logs", "Click 'Audit Logs' in sidebar.", "The Audit Log records every login, upload, and permission change with an immutable timestamp, user email, and actor IP address."),
        ("Step 22: System Health Telemetry", "Click 'System Health' in sidebar.", "The System Health dashboard confirms that our SQLite database is connected and storage directories are fully operational."),
        ("Step 23: Log Out Admin Session", "Click avatar -> Click 'Sign Out'.", "I will now log out of the Administrator account."),
        ("Step 24: Sign In as Knowledge Worker", "Select 'Knowledge Worker' -> Click 'Sign In'.", "I will sign in as a Knowledge Worker to demonstrate strict role-based access control."),
        ("Step 25: Demonstrate Worker Role Isolation", "Show sidebar with admin items missing.", "Notice that User Management, Custom Roles, Audit Logs, and System Health are completely absent from the worker sidebar."),
        ("Step 26: Worker Grounded Q&A", "Ask a question in worker assistant.", "Knowledge Workers can upload departmental manuals, search, and ask grounded questions for daily productivity."),
        ("Step 27: Log Out Worker Session", "Click 'Sign Out'.", "Logging out of the worker account."),
        ("Step 28: Sign In as Knowledge Analyst", "Select 'Analyst' -> Click 'Sign In'.", "Now I will sign in as a Knowledge Analyst."),
        ("Step 29: Demonstrate Analyst Evaluation Suite", "Click 'Evaluation' -> Show Precision, Recall, MRR.", "The Analyst has access to our Information Retrieval evaluation suite, tracking Precision@K, Recall@K, Mean Reciprocal Rank, and latency benchmarks."),
        ("Step 30: Analyst Data Export Center", "Click 'Reports & Export' -> Show CSV/JSON exports.", "The Analyst can export catalog records, evaluation logs, and graph topologies into CSV and JSON formats."),
        ("Step 31: Conclusion & Thank You", "Summarize project impact.", "In summary, Enterprise Knowledge Navigator solves enterprise knowledge silos by combining hybrid search, GraphRAG, verified citations, and multi-tenant RBAC. Thank you, Sir, and I welcome any questions.")
    ]

    for step_num, action, speech in demo_steps:
        add_heading_2(doc, step_num)
        add_body(doc, action, bold_prefix="Action: ")
        add_script_box(doc, speech)
        doc.add_paragraph()

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 7: PRE-FLIGHT CHECKLIST & TROUBLESHOOTING
    # =========================================================================
    add_heading_1(doc, "Chapter 7 — Pre-Flight Safety Checklist & Emergency Troubleshooting")

    add_heading_2(doc, "7.1 10-Point Pre-Flight Verification Checklist")
    checklist_items = [
        "1. Server running on localhost:8000 (python run.py executed in terminal).",
        "2. Google Chrome or Edge open to http://127.0.0.1:8000/.",
        "3. Demo accounts verified: admin@eknavigator.com, worker@eknavigator.com, analyst@eknavigator.com.",
        "4. 'Demo_Enterprise_Security_Policy.docx' is indexed in the repository with status 'indexed'.",
        "5. Search returns results for 'AES-256' in under 50 milliseconds.",
        "6. Grounded Assistant produces answer and citation for 'What encryption standard is used at rest?'.",
        "7. GraphRAG checkbox toggles relational expansion on and off.",
        "8. Knowledge Graph renders physics layout with interactive nodes.",
        "9. Evaluation view displays Precision@K, Recall@K, and MRR metrics.",
        "10. Terminal displays zero critical errors or uncaught exceptions."
    ]
    for chk in checklist_items:
        add_bullet(doc, chk)

    add_heading_2(doc, "7.2 12 Emergency Troubleshooting Procedures")
    emergencies = [
        ("Website does not open", "Verify uvicorn is running in terminal; confirm http://127.0.0.1:8000/ is typed correctly."),
        ("Port 8000 conflict", "Kill existing process: 'taskkill /PID <PID> /F' or use alternative port 8080."),
        ("Login button does nothing", "Check browser console (F12) for network errors; confirm backend is healthy via /api/v1/health."),
        ("Upload fails with 409 Conflict", "Document is already indexed with identical content; rename file or use existing indexed document."),
        ("Document stuck in 'indexing'", "Click 'Reload List'; refresh page; check terminal log for parsing warnings."),
        ("Scanned PDF upload fails", "Raster-only PDF has no text layer; use digital PDF or Word .docx document."),
        ("Assistant gives generic answer", "Confirm document is indexed; ensure question references topics in the uploaded document."),
        ("Graph does not render", "Check if D3.js CDN loaded; confirm at least one document with entities is indexed."),
        ("Export download blocked", "Allow browser pop-ups / downloads for http://127.0.0.1:8000."),
        ("Worker sees Admin links", "Clear browser cache and localStorage; re-login as worker."),
        ("Evaluation suite takes long", "Evaluation runs across query suite; allow 2-3 seconds for all metrics to compute."),
        ("Database locked", "Ensure no external SQLite browser has the database file locked in exclusive write mode.")
    ]
    for em_title, em_fix in emergencies:
        add_callout(doc, f"Emergency: {em_title}", f"Immediate Action: {em_fix}", icon="🛠️", bg_hex="F8FAFC")

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 8: TOP 25 VIVA VOCE QUESTIONS & ANSWERS
    # =========================================================================
    add_heading_1(doc, "Chapter 8 — Top 25 Viva Voce Questions & Model Answers")

    viva_qas = [
        ("Q1: What is the main problem your project solves?",
         "Enterprise Knowledge Navigator solves the problem of enterprise knowledge silos. Organizations store policies and technical manuals across hundreds of PDF and Word documents. Traditional keyword searches miss synonyms, while generic cloud AI models hallucinate false facts without citations. Our project combines hybrid search, knowledge graphs, and grounded question answering with page-level citations to provide verified answers locally."),

        ("Q2: What is the difference between TF-IDF and BM25?",
         "TF-IDF is a statistical vector space technique that weights terms based on their frequency in a document chunk and their rarity across the entire corpus. BM25 is an advanced probabilistic ranking algorithm that improves on TF-IDF by adding term frequency saturation and document length normalization, making it exceptionally effective for short queries, acronyms, and exact codes."),

        ("Q3: What is Reciprocal Rank Fusion (RRF) and why did you use it?",
         "RRF is an unsupervised rank aggregation algorithm that merges ranked candidate lists from multiple search algorithms (in our case: TF-IDF vector search and BM25 keyword search). Its formula is RRF(d) = sum(w / (k + rank)), where k is a smoothing constant set to 60. It balances precision and recall without requiring score normalization."),

        ("Q4: Why does your system claim zero hallucinations in local mode?",
         "In local zero-key mode, our assistant uses deterministic extractive synthesis. It retrieves top-k evidence passages strictly from indexed documents, evaluates whether query terms match the evidence, and extracts verified sentences directly. If the information is not present, it triggers heuristic abstention with confidence 0.0 rather than inventing an answer."),

        ("Q5: How is GraphRAG implemented in this project?",
         "During document ingestion, our KnowledgeGraphService uses rule-based regex patterns to extract named entities (organizations, technologies, policies) and relational links (REQUIRES, OWNS, MAINTAINS). When GraphRAG is enabled, the system queries the graph for 1-hop connected facts and injects them into the synthesis context."),

        ("Q6: What is sliding-window chunking and why is overlap needed?",
         "Sliding-window chunking divides long text into passages of 400 tokens with a 60-token overlap between consecutive chunks. Overlap is crucial because it ensures that statements occurring at the boundary between two chunks are not fractured, preserving complete contextual meaning."),

        ("Q7: What database is used and why?",
         "We use an embedded SQLite database managed through SQLAlchemy ORM. SQLite requires zero configuration, runs entirely within the project directory, and guarantees 100% reproducible local execution. SQLAlchemy provides an abstraction that allows switching to PostgreSQL for cloud deployment."),

        ("Q8: How does password security work in your platform?",
         "Passwords are never stored in plaintext. They are salted and hashed using passlib with bcrypt and 12 work factor rounds. During login, bcrypt.verify() compares the password hash in constant time to prevent timing attacks."),

        ("Q9: How does JWT authentication work?",
         "Upon successful login, the backend generates a signed JSON Web Token using HMAC-SHA256 (HS256). The token payload contains user ID, role, department, and expiration. On subsequent requests, the frontend sends this token in the Authorization header to authenticate the user."),

        ("Q10: What happens if a Knowledge Worker tries to access an Admin endpoint?",
         "The administrative links are removed from the worker UI. Furthermore, every administrative API endpoint is protected by FastAPI's @require_permission dependency. If a worker calls an admin endpoint directly, the backend checks the JWT token, rejects the request with HTTP 403 Forbidden, and records a security audit log."),

        ("Q11: How does duplicate document detection work?",
         "During file upload, the backend computes the SHA-256 cryptographic hash of the incoming file and checks whether an indexed document with that exact hash already exists in SQLite. If found, the upload is rejected with HTTP 409 Conflict."),

        ("Q12: How does the D3.js knowledge graph work?",
         "D3.js v7 uses a physics-based force simulation. It applies d3.forceLink() to pull connected entities together, d3.forceManyBody() to push unconnected nodes apart, and d3.forceCenter() to keep the network centered on the SVG canvas."),

        ("Q13: What is Precision@K?",
         "Precision@K measures the proportion of retrieved documents in the top-K positions that are relevant to the query: Precision@K = |Relevant Chunks in Top-K| / K. Our benchmark corpus achieves 94% Precision@K."),

        ("Q14: What is Mean Reciprocal Rank (MRR)?",
         "MRR evaluates how highly the first relevant document appears across test queries: MRR = (1 / |Q|) * sum(1 / rank_i). An MRR of 1.00 indicates that the first relevant answer passage appears in position 1 across all benchmark queries."),

        ("Q15: How does the self-service password recovery flow work?",
         "The user enters their email, and the server generates a 6-digit numeric OTP using Python's secrets module, hashing it with SHA-256 and setting a 10-minute expiry. The user enters the OTP alongside a new password, and the server verifies the hash before updating the password."),

        ("Q16: Can administrators delete operational audit logs?",
         "No. Audit logs are append-only to maintain compliance with SOC 2 and ISO 27001 standards. Our backend API exposes no DELETE or UPDATE routes for audit logs, ensuring that not even senior administrators can tamper with the record."),

        ("Q17: What file formats are supported for ingestion?",
         "We support PDF (.pdf) via pypdf and PyPDF2, Word documents (.docx) via python-docx, and plain text (.txt) with Unicode NFKC normalization."),

        ("Q18: How fast is hybrid search?",
         "By pre-computing TF-IDF vectors and inverted indices upon ingestion, hybrid search executes in under 12 milliseconds on a standard local CPU."),

        ("Q19: What is heuristic abstention?",
         "Heuristic abstention is our zero-hallucination guardrail. When query similarity falls below confidence thresholds or asks about out-of-domain topics (like Mars), the system returns confidence 0.0 and status 'abstained' rather than guessing."),

        ("Q20: How many automated tests pass?",
         "Our test suite comprises 67 automated Pytest tests across 10 test modules, achieving a 100% pass rate in 28 seconds, supplemented by a 29-check deep audit script."),

        ("Q21: What are Collections?",
         "Collections are collaborative project workspaces allowing teams to group related documents together without duplicating physical files on disk."),

        ("Q22: What are the three user roles?",
         "Administrator (full system governance and 11 capabilities), Knowledge Worker (operational document discovery and grounded Q&A), and Analyst (knowledge graph traversal, IR benchmarks, and data exports)."),

        ("Q23: How are citations verified?",
         "When an answer is synthesized, the system verifies that the extracted facts exist inside the physical SQLite chunk and formats a citation containing the source filename and page number: [Filename, Page X]."),

        ("Q24: What are the main limitations of the current implementation?",
         "In local zero-key mode, answers are extracted sentences rather than conversational summaries; entity extraction is rule-based rather than deep learning NER; and scanned PDFs without digital text layers require external OCR."),

        ("Q25: What is planned for future work?",
         "Future enhancements include integrating native Tesseract OCR for physical scanned archives, dense neural embeddings via ONNX sentence-transformers, and PostgreSQL with pgvector for horizontal cloud scaling.")
    ]

    for q_title, a_text in viva_qas:
        add_heading_2(doc, q_title)
        add_body(doc, a_text)
        doc.add_paragraph()

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 9: ACADEMIC VERIFICATION & FORMULAS
    # =========================================================================
    add_heading_1(doc, "Chapter 9 — Academic Verification, Retrieval Math & Test Results")

    add_heading_2(doc, "9.1 Mathematical Foundations of Retrieval")
    add_body(doc, "1. Sparse Statistical Vector Modeling (TF-IDF & Cosine Similarity):", bold_prefix="• ")
    add_body(doc, "TF(t, d) = 1 + log(tf) (sublinear scaling); IDF(t, D) = log((1 + |D|) / (1 + DF(t))) + 1", italic=True)
    add_body(doc, "Cosine Similarity(q, d) = (q · d) / (||q||_2 * ||d||_2)", italic=True)

    add_body(doc, "2. Lexical Keyword Retrieval (BM25):", bold_prefix="• ")
    add_body(doc, "BM25(D, Q) = sum IDF(q_i) * [ (f(q_i, D) * (k_1 + 1)) / (f(q_i, D) + k_1 * (1 - b + b * (|D| / avgdl))) ]", italic=True)
    add_body(doc, "Where k_1 = 1.5, b = 0.75, |D| is chunk length, and avgdl is average length.", italic=True)

    add_body(doc, "3. Reciprocal Rank Fusion (RRF):", bold_prefix="• ")
    add_body(doc, "RRF Score(d) = sum [ w_m / (k + rank_m(d)) ], where k = 60, w_semantic = 0.7, w_keyword = 0.3.", italic=True)

    add_heading_2(doc, "9.2 Verified Automated Test Results")
    test_headers = ["Test Module", "Test Focus Area", "Tests", "Status"]
    test_rows = [
        ["test_accuracy_benchmark.py", "Factual grounding, numbers, abstention, citations", "7", "Passed"],
        ["test_auth_and_roles.py", "Seeded logins, RBAC guards, OTP recovery, custom roles", "13", "Passed"],
        ["test_edge_cases_and_resilience.py", "Zero-text PDFs, special characters, prompt injection", "6", "Passed"],
        ["test_foundation.py", "Health checks, root mount, system info, refresh APIs", "6", "Passed"],
        ["test_full_pipeline_verification.py", "Ingestion, chunking, search, deletion, metrics", "9", "Passed"],
        ["test_graphrag_expansion.py", "GraphRAG toggle, 9 benchmark questions, citations", "4", "Passed"],
        ["test_ml_engine.py", "Direct TF-IDF similarity, clustering, ML REST endpoints", "4", "Passed"],
        ["test_navigator_pipeline.py", "TXT upload, hybrid retrieval, grounded Q&A, graph", "7", "Passed"],
        ["test_security_and_access_control.py", "Production secret key guard, demo gating, isolation", "5", "Passed"],
        ["test_workspace_features.py", "Collections, saved answers, notifications, export", "6", "Passed"],
        ["Total / Overall", "Automated Pytest Suite (All 10 Test Modules)", "67", "100% Passed (28.16s)"]
    ]
    create_styled_table(doc, test_headers, test_rows, col_widths=[2.4, 2.8, 0.6, 1.0])

    add_body(doc, "In addition, scripts/comprehensive_final_audit.py verified 29/29 checks covering all REST endpoints, duplicate prevention, and database schema integrity.")

    # Save to both project folder and workspace root
    doc.save(str(OUTPUT_DOCX_PROJECT))
    print(f"[SUCCESS] Saved concise report to: {OUTPUT_DOCX_PROJECT} ({OUTPUT_DOCX_PROJECT.stat().st_size} bytes)")
    doc.save(str(OUTPUT_DOCX_WORKSPACE))
    print(f"[SUCCESS] Saved workspace report copy to: {OUTPUT_DOCX_WORKSPACE} ({OUTPUT_DOCX_WORKSPACE.stat().st_size} bytes)")

if __name__ == "__main__":
    build_entire_report()
