"""
Master Word Document Generator:
Enterprise_Knowledge_Navigator_Complete_Project_Presentation_and_Demo_Guide.docx

Full 16-part comprehensive capstone defense manual, live demonstration guide,
and viva voce examination kit.
"""

import os
import sys
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "scripts"))

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

from build_demonstration_guide_docx import (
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
    add_screenshot_block,
    add_section_a_screenshots,
    add_section_b_screenshots,
    add_section_c_screenshots,
    add_section_d_screenshots,
    add_section_e_speech,
    add_section_f_viva,
    COLOR_PRIMARY,
    COLOR_SECONDARY,
    COLOR_TEXT,
    COLOR_MUTED,
    COLOR_LIGHT_BG,
    COLOR_SCRIPT_BG,
    COLOR_SUCCESS,
    COLOR_WARNING,
    SCREENSHOT_DIR,
    DIAGRAM_DIR
)

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DOCX_PROJECT = BASE_DIR / "Enterprise_Knowledge_Navigator_Complete_Project_Presentation_and_Demo_Guide.docx"
OUTPUT_DOCX_WORKSPACE = BASE_DIR.parent / "Enterprise_Knowledge_Navigator_Complete_Project_Presentation_and_Demo_Guide.docx"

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

def build_master_presentation_guide():
    doc = Document()

    # Configure Margins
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
    p_title.paragraph_format.space_before = Pt(56)
    p_title.paragraph_format.space_after = Pt(8)
    r_t = p_title.add_run("Enterprise Knowledge Navigator")
    r_t.font.name = "Segoe UI"
    r_t.font.size = Pt(26)
    r_t.font.bold = True
    r_t.font.color.rgb = COLOR_PRIMARY

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(14)
    r_sub = p_sub.add_run("Enterprise Semantic Retrieval, GraphRAG & Institutional Intelligence Platform\nComplete Project Presentation, Live Demonstration Guide & Viva Voce Defense Kit")
    r_sub.font.name = "Segoe UI"
    r_sub.font.size = Pt(12)
    r_sub.font.color.rgb = COLOR_SECONDARY

    # Divider
    p_div = doc.add_paragraph()
    p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_div.paragraph_format.space_after = Pt(24)
    r_div = p_div.add_run("―" * 46)
    r_div.font.color.rgb = COLOR_MUTED

    # Metadata Table
    meta_headers = ["Project Specification Dimension", "Verified Implementation Details"]
    meta_rows = [
        ["Project Title", "Enterprise Knowledge Navigator"],
        ["Subtitle & Technical Scope", "Enterprise Semantic Retrieval, GraphRAG & Institutional Intelligence Platform"],
        ["Repository Reference", "https://github.com/shweeta1015/enterprise-knowledge-navigator (Branch: main)"],
        ["Target Roles Demonstrated", "1. Senior Administrator | 2. Knowledge Worker | 3. Knowledge Analyst"],
        ["Verification Standard", "100% Passed (67 Pytest Automated Unit/Integration Tests & 29 Deep Audit Checks)"],
        ["Demonstration Runtime", "Localhost Zero-Key Deterministic Extractive RAG (http://127.0.0.1:8000)"],
        ["Frontend Architecture", "Modern Semantic HTML5, Vanilla ES6+ Single Page App (SPA), CSS3, D3.js v7"],
        ["Backend Architecture", "FastAPI (Python 3.11/3.14 ASGI), Uvicorn, SQLAlchemy ORM, SQLite3, Scikit-Learn"],
        ["Document Purpose", "Student Project Presentation Manual, Live Demonstration Guide, and Oral Viva Voce Kit"],
        ["Academic Year", "Academic Year 2026–2027 / Verified Live Implementation"]
    ]
    create_styled_table(doc, meta_headers, meta_rows, col_widths=[2.4, 4.4])

    doc.add_page_break()

    # =========================================================================
    # TABLE OF CONTENTS
    # =========================================================================
    add_heading_1(doc, "Master Guide Table of Contents & Roadmap")
    add_body(doc, "This master document is structured into 16 comprehensive parts designed specifically for presenting the project to an academic instructor or examination panel, conducting a live website demonstration across all three enterprise roles, and defending the underlying software engineering choices during viva voce questioning.")

    toc_headers = ["Part", "Module Title & Scope", "Core Deliverables & Highlights"]
    toc_rows = [
        ["Part 1", "Project Inspection & Verified Foundations", "Codebase audit, file tree, test metrics (67 tests, 29 audit checks)."],
        ["Part 2", "Document Architecture & Formatting", "Professional typography, palette tokens, captions, and layout standard."],
        ["Part 3", "Project Introduction and Overview", "Title breakdown, real-world scenario, academic problem, solution, 11 objectives, 3 roles, 17-item tech stack table, architecture, 23-term glossary."],
        ["Part 4", "Website Startup and Preparation", "Windows step-by-step setup, startup commands, ports, URLs, error handling."],
        ["Part 5 & 6", "Complete Screenshot Catalog & Role Walkthroughs", "31 genuine localhost screenshots across Public, Admin (19), Worker (5), and Analyst (4) with 11-point element breakdowns and spoken scripts."],
        ["Part 7", "Document Upload Process in Full Detail", "18-step end-to-end ingestion deep dive with SHA-256 duplicate detection."],
        ["Part 8", "Search Modes In-Depth Comparison", "Hybrid RRF (k=60), Sparse Vector TF-IDF, Exact Keyword BM25."],
        ["Part 9", "Grounded AI Q&A and Source Citations", "6 verified benchmark Q&As with exact citations + 1 abstention case."],
        ["Part 10", "GraphRAG and Knowledge Graph Engine", "Rule-based entities, relations, D3.js force physics, 1-hop expansion."],
        ["Part 11", "Exhaustive Remaining Feature Reference", "Copy, Save, Download, Preview, Delete, Filters, Exports, Notifications."],
        ["Part 12", "Complete Live Demonstration Script", "31-step ready-to-speak continuous first-person presentation script."],
        ["Part 13", "Troubleshooting & Demonstration Safety", "Pre-flight checklist & 12 emergency diagnostic procedures."],
        ["Part 14", "Academic Viva Voce Examination Kit", "25 core viva questions with comprehensive, code-grounded model answers."],
        ["Part 15", "Project Limitations and Future Scope", "Current verified architectural boundaries vs. realistic future roadmap."],
        ["Part 16", "Quality Verification Before Delivering", "Final quality confirmation, test suite pass rate, and delivery details."]
    ]
    create_styled_table(doc, toc_headers, toc_rows, col_widths=[0.9, 2.5, 3.4])

    doc.add_page_break()

    # =========================================================================
    # PART 1: PROJECT INSPECTION & VERIFIED FOUNDATIONS
    # =========================================================================
    add_heading_1(doc, "Part 1 — Project Inspection & Verified Foundations")
    add_body(doc, "Before presenting this project to your instructor, it is vital to know the exact state of the codebase. Every claim in this guide is grounded in the actual source code of Enterprise Knowledge Navigator.")

    add_heading_2(doc, "Verified Codebase Baseline")
    add_bullet(doc, "https://github.com/shweeta1015/enterprise-knowledge-navigator (Branch: main)", bold_prefix="Repository: ")
    add_bullet(doc, "Modern Vanilla ES6+ Single Page Application (frontend/index.html, frontend/app.js, frontend/style.css) featuring D3.js v7 force-directed physics, SVG canvas rendering, and zero frontend build-tool dependencies.", bold_prefix="Frontend Layer: ")
    add_bullet(doc, "FastAPI (Python 3.11/3.14 ASGI) running under Uvicorn with Pydantic v2 data validation, SQLAlchemy ORM, and SQLite relational persistence (data/knowledge_navigator.db).", bold_prefix="Backend API: ")
    add_bullet(doc, "Automated parsers for PDF (pypdf with PyPDF2 fallback), Word DOCX (python-docx), and plain text (.txt) with Unicode NFKC normalization, SHA-256 cryptographic duplicate detection, and sliding-window chunking (400 tokens, 60-token overlap).", bold_prefix="Document Ingestion: ")
    add_bullet(doc, "Scikit-Learn TfidfVectorizer (sublinear term-frequency scaling, n-grams 1-2, English stop-words) and cosine similarity combined with Lexical Keyword BM25/frequency-density scoring via Reciprocal Rank Fusion (RRF, k=60, weights: semantic=0.7, keyword=0.3).", bold_prefix="Hybrid Search Engine: ")
    add_bullet(doc, "Deterministic extractive synthesis that verifies claims directly against indexed SQLite chunks and formats explicit [Filename, Page X] citations. When information is absent, the system strictly abstains (confidence: 0.0, status: 'abstained').", bold_prefix="Grounded AI Assistant: ")
    add_bullet(doc, "Rule-based regex entity recognition (PERSON, ORG, TECH, PRODUCT, POLICY) and relational link extraction (REQUIRES, PROTECTED_BY, OWNS, MAINTAINS, MANAGES, COORDINATES) with 1-hop context expansion during RAG.", bold_prefix="GraphRAG Engine: ")
    add_bullet(doc, "Salted bcrypt password hashing (passlib), signed HS256 JWT session tokens, 11 fine-grained capabilities, 3 built-in roles, custom dynamic role creation, and 6-digit OTP password recovery.", bold_prefix="Security & RBAC: ")
    add_bullet(doc, "67 pytest unit and integration tests passing with 100% success rate, alongside a 29-check deep audit script verifying end-to-end functionality.", bold_prefix="Automated Testing: ")

    doc.add_page_break()

    # =========================================================================
    # PART 2: DOCUMENT ARCHITECTURE & PROFESSIONAL FORMATTING
    # =========================================================================
    add_heading_1(doc, "Part 2 — Document Architecture & Professional Formatting Standard")
    add_body(doc, "This document adheres to professional academic and technical documentation standards:")
    add_bullet(doc, "Deep Navy Indigo (#1E1B4B) for primary headers, Royal Purple (#5B21B6) for section titles, Dark Slate (#0F172A) for body text, and Soft Lavender (#F5F3FF) for callout panels.", bold_prefix="Color Palette: ")
    add_bullet(doc, "Segoe UI throughout, with 26pt bold document titles, 18pt bold Level-1 headings, 13.5pt bold Level-2 headings, 11pt bold Level-3 headings, and 9.5pt body copy with 1.15 line spacing.", bold_prefix="Typography: ")
    add_bullet(doc, "All 31 genuine screenshots captured from the live localhost:8000 application are embedded with Figure numbers, captions, and exhaustive 11-point element breakdowns immediately following each image.", bold_prefix="Screenshot Discipline: ")
    add_bullet(doc, "Dedicated callout boxes with microphone icons provide natural, first-person speaking scripts that you can read aloud directly to your sir.", bold_prefix="Oral Speaking Scripts: ")

    doc.add_page_break()

    # =========================================================================
    # PART 3: PROJECT INTRODUCTION AND OVERVIEW
    # =========================================================================
    add_heading_1(doc, "Part 3 — Project Introduction and Overview")

    add_heading_2(doc, "3.1 Project Title Breakdown")
    add_body(doc, "Full Project Title: Enterprise Knowledge Navigator — Enterprise Semantic Retrieval, GraphRAG & Institutional Intelligence Platform")
    add_bullet(doc, "Refers to corporate and institutional environments where critical data resides in large volumes across diverse departments, policies, guidelines, and manuals.", bold_prefix="Enterprise: ")
    add_bullet(doc, "Indicates an active discovery and exploration system that guides users directly to relevant facts, related concepts, and verifiable evidence rather than forcing them to browse manual folder trees.", bold_prefix="Knowledge Navigator: ")
    add_bullet(doc, "In this project, semantic retrieval is powered by sparse statistical vector space modeling (TF-IDF with cosine similarity), allowing the system to locate conceptually relevant passages even when the user's wording differs from the source text.", bold_prefix="Semantic Retrieval: ")
    add_bullet(doc, "Retrieval-Augmented Generation enhanced by an entity-relationship knowledge graph. Extracted entities and their relationships provide structural context that expands the evidence supplied to the question-answering assistant.", bold_prefix="GraphRAG: ")
    add_bullet(doc, "A unified system that combines search, question answering, relationship exploration, access control, and quality evaluation into a single operational interface for organizational decision-making.", bold_prefix="Institutional Intelligence Platform: ")

    add_heading_2(doc, "3.2 What Is This Project? Real-World Example")
    add_body(doc, "Enterprise Knowledge Navigator is a centralized software platform that allows organizations to upload supported documents, index their contents, ask questions in natural language, explore connections between extracted concepts, and verify every answer through precise source citations.")
    
    add_callout(
        doc,
        "Real-World Scenario: The Employee Security Question",
        "Imagine an enterprise called ExampleCorp that stores security policies, technical manuals, employee guidelines, and compliance standards across dozens of PDF, Word, and text documents.\n\n"
        "An employee needs to know: 'What encryption standard must be used for enterprise data at rest?'\n\n"
        "Without Enterprise Knowledge Navigator, the employee would have to search file shares, open multiple long documents, scan pages manually, and hope they found the latest policy version.\n\n"
        "With Enterprise Knowledge Navigator, the employee opens the web application, asks the question in the assistant, and immediately receives: 'ExampleCorp requires sensitive enterprise data stored on company-managed systems to be encrypted at rest using AES-256' accompanied by a verified citation: [Demo_Enterprise_Security_Policy.docx, Page 1].\n\n"
        "The employee gets the exact answer in seconds and can click the citation to view the original source document.",
        icon="🏢"
    )

    add_heading_2(doc, "3.3 Academic Problem Statement")
    add_body(doc, "In modern enterprises and educational institutions, unstructured document repositories suffer from four critical challenges:")
    add_numbered(doc, "Critical operational knowledge is trapped inside PDFs, Word manuals, and text files scattered across departments, creating information silos.", bold_prefix="Knowledge Fragmentation: ")
    add_numbered(doc, "Classic lexical search (exact keyword matching) fails when users ask questions using synonyms, paraphrases, or conceptual descriptions that do not match the exact document wording.", bold_prefix="Semantic Blindness: ")
    add_numbered(doc, "Standard generative AI tools often fabricate plausible-sounding answers ('hallucinations') that have no basis in reality and provide no verifiable source attribution, creating severe compliance risks.", bold_prefix="Hallucinations & Lack of Attribution: ")
    add_numbered(doc, "Enterprises lack granular role-based access control over who can view confidential documents, manage users, or inspect administrative logs.", bold_prefix="Missing Access Governance: ")

    add_heading_2(doc, "3.4 Proposed Solution & System Workflow")
    add_body(doc, "Enterprise Knowledge Navigator solves these problems through an integrated, local-first architecture:")
    add_bullet(doc, "Uploads and sanitizes PDF, DOCX, and TXT files, extracting clean text and splitting it into 400-token chunks with 60-token overlap.", bold_prefix="1. Ingestion & Chunking: ")
    add_bullet(doc, "Fuses lexical keyword matching and sparse statistical vector search (TF-IDF + Cosine Similarity) using Reciprocal Rank Fusion (RRF, k=60) for balanced precision and recall.", bold_prefix="2. Hybrid Retrieval: ")
    add_bullet(doc, "Builds an interactive entity-relationship graph in D3.js and injects 1-hop connected facts into the retrieval context for enhanced answering.", bold_prefix="3. GraphRAG Context Expansion: ")
    add_bullet(doc, "Produces evidence-backed answers with explicit [Filename, Page X] citations, strictly abstaining when evidence is insufficient.", bold_prefix="4. Grounded Synthesis & Citations: ")
    add_bullet(doc, "Enforces strict privilege separation across Administrators, Knowledge Workers, and Analysts.", bold_prefix="5. Role-Based Access Control: ")

    # Architecture ASCII Diagram
    add_heading_3(doc, "High-Level Architecture Workflow Diagram")
    add_callout(
        doc,
        "Conceptual Workflow Diagram",
        "       USER\n"
        "        |\n"
        "        v\n"
        "FRONTEND INTERFACE (HTML5 / CSS3 / ES6 / D3.js)\n"
        "        |\n"
        "        v\n"
        "   BACKEND API (FastAPI / Starlette ASGI)\n"
        "        |\n"
        "  +-----+-----+\n"
        "  |           |\n"
        "  v           v\n"
        "USER AUTH   DOCUMENT INGESTION\n"
        "  |           |\n"
        "  v           v\n"
        "ROLE PERMS  TEXT EXTRACTION (pypdf, python-docx)\n"
        "              |\n"
        "              v\n"
        "           SLIDING-WINDOW CHUNKING (400 tokens / 60 overlap)\n"
        "              |\n"
        "              v\n"
        "           INDEXING (TF-IDF Vectors & Lexical Inverted Index)\n"
        "              |\n"
        "              v\n"
        "          HYBRID SEARCH (Reciprocal Rank Fusion, k=60)\n"
        "              |\n"
        "        +-----+-----+\n"
        "        |           |\n"
        "        v           v\n"
        "     RELEVANT   KNOWLEDGE GRAPH (Entity & Relation Triples)\n"
        "      CHUNKS        |\n"
        "        |           |\n"
        "        +-----+-----+\n"
        "              |\n"
        "              v\n"
        "          GROUNDED ANSWERING LOGIC (Extractive / GraphRAG)\n"
        "              |\n"
        "              v\n"
        "          VERIFIED ANSWER AND CITATIONS [Filename, Page X]",
        icon="📐",
        bg_hex="F8FAFC"
    )

    arch_img = DIAGRAM_DIR / "arch_overall.png"
    if arch_img.exists():
        doc.add_picture(str(arch_img), width=Inches(6.6))
        p_cap = doc.add_paragraph("Figure 3.1: End-to-end layered architecture diagram of Enterprise Knowledge Navigator.")
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.runs[0].font.size = Pt(8.5)
        p_cap.runs[0].font.italic = True
        doc.add_paragraph()

    add_heading_2(doc, "3.5 Project Objectives (11 Core Objectives)")
    objectives_data = [
        ("1. Centralize Knowledge Access", "Provide a single web portal where staff can access all organizational documentation without searching disparate file shares."),
        ("2. Multi-Format Ingestion", "Support PDF, DOCX, and TXT files, handling parsing, sanitization, and Unicode normalization seamlessly."),
        ("3. Sliding-Window Chunking", "Divide long documents into standardized 400-token passages with 60-token overlap to maintain sentence integrity across boundaries."),
        ("4. Hybrid Retrieval Pipeline", "Combine lexical keyword search and sparse vector modeling using Reciprocal Rank Fusion to maximize retrieval recall and precision."),
        ("5. Natural-Language Q&A", "Enable users to ask conversational questions and receive direct, question-specific answers."),
        ("6. Verifiable Citations", "Attribute every synthesized answer to exact source documents and page numbers for auditability."),
        ("7. Hallucination Mitigation", "Implement deterministic extractive synthesis and strict heuristic abstention to prevent fabricated facts."),
        ("8. Knowledge Graph Exploration", "Extract institutional entities and relations, visualizing them with D3.js and expanding prompt context via GraphRAG."),
        ("9. Enterprise RBAC", "Enforce strict privilege separation across Administrators, Knowledge Workers, and Analysts backed by JWT authentication."),
        ("10. Quantitative Evaluation", "Provide automated benchmarking measuring Precision@K, Recall@K, Mean Reciprocal Rank (MRR), and query latency."),
        ("11. Workspace Productivity", "Offer project collections, saved insights, search audit history, and structured compliance data exports.")
    ]
    for obj_title, obj_desc in objectives_data:
        add_bullet(doc, obj_desc, bold_prefix=f"{obj_title}: ")

    add_heading_2(doc, "3.6 Who Can Use This Project? (Three Role Personas)")
    role_headers = ["Role Persona", "Primary Responsibilities", "Accessible Features & Scope", "Security Guardrails"]
    role_rows = [
        ["Administrator", "IT directors, compliance officers, security admins", "All 19 platform views: user directory, custom roles, audit logs, system telemetry, full repository.", "Cannot delete own account; cannot delete system built-in roles."],
        ["Knowledge Worker", "General employees, operational staff, engineers", "5 core operational views: document upload, hybrid search, grounded Q&A, personal collections, profile.", "Administrative endpoints blocked with HTTP 403; cannot view other users' credentials."],
        ["Knowledge Analyst", "Data analysts, QA evaluators, research staff", "6 analytical views: knowledge graph exploration, GraphRAG, IR evaluation suite, compliance data exports.", "Blocked from user provisioning, role governance, and document deletion."]
    ]
    create_styled_table(doc, role_headers, role_rows, col_widths=[1.2, 1.8, 2.2, 1.6])

    add_heading_2(doc, "3.7 Verified Technology Stack Table (17 Technologies)")
    tech_headers = ["Technology", "Component Name", "System Purpose", "Implementation Rationale", "Code Location"]
    tech_rows = [
        ["Python", "Core Language (v3.11/3.14)", "Backend server & ML logic", "Rich NLP ecosystem, type safety, fast execution", "backend/app/"],
        ["FastAPI", "Web Framework (ASGI)", "REST API routing & OpenAPI", "High performance, async support, automatic Swagger docs", "backend/app/main.py"],
        ["Uvicorn", "ASGI Web Server", "HTTP request processing", "Production-grade async server for FastAPI on port 8000", "run.py"],
        ["Pydantic v2", "Validation Library", "Data schema enforcement", "Strict runtime request/response payload validation", "backend/app/schemas/"],
        ["SQLAlchemy", "ORM Layer", "Database operations", "Database abstraction and SQL injection defense", "backend/app/core/database.py"],
        ["SQLite3", "Relational Database", "Application persistence", "Zero-config local persistence for documents, users, logs", "data/knowledge_navigator.db"],
        ["HTML5", "Semantic Markup", "Frontend page structure", "Clean, accessible single-page layout without heavy frameworks", "frontend/index.html"],
        ["CSS3", "Custom Properties", "Responsive styling & tokens", "Modern responsive design system with lavender-blue theme", "frontend/style.css"],
        ["JavaScript", "Vanilla ES6+", "Client-side SPA controller", "Fast DOM manipulation, state management, zero npm build steps", "frontend/app.js"],
        ["scikit-learn", "Machine Learning Library", "TF-IDF vector space modeling", "Sparse statistical vectorization with cosine similarity", "backend/app/services/vector_index.py"],
        ["BM25", "Lexical Retrieval Algorithm", "Keyword search & ranking", "Exact term frequency-density matching for codes and terms", "backend/app/services/vector_index.py"],
        ["RRF", "Reciprocal Rank Fusion", "Rank aggregation (k=60)", "Merges lexical and vector ranking lists without normalization", "backend/app/services/vector_index.py"],
        ["pypdf", "PDF Parser", "PDF text extraction", "Fast, modern PDF text extraction with PyPDF2 fallback", "backend/app/services/document_processor.py"],
        ["python-docx", "DOCX Parser", "Word document processing", "Structured paragraph and table extraction from .docx files", "backend/app/services/document_processor.py"],
        ["D3.js v7", "Graph Visualization", "Force-directed physics graph", "Interactive SVG network layout for entity relationships", "frontend/app.js"],
        ["passlib / bcrypt", "Cryptographic Hashing", "Password security", "One-way salted password hashing protecting credentials", "backend/app/core/security.py"],
        ["python-jose", "JWT Token Library", "Bearer token authentication", "Signed HS256 tokens for session authentication & RBAC", "backend/app/core/security.py"]
    ]
    create_styled_table(doc, tech_headers, tech_rows, col_widths=[1.0, 1.2, 1.4, 1.8, 1.4])

    add_heading_2(doc, "3.8 Architecture and Layered Workflow")
    add_body(doc, "Enterprise Knowledge Navigator follows a 4-tier layered architecture:")
    add_numbered(doc, "Single Page Application (SPA) served directly by FastAPI. Renders dashboard views, search interfaces, grounded Q&A, and interactive D3.js force-directed knowledge graphs.", bold_prefix="Tier 1 — Client Interface: ")
    add_numbered(doc, "FastAPI application server exposing versioned REST API endpoints (/api/v1). Enforces authentication, JWT verification, and role-based access control via @require_permission decorators.", bold_prefix="Tier 2 — API Gateway & Security: ")
    add_numbered(doc, "Modular services handling document ETL, TF-IDF vectorization, BM25 keyword ranking, RRF rank fusion, rule-based entity/relation extraction, and deterministic answer grounding.", bold_prefix="Tier 3 — ML & NLP Engine: ")
    add_numbered(doc, "SQLite3 relational database, serialized TF-IDF index files (.pkl), chunks metadata (.json), uploaded raw documents (data/raw/), and knowledge graph network artifacts.", bold_prefix="Tier 4 — Persistence Layer: ")

    add_heading_2(doc, "3.9 Important Technical Terms Glossary (23 Key Terms)")
    glossary_items = [
        ("Document Ingestion", "The automated process of receiving, validating, sanitizing, and preparing uploaded files for searching.", "Uploading 'Demo_Enterprise_Security_Policy.docx' into the system."),
        ("Text Extraction", "Converting binary document formats (PDF, DOCX) into clean plain text strings.", "Extracting raw paragraphs from a Word document using python-docx."),
        ("Chunking", "Splitting long extracted text into smaller, standardized passages for retrieval.", "Dividing a 10-page policy into 400-token passages with 60-token overlap."),
        ("Indexing", "Building searchable data structures (vector spaces and inverted indices) from document chunks.", "Computing TF-IDF matrices so chunks can be retrieved in milliseconds."),
        ("Semantic Search", "Retrieving passages based on conceptual meaning rather than exact keyword overlap.", "Searching for 'remote work guidelines' and finding sections about 'telecommuting policy'."),
        ("Keyword Search", "Matching exact characters, words, and n-gram phrases against document text.", "Searching for the exact standard identifier 'AES-256' or 'TLS 1.2'."),
        ("Hybrid Search", "Combining keyword search and semantic vector search into a single unified search result.", "Running both BM25 and TF-IDF simultaneously and fusing their results."),
        ("TF-IDF", "Term Frequency–Inverse Document Frequency; a statistical formula weighting term importance.", "A rare word like 'cryptographic' receives higher weight than a common word like 'the'."),
        ("BM25", "Best Matching 25; an advanced probabilistic ranking algorithm based on keyword density.", "Ranking a chunk higher if it mentions the query terms multiple times in a concise passage."),
        ("Cosine Similarity", "A mathematical metric calculating the cosine of the angle between two text vectors.", "Measuring the angle between query vector and chunk vector; 1.0 means identical direction."),
        ("Reciprocal Rank Fusion (RRF)", "An unsupervised algorithm that merges multiple ranked lists: RRF(d) = sum(w / (k + rank)).", "Combining top-5 keyword hits with top-5 vector hits into a balanced top-5 list."),
        ("Retrieval-Augmented Generation (RAG)", "Enhancing AI responses by retrieving verified external document passages before generating answers.", "Searching the corporate manual first and feeding the relevant page into the answer generator."),
        ("GraphRAG", "Retrieval-Augmented Generation that utilizes an entity-relationship knowledge graph for extra context.", "Using graph links to discover that 'Security Team' is responsible for 'Key Rotation'."),
        ("Entity", "A distinct named real-world concept identified in text (Organization, Person, Technology, Policy).", "'ExampleCorp' (Organization), 'AES-256' (Technology), 'Security Team' (Organization)."),
        ("Relationship", "A directed connection or semantic link between two entities extracted from text.", "ExampleCorp --[REQUIRES]--> AES-256."),
        ("Knowledge Graph", "A network data structure composed of entity nodes and relationship edges.", "An interactive visual map showing how enterprise policies connect to technologies and teams."),
        ("Grounded Answer", "An answer that is strictly derived from and supported by verified source document evidence.", "Stating 'Keys must rotate every 90 days' because Section 3 of the policy explicitly says so."),
        ("Source Citation", "A specific reference identifying the source document name, page number, and chunk index.", "[Demo_Enterprise_Security_Policy.docx, Page 1]."),
        ("Role-Based Access Control (RBAC)", "A security mechanism restricting system features based on the authenticated user's role.", "Allowing Administrators to provision users while blocking Knowledge Workers from doing so."),
        ("Authentication", "The process of verifying the identity of a user attempting to access the system.", "Checking the submitted email and bcrypt password hash during login."),
        ("Authorization", "The process of verifying whether an authenticated user has permission to perform an action.", "Checking whether a user has the 'can_delete_documents' permission before deletion."),
        ("Precision@K", "The proportion of retrieved documents in the top-K positions that are relevant to the query.", "If 4 out of 5 returned passages are relevant, Precision@5 is 4/5 = 80%."),
        ("Recall@K", "The proportion of all relevant documents in the repository that appear in the top-K results.", "If there are 4 relevant passages in the corpus and top-5 returns 3, Recall@5 is 3/4 = 75%."),
        ("Mean Reciprocal Rank (MRR)", "The average of the reciprocal ranks of the first relevant document across all test queries.", "If the correct answer appears at rank 1 for query A (1.0) and rank 2 for query B (0.5), MRR is 0.75.")
    ]
    for term, definition, example in glossary_items:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        r_term = p.add_run(f"• {term}: ")
        r_term.font.name = "Segoe UI"
        r_term.font.size = Pt(9.5)
        r_term.font.bold = True
        r_term.font.color.rgb = COLOR_PRIMARY
        
        r_def = p.add_run(f"{definition} ")
        r_def.font.name = "Segoe UI"
        r_def.font.size = Pt(9.5)
        r_def.font.color.rgb = COLOR_TEXT
        
        r_ex = p.add_run(f"Example: {example}")
        r_ex.font.name = "Segoe UI"
        r_ex.font.size = Pt(9)
        r_ex.font.italic = True
        r_ex.font.color.rgb = COLOR_MUTED

    doc.add_page_break()

    # =========================================================================
    # PART 4: WEBSITE STARTUP AND PREPARATION
    # =========================================================================
    add_heading_1(doc, "Part 4 — Website Startup and Preparation (Windows Guide)")
    add_body(doc, "Follow these exact step-by-step instructions to run the application on your Windows machine during your live demonstration:")

    add_numbered(doc, "Open File Explorer and navigate to c:\\Users\\Shweta\\Desktop\\anti_gravity_workspace\\enterprise-knowledge-navigator.", bold_prefix="Step 1: Open Project Directory: ")
    add_numbered(doc, "Click in the File Explorer address bar, type 'cmd' or 'powershell', and press Enter to launch the terminal directly inside the project directory.", bold_prefix="Step 2: Launch Terminal: ")
    add_numbered(doc, "Activate the Python virtual environment: .venv\\Scripts\\activate (in PowerShell or Command Prompt).", bold_prefix="Step 3: Activate Environment: ")
    add_numbered(doc, "Launch the application using the verified entry point: python run.py (Alternative direct command: uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload).", bold_prefix="Step 4: Start Server: ")
    add_numbered(doc, "Look for the terminal output: 'INFO: Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)' and 'Application startup complete.'", bold_prefix="Step 5: Verify Startup: ")
    add_numbered(doc, "Open Google Chrome or Microsoft Edge and navigate to http://127.0.0.1:8000/ to access the live single-page application.", bold_prefix="Step 6: Open Web Application: ")
    add_numbered(doc, "To stop the application safely when your demonstration is finished, switch back to the terminal and press Ctrl + C.", bold_prefix="Step 7: Safe Shutdown: ")

    add_heading_2(doc, "Key Application URLs & Probes")
    url_headers = ["Endpoint Name", "Localhost URL", "Description & Health Probe"]
    url_rows = [
        ["Web Application UI", "http://127.0.0.1:8000/", "Main single-page interface for all three roles."],
        ["Alternative Local URL", "http://localhost:8000/", "Host-based address pointing to the same server."],
        ["Interactive Swagger Docs", "http://127.0.0.1:8000/docs", "OpenAPI interactive API test console."],
        ["ReDoc API Documentation", "http://127.0.0.1:8000/redoc", "Offline OpenAPI specification reference."],
        ["System Health Probe", "http://127.0.0.1:8000/api/v1/health", "Real-time database connectivity and storage health JSON."]
    ]
    create_styled_table(doc, url_headers, url_rows, col_widths=[1.5, 2.5, 2.8])

    add_heading_2(doc, "Troubleshooting Common Startup Errors")
    startup_issues = [
        ("Port 8000 already in use", "Another application or previous uvicorn process is occupying port 8000.", "Run 'netstat -ano | findstr :8000' in Command Prompt, find the PID, and run 'taskkill /PID <PID> /F', or set PORT=8080 in .env."),
        ("ModuleNotFoundError: No module named 'fastapi'", "Dependencies were not installed or the virtual environment is not activated.", "Run '.venv\\Scripts\\activate' and 'pip install -r requirements.txt'."),
        ("Database locked error", "SQLite database file is opened exclusively by another viewer.", "Close external SQLite viewer tools or restart the Python server."),
        ("Login fails with 'Invalid credentials'", "Incorrect password or database seeding was interrupted.", "Use the verified demo accounts seeded on startup: admin@eknavigator.com / Admin123!.")
    ]
    for issue, cause, fix in startup_issues:
        add_callout(doc, f"Startup Issue: {issue}", f"Cause: {cause}\nFix: {fix}", icon="⚠️", bg_hex="FEF3C7")

    doc.add_page_break()

    # =========================================================================
    # PART 5 & 6: SCREENSHOT EVERY PAGE & DEMONSTRATE ALL THREE ROLES
    # =========================================================================
    add_heading_1(doc, "Part 5 & 6 — Screenshot Catalog & Complete Three-Role Walkthrough")
    add_body(doc, "This section presents all 31 genuine application screenshots captured directly from localhost:8000, organized across the three platform roles: Administrator, Knowledge Worker, and Analyst. Every single visible button, field, status label, table column, and modal is explained across 11 standardized dimensions alongside exact spoken demonstration scripts.")

    add_section_a_screenshots(doc)
    doc.add_page_break()

    add_section_b_screenshots(doc)
    doc.add_page_break()

    add_section_c_screenshots(doc)
    doc.add_page_break()

    add_section_d_screenshots(doc)
    doc.add_page_break()

    # =========================================================================
    # PART 7: EXPLAIN DOCUMENT UPLOAD IN FULL DETAIL
    # =========================================================================
    add_heading_1(doc, "Part 7 — Document Upload & Ingestion Process (18 Steps)")
    add_body(doc, "Demonstrating document ingestion proves that the platform does not merely store raw files, but performs full-text extraction, sliding-window chunking, vectorization, and knowledge graph construction.")

    upload_steps = [
        ("Step 1: Sign in as Authorized User", "Sign in with an account having 'doc_ingestion' permission (Administrator or Knowledge Worker)."),
        ("Step 2: Navigate to Documents Hub", "Click 'Document Hub' or 'Documents' in the sidebar navigation."),
        ("Step 3: Inspect Ingestion Card", "Review the upload area supporting PDF, DOCX, and TXT files up to 25 MB."),
        ("Step 4: Select Demonstration File", "Choose 'Demo_Enterprise_Security_Policy.docx' (located in data/raw/)."),
        ("Step 5: Inspect Form Fields", "Verify that Department defaults to 'All' or user department, and Clearance defaults to 'Internal'."),
        ("Step 6: Click 'Upload Document'", "Click the primary upload button. The button displays a spinning loading indicator."),
        ("Step 7: SHA-256 Duplicate Check", "The backend calculates the SHA-256 hash of the binary file and queries the database for identical existing hashes."),
        ("Step 8: Duplicate Handling", "If an identical hash is found, the server safely aborts with HTTP 409 Conflict ('Document with identical content is already indexed')."),
        ("Step 9: Text Extraction", "python-docx extracts structured paragraphs and tables; pypdf extracts text from PDFs; plain text is read with UTF-8/NFKC normalization."),
        ("Step 10: Sliding-Window Chunking", "The text is tokenized into 400-token chunks with 60-token overlap to maintain context across sentence boundaries."),
        ("Step 11: TF-IDF Vectorization", "Scikit-Learn computes sublinear TF-IDF vectors for each chunk and persists them to the hybrid vector index."),
        ("Step 12: Inverted Index Update", "BM25 keyword indices are updated with term frequencies and document lengths for lexical search."),
        ("Step 13: Entity & Relation Extraction", "Rule-based regex parsers scan chunks for entities (ExampleCorp, AES-256, Security Team) and relations (REQUIRES, OWNS)."),
        ("Step 14: Relational Graph Update", "New entity nodes and relationship edges are written to the SQLite database and graph store."),
        ("Step 15: Status Transition", "The document status transitions from 'indexing' to 'indexed' in the Document Library table."),
        ("Step 16: Document Preview Verification", "Click 'Preview' on the document row to view the extracted clean text in a modal."),
        ("Step 17: Query Verification", "Navigate to Search or Assistant and ask a question based on the newly uploaded document."),
        ("Step 18: Cascading Purge on Deletion", "Deleting a document purges its database record, raw file, all vector chunks, and associated knowledge graph edges.")
    ]
    for step_title, step_desc in upload_steps:
        add_numbered(doc, step_desc, bold_prefix=f"{step_title}: ")

    add_script_box(
        doc,
        "Sir, to demonstrate document ingestion, I will upload our sample enterprise security policy. "
        "Notice what happens behind the scenes: the system first computes a SHA-256 cryptographic hash to prevent duplicate uploads. "
        "It then extracts the text, applies a sliding-window tokenizer with 400 tokens and 60-token overlap, builds the TF-IDF vector space, "
        "extracts entity relationships, and updates the status to 'indexed'. In just a few seconds, this document is fully searchable."
    )

    doc.add_page_break()

    # =========================================================================
    # PART 8: SEARCH MODES IN-DEPTH COMPARISON
    # =========================================================================
    add_heading_1(doc, "Part 8 — Search Modes In-Depth Comparison")
    add_body(doc, "Enterprise Knowledge Navigator features three distinct retrieval modes accessible via a dropdown selector on the Search and Assistant views:")

    add_heading_2(doc, "Mode 1: Hybrid Search (Reciprocal Rank Fusion — Default)")
    add_body(doc, "Hybrid search fuses the strengths of lexical keyword matching and sparse statistical vector search. It executes both retrievers concurrently and combines candidate rankings using Reciprocal Rank Fusion (RRF):")
    add_body(doc, "RRF Score(d) = sum_{m in {semantic, keyword}} [ w_m / (k + rank_m(d)) ]", italic=True)
    add_bullet(doc, "Smoothing constant k = 60 prevents high-ranked items in one list from completely dominating.", bold_prefix="Smoothing Constant: ")
    add_bullet(doc, "Default weights: w_semantic = 0.7, w_keyword = 0.3, balancing conceptual understanding with exact terminology.", bold_prefix="Modality Weights: ")
    add_bullet(doc, "Best for general enterprise queries where both conceptual intent and exact terms are important.", bold_prefix="When to Choose: ")

    add_heading_2(doc, "Mode 2: Semantic Vector Search (TF-IDF + Cosine Similarity)")
    add_body(doc, "Semantic Vector mode projects documents and queries into a high-dimensional vocabulary space using Scikit-Learn's TfidfVectorizer with sublinear term-frequency scaling (sublinear_tf=True):")
    add_body(doc, "Cosine Similarity(u, v) = (u . v) / (||u||_2 * ||v||_2)", italic=True)
    add_bullet(doc, "Captures thematic relevance locally without external API dependencies or GPU requirements.", bold_prefix="Advantage: ")
    add_bullet(doc, "Best for natural-language questions and conceptual queries where exact words may differ.", bold_prefix="When to Choose: ")

    add_heading_2(doc, "Mode 3: Exact Keyword Search (BM25 / Frequency-Density)")
    add_body(doc, "Keyword mode matches exact query terms, acronyms, and multi-word n-gram phrases using length-normalized frequency-density scoring:")
    add_bullet(doc, "Calculates query-term frequency normalized by document chunk length.", bold_prefix="Scoring: ")
    add_bullet(doc, "Best for specific policy numbers, standard identifiers ('AES-256', 'TLS 1.2'), acronyms ('VPN', 'MFA'), and verbatim quotes.", bold_prefix="When to Choose: ")

    add_heading_2(doc, "Search Mode Comparison Matrix")
    search_headers = ["Retrieval Mode", "Algorithm & Formula", "Best Used For", "Example Query", "Expected Behavior"]
    search_rows = [
        ["Hybrid (RRF)", "RRF Fusion (k=60, 0.7/0.3 weights)", "General enterprise inquiries", "encryption requirements for data", "Returns top chunk matching both concept and exact keyword."],
        ["Semantic Vector", "TF-IDF + Cosine Similarity", "Conceptual & descriptive queries", "protecting stored information", "Finds encryption policy even without the word 'protecting'."],
        ["Exact Keyword", "BM25 / Term frequency-density", "Acronyms, codes, standard names", "AES-256", "Direct hit on Chunk #0 and Chunk #1 containing exact string."]
    ]
    create_styled_table(doc, search_headers, search_rows, col_widths=[1.2, 1.8, 1.4, 1.2, 1.2])

    doc.add_page_break()

    # =========================================================================
    # PART 9: GROUNDED AI Q&A AND SOURCE CITATIONS
    # =========================================================================
    add_heading_1(doc, "Part 9 — Grounded AI Question Answering & Citations")
    add_body(doc, "The Grounded AI Assistant is designed to eliminate hallucinations by strictly enforcing evidence-based synthesis. Below are 6 verified benchmark questions whose answers are explicitly grounded in 'Demo_Enterprise_Security_Policy.docx', plus 1 unanswerable question verifying strict heuristic abstention.")

    benchmark_qas = [
        (
            "Question 1: Data Encryption Standard at Rest",
            "What encryption standard must be used for enterprise data at rest?",
            "ExampleCorp requires sensitive enterprise data stored on company-managed systems to be encrypted at rest using AES-256.",
            "Demo_Enterprise_Security_Policy.docx",
            "Page 1 (Section 2: Data Encryption)",
            "The assistant returns the exact standard 'AES-256' with the document citation.",
            "Sir, when I ask what encryption standard must be used for enterprise data at rest, the assistant returns AES-256 and cites Demo_Enterprise_Security_Policy.docx on Page 1."
        ),
        (
            "Question 2: Network Protocol in Transit",
            "Which protocol protects data sent across networks?",
            "Data sent across networks must be protected with TLS 1.2 or a newer version.",
            "Demo_Enterprise_Security_Policy.docx",
            "Page 1 (Section 2: Data Encryption)",
            "Identifies 'TLS 1.2 or a newer version' as the mandatory transit encryption standard.",
            "Asking which protocol protects data across networks immediately retrieves TLS 1.2 or newer, supported by Section 2."
        ),
        (
            "Question 3: Key Rotation Frequency",
            "How often must production encryption keys be rotated?",
            "Production encryption keys must be rotated at least once every 90 days and immediately after suspected compromise.",
            "Demo_Enterprise_Security_Policy.docx",
            "Page 1 (Section 3: Encryption Key Management)",
            "Returns 'at least once every 90 days' and the compromise clause.",
            "For key rotation frequency, the assistant accurately retrieves the 90-day requirement from Section 3."
        ),
        (
            "Question 4: Ownership of Key Management",
            "Who is responsible for encryption-key management?",
            "The Security Team owns encryption-key management and maintains encryption requirements.",
            "Demo_Enterprise_Security_Policy.docx",
            "Page 1 (Section 3: Encryption Key Management)",
            "Identifies 'Security Team' as the responsible owner.",
            "The assistant confirms that the Security Team owns encryption-key management."
        ),
        (
            "Question 5: Remote Work Access Requirements",
            "What must an employee use to access company resources remotely?",
            "Employees working remotely must connect to internal company resources through the approved company VPN, and multi-factor authentication (MFA) is required.",
            "Demo_Enterprise_Security_Policy.docx",
            "Page 1 (Section 4: Remote Work)",
            "Returns both requirements: approved company VPN and Multi-Factor Authentication (MFA).",
            "For remote work access, the assistant identifies both the approved company VPN and mandatory Multi-Factor Authentication."
        ),
        (
            "Question 6: Incident Reporting Deadline",
            "How soon must a suspected security incident be reported?",
            "Employees must report suspected data exposure, lost company devices, phishing, or unauthorized access to the Security Team within 24 hours of discovery.",
            "Demo_Enterprise_Security_Policy.docx",
            "Page 1 (Section 5: Security Incident Reporting)",
            "Returns the explicit 24-hour deadline and reporting destination (Security Team).",
            "When asking about incident reporting, the assistant retrieves the 24-hour deadline from Section 5."
        ),
        (
            "Question 7: Unanswerable Query (Heuristic Abstention Test)",
            "What is the capital of planet Mars according to the documents?",
            "I could not find sufficient information in the indexed enterprise documents to answer this question.",
            "None (No relevant document chunks exist)",
            "N/A (Confidence: 0.0, Status: 'abstained')",
            "The system strictly refuses to hallucinate facts and outputs a clean abstention response.",
            "Notice what happens when I ask a question outside our documents, like the capital of Mars. The assistant strictly abstains rather than making up an answer, demonstrating our zero-hallucination guardrail."
        )
    ]

    for q_num, q_title, q_text, expected_ans, doc_ref, page_ref, verif, script in [
        (idx + 1, item[0], item[1], item[2], item[3], item[4], item[5], item[6])
        for idx, item in enumerate(benchmark_qas)
    ]:
        add_heading_2(doc, f"Benchmark {q_num}: {q_title}")
        add_body(doc, q_text, bold_prefix="Question: ")
        add_body(doc, expected_ans, bold_prefix="Expected Answer: ")
        add_bullet(doc, doc_ref, bold_prefix="Source Document: ")
        add_bullet(doc, page_ref, bold_prefix="Page Reference: ")
        add_bullet(doc, verif, bold_prefix="Verification: ")
        add_script_box(doc, script)
        doc.add_paragraph()

    doc.add_page_break()

    # =========================================================================
    # PART 10: GRAPHRAG AND THE KNOWLEDGE GRAPH
    # =========================================================================
    add_heading_1(doc, "Part 10 — GraphRAG & The Knowledge Graph Engine")
    add_body(doc, "Enterprise Knowledge Navigator bridges unstructured text retrieval with structured knowledge graph traversal:")

    add_heading_2(doc, "10.1 Entity and Relationship Extraction")
    add_body(doc, "During document ingestion, rule-based regular expression parsers scan extracted chunks for recognized corporate entities across five primary categories:")
    add_bullet(doc, "Organizations and departments: ExampleCorp, Security Team, IT Department.", bold_prefix="ORG: ")
    add_bullet(doc, "Named employees, directors, and officers.", bold_prefix="PERSON: ")
    add_bullet(doc, "Technologies and protocols: AES-256, TLS 1.2, VPN, MFA, SQLite, FastAPI.", bold_prefix="TECH: ")
    add_bullet(doc, "Enterprise software systems: Knowledge Navigator.", bold_prefix="PRODUCT: ")
    add_bullet(doc, "Compliance and regulatory standards: Encryption Key Management, Incident Reporting.", bold_prefix="POLICY: ")

    add_heading_2(doc, "10.2 Relational Triples in Demo Policy")
    add_body(doc, "In 'Demo_Enterprise_Security_Policy.docx', the system extracts 6 verified relational triples:")
    add_numbered(doc, "ExampleCorp --[REQUIRES]--> AES-256", bold_prefix="Triple 1: ")
    add_numbered(doc, "Data sent across networks --[PROTECTED_BY]--> TLS 1.2", bold_prefix="Triple 2: ")
    add_numbered(doc, "Security Team --[OWNS]--> Encryption-Key Management", bold_prefix="Triple 3: ")
    add_numbered(doc, "Security Team --[MAINTAINS]--> Encryption Requirements", bold_prefix="Triple 4: ")
    add_numbered(doc, "Security Team --[MANAGES]--> Encryption Keys", bold_prefix="Triple 5: ")
    add_numbered(doc, "Security Team --[COORDINATES]--> Incident Response", bold_prefix="Triple 6: ")

    add_heading_2(doc, "10.3 Interactive D3.js Force Simulation")
    add_body(doc, "The Knowledge Graph view (Screenshots B-9 and D-2) renders an interactive force-directed graph using D3.js v7:")
    add_bullet(doc, "Acts like springs pulling connected entity nodes together.", bold_prefix="d3.forceLink(): ")
    add_bullet(doc, "Applies electrostatic repulsion keeping unconnected nodes apart.", bold_prefix="d3.forceManyBody(): ")
    add_bullet(doc, "Keeps the entire network centered on the SVG canvas.", bold_prefix="d3.forceCenter(): ")

    add_heading_2(doc, "10.4 GraphRAG Relational Context Expansion")
    add_body(doc, "On the Grounded Assistant page, users can toggle the 'Enable GraphRAG Relational Expansion' checkbox (#enableGraphRAG):")
    add_bullet(doc, "The assistant retrieves only top-k text passages from indexed chunks.", bold_prefix="When GraphRAG is Disabled: ")
    add_bullet(doc, "The assistant queries the knowledge graph for 1-hop connected facts linked to the query's entities, appending a structured relational context block to the prompt.", bold_prefix="When GraphRAG is Enabled: ")

    doc.add_page_break()

    # =========================================================================
    # PART 11: EXPLAIN EVERY REMAINING FEATURE
    # =========================================================================
    add_heading_1(doc, "Part 11 — Comprehensive Remaining Feature Catalog")
    add_body(doc, "Below is an exhaustive reference for every secondary and utility feature implemented across the application:")

    features_list = [
        ("Copy Answer Button", "Copies synthesized answer and citations directly to clipboard.", "All roles", "Assistant answer card", "Click copy button; toast displays 'Copied to clipboard.'"),
        ("Save Insight Button", "Saves a Q&A exchange to personal bookmarked insights.", "All roles", "Assistant answer card", "Click save; insight appears in 'Saved Insights' view."),
        ("Download Document", "Downloads the original uploaded file from storage.", "Admin, Worker", "Document Library table", "Click download icon; browser receives binary file."),
        ("Preview Document Modal", "Opens an in-browser modal displaying raw extracted text.", "All roles", "Document Library table", "Click 'Preview' button on document row."),
        ("Delete Document Button", "Permanently deletes document and cascades chunk/graph purge.", "Admin, Document Owner", "Document Library table", "Click trash icon; confirm deletion dialog."),
        ("Filter by Status Dropdown", "Filters document catalog by status (All, Indexed, Indexing, Error).", "All roles", "Document Library toolbar", "Select status; table re-filters immediately."),
        ("Search Catalog Box", "Real-time client-side filter across filenames and departments.", "All roles", "Document Library toolbar", "Type search term; matching rows filter on keyup."),
        ("Reload List Button", "Refetches document list from API without reloading page.", "All roles", "Document Library toolbar", "Click refresh button; table updates with latest state."),
        ("Citation Link Pills", "Clickable badges showing [Filename, Page X] on answers.", "All roles", "Assistant answer cards", "Click citation pill to open source chunk preview."),
        ("Collections Workspace", "Custom project containers for organizing related documents.", "All roles", "Collections sidebar item", "Create collection; add documents; browse scoped records."),
        ("Search Audit History", "Search history tracking previous queries and timestamps.", "All roles", "Search history view", "Browse past search queries and re-run with one click."),
        ("Data Export Center", "Exports catalog records, evaluation benchmarks, and audit logs.", "Admin, Analyst", "Reports & Export sidebar", "Select CSV or JSON format; download formatted file."),
        ("Security Audit Logs", "Tamper-evident operational log recording logins and actions.", "Admin only", "Audit Logs sidebar item", "Browse immutable event logs with actor IP and timestamp."),
        ("System Health Telemetry", "Real-time storage, vector space, and database diagnostic card.", "Admin only", "System Health sidebar", "Inspect database status, storage paths, and vector stats."),
        ("Notification Center", "Real-time alerts for system events, uploads, and logins.", "All roles", "Top-right bell icon", "Click bell icon; dropdown shows unread security notifications."),
        ("Profile Settings Menu", "Manage personal credentials and password updates.", "All roles", "Top-right avatar dropdown", "Update display name, email, or change password with bcrypt."),
        ("Session Logout Button", "Terminates active session and clears JWT bearer token.", "All roles", "Top-right header / avatar", "Click 'Sign Out'; token cleared from localStorage; login mounts.")
    ]
    for name, desc, access, loc, usage in features_list:
        add_heading_2(doc, f"Feature: {name}")
        add_bullet(doc, desc, bold_prefix="Description: ")
        add_bullet(doc, access, bold_prefix="Role Access: ")
        add_bullet(doc, loc, bold_prefix="Location: ")
        add_bullet(doc, usage, bold_prefix="How to Use: ")
        doc.add_paragraph()

    doc.add_page_break()

    # =========================================================================
    # PART 12: COMPLETE LIVE DEMONSTRATION SCRIPT
    # =========================================================================
    add_heading_1(doc, "Part 12 — Complete Live Demonstration Script (31 Steps)")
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
    # PART 13: TROUBLESHOOTING AND DEMONSTRATION SAFETY
    # =========================================================================
    add_heading_1(doc, "Part 13 — Troubleshooting & Demonstration Safety Checklist")
    add_body(doc, "Review this 10-point checklist before your demonstration to guarantee zero hiccups during your presentation:")

    checklist_items = [
        "1. Server running on localhost:8000 (python run.py in terminal).",
        "2. Google Chrome / Edge open to http://127.0.0.1:8000/.",
        "3. Demo accounts tested (admin@eknavigator.com, worker@eknavigator.com, analyst@eknavigator.com).",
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

    add_heading_2(doc, "12 Emergency Troubleshooting Procedures")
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
    # PART 14: ACADEMIC VIVA VOCE EXAMINATION KIT (25 QUESTIONS & ANSWERS)
    # =========================================================================
    add_heading_1(doc, "Part 14 — Academic Viva Voce Examination Kit (25 Questions)")
    add_body(doc, "Study these 25 technical questions and model answers to defend your project confidently in front of your examination panel:")

    add_section_f_viva(doc)
    doc.add_page_break()

    # =========================================================================
    # PART 15: PROJECT LIMITATIONS AND FUTURE SCOPE
    # =========================================================================
    add_heading_1(doc, "Part 15 — Project Limitations & Realistic Future Scope")

    add_heading_2(doc, "15.1 Verified Current Implementation Limitations")
    add_bullet(doc, "In zero-key local mode, the assistant performs deterministic extractive synthesis rather than open-ended autoregressive language modeling. While eliminating hallucinations, answers are extracted fact sentences rather than conversational prose.", bold_prefix="1. Extractive vs Generative Synthesis: ")
    add_bullet(doc, "Entity and relationship extraction uses regular expressions and rule-based patterns rather than deep learning NER models (e.g., spaCy transformers). Unconventional grammatical structures may be missed.", bold_prefix="2. Rule-Based Entity Extraction: ")
    add_bullet(doc, "PDF parsing relies on digital text layers. Scanned bitmap PDFs without embedded text return HTTP 422 Unprocessable Content unless external OCR binaries (Tesseract) are installed.", bold_prefix="3. Scanned PDF Limitations: ")
    add_bullet(doc, "GraphRAG expansion currently traverses 1-hop neighbor relationships. Multi-hop path reasoning (e.g., 3-hop associative inference) is planned for future releases.", bold_prefix="4. Graph Traversal Depth: ")
    add_bullet(doc, "SQLite operates on a single file with database-level write locking, suitable for local deployment but not horizontal clustering across multiple cloud servers.", bold_prefix="5. Single-Node Relational Storage: ")

    add_heading_2(doc, "15.2 Realistic Proposed Future Roadmap")
    add_bullet(doc, "Integrate Tesseract OCR via pytesseract and pdf2image to automatically extract text from physical scanned paper documents.", bold_prefix="1. Native Optical Character Recognition: ")
    add_bullet(doc, "Incorporate lightweight local neural embedding models (e.g., sentence-transformers/all-MiniLM-L6-v2) via ONNX runtime for dense vector search alongside TF-IDF.", bold_prefix="2. Dense Neural Semantic Embeddings: ")
    add_bullet(doc, "Implement multi-hop graph neural network traversal and community summary detection based on the Microsoft GraphRAG methodology.", bold_prefix="3. Advanced Multi-Hop GraphRAG: ")
    add_bullet(doc, "Support managed PostgreSQL with pgvector for horizontal clustering and distributed enterprise multi-tenancy.", bold_prefix="4. Distributed PostgreSQL & Vector Store: ")
    add_bullet(doc, "Add parsers for Markdown (.md), Excel spreadsheets (.xlsx), and HTML intranets.", bold_prefix="5. Additional Document Formats: ")

    doc.add_page_break()

    # =========================================================================
    # PART 16: QUALITY VERIFICATION & DELIVERABLES SUMMARY
    # =========================================================================
    add_heading_1(doc, "Part 16 — Quality Verification & Deliverables Summary")
    add_body(doc, "This final section confirms that the project and demonstration manual have undergone comprehensive quality assurance:")

    add_bullet(doc, "All 67 unit and integration tests across tests/ pass with 100% success rate (python -m pytest).", bold_prefix="Pytest Suite: ")
    add_bullet(doc, "All 29 end-to-end verification checks in scripts/comprehensive_final_audit.py pass with zero errors.", bold_prefix="Comprehensive Audit: ")
    add_bullet(doc, "GitHub Actions CI pipeline is fully passing (Green) on branch main (Commit: db4c8e6).", bold_prefix="Continuous Integration: ")
    add_bullet(doc, "Zero secrets, credentials, or private databases are committed to version control.", bold_prefix="Security & Data Protection: ")
    add_bullet(doc, "All 31 screenshots embedded in this document are genuine captures from localhost:8000 with zero mockups or repeated images.", bold_prefix="Visual Evidence: ")

    add_callout(
        doc,
        "Instructions to Open and Study This Document",
        "1. Open Microsoft Word on your Windows computer.\n"
        "2. Click 'File' -> 'Open' -> 'Browse'.\n"
        "3. Navigate to: c:\\Users\\Shweta\\Desktop\\anti_gravity_workspace\\enterprise-knowledge-navigator\\Enterprise_Knowledge_Navigator_Complete_Project_Presentation_and_Demo_Guide.docx\n"
        "4. Review the speaking scripts, study the viva voce questions, and follow Part 12 during your live demonstration.",
        icon="📖",
        bg_hex="F5F3FF"
    )

    # Save to workspace root and project root
    doc.save(str(OUTPUT_DOCX_WORKSPACE))
    print(f"[SUCCESS] Saved workspace Word document: {OUTPUT_DOCX_WORKSPACE} ({OUTPUT_DOCX_WORKSPACE.stat().st_size} bytes)")

    try:
        doc.save(str(OUTPUT_DOCX_PROJECT))
        print(f"[SUCCESS] Saved project Word document: {OUTPUT_DOCX_PROJECT} ({OUTPUT_DOCX_PROJECT.stat().st_size} bytes)")
    except PermissionError:
        print(f"[NOTICE] {OUTPUT_DOCX_PROJECT.name} is currently locked by another program.")
        stage_path = BASE_DIR / "Enterprise_Knowledge_Navigator_Complete_Project_Presentation_and_Demo_Guide.staged.docx"
        doc.save(str(stage_path))
        print(f"[SUCCESS] Staged update saved to {stage_path}.")

if __name__ == "__main__":
    build_master_presentation_guide()
