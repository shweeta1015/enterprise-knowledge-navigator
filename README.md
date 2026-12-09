# Enterprise Knowledge Navigator
**LangGraph-Orchestrated Neural Semantic Retrieval (Sentence Transformers + FAISS L2 + Cross-Encoder Reranking), Multi-Agent Document Validation, GraphRAG & Institutional Intelligence Platform**

Enterprise Knowledge Navigator is an agent-based organizational knowledge management platform built with **FastAPI**, **LangGraph**, **Sentence Transformers (`all-MiniLM-L6-v2`)**, **FAISS (`IndexFlatL2`)**, **Cross-Encoder Reranking (`ms-marco-MiniLM-L-6-v2`)**, **Google Gemini (`google-genai`)**, **Vision-Language Models (VLM)**, **SQLite**, and an interactive **D3.js Knowledge Graph**.

---

## Table of Contents

- [1. Overview & Upgraded Architecture](#1-overview--upgraded-architecture)
- [2. Why Sentence Transformers, FAISS L2 & Cross-Encoder Reranking](#2-why-sentence-transformers-faiss-l2--cross-encoder-reranking)
- [3. LangGraph Agentic Workflows](#3-langgraph-agentic-workflows)
- [4. Agent 1 – Document Validation Agent & VLM Inspection](#4-agent-1--document-validation-agent--vlm-inspection)
- [5. Agent 2 – Retrieval and Answer Agent & Citation Verification](#5-agent-2--retrieval-and-answer-agent--citation-verification)
- [6. Search Modes, Caching, Knowledge Graph & GraphRAG](#6-search-modes-caching-knowledge-graph--graphrag)
- [7. Role-Based Access Control (RBAC)](#7-role-based-access-control-rbac)
- [8. Scenario-Based Evaluation](#8-scenario-based-evaluation)
- [9. Database & Index Persistence](#9-database--index-persistence)
- [10. Environment Variables & API Key Configuration](#10-environment-variables--api-key-configuration)
- [11. Installation, Running & Testing](#11-installation-running--testing)
- [12. Repository Structure & Project Materials](#12-repository-structure--project-materials)
- [13. Known Limitations](#13-known-limitations)

---

## 1. Overview & Upgraded Architecture

The platform coordinates document validation, visual PDF understanding, neural retrieval, permission enforcement, citation verification, and grounded Q&A through two **LangGraph (`StateGraph`)** workflows:

1. **Document Validation Agent (`backend/app/agents/document_validation_agent.py`)**: Inspects every uploaded PDF, DOCX, and TXT file *before* it enters the repository, FAISS index, or Knowledge Graph.
2. **Retrieval & Answer Agent (`backend/app/agents/retrieval_answer_agent.py`)**: Orchestrates question understanding, RBAC authorization, Sentence Transformer query embedding, FAISS `IndexFlatL2` retrieval, GraphRAG relational expansion, Cross-Encoder reranking, evidence sufficiency checks, Gemini/extractive answer generation, and 5-point citation verification.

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
|  - Magic-byte & Format Inspection |       |  - Question Understanding         |
|  - SHA-256 & Near-Duplicate Check |       |  - RBAC Permission Verification   |
|  - Native PDF / DOCX / TXT Parse  |       |  - SentenceTransformer Embedding  |
|  - Gemini VLM Visual Inspection   |       |  - FAISS IndexFlatL2 Retrieval    |
|  - Quality & Blank-Page Analysis  |       |  - Cross-Encoder Reranking        |
|  - Decision: ACCEPT/REJECT/REVIEW |       |  - Sufficiency, Gen & Citations   |
+-----------------+-----------------+       +-----------------+-----------------+
                  |                                             |
                  +----------------------+----------------------+
                                         v
      +-------------------------------------------------------------------+
      | SQLite DB + FAISS IndexFlatL2 + Embedding Cache + Graph Store     |
      | - faiss_l2.index / chunks_metadata.json / embeddings_cache.pkl    |
      | - documents / document_chunks / graph_entities / graph_relations  |
      | - pending_validation_uploads / agent_execution_logs / scenarios   |
      +-------------------------------------------------------------------+
```

For deep algorithm and workflow specifications, see [ARCHITECTURE_AND_RETRIEVAL.md](docs/ARCHITECTURE_AND_RETRIEVAL.md).

---

## 2. Why Sentence Transformers, FAISS L2 & Cross-Encoder Reranking

Legacy bag-of-words techniques (`TF-IDF`, `BM25`) and `cosine similarity` / `RRF` fusion have been completely removed from active retrieval and replaced by a modern two-stage neural pipeline engineered for CPU-based Windows systems:

1. **Sentence Transformer Embeddings (`sentence-transformers/all-MiniLM-L6-v2`)**:
   - Generates 384-dimensional dense semantic embeddings that understand synonyms, paraphrasing, and varied phrasing rather than exact token overlap.
   - Uses SHA-256 content-hashed caching (`data/vector_store/embeddings_cache.pkl`) so unchanged document chunks are reused immediately without re-encoding on uploads, deletions, or server restarts.
2. **FAISS `IndexFlatL2` Vector Retrieval (`Euclidean / L2 Distance`)**:
   - Uses Meta AI's **FAISS** (`faiss-cpu`) configured explicitly with `faiss.IndexFlatL2` (`faiss.METRIC_L2`) over unnormalized float32 vectors, computing exact Euclidean distances ($\|q - d\|_2^2$).
   - Maintains ordered metadata mapping (`faiss_id` → `chunk_id`, `document_id`, `owner_id`, `access_level`, `allowed_roles`, `filename`, `page_number`, `content`, `content_hash`).
3. **Cross-Encoder Reranking (`cross-encoder/ms-marco-MiniLM-L-6-v2`)**:
   - Bi-encoders embed queries and passages independently for speed; **Cross-Encoders** jointly process `(query, candidate_passage)` pairs with full cross-attention to capture fine-grained factual alignment (e.g., distinguishing *sick leave* vs *annual leave* rules in the same handbook).
   - Running the Cross-Encoder only on the top FAISS L2 candidates keeps CPU latency practical while markedly improving top-result precision.

---

## 3. LangGraph Agentic Workflows

Both agents run real **LangGraph `StateGraph`** graphs with typed shared states (`TypedDict`), conditional routing edges, timeout controls (`AGENT_TIMEOUT_SECONDS`), explicit model failure handling (zero silent fallback to deprecated retrieval methods), and execution trace persistence in `agent_execution_logs` (visible in **Agent Activity**).

---

## 4. Agent 1 – Document Validation Agent & VLM Inspection

Every uploaded document uses a two-step UI flow (**Select File → Validate Document → Confirm Upload & Index**) via `/api/v1/navigator/documents/validate` and `/api/v1/navigator/documents/confirm-upload` (also enforced on `/api/v1/navigator/documents/upload`).

- **Format & Magic-Byte Integrity**: `.pdf`, `.docx`, `.txt`, 25 MB limit, `%PDF-` / OOXML structure verification.
- **SHA-256 & Near-Duplicate Detection**: Blocks exact duplicates (`REJECT`) and flags high-overlap variants (`MANUAL_REVIEW`).
- **Blank & Readability Checks**: Rejects empty/blank documents and flags damaged or partially readable files (`MANUAL_REVIEW`).
- **VLM Visual Inspection (No Traditional OCR)**: Uses `pypdfium2` + `Pillow` pixel checks plus **Google Gemini multimodal VLM** (`gemini-2.5-flash` via `google-genai`) for image-based PDFs. Safely routes to `MANUAL_REVIEW` when `GEMINI_API_KEY` is unavailable or times out.
- **Immediate FAISS L2 Indexing & Cleanup**: Only `ACCEPT` (or admin-approved `MANUAL_REVIEW`) documents are embedded and added to `faiss_l2.index`; deleting or reprocessing documents immediately updates `faiss_l2.index`, `chunks_metadata.json`, and `embeddings_cache.pkl`.

---

## 5. Agent 2 – Retrieval and Answer Agent & Citation Verification

All Ask AI queries (`POST /api/v1/navigator/ask`) execute the updated LangGraph pipeline:

```
[START] -> understand_question --(injection)--> finalize_response (REFUSED)
                |
                +--(incomplete)--> abstain_response
                v
         verify_permissions --(forbidden)--> finalize_response (REFUSED)
                v (authorized doc IDs)
           embed_query (SentenceTransformer all-MiniLM-L6-v2)
                | (error) -> abstain_response
                v
        faiss_l2_retrieve <---------------------------+
        (FAISS IndexFlatL2 + GraphRAG expansion)      | (1 conditional retry
                | (0 candidates) -> abstain_response  |  if insufficient)
                v                                     |
       cross_encoder_rerank                           |
       (ms-marco-MiniLM-L-6-v2)                       |
                v                                     |
    check_evidence_sufficiency --(insufficient)-> abstain_response
                v (sufficient)                        |
         generate_answer                              |
         (Gemini / Grounded Extractive)               |
                v                                     |
         verify_citations ---(retry)------------------+
         (5-Point Gate: Relevance, Support, Fidelity, DB Citations, RBAC)
                |
        +-------+-------+
        | (verified)    | (abstain)
        v               v
finalize_response   abstain_response -> finalize_response -> [END]
```

If required embedding or reranker models cannot be loaded, the workflow explicitly reports the error and abstains safely rather than falling back to legacy keyword/cosine hacks.

---

## 6. Search Modes, Caching, Knowledge Graph & GraphRAG

- **Search Modes** (`POST /api/v1/navigator/search`):
  - **Cross-Encoder Reranked (`reranked`)**: Sentence Transformer embedding → FAISS `IndexFlatL2` candidate retrieval → Cross-Encoder pairwise reranking.
  - **FAISS Vector Search (`faiss_l2`)**: Direct Sentence Transformer + FAISS `IndexFlatL2` Euclidean distance ranking.
  - **Semantic Embedding Retrieval (`semantic`)**: Sentence Transformer semantic vector retrieval via FAISS L2.
- **Concise Passages & Transparency**: Each result displays filename, page/chunk numbers, FAISS ID, Euclidean L2 distance, Cross-Encoder logit score, 1–3 highlighted sentences, section title, and **View Full Passage Chunk** expansion.
- **Knowledge Graph & GraphRAG**: Extracts typed entities and relations only from validated documents and filters visualizations and traversals strictly by authorized `document_id`s.

---

## 7. Role-Based Access Control (RBAC)

Three built-in roles (**Admin**, **Knowledge Worker**, **Analyst**) plus custom admin roles are enforced on the backend before FAISS candidate selection and across:
- Document list, preview, download, deletion, and reprocessing
- FAISS L2 Search & Cross-Encoder Reranking
- LangGraph Retrieval & Answer Agent
- Knowledge Graph & GraphRAG expansion
- Collections, Saved Answers, Search History, Agent Activity logs, and Exports

---

## 8. Scenario-Based Evaluation

Instead of ranking metrics (`Precision@K`, `Recall@K`, `MRR`), the platform runs **10 Practical End-to-End Scenarios** (`POST /api/v1/navigator/evaluate/scenarios`) testing grounded retrieval, FAISS L2 + Cross-Encoder evidence relevance, document/page citations, abstention, RBAC isolation, evidence verification, distractor rejection, and incomplete query handling.

---

## 9. Database & Index Persistence

- **SQLite (`data/knowledge_navigator.db`)**: Safely upgraded without deleting existing user/document data (`documents`, `document_chunks`, `graph_entities`, `graph_relations`, `pending_validation_uploads`, `agent_execution_logs`, `scenario_evaluation_runs`, `users`, `roles`, `audit_logs`).
- **FAISS L2 Store (`data/vector_store/`)**:
  - `faiss_l2.index` — persisted `faiss.IndexFlatL2` Euclidean vector index
  - `chunks_metadata.json` — ordered `faiss_id` ↔ `chunk_id` / `document_id` / RBAC / page / filename mapping
  - `embeddings_cache.pkl` — persistent SHA-256 content-hashed `float32` embedding cache

---

## 10. Environment Variables & API Key Configuration

Copy `.env.example` to `.env` (`.env` is excluded by `.gitignore`; never commit secrets):

| Variable | Purpose | Default / Notes |
| :--- | :--- | :--- |
| `SECRET_KEY` | JWT signing secret (min 32 chars in production) | Required |
| `EMBEDDING_PROVIDER` | Embedding backend | `sentence-transformers` |
| `EMBEDDING_MODEL` | Sentence Transformer model or local path | `sentence-transformers/all-MiniLM-L6-v2` |
| `RERANKER_PROVIDER` | Reranker backend | `sentence-transformers` |
| `RERANKER_MODEL` | Cross-Encoder model or local path | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| `FAISS_METRIC` | FAISS index distance metric | `L2` (`IndexFlatL2`) |
| `LLM_PROVIDER` | Cloud LLM provider for grounded synthesis | `gemini` |
| `LLM_MODEL` | Gemini QA model | `gemini-2.5-flash` |
| `GEMINI_API_KEY` | Google AI Studio key for Gemini QA & VLM inspection | Optional (without it, QA uses deterministic grounded synthesis and image PDFs go to `MANUAL_REVIEW`) |
| `VLM_TIMEOUT_SECONDS` | Timeout for Gemini VLM calls (seconds) | `20.0` |
| `AGENT_TIMEOUT_SECONDS` | Timeout for LangGraph workflows (seconds) | `30.0` |

---

## 11. Installation, Running & Testing

```bash
cd enterprise-knowledge-navigator
python -m pip install -r requirements.txt
python run.py
```

Access locally:
- **Web Interface**: `http://127.0.0.1:8000/`
- **Swagger API Docs**: `http://127.0.0.1:8000/docs`
- **Health Endpoint**: `http://127.0.0.1:8000/api/v1/health`

Run the complete automated test suite:
```bash
python -m pytest tests -v
```

Default seeded development accounts (`ENABLE_DEMO_ACCOUNTS=true`):
- **Administrator**: `admin@eknavigator.com` / `Admin@123456`
- **Knowledge Worker**: `worker@eknavigator.com` / `Worker@123456`
- **Analyst**: `analyst@eknavigator.com` / `Analyst@123456`

---

## 12. Repository Structure & Project Materials

```text
enterprise-knowledge-navigator/
├── backend/                     # FastAPI app, LangGraph agents, FAISS L2 + Cross-Encoder services, RBAC & DB
│   └── app/
│       ├── agents/              # Document Validation Agent & Retrieval/Answer Agent (LangGraph)
│       ├── api/                 # REST endpoints (/auth, /navigator, /admin, /health)
│       ├── core/                # Config, JWT security, RBAC & audit dependencies
│       ├── db/                  # SQLite database initialization & safe migrations
│       ├── models/              # SQLAlchemy ORM models
│       └── services/            # Embeddings, FAISS L2, Cross-Encoder, Gemini QA/VLM, GraphRAG
├── frontend/                    # Web UI (HTML, CSS, vanilla JS + D3.js Knowledge Graph)
├── tests/                       # Automated pytest suite (agents, retrieval, RBAC, Gemini, e2e)
├── docs/
│   ├── ARCHITECTURE_AND_RETRIEVAL.md
│   ├── project-materials/       # Final College Project Report (.docx), Presentation (.pptx) & Demo Guide (.docx)
│   ├── diagrams/                # System architecture, workflow & database diagrams
│   ├── screenshots/             # Verified application UI captures
│   └── archive/                 # Historical milestone reports & sprint notes
├── samples/                     # Sample Northstar HR/IT Handbook (.pdf/.docx) & Demo Q&A guide
├── scripts/                     # Setup, audit, diagram & document generation utilities
├── deploy/                      # Deployment configuration & production templates
├── .env.example                 # Environment variable template (copy to .env locally)
├── .gitignore                   # Excludes .env files, runtime SQLite DBs, logs & local caches
├── Dockerfile                   # Container image specification
├── docker-compose.yml           # Local/container orchestration setup
├── requirements.txt             # Python dependencies
└── run.py                       # Application launcher
```

### Project Documentation & Demo Files
- **Technical Architecture & Retrieval**: [docs/ARCHITECTURE_AND_RETRIEVAL.md](docs/ARCHITECTURE_AND_RETRIEVAL.md)
- **College Project Report**: [docs/project-materials/Enterprise_Knowledge_Navigator_College_Project_Report.docx](docs/project-materials/Enterprise_Knowledge_Navigator_College_Project_Report.docx)
- **Project Presentation Slides**: [docs/project-materials/Enterprise_Knowledge_Navigator_Presentation.pptx](docs/project-materials/Enterprise_Knowledge_Navigator_Presentation.pptx)
- **Presentation & Viva Demo Guide**: [docs/project-materials/Enterprise_Knowledge_Navigator_Complete_Project_Presentation_and_Demo_Guide.docx](docs/project-materials/Enterprise_Knowledge_Navigator_Complete_Project_Presentation_and_Demo_Guide.docx)
- **Sample Demonstration Documents**: [samples/Northstar_Employee_Policy_Handbook.pdf](samples/Northstar_Employee_Policy_Handbook.pdf), [samples/Northstar_Employee_Policy_Handbook.docx](samples/Northstar_Employee_Policy_Handbook.docx), [samples/Demo_Questions_and_Expected_Answers.docx](samples/Demo_Questions_and_Expected_Answers.docx)

---

## 13. Known Limitations

- **First-Run Model Download**: `sentence-transformers/all-MiniLM-L6-v2` (~90 MB) and `cross-encoder/ms-marco-MiniLM-L-6-v2` (~80 MB) require internet access on first run unless pre-cached in the local HuggingFace cache or pointed to a local folder via `EMBEDDING_MODEL` / `RERANKER_MODEL`. Once cached, subsequent loads run offline directly from disk.
- **CPU Inference Latency**: Cross-Encoder reranking on CPU typically takes ~0.5–2.5 seconds depending on candidate count and hardware; keeping candidate pools bounded (`top_k * 4`, min 20) balances speed and precision.
- **Image-Based PDFs without `GEMINI_API_KEY`**: Without a configured Google AI Studio `GEMINI_API_KEY`, non-blank image-only PDFs are detected by `pypdfium2` and transparently routed to `MANUAL_REVIEW`.
- **Single-Host SQLite & Local FAISS**: Built for single-node local/institutional deployments; multi-worker horizontal scaling would require migrating `DATABASE_URL` to PostgreSQL and using a shared/service vector store.
