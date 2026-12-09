# Enterprise Knowledge Navigator — System & Retrieval Architecture

![Overall System Architecture](diagrams/arch_overall.png)

## 1. Architectural Overview

Enterprise Knowledge Navigator uses a four-tier modular architecture built around **FastAPI**, **LangGraph (`StateGraph`)**, **Sentence Transformers**, **FAISS (`IndexFlatL2`)**, **Cross-Encoder Reranking**, **Google Gemini (`google-genai`)**, **SQLite / SQLAlchemy 2.0**, and a **D3.js** Knowledge Graph:

1. **Presentation Layer (`frontend/`)**: Single-page application built with semantic HTML5, CSS3, Vanilla ES6+ JavaScript, and D3.js v7. Includes interactive role-selection cards on `/login`, role-scoped dashboards, two-step validated document ingestion, neural search, grounded Q&A, Agent Activity logs, and Scenario-Based Evaluation views.
2. **API & Security Layer (`backend/app/api/`, `backend/app/core/`)**: FastAPI routers (`/auth`, `/navigator`, `/workspace`, `/ml`, `/health`) guarded by JWT HMAC-SHA256 tokens, salted bcrypt password hashing, RBAC dependencies, filename sanitization, and tamper-evident audit logging.
3. **Agentic Orchestration & Neural Retrieval (`backend/app/agents/`, `backend/app/services/`)**: Two real LangGraph `StateGraph` workflows orchestrate document validation and retrieval-augmented generation over verified CPU neural models.
4. **Persistence & Vector Storage (`data/`)**: SQLite (`knowledge_navigator.db`), FAISS L2 index (`faiss_l2.index`), ordered chunk/RBAC metadata (`chunks_metadata.json`), and SHA-256 content-hashed embedding cache (`embeddings_cache.pkl`).

![Client-Server-Agent-Storage Interaction](diagrams/arch_interaction.png)

---

## 2. Agent 1 — LangGraph Document Validation Agent

Implemented in `backend/app/agents/document_validation_agent.py`. Every uploaded file is staged and inspected **before** repository insertion, vector indexing, or Knowledge Graph extraction:

```text
[START] -> file_inspection --(invalid format/size/corrupt)--> finalize_decision (REJECT)
                | (valid format)
                v
           duplicate_check --(SHA-256 exact match)----------> finalize_decision (REJECT)
                | (unique hash)
                v
        content_extraction
                |
                +--(empty/corrupt DOC/TXT)------------------> finalize_decision (REJECT)
                +--(PDF has 0 embedded text)----------------> vlm_visual_analysis
                |                                                  |
                |   (pypdfium2 + Pillow + Gemini VLM)              +-> quality_analysis
                +--(text extracted)--------------------------------> quality_analysis
                                                                           |
                                                                           v
                                                                   finalize_decision -> [END]
                                                        (ACCEPT | REJECT | MANUAL_REVIEW)
```

- **Format & Structural Validation**: Verifies `.pdf`, `.docx`, or `.txt` extension, 25 MB limit, `%PDF-` / OOXML archive integrity, and non-zero readability.
- **Duplicate Checks**: Blocks exact SHA-256 duplicates (`REJECT`) and flags high token overlap (`MANUAL_REVIEW`).
- **Visual Document Understanding (`backend/app/services/vlm_service.py`)**: Does **not** use legacy OCR. Renders PDF pages with `pypdfium2` + `Pillow` for pixel/ink-density blank screening and sends visual pages to Google Gemini multimodal (`gemini-flash-latest`) when `GEMINI_API_KEY` is configured. Unconfigured or timed-out VLM requests safely route non-blank image PDFs to `MANUAL_REVIEW`.
- **Safe Failure Cleanup**: Rejected or failed uploads clean up staged temp files (`temp_uploads/`), partial chunks/records, and raw files (`data/raw/`) without polluting the searchable repository.

![Validation & Indexing Pipeline](diagrams/pipeline_ingest.png)

---

## 3. Two-Stage Neural Retrieval & Reranking

Implemented in `backend/app/services/vector_index.py`:

### Stage 1: Dense Embeddings & FAISS `IndexFlatL2`
- **Bi-Encoder**: `SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")` generates 384-dimensional **unnormalized** `float32` semantic embeddings.
- **SHA-256 Caching**: Embeddings are cached by chunk `content_hash` in `data/vector_store/embeddings_cache.pkl` so unchanged chunks avoid redundant inference during restarts or single-document updates.
- **Exact L2 Indexing**: Embeddings are stored in `faiss.IndexFlatL2` (`faiss.METRIC_L2`), computing exact Euclidean distances ($\|q - d\|_2^2$).
- **RBAC Pre-Filtering**: Allowed `document_id` sets resolved by backend RBAC filter candidate `faiss_id`s before any ranking occurs.

### Stage 2: Cross-Encoder Pairwise Reranking
- Top `max(top_k * 4, 20)` authorized candidates from FAISS `IndexFlatL2` are scored jointly with the query using `CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")`.
- Joint cross-attention distinguishes fine-grained clause boundaries (e.g., *annual leave* vs. *sick leave* in the same handbook), deduplicates adjacent overlaps, and exposes both L2 distance and Cross-Encoder logit scores transparently.

### Explicit Error Policy
- Missing or offline embedding/reranker weights raise `RetrievalEngineError` -> HTTP `503 Service Unavailable` on search APIs and safe abstention inside the Retrieval Agent. No silent fallback to sparse lexical matching exists.

---

## 4. Agent 2 — LangGraph Retrieval & Answer Agent

Implemented in `backend/app/agents/retrieval_answer_agent.py`:

```text
[START] -> understand_question --(injection)--> finalize_response (REFUSED)
                |
                +--(incomplete query)---------> abstain_response -> finalize_response
                v
         verify_permissions --(forbidden)-----> finalize_response (REFUSED)
                v (authorized doc IDs)
            embed_query (SentenceTransformer all-MiniLM-L6-v2)
                | (model error) -> abstain_response
                v
        faiss_l2_retrieve <---------------------------+
        (FAISS IndexFlatL2 + RBAC GraphRAG fetch)     | (1 conditional retry)
                | (0 candidates) -> abstain_response  |
                v                                     |
       cross_encoder_rerank                           |
       (ms-marco-MiniLM-L-6-v2)                       |
                v                                     |
    check_evidence_sufficiency --(insufficient)-------+---> abstain_response
                v (sufficient)                        |
         generate_answer (Gemini / Grounded Extractive)
                v                                     |
         verify_citations (5-Point Gate) --(retry)----+
                |
        +-------+-------+
        | (verified)    | (abstain)
        v               v
finalize_response   abstain_response -> finalize_response -> [END]
```

![LangGraph Neural Retrieval & Citation Gate](diagrams/flow_search_rag.png)

### Knowledge Graph & GraphRAG (`backend/app/services/knowledge_graph.py`)
- Extracts typed entities (`PERSON`, `ORG`, `TECH`, `POLICY`, `PRODUCT`) and relationships (`MANAGES`, `DEVELOPS`, `OPERATES_IN`, `GOVERNS`, `INTEGRATES_WITH`) from validated documents.
- Filters graph topology visualizations and multi-hop GraphRAG expansion context strictly against caller-authorized `document_id`s.

![Knowledge Graph & GraphRAG Pipeline](diagrams/pipeline_graph.png)
