# Enterprise Knowledge Navigator

An AI-powered enterprise knowledge management and retrieval system featuring LangGraph-orchestrated document validation, semantic FAISS L2 vector search, Cross-Encoder reranking, grounded RAG/GraphRAG question answering with citation verification, and role-based access control.

---

## Table of Contents

- [1. Problem Statement & Objectives](#1-problem-statement--objectives)
- [2. Key Features](#2-key-features)
- [3. System Architecture](#3-system-architecture)
- [4. Technology Stack](#4-technology-stack)
- [5. Agentic Workflows & Pipelines](#5-agentic-workflows--pipelines)
- [6. Retrieval Architecture](#6-retrieval-architecture)
- [7. Role-Based Access Control (RBAC)](#7-role-based-access-control-rbac)
- [8. Project Folder Structure](#8-project-folder-structure)
- [9. Installation & Environment Setup](#9-installation--environment-setup)
- [10. Running the Application & Tests](#10-running-the-application--tests)
- [11. Sample Demonstration Guide](#11-sample-demonstration-guide)
- [12. Application Screenshots](#12-application-screenshots)
- [13. Known Implementation Limitations](#13-known-implementation-limitations)

---

## 1. Problem Statement & Objectives

### Problem Statement
Organizations store critical operational knowledge across scattered PDF, DOCX, and TXT files. Traditional file search relies on rigid keyword matching that fails on paraphrased questions, accepts invalid or blank uploads without quality gates, exposes sensitive documents without granular access enforcement, and often allows generative AI tools to hallucinate answers without verifiable citations.

### Project Objectives
- **Automated Quality Gate**: Inspect uploaded PDF, DOCX, and TXT documents for format integrity, blank pages, duplicates, readability, and visual content before indexing.
- **Semantic Precision Retrieval**: Replace sparse lexical heuristics with dense semantic embeddings (`Sentence Transformers`), exact Euclidean nearest-neighbor indexing (`FAISS IndexFlatL2`), and pairwise `Cross-Encoder` reranking.
- **Grounded, Citation-Verified Q&A**: Enforce multi-step evidence sufficiency checks, verifiable database-backed source citations, and strict abstention when answers are absent from authorized documents.
- **Zero-Trust RBAC**: Isolate document access, semantic retrieval, Knowledge Graph exploration, saved insights, and exports across **Admin**, **Knowledge Worker**, and **Analyst** roles.

---

## 2. Key Features

- **Two-Stage Validated Document Ingestion**: Format & magic-byte validation, SHA-256 exact & near-duplicate detection, blank/readability analysis, and optional Gemini multimodal VLM inspection for scanned/image-only PDFs (`ACCEPT`, `REJECT`, or `MANUAL_REVIEW`).
- **Neural Semantic Search & Cross-Encoder Reranking**: Three retrieval modes (`reranked`, `faiss_l2`, `semantic`) with extracted 1–3 sentence focused passages, term highlighting, L2/logit transparency, and expandable full chunks.
- **Grounded AI Assistant (RAG + GraphRAG)**: LangGraph-coordinated question answering using Google Gemini (`google-genai`) or deterministic extractive synthesis, backed by a 5-point citation verification gate and strict out-of-domain abstention.
- **Interactive D3.js Knowledge Graph**: Extracts typed entities (`PERSON`, `ORG`, `TECH`, `POLICY`, `PRODUCT`) and relationships (`MANAGES`, `DEVELOPS`, `OPERATES_IN`, `GOVERNS`, `INTEGRATES_WITH`) filtered by caller document permissions.
- **Agent Execution Telemetry**: Persists sanitized LangGraph node traces, latencies, and outcomes to SQLite (`agent_execution_logs`) for live inspection in **Agent Activity**.
- **Scenario-Based Evaluation**: Runs practical end-to-end verification scenarios covering grounded answers, citations, abstention, RBAC isolation, distractors, and incomplete queries.
- **Workspace & Governance**: Collections, saved Q&A bookmarks, search history, user & custom role management, tamper-evident audit logs, notifications, and CSV/JSON exports.

---

## 3. System Architecture

```text
+-------------------------------------------------------------------------+
|               Web Client (HTML5, CSS3, Vanilla JS, D3.js)               |
+------------------------------------+------------------------------------+
                                     | REST + JWT Bearer Auth
                                     v
+-------------------------------------------------------------------------+
|                    FastAPI Application (backend/app/)                   |
|   /api/v1/auth  |  /api/v1/navigator  |  /api/v1/workspace  |  /health  |
+------------------+-----------------------------------+------------------+
                   |                                   |
                   v                                   v
+--------------------------------------+  +--------------------------------------+
| Agent 1: Document Validation Agent   |  | Agent 2: Retrieval & Answer Agent    |
| (LangGraph StateGraph)               |  | (LangGraph StateGraph)               |
| - Magic-byte & structure verification|  | - Question & injection screening     |
| - SHA-256 & near-duplicate checks    |  | - Backend RBAC doc authorization     |
| - Native PDF/DOCX/TXT extraction     |  | - SentenceTransformer query vector   |
| - Gemini VLM image-PDF analysis      |  | - FAISS IndexFlatL2 + GraphRAG fetch |
| - Readability & quality classification| | - Cross-Encoder pairwise reranking   |
| -> ACCEPT / REJECT / MANUAL_REVIEW   |  | - 5-Point Citation Verification Gate |
+------------------+-------------------+  +------------------+-------------------+
                   |                                         |
                   +--------------------+--------------------+
                                        v
+-------------------------------------------------------------------------+
|                  Persistence & Neural Storage Layer                     |
| - SQLite (data/knowledge_navigator.db) via SQLAlchemy 2.0 ORM           |
| - FAISS IndexFlatL2 (data/vector_store/faiss_l2.index)                  |
| - Chunk Metadata Map (data/vector_store/chunks_metadata.json)           |
| - SHA-256 Embedding Cache (data/vector_store/embeddings_cache.pkl)      |
+-------------------------------------------------------------------------+
```

For full mathematical and workflow specifications, see [docs/architecture/ARCHITECTURE_AND_RETRIEVAL.md](docs/architecture/ARCHITECTURE_AND_RETRIEVAL.md).

---

## 4. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend API** | Python 3.11+, FastAPI, Uvicorn, Pydantic v2 |
| **Agent Orchestration** | LangGraph (`StateGraph`), `langchain-core` |
| **Semantic Embeddings** | `sentence-transformers/all-MiniLM-L6-v2` (384-dim dense vectors) |
| **Vector Index** | `faiss-cpu` (`faiss.IndexFlatL2`, explicit Euclidean L2 metric) |
| **Neural Reranker** | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| **LLM / VLM & ML** | Google Gemini (`google-genai` `gemini-2.5-flash`), deterministic extractive fallback, scikit-learn KMeans clustering |
| **Document Parsing** | `pypdf`, `PyPDF2`, `python-docx`, `pypdfium2`, `Pillow` |
| **Database & Persistence** | SQLite, SQLAlchemy 2.0 ORM, JSON/Pickle vector metadata caches |
| **Security & Auth** | `PyJWT`, `python-jose`, `passlib` / `bcrypt`, RBAC dependencies |
| **Frontend** | Semantic HTML5, CSS3, Vanilla ES6+ JavaScript, D3.js v7 |
| **Testing & CI** | `pytest`, `pytest-asyncio`, `reportlab`, GitHub Actions, Docker |

---

## 5. Agentic Workflows & Pipelines

### End-to-End Ingestion & Query Flow
1. **Upload Selection & Validation**: An authorized user selects a PDF, DOCX, or TXT file and triggers `/api/v1/navigator/documents/validate`.
2. **Agent 1 — Document Validation Agent (`backend/app/agents/document_validation_agent.py`)**:
   - Nodes: `file_inspection` → `duplicate_check` → `content_extraction` → (conditional `vlm_visual_analysis` for image-only/low-text PDFs) → `quality_analysis` → `finalize_decision`.
   - Blocks empty, corrupted, unsupported, gibberish, or exact duplicate files before they enter the repository or vector index.
3. **Commit & Indexing**: Only `ACCEPT` documents (or admin-approved `MANUAL_REVIEW` uploads) proceed via `/confirm-upload` into chunking, embedding generation, FAISS L2 indexing, and Knowledge Graph extraction.
4. **Agent 2 — Retrieval & Answer Agent (`backend/app/agents/retrieval_answer_agent.py`)**:
   - Nodes: `understand_question` → `verify_permissions` → `embed_query` → `faiss_l2_retrieve` → `cross_encoder_rerank` → `check_evidence_sufficiency` → `generate_answer` → `verify_citations` → `finalize_response` (or `abstain_response`).
   - Enforces one conditional retrieval retry on weak initial verification and strictly refuses unsupported answers or prompt-injection attempts.

---

## 6. Retrieval Architecture

Sparse lexical search (`TF-IDF`, `BM25`) and cosine similarity have been completely removed from active retrieval in favor of a two-stage neural pipeline engineered for CPU environments:

1. **Sentence Transformer Embeddings (`all-MiniLM-L6-v2`)**: Converts chunks and user questions into 384-dimensional unnormalized dense vectors, cached by SHA-256 `content_hash` in `embeddings_cache.pkl`.
2. **FAISS `IndexFlatL2` (`Euclidean / L2 Distance`)**: Indexes unnormalized `float32` chunk vectors using `faiss.METRIC_L2` (`\|q - d\|_2^2`) and pre-filters candidate indices against caller-authorized `document_id`s.
3. **Cross-Encoder Reranking (`ms-marco-MiniLM-L-6-v2`)**: Jointly attends over `(query, candidate_chunk)` pairs from FAISS L2 (`max(top_k * 4, 20)`) to separate closely related clauses (such as *annual leave* vs. *sick leave*).
4. **Explicit Failure Guard**: Missing or uncached embedding/reranker models raise explicit `503 Service Unavailable` / agent abstention errors rather than silently falling back to outdated keyword hacks.

---

## 7. Role-Based Access Control (RBAC)

Backend authorization is enforced at both route-guard and `document_id` query levels across all built-in and custom roles:

| Role | Default Permissions |
| :--- | :--- |
| **Admin** | Full platform governance, user & custom role management, audit logs, system health, uploads/deletions, all authorized documents |
| **Knowledge Worker** | Document search, Ask AI, Knowledge Graph exploration, collections, saved insights; isolated from restricted/unauthorized documents |
| **Analyst** | Search, Ask AI, Knowledge Graph/GraphRAG exploration, scenario evaluation, and analytics exports across authorized documents |

Document access levels (`public`, `internal`, `confidential`, `restricted`) are enforced consistently across search results, Ask AI evidence selection, GraphRAG edges, previews, downloads, saved answers, and exports.

---

## 8. Project Folder Structure

```text
enterprise-knowledge-navigator/
├── .github/
│   └── workflows/
│       └── ci.yml                          # GitHub Actions CI & conditional deploy hook
├── backend/
│   └── app/
│       ├── agents/                         # LangGraph validation & retrieval agents
│       ├── api/v1/                         # Auth, Navigator, Workspace, ML & Health APIs
│       ├── core/                           # Config, SQLite DB setup, logging, JWT/RBAC
│       ├── models/                         # SQLAlchemy ORM schemas
│       ├── schemas/                        # Pydantic request/response contracts
│       └── services/                       # FAISS L2, Cross-Encoder, Gemini QA/VLM, GraphRAG
├── frontend/
│   ├── index.html                          # Single-page UI layout
│   ├── style.css                           # Light enterprise visual design system
│   └── app.js                              # Client router, views & D3.js Knowledge Graph
├── tests/                                  # Pytest regression, security, RBAC & neural suites
├── docs/
│   ├── architecture/
│   │   └── ARCHITECTURE_AND_RETRIEVAL.md   # Deep architecture & LangGraph specifications
│   ├── diagrams/                           # Architecture, pipeline & workflow PNG diagrams
│   ├── project-materials/                  # Final College Report (.docx), Presentation (.pptx) & Demo Guide (.docx)
│   └── screenshots/                        # Verified UI captures across all 3 roles
├── data/
│   └── sample_documents/                   # Northstar HR/IT Handbook (.pdf/.docx) & Demo Q&A Guide
├── scripts/                                # Audit, verification, diagram & document utilities
├── deploy/                                 # Reverse-proxy templates (nginx.conf, Caddyfile)
├── .env.example                            # Template for environment variables
├── .gitignore                              # Excludes .env secrets, SQLite DBs, logs & local caches
├── CHANGELOG.md
├── Dockerfile
├── LICENSE
├── docker-compose.yml
├── pytest.ini
├── requirements.txt
└── run.py                                  # Local Uvicorn server launcher
```

---

## 9. Installation & Environment Setup

### Prerequisites
- Python 3.11+
- Node.js (optional, used only for `node --check frontend/app.js` syntax validation)

### Install Dependencies
```bash
git clone https://github.com/shweeta1015/enterprise-knowledge-navigator.git
cd enterprise-knowledge-navigator
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Environment Configuration
Copy `.env.example` to `.env` (never commit `.env` or API keys):

| Variable | Description | Default |
| :--- | :--- | :--- |
| `SECRET_KEY` | JWT signing secret (min 32 chars in production) | Required |
| `ENVIRONMENT` | `development`, `test`, or `production` | `development` |
| `ENABLE_DEMO_ACCOUNTS` | Seeds demo Admin/Worker/Analyst accounts in dev/test | `true` |
| `EMBEDDING_MODEL` | Sentence Transformer model ID or local directory | `sentence-transformers/all-MiniLM-L6-v2` |
| `RERANKER_MODEL` | Cross-Encoder model ID or local directory | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| `FAISS_METRIC` | Vector index distance metric | `L2` |
| `LLM_PROVIDER` / `LLM_MODEL` | Cloud LLM provider & model for grounded QA | `gemini` / `gemini-2.5-flash` |
| `GEMINI_API_KEY` | Optional Google AI Studio API key (enables Gemini QA & VLM inspection; without it, deterministic synthesis runs and image PDFs go to `MANUAL_REVIEW`) | `""` |

---

## 10. Running the Application & Tests

### Start Locally
```bash
python run.py
```
- **Web Interface**: `http://127.0.0.1:8000/`
- **Interactive API Docs**: `http://127.0.0.1:8000/docs`
- **Health Check**: `http://127.0.0.1:8000/api/v1/health`

### Run via Docker Compose
```bash
cp .env.example .env
docker compose up --build
```

### Run Tests & Quality Checks
```bash
# Automated pytest regression & agent suite (90 tests)
python -m pytest tests -v --tb=short

# End-to-end FastAPI integration & database integrity audit (29 checks)
python scripts/comprehensive_final_audit.py

# Frontend JavaScript syntax check
node --check frontend/app.js
```

---

## 11. Sample Demonstration Guide

Ready-to-use demonstration assets are stored in [data/sample_documents/](data/sample_documents/):
- **Sample Policy Document**: [Northstar_Employee_Policy_Handbook.pdf](data/sample_documents/Northstar_Employee_Policy_Handbook.pdf) (also editable `.docx`)
- **Evaluator Q&A Script**: [Demo_Questions_and_Expected_Answers.docx](data/sample_documents/Demo_Questions_and_Expected_Answers.docx)

**Demo Accounts** (enabled when `ENABLE_DEMO_ACCOUNTS=true`):
- **Admin**: `admin@eknavigator.com` / `Admin@123456`
- **Knowledge Worker**: `worker@eknavigator.com` / `Worker@123456`
- **Analyst**: `analyst@eknavigator.com` / `Analyst@123456`

**Live Verification Flow**:
1. Sign in as **Admin**, upload `Northstar_Employee_Policy_Handbook.pdf` via **Validate Document** → **Confirm Upload**.
2. Query *"How many sick leave days are provided per year?"* → returns **10 paid sick leave days per calendar year** with `Northstar_Employee_Policy_Handbook.pdf` citation.
3. Query *"What is the company's annual revenue?"* (absent from the handbook) → the agent triggers strict abstention rather than inventing figures.

---

## 12. Application Screenshots

| Landing Portal | Administrator Dashboard |
| :---: | :---: |
| ![Landing Page](docs/screenshots/01_landing_hero.png) | ![Admin Dashboard](docs/screenshots/admin_01_dashboard.png) |

| Neural Search & Reranking | Grounded AI Assistant & Citations |
| :---: | :---: |
| ![Neural Search](docs/screenshots/admin_04_hybrid_search.png) | ![Ask AI Citations](docs/screenshots/admin_05_grounded_assistant.png) |

| Interactive Knowledge Graph | Analyst Scenario Evaluation |
| :---: | :---: |
| ![Knowledge Graph](docs/screenshots/admin_09_knowledge_graph.png) | ![Scenario Evaluation](docs/screenshots/analyst_03_evaluation.png) |

---

## 13. Known Implementation Limitations

- **First-Run Model Download**: `sentence-transformers/all-MiniLM-L6-v2` (~90 MB) and `cross-encoder/ms-marco-MiniLM-L-6-v2` (~80 MB) require network access on first execution unless pre-cached locally or configured via local paths in `EMBEDDING_MODEL` / `RERANKER_MODEL`.
- **CPU Inference Latency**: Cross-Encoder reranking typically runs in ~0.5–2.5 seconds on standard CPUs; candidate sets are bounded (`max(top_k * 4, 20)`) to keep response times responsive.
- **Visual PDF Inspection without `GEMINI_API_KEY`**: Without a valid `GEMINI_API_KEY`, non-blank image-based PDFs are safely routed to `MANUAL_REVIEW` instead of bypassing validation.
- **Single-Node Storage**: Default SQLite + local `faiss_l2.index` file persistence is designed for single-host academic/pilot deployments; multi-worker horizontal scaling would require migrating `DATABASE_URL` to PostgreSQL and deploying a shared vector index service.
