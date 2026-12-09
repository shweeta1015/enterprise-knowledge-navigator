# Enterprise Knowledge Navigator
**LangGraph-Orchestrated Semantic Retrieval, Multi-Agent Document Validation, GraphRAG & Institutional Intelligence Platform**

Enterprise Knowledge Navigator is an agent-based organizational knowledge management platform built with **FastAPI**, **LangGraph**, **Vision-Language Models (VLM)**, **Hybrid Search (BM25 + Dense Vectors + RRF)**, **SQLite**, and an interactive **D3.js Knowledge Graph**.

---

## Table of Contents

- [1. Overview & Upgraded Architecture](#1-overview--upgraded-architecture)
- [2. LangGraph Agentic Workflows](#2-langgraph-agentic-workflows)
- [3. Agent 1 – Document Validation Agent & VLM Inspection](#3-agent-1--document-validation-agent--vlm-inspection)
- [4. Agent 2 – Retrieval and Answer Agent & Evidence Verification](#4-agent-2--retrieval-and-answer-agent--evidence-verification)
- [5. Search, Knowledge Graph & GraphRAG](#5-search-knowledge-graph--graphrag)
- [6. Role-Based Access Control (RBAC)](#6-role-based-access-control-rbac)
- [7. Scenario-Based Evaluation](#7-scenario-based-evaluation)
- [8. Database Schema & Safe Migrations](#8-database-schema--safe-migrations)
- [9. Environment Variables & API Key Configuration](#9-environment-variables--api-key-configuration)
- [10. Installation, Running & Testing](#10-installation-running--testing)
- [11. Known Limitations](#11-known-limitations)

---

## 1. Overview & Upgraded Architecture

The platform coordinates document validation, visual PDF understanding, permission-aware retrieval, evidence verification, and grounded Q&A through two **LangGraph (`StateGraph`)** workflows:

1. **Document Validation Agent (`backend/app/agents/document_validation_agent.py`)**: Inspects every uploaded PDF, DOCX, and TXT file *before* it enters the repository, vector store, or Knowledge Graph.
2. **Retrieval & Answer Agent (`backend/app/agents/retrieval_answer_agent.py`)**: Coordinates query understanding, RBAC authorization, Hybrid RRF + GraphRAG retrieval tools, grounded answer synthesis, and a **5-point Evidence Verification gate**.

```
                   +-----------------------------------+
                   |     Web UI / FastAPI Endpoints    |
                   +-----------------+-----------------+
                                     |
          +--------------------------+--------------------------+
          v                                                     v
+-----------------------------------+       +-----------------------------------+
|  Agent 1: Document Validation     |       |  Agent 2: Retrieval & Answer      |
|  (LangGraph StateGraph)           |       |  (LangGraph StateGraph)           |
|  - Magic-byte & Format Inspection |       |  - Intent & Injection Guard       |
|  - SHA-256 & Near-Duplicate Check |       |  - RBAC Document Access Guard     |
|  - Native PDF / DOCX / TXT Parse  |       |  - Hybrid Search + GraphRAG Tools |
|  - VLM Visual PDF Inspection      |       |  - Grounded Synthesis             |
|  - Quality & Blank-Page Analysis  |       |  - 5-Point Evidence Verification  |
|  - Decision: ACCEPT/REJECT/REVIEW |       |  - Safe Abstention Branching      |
+-----------------+-----------------+       +-----------------+-----------------+
                  |                                             |
                  +----------------------+----------------------+
                                         v
            +---------------------------------------------------------+
            |  SQLite Database + Persistent Vector Store + Graph JSON |
            |  - documents / document_chunks / graph_entities         |
            |  - pending_validation_uploads / agent_execution_logs    |
            |  - scenario_evaluation_runs / users / roles / audit     |
            +---------------------------------------------------------+
```

---

## 2. LangGraph Agentic Workflows

Both agents use **LangGraph `StateGraph`** with strongly typed shared states (`TypedDict`), deterministic conditional edges, retry/fallback routing, execution timeouts, and persistent telemetry recorded into `agent_execution_logs` (visible in the **Agent Activity** console view).

---

## 3. Agent 1 – Document Validation Agent & VLM Inspection

Every uploaded document goes through a two-stage UI flow (**Select File → Validate Document → Confirm Upload & Index**) backed by `/api/v1/navigator/documents/validate` and `/api/v1/navigator/documents/confirm-upload` (and enforced automatically on `/api/v1/navigator/documents/upload` as well).

### Validation Checks
1. **File Format & Magic-Byte Integrity**: Verifies extension (`.pdf`, `.docx`, `.txt`), 25 MB limit, non-zero byte size, `%PDF-` signature, OOXML ZIP `word/document.xml` integrity, and rejects binary payloads masquerading as `.txt`.
2. **Duplicate Detection**: Exact SHA-256 hash rejection + near-duplicate Jaccard content overlap warning (`MANUAL_REVIEW`).
3. **Blank Document Detection**: Rejects 0-byte files, whitespace-only text, empty DOCX containers, and visually blank PDF pages.
4. **Vision-Language Model (VLM) Understanding (No Legacy OCR)**:
   - Uses **`pypdfium2`** + **`Pillow`** to inspect rendered PDF pages without Tesseract/traditional OCR.
   - Visually blank pages are deterministically **REJECTED**.
   - Image-based pages containing charts, tables, diagrams, or scanned content invoke **Google Gemini multimodal VLM** (`gemini-2.5-flash` via `google-genai`) when `GEMINI_API_KEY` is configured.
   - If `GEMINI_API_KEY` is missing or the VLM call times out/fails, the system **never fakes success** and safely routes the file to **`MANUAL_REVIEW`**.
5. **Readability & Meaningful Content Validation**: Detects corrupted character encodings (`\ufffd`), repeated characters/tokens, symbol noise, gibberish, and empty headings-only documents; flags partially readable multi-page documents for **`MANUAL_REVIEW`**.

```
[START] -> file_inspection --(invalid)--> finalize_decision (REJECT)
                |
                v (valid)
           duplicate_check --(exact dup)--> finalize_decision (REJECT)
                |
                v (unique)
         content_extraction --(corrupt/empty)--> finalize_decision (REJECT)
                |
        +-------+-------+
        | (no embedded  | (embedded text present)
        |  PDF text)    v
        v           quality_analysis
vlm_visual_analysis     |
   |   |                v
   |   +--(meaningful)->+
   +--(blank/unavail)--> finalize_decision (ACCEPT / REJECT / MANUAL_REVIEW) -> [END]
```

---

## 4. Agent 2 – Retrieval and Answer Agent & Evidence Verification

All Ask AI queries (`POST /api/v1/navigator/ask`) are executed by the LangGraph **Retrieval & Answer Agent**:

```
[START] -> understand_question --(prompt injection)--> finalize_response (REFUSED)
                |
                +--(incomplete query)--> abstain_response
                |
                v (valid query)
         verify_permissions --(doc_filter forbidden)--> finalize_response (REFUSED)
                |
                v (authorized doc IDs)
         retrieve_evidence <--------------------+
                |                               | (1 conditional retry
                v                               |  if insufficient & retryable)
         generate_answer                        |
                |                               |
                v                               |
         verify_evidence ---(retry)-------------+
                |
        +-------+-------+
        | (passed)      | (insufficient)
        v               v
finalize_response   abstain_response -> finalize_response -> [END]
```

### 5-Point Evidence Verification Gate
Before returning any answer, `verify_evidence` validates:
1. **Passages Relevant**: Retrieved chunks share topical/root alignment with the user's question.
2. **Evidence Supports Answer**: Claim-to-evidence overlap check (`claim_support_rate >= 0.70`, exact numeric/date check).
3. **No Unsupported Facts**: Prevents hallucinated statements or invented figures.
4. **Citations Verified**: Every citation exists in SQLite `documents` and `document_chunks` with matching page numbers.
5. **RBAC Permissions Verified**: Confirms 100% of cited documents and GraphRAG relations belong to `allowed_doc_ids`.

---

## 5. Search, Knowledge Graph & GraphRAG

- **Three Independent Search Methods** (`/api/v1/navigator/search`):
  - **Exact Keyword Search**: BM25 lexical matching without synonym expansion.
  - **Semantic Vector Search**: Dense TF-IDF concept cosine similarity with query concept alignment.
  - **Hybrid Search**: Combines Semantic + Keyword rankings via **Reciprocal Rank Fusion (RRF)** and deduplicates chunks.
- **Extractive Search Snippets**: Displays 1–3 focused, highlighted sentences with document name, page number, section title, retrieval method, relevance score, and an expandable **View Full Passage Chunk** toggle.
- **Knowledge Graph & GraphRAG**: Extracts entities and relationships only from validated, accepted documents, and filters all graph visualizations and GraphRAG traversals strictly by authorized document IDs.

---

## 6. Role-Based Access Control (RBAC)

Three built-in roles (**Admin**, **Knowledge Worker**, **Analyst**) plus custom admin-defined roles are enforced on the backend across:
- Document list, preview, download, and deletion
- Exact Keyword Search, Semantic Search, and Hybrid Search
- LangGraph Retrieval & Answer Agent Q&A
- Knowledge Graph and GraphRAG expansion
- Collections, Saved Answers, Search History, Agent Activity logs, and CSV/JSON Exports

---

## 7. Scenario-Based Evaluation

Instead of traditional ranking metrics (Precision@K, Recall@K, MRR), the platform uses **Practical Scenario-Based Evaluation** (`POST /api/v1/navigator/evaluate/scenarios`) running 10 live end-to-end test scenarios:
1. Correct Answer Retrieval
2. Relevant Evidence Retrieval
3. Correct Document Citation
4. Correct Page Citation
5. Unsupported-Question Abstention
6. Permission-Aware Retrieval
7. Restricted-Document Protection
8. Evidence Verification
9. Handling Irrelevant Search Results
10. Handling Questions with Incomplete Information

Results are displayed in the UI as **Test Case**, **Input Question**, **Expected Behaviour**, **Actual Behaviour**, **Pass/Fail**, and **Explanation**.

---

## 8. Database Schema & Safe Migrations

Startup runs `ensure_database_schema_upgrades(engine)` and `Base.metadata.create_all(bind=engine)` without deleting or resetting existing data:
- **`documents`** (upgraded safely via `ALTER TABLE`): adds `validation_status`, `validation_result_json`, `rejection_reason`, `last_agent_run_id`.
- **`pending_validation_uploads`**: stages validated files awaiting confirmation and prevents rejected files from indexing.
- **`agent_execution_logs`**: stores sanitized LangGraph node traces, status, and duration for both agents.
- **`scenario_evaluation_runs`**: stores scenario evaluation runs and per-case outcomes.

---

## 9. Environment Variables & API Key Configuration

Copy `.env.example` to `.env` and configure as needed (never commit real secrets):

| Variable | Purpose | Required? |
| :--- | :--- | :--- |
| `SECRET_KEY` | JWT signing secret (min 32 chars in production) | Required |
| `GEMINI_API_KEY` | Enables Google Gemini VLM (`gemini-2.5-flash`) visual inspection for image-based PDFs | Optional (without it, image PDFs route safely to `MANUAL_REVIEW`) |
| `GROQ_API_KEY` | Enables optional Groq LLM synthesis (`llama-3.3-70b-versatile`) with evidence verification | Optional (built-in grounded extractive synthesis runs without external keys) |
| `VLM_PROVIDER` | VLM provider identifier (default: `gemini`) | Optional |
| `VLM_MODEL` | Gemini multimodal model (default: `gemini-2.5-flash`) | Optional |
| `VLM_TIMEOUT_SECONDS` | Timeout for VLM calls in seconds (default: `20.0`) | Optional |
| `AGENT_TIMEOUT_SECONDS` | Timeout for LangGraph workflow execution (default: `30.0`) | Optional |

---

## 10. Installation, Running & Testing

```bash
cd enterprise-knowledge-navigator
python -m pip install -r requirements.txt
python run.py
```

Access the application:
- **Web Interface**: `http://127.0.0.1:8000/`
- **Swagger API Docs**: `http://127.0.0.1:8000/docs`
- **Health Endpoint**: `http://127.0.0.1:8000/api/v1/health`

Run the complete automated test suite (76 tests):
```bash
python -m pytest tests -v
```

Default seeded development accounts (`ENABLE_DEMO_ACCOUNTS=true`):
- **Administrator**: `admin@eknavigator.com` / `Admin@123456`
- **Knowledge Worker**: `worker@eknavigator.com` / `Worker@123456`
- **Analyst**: `analyst@eknavigator.com` / `Analyst@123456`

---

## 11. Known Limitations

- **Image-Based PDFs without `GEMINI_API_KEY`**: Because traditional OCR is intentionally excluded, scanned/image-only PDFs with visual content require `GEMINI_API_KEY` for automated VLM understanding. When the key is absent, the Document Validation Agent detects the visual content via `pypdfium2` and transparently routes the file to `MANUAL_REVIEW` rather than guessing or silently accepting it.
- **External LLM Synthesis**: Without `GROQ_API_KEY`, the Retrieval & Answer Agent relies on deterministic grounded extractive synthesis, which guarantees factual fidelity from retrieved sentences but has more structured phrasing than an instruction-tuned LLM.
- **Single-Host SQLite**: Designed for local and single-node academic/enterprise deployment; high-concurrency production deployments should migrate `DATABASE_URL` to PostgreSQL.
