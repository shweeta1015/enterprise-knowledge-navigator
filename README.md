# Enterprise Knowledge Navigator

An AI-powered enterprise knowledge management, document validation, and neural retrieval platform built with **FastAPI**, **LangGraph**, **Sentence Transformers**, **FAISS (`IndexFlatL2`)**, **Cross-Encoder Reranking**, **Google Gemini**, **SQLite**, and a **D3.js** Knowledge Graph.

---

## Table of Contents

- [1. Project Overview](#1-project-overview)
- [2. Problem Statement & Objectives](#2-problem-statement--objectives)
- [3. Key Features](#3-key-features)
- [4. System Architecture](#4-system-architecture)
- [5. Final Technology Stack](#5-final-technology-stack)
- [6. LangGraph Agents & Workflows](#6-langgraph-agents--workflows)
- [7. Neural Retrieval, GraphRAG & Gemini Generation](#7-neural-retrieval-graphrag--gemini-generation)
- [8. Role-Based Access Control & Security](#8-role-based-access-control--security)
- [9. Project Directory Structure](#9-project-directory-structure)
- [10. Installation & Environment Setup](#10-installation--environment-setup)
- [11. Running the Application & API Docs](#11-running-the-application--api-docs)
- [12. Running Tests & Quality Checks](#12-running-tests--quality-checks)
- [13. Sample Demonstration Workflow](#13-sample-demonstration-workflow)
- [14. Application Screenshots](#14-application-screenshots)
- [15. Known Limitations & Future Improvements](#15-known-limitations--future-improvements)

---

## 1. Project Overview

Enterprise Knowledge Navigator enables teams to ingest PDF, DOCX, and TXT files through an automated AI validation gate, search documents semantically using dense neural embeddings and Cross-Encoder reranking, explore connected concepts in an interactive Knowledge Graph, and obtain verified, citation-backed answers—while strictly enforcing user and document-level access permissions in the backend.

---

## 2. Problem Statement & Objectives

### Problem Statement
Institutional policies, handbooks, and technical manuals frequently live across unstructured documents where standard keyword search misses paraphrased questions, unvalidated uploads clutter repositories with blank or corrupted files, sensitive documents lack fine-grained authorization boundaries, and unconstrained LLM chatbots fabricate ungrounded answers.

### Project Objectives
1. **Prevent Invalid Ingestion**: Automatically inspect every uploaded file for format integrity, duplicates, blank pages, readability, and visual content before indexing.
2. **High-Precision Neural Retrieval**: Combine semantic bi-encoder embeddings (`all-MiniLM-L6-v2`), exact Euclidean nearest-neighbor search (`FAISS IndexFlatL2`), and pairwise `Cross-Encoder` reranking (`ms-marco-MiniLM-L-6-v2`).
3. **Verifiable Grounded Q&A**: Orchestrate query analysis, RBAC filtering, retrieval, evidence sufficiency checks, Gemini generation, and 5-point citation verification via **LangGraph**, abstaining cleanly whenever evidence is absent.
4. **Enforce Backend Security**: Guarantee that selecting a role in the UI never bypasses backend JWT authentication, RBAC permissions, or document access controls.

---

## 3. Key Features

- **LangGraph Document Validation Agent**: Magic-byte verification, SHA-256 exact & near-duplicate checks, blank-page detection, quality screening, and Gemini Vision-Language Model (VLM) inspection for image-based PDFs (no legacy OCR pipeline).
- **Neural Search Console (`reranked`, `faiss_l2`, `semantic`)**: Returns focused 1–3 sentence snippets, inferred section titles, term highlights, Euclidean L2 distance & Cross-Encoder scores, and expandable full-chunk views.
- **Grounded AI Assistant (Gemini + Extractive Fallback)**: Synthesizes concise answers grounded strictly in retrieved passages and GraphRAG relations, protected by prompt-injection detection, contradiction alerts, 5-point evidence verification, and automatic abstention.
- **RBAC-Filtered Knowledge Graph & GraphRAG**: Extracts 5 entity classes (`PERSON`, `ORG`, `TECH`, `POLICY`, `PRODUCT`) and typed relations rendered interactively via **D3.js v7**, restricted strictly to caller-authorized `document_id`s.
- **Agent Execution Activity Telemetry**: Records real LangGraph node steps, latencies, and outcomes into `agent_execution_logs` for transparent live inspection.
- **System-Level Scenario Evaluation**: Executes 10 end-to-end verification scenarios testing answer groundedness, document/page citation accuracy, abstention safety, RBAC isolation, distractor resilience, and incomplete query handling.
- **Enterprise Workspace & Governance**: Interactive login role-selection cards, role-scoped dashboards (Admin, Knowledge Worker, Analyst), user & custom role CRUD, document preview/download/collections, saved insights, search history, notifications, OTP password recovery, tamper-evident audit logs, and CSV/JSON exports.

---

## 4. System Architecture

![Overall System Architecture](docs/diagrams/arch_overall.png)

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
| - Magic-byte & format inspection     |  | - Query understanding & injection    |
| - SHA-256 & near-duplicate checks    |  | - Backend RBAC doc authorization     |
| - pypdf / docx / TXT text extraction |  | - SentenceTransformer query vector   |
| - pypdfium2 + Gemini VLM (image PDF) |  | - FAISS IndexFlatL2 + GraphRAG fetch |
| - Blank & readability screening      |  | - Cross-Encoder pairwise reranking   |
| -> ACCEPT / REJECT / MANUAL_REVIEW   |  | - 5-Point Citation Verification Gate |
+------------------+-------------------+  +------------------+-------------------+
                   |                                         |
                   +--------------------+--------------------+
                                        v
+-------------------------------------------------------------------------+
|                  Persistence & Neural Storage Layer                     |
| - SQLite (data/knowledge_navigator.db) via SQLAlchemy 2.0 ORM           |
| - FAISS IndexFlatL2 (data/vector_store/faiss_l2.index)                  |
| - Chunk & RBAC Map (data/vector_store/chunks_metadata.json)             |
| - SHA-256 Embedding Cache (data/vector_store/embeddings_cache.pkl)      |
+-------------------------------------------------------------------------+
```

Detailed diagrams and node specifications are documented in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/AI_AGENTS.md](docs/AI_AGENTS.md), and [docs/RETRIEVAL_PIPELINE.md](docs/RETRIEVAL_PIPELINE.md).

---

## 5. Final Technology Stack

| Component | Verified Implementation |
| :--- | :--- |
| **Backend & API** | Python 3.11+, FastAPI, Uvicorn, Pydantic v2 |
| **Agent Orchestration** | LangGraph (`StateGraph`), `langchain-core` |
| **Semantic Embeddings** | `sentence-transformers/all-MiniLM-L6-v2` (384-dim dense vectors, CPU) |
| **Vector Retrieval** | `faiss-cpu` (`faiss.IndexFlatL2`, explicit Euclidean L2 metric) |
| **Candidate Reranking** | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| **LLM & Multimodal VLM** | Google Gemini (`google-genai`, `gemini-flash-latest`) + deterministic extractive fallback |
| **Document Parsing & Rendering** | `pypdf`, `PyPDF2`, `python-docx`, `pypdfium2`, `Pillow` |
| **Database & Persistence** | SQLite, SQLAlchemy 2.0 ORM, JSON/Pickle vector metadata store |
| **Clustering Analytics** | `scikit-learn` KMeans over Sentence Transformer embeddings (`/api/v1/ml/cluster`) |
| **Authentication & Security** | `PyJWT`, `python-jose[cryptography]`, `passlib[bcrypt]`, RBAC guards |
| **Frontend** | HTML5, CSS3, Vanilla ES6+ JS, D3.js v7 |
| **Testing & DevOps** | `pytest`, `pytest-asyncio`, `reportlab`, GitHub Actions, Docker, Nginx, Caddy |

See [docs/TECH_STACK.md](docs/TECH_STACK.md) for package roles.

---

## 6. LangGraph Agents & Workflows

### Agent 1: Document Validation Workflow (`backend/app/agents/document_validation_agent.py`)
1. `file_inspection` — Validates `.pdf` / `.docx` / `.txt` extension, 25 MB size bound, and binary headers (`%PDF-`, ZIP/OOXML structure). Rejects corrupted or unsupported files immediately.
2. `duplicate_check` — Computes SHA-256 digest and rejects exact duplicate files.
3. `content_extraction` — Extracts page-level text via `pypdf` / `PyPDF2` / `python-docx` / UTF-8 decoder.
4. `vlm_visual_analysis` *(conditional)* — Triggered when a PDF lacks embedded text. Renders pages with `pypdfium2` + `Pillow` for ink-density blank detection, then invokes Gemini multimodal VLM (`gemini-flash-latest`) if `GEMINI_API_KEY` is present (no traditional OCR). Non-blank image PDFs route safely to `MANUAL_REVIEW` when VLM is unconfigured or unavailable.
5. `quality_analysis` — Rejects blank, symbol-only, repeated-character, or headings-only files; routes partial/uncertain extractions to `MANUAL_REVIEW`.
6. `finalize_decision` — Outputs `ACCEPT`, `REJECT`, or `MANUAL_REVIEW` and logs sanitized execution steps. Rejected uploads never enter SQLite, `faiss_l2.index`, or the Knowledge Graph, and failed indexing cleans up staged/raw files atomically.

![Validation & Indexing Pipeline](docs/diagrams/pipeline_ingest.png)

### Agent 2: Retrieval & Answer Workflow (`backend/app/agents/retrieval_answer_agent.py`)
1. `understand_question` — Extracts keywords/intent, blocks prompt injection attempts (`REFUSED`), and catches incomplete single-word queries (`abstained`).
2. `verify_permissions` — Resolves caller role and allowed `document_id`s from SQLite ACLs.
3. `embed_query` — Encodes the query with `all-MiniLM-L6-v2` (explicit failure -> safe abstention; never silently falls back to legacy keyword search).
4. `faiss_l2_retrieve` — Searches `faiss.IndexFlatL2` filtered strictly to authorized `document_id`s and gathers GraphRAG relations when enabled.
5. `cross_encoder_rerank` — Scores candidate `(query, passage)` pairs with `ms-marco-MiniLM-L-6-v2` and detects conflicting numbers across sources.
6. `check_evidence_sufficiency` — Routes empty or off-topic candidate sets to `abstain_response` (allowing 1 conditional retry on initial shortfall).
7. `generate_answer` — Calls Gemini (`gemini-flash-latest`) or deterministic grounded extractive synthesis (`rag_assistant.py`).
8. `verify_citations` — Runs a 5-point gate: passage relevance, claim support rate, zero unsupported facts, SQLite chunk/page citation verification, and RBAC provenance validation.

![LangGraph Neural Retrieval & Citation Gate](docs/diagrams/flow_search_rag.png)

---

## 7. Neural Retrieval, GraphRAG & Gemini Generation

- **Document Extraction**: Extracts clean page-numbered segments from PDF, DOCX, and TXT files (`document_processor.py`) and builds overlapping chunks (`400` tokens, `60`-token overlap).
- **Sentence Transformer Embeddings**: Encodes chunks into 384-dimensional unnormalized `float32` vectors and caches them in `embeddings_cache.pkl` by SHA-256 `content_hash`, skipping redundant encodings across restarts, uploads, and deletions.
- **FAISS L2 Retrieval**: Uses `faiss.IndexFlatL2` (`faiss.METRIC_L2`) to compute exact Euclidean distance ($\|q - d\|_2^2$) over authorized chunk vectors.
- **Cross-Encoder Reranking**: Reranks the top `max(top_k * 4, 20)` FAISS L2 candidates with `cross-encoder/ms-marco-MiniLM-L-6-v2` so distinct policy rules (e.g., sick leave vs. annual leave) stay cleanly separated.
- **GraphRAG Integration**: `knowledge_graph.py` constructs entity-relation subgraphs from validated documents and expands Q&A context only with authorized `document_id` edges.
- **Gemini Answer Generation**: Sends structured grounding instructions (`temperature=0.05`, JSON schema output) via `google-genai` and re-validates every claim in the returned response against retrieved evidence before displaying citations.

---

## 8. Role-Based Access Control & Security

### Role Capabilities & Backend Enforcement
| Role | Access Scope |
| :--- | :--- |
| **Administrator** | User & custom role provisioning, audit logs, system health, uploads/deletions, validation overrides, Knowledge Graph, evaluations, exports, and authorized documents |
| **Knowledge Worker** | Validated document uploads & deletions, neural search, Ask AI, collections, and saved insights/history on permitted documents (blocked from Knowledge Graph, Evaluation, Exports, and Admin endpoints) |
| **Analyst** | Neural search, interactive Knowledge Graph & GraphRAG exploration, 10-scenario evaluation suite, and document/evaluation CSV/JSON exports on permitted documents (blocked from uploads, deletions, Audit Logs, and Admin endpoints) |

### Security Controls
- **Zero-Trust Backend Auth**: Selecting a role card on `/login` sets UI context and passes an optional `preferred_role` hint without hardcoding or clearing entered credentials; actual role and permissions are resolved strictly from signed Bearer JWTs and SQLite user/role records, and every capability-gated endpoint checks role permissions in the backend.
- **Document ACL Isolation**: Documents store `owner_id`, `access_level` (`public`, `internal`, `confidential`, `restricted`), and `allowed_roles`. Access checks are enforced across Search, Ask AI, GraphRAG, Previews, Downloads, Deletions, Collections, Saved Answers, History, Agent Activity logs, and Exports.
- **Input & Secret Hygiene**: Magic-byte + extension checks, 25 MB upload caps, filename sanitization, salted `bcrypt` hashes, OTP brute-force limits, prompt-injection defense, and `.gitignore` exclusion of `.env` and `*.db`.

---

## 9. Project Directory Structure

```text
enterprise-knowledge-navigator/
├── .github/
│   └── workflows/
│       └── ci.yml                          # GitHub Actions CI & conditional deploy hook
├── backend/
│   └── app/
│       ├── agents/                         # Document Validation & Retrieval/Answer LangGraph agents
│       ├── api/v1/                         # FastAPI route handlers (auth, navigator, workspace, ml, health)
│       ├── core/                           # Config settings, SQLite DB & migrations, logging, JWT/RBAC
│       ├── models/                         # SQLAlchemy ORM models
│       ├── schemas/                        # Pydantic request/response schemas
│       └── services/                       # FAISS L2, Cross-Encoder, Gemini QA/VLM, GraphRAG, Eval
├── frontend/
│   ├── index.html                          # Single-page UI layout
│   ├── style.css                           # Light theme design system & role cards
│   └── app.js                              # Client router, views & D3.js Knowledge Graph
├── tests/                                  # 91 automated pytest tests across 13 suites
├── docs/
│   ├── ARCHITECTURE.md                     # Detailed system, agent & retrieval architecture
│   ├── AI_AGENTS.md                        # LangGraph Validation & Retrieval agent specs
│   ├── RETRIEVAL_PIPELINE.md               # Sentence Transformer, FAISS L2 & Cross-Encoder guide
│   ├── TECH_STACK.md                       # Verified component breakdown
│   ├── SETUP_GUIDE.md                      # Installation, config & execution guide
│   ├── diagrams/                           # Architectural & pipeline PNG diagrams
│   ├── project-materials/                  # Final College Report (.docx), Presentation (.pptx) & Demo Guide (.docx)
│   └── screenshots/                        # Application UI captures across roles
├── data/
│   ├── sample_documents/                   # Canonical Northstar PDF handbook & Demo Q&A guide
│   └── ... (.gitkeep)                      # Runtime raw, processed, vector_store & graph_store dirs
├── scripts/                                # Verification, CI audit, diagram & setup scripts
├── deploy/                                 # Nginx & Caddy reverse-proxy configs
├── .env.example                            # Safe environment variable template
├── .gitignore
├── CHANGELOG.md
├── Dockerfile
├── LICENSE
├── docker-compose.yml
├── pytest.ini
├── render.yaml
├── requirements.txt
└── run.py
```

---

## 10. Installation & Environment Setup

### 1. Clone & Install
```bash
git clone https://github.com/shweeta1015/enterprise-knowledge-navigator.git
cd enterprise-knowledge-navigator
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Configure `.env`
```bash
cp .env.example .env
```

| Variable | Description | Default |
| :--- | :--- | :--- |
| `SECRET_KEY` | JWT signing secret (`>= 32` chars in production) | Required |
| `ENVIRONMENT` | `development`, `test`, or `production` | `development` |
| `ENABLE_DEMO_ACCOUNTS` | Seeds demo Admin/Worker/Analyst users in dev/test | `true` |
| `EMBEDDING_MODEL` | Sentence Transformer model ID or local path | `sentence-transformers/all-MiniLM-L6-v2` |
| `RERANKER_MODEL` | Cross-Encoder model ID or local path | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| `FAISS_METRIC` | FAISS vector distance metric | `L2` |
| `LLM_PROVIDER` / `LLM_MODEL` | Gemini provider & active model | `gemini` / `gemini-flash-latest` |
| `VLM_PROVIDER` / `VLM_MODEL` | Multimodal VLM provider & model | `gemini` / `gemini-flash-latest` |
| `GEMINI_API_KEY` | Optional Google AI Studio key for Gemini QA & VLM inspection | `""` |

---

## 11. Running the Application & API Docs

### Backend & Frontend Together (Recommended)
FastAPI automatically mounts and serves the `frontend/` SPA, so starting the backend serves the complete application:
```bash
python run.py
```
Or directly with Uvicorn:
```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
- **Frontend Web UI**: `http://127.0.0.1:8000/` (Login page: `http://127.0.0.1:8000/login`)
- **Swagger UI (API Docs)**: `http://127.0.0.1:8000/docs`
- **ReDoc**: `http://127.0.0.1:8000/redoc`
- **Health Check**: `http://127.0.0.1:8000/api/v1/health`

### Standalone Static Frontend (Optional Dev Preview)
If serving `frontend/` separately on port `8080`, keep the FastAPI backend running on port `8000` (configured in `CORS_ORIGINS`):
```bash
python -m http.server 8080 --directory frontend
```

### Docker Compose
```bash
cp .env.example .env
docker compose up --build
```

### API Documentation Endpoints
Interactive OpenAPI documentation is served automatically at `/docs` (Swagger UI) and `/redoc` (ReDoc):
- **Auth & Governance (`/api/v1/auth`)**: `/login`, `/register`, `/me`, `/my-permissions`, `/users`, `/users/provision`, `/admin/roles`, `/admin/audit-logs`, `/admin/system-health`, OTP password recovery (`/forgot-password/*`).
- **Validation, Search, Q&A & Graph (`/api/v1/navigator`)**: `/documents/validate`, `/documents/confirm-upload`, `/documents/upload`, `/documents`, `/documents/{id}/preview|download|reprocess`, `/search`, `/ask`, `/graph`, `/agents/activity`, `/evaluate/scenarios`, `/evaluate/history`, `/dashboard/metrics`.
- **Workspace & Exports (`/api/v1/workspace`)**: `/collections`, `/saved-answers`, `/search-history`, `/notifications`, `/profile/*`, `/reports/export/documents|evaluations|audit-logs`.
- **ML Diagnostics (`/api/v1/ml`) & Health (`/api/v1/health`)**: `/ml/similarity`, `/ml/cluster`, `/health`, `/system/info`, `/ping`.

---

## 12. Running Tests & Quality Checks

```bash
# Complete automated test suite (91 tests)
python -m pytest tests -v --tb=short

# End-to-end API, RBAC, search & database audit (29 checks)
python scripts/comprehensive_final_audit.py

# Frontend JavaScript syntax validation
node --check frontend/app.js
```

---

## 13. Sample Demonstration Workflow

Canonical sample files are located in [data/sample_documents/](data/sample_documents/):
- [Northstar_Employee_Policy_Handbook.pdf](data/sample_documents/Northstar_Employee_Policy_Handbook.pdf)
- [Demo_Questions_and_Expected_Answers.docx](data/sample_documents/Demo_Questions_and_Expected_Answers.docx)

Academic reports and presentation decks are stored in [docs/project-materials/](docs/project-materials/):
- [Enterprise_Knowledge_Navigator_College_Project_Report.docx](docs/project-materials/Enterprise_Knowledge_Navigator_College_Project_Report.docx)
- [Enterprise_Knowledge_Navigator_Presentation.pptx](docs/project-materials/Enterprise_Knowledge_Navigator_Presentation.pptx)
- [Enterprise_Knowledge_Navigator_Complete_Project_Presentation_and_Demo_Guide.docx](docs/project-materials/Enterprise_Knowledge_Navigator_Complete_Project_Presentation_and_Demo_Guide.docx)

**Demo Credentials** *(when `ENABLE_DEMO_ACCOUNTS=true`)*:
- **Administrator**: `admin@eknavigator.com` / `Admin@123456`
- **Knowledge Worker**: `worker@eknavigator.com` / `Worker@123456`
- **Analyst**: `analyst@eknavigator.com` / `Analyst@123456`

**Live Evaluation Steps**:
1. Open `/login`, select a role card, and sign in.
2. Upload `Northstar_Employee_Policy_Handbook.pdf` via **Validate Document** → **Confirm Upload**, and test rejecting a blank/empty file.
3. Ask *"How many sick leave days are provided per year?"* → returns **10 paid sick leave days** with verified page citation.
4. Ask *"What is the company's annual revenue?"* → returns safe abstention without fabrication.

---

## 14. Application Screenshots

| Interactive Login Role Cards | Administrator Dashboard |
| :---: | :---: |
| ![Login Role Cards](docs/screenshots/02_login_portal.png) | ![Admin Dashboard](docs/screenshots/admin_01_dashboard.png) |

| Neural Search & Reranking | Grounded AI Assistant & Citations |
| :---: | :---: |
| ![Neural Search](docs/screenshots/admin_04_hybrid_search.png) | ![Ask AI Citations](docs/screenshots/admin_05_grounded_assistant.png) |

| Interactive Knowledge Graph | Analyst Scenario Evaluation |
| :---: | :---: |
| ![Knowledge Graph](docs/screenshots/admin_09_knowledge_graph.png) | ![Scenario Evaluation](docs/screenshots/analyst_03_evaluation.png) |

---

## 15. Known Limitations & Future Improvements

### Known Limitations
- **First-Run Model Download**: `sentence-transformers/all-MiniLM-L6-v2` (~90 MB) and `cross-encoder/ms-marco-MiniLM-L-6-v2` (~80 MB) require internet access on first run unless pre-cached in the local HuggingFace cache or pointed to local directories via `EMBEDDING_MODEL` / `RERANKER_MODEL`.
- **CPU Inference Latency**: Cross-Encoder reranking on CPU typically takes ~0.5–2.5 seconds depending on candidate count and hardware; candidate pools are bounded (`max(top_k * 4, 20)`) to keep latency responsive.
- **Image PDFs without `GEMINI_API_KEY`**: Without a configured Google AI Studio key, non-blank image-based PDFs are safely sent to `MANUAL_REVIEW` rather than bypassed.
- **Single-Host Storage**: Default SQLite and local `faiss_l2.index` file persistence targets single-node pilot/local deployments.

### Future Improvements
- PostgreSQL + pgvector or dedicated FAISS/Qdrant service for multi-worker horizontal scaling.
- Document version history and diff comparison across policy revisions.
- Streaming token responses over Server-Sent Events (SSE) in Ask AI.
- Automated scheduled email/webhook alerts for audit anomalies and expiring manual reviews.
