# Enterprise Knowledge Navigator — AI Agents Architecture

Enterprise Knowledge Navigator runs **two genuine LangGraph (`StateGraph`) AI agents** in the backend, both recording real execution telemetry into SQLite (`agent_execution_logs`) via `backend/app/services/agent_monitor.py`. No simulated or placeholder agents exist.

---

## Agent 1: Document Validation Agent

- **Implementation**: `backend/app/agents/document_validation_agent.py` (`DocumentValidationAgent`)
- **StateGraph Definition**: `StateGraph(DocumentValidationState)`
- **Purpose**: Inspects every uploaded document **before** database insertion, vector indexing, or Knowledge Graph extraction so blank, corrupted, unsupported, meaningless, or duplicate files never pollute the searchable repository.

### Responsibilities
1. **Format & Magic-Byte Inspection**: Validates `.pdf`, `.docx`, `.txt` extensions, 25 MB size bound, `%PDF-` / OOXML ZIP container structure, and rejects executables or binary payloads disguised as `.txt`.
2. **Duplicate Detection**: Computes SHA-256 hashes to reject exact duplicates (`REJECT`) and flags high token-overlap near-duplicates (`MANUAL_REVIEW`).
3. **Text & Visual Extraction (`vlm_service.py`)**: Extracts native text with `pypdf` / `PyPDF2`, `python-docx`, and UTF-8/CP1252 decoders. For PDFs with `0` embedded text characters, uses `pypdfium2` + `Pillow` pixel/ink-density inspection to confirm blank pages vs. visual pages, and invokes Google Gemini multimodal VLM (`gemini-flash-latest`) when `GEMINI_API_KEY` is configured (no traditional OCR).
4. **Content Quality Analysis**: Detects blank/whitespace files, unreadable control/replacement character streams, symbol-heavy noise, repeated characters, and headings-only skeletons.
5. **Decision & Atomic Cleanup**: Emits `ACCEPT`, `REJECT`, or `MANUAL_REVIEW`, deletes rejected temporary files immediately, and routes uncertain non-blank image PDFs to `MANUAL_REVIEW` for explicit Admin sign-off.

### Inputs & Outputs
- **Input (`DocumentValidationState`)**: `file_path`, `filename`, `declared_extension`, `file_size_bytes`, `user_id`, `user_role`, SQLite `Session`.
- **Output (`ValidationReportResponse`)**: `validation_id`, `agent_run_id`, `decision` (`ACCEPT | REJECT | MANUAL_REVIEW`), `validation_status`, structured check results (`blank_page_detection`, `readability_result`, `duplicate_detection_result`, `content_quality_result`, `vlm_analysis_result`), `reason`, `duration_ms`, and `trace_steps`.

### Workflow Connections
```text
[START]
  -> file_inspection
       |--(invalid format / empty / oversized / corrupt)--> finalize_decision (REJECT) -> [END]
       +--(valid)-----------------------------------------> duplicate_check
                                                              |--(exact SHA-256 match)--> finalize_decision (REJECT)
                                                              +--(unique hash)----------> content_extraction
                                                                                            |--(DOCX/TXT empty/error)-----> finalize_decision (REJECT)
                                                                                            |--(PDF 0 embedded text)------> vlm_visual_analysis -> quality_analysis
                                                                                            +--(text extracted)-----------> quality_analysis
                                                                                                                              -> finalize_decision -> [END]
```

---

## Agent 2: Retrieval & Answer Agent

- **Implementation**: `backend/app/agents/retrieval_answer_agent.py` (`RetrievalAnswerAgent`)
- **StateGraph Definition**: `StateGraph(RetrievalAnswerState)`
- **Purpose**: Orchestrates question understanding, RBAC authorization, neural vector retrieval, Cross-Encoder reranking, GraphRAG expansion, grounded answer synthesis, and 5-point citation verification.

### Responsibilities
1. **Question Understanding & Guardrails (`understand_question`)**: Detects prompt-injection / system-prompt extraction attempts (`REFUSED`), blocks incomplete queries (`abstained`), and extracts intent/keywords.
2. **Backend Permission Resolution (`verify_permissions`)**: Computes `allowed_doc_ids` from caller `UserRecord`, `access_level`, `allowed_roles`, and `owner_id`.
3. **Dense Query Embedding (`embed_query`)**: Encodes the query using `sentence-transformers/all-MiniLM-L6-v2` on CPU; on missing/failed models, safely abstains (`RetrievalEngineError`) without silent lexical fallback.
4. **FAISS L2 + GraphRAG Retrieval (`faiss_l2_retrieve`)**: Executes `faiss.IndexFlatL2` retrieval strictly inside `allowed_doc_ids`, optionally expands relational graph triples via `knowledge_graph_service` (`enable_graphrag=True`), and scopes by `document_filter` if requested.
5. **Pairwise Cross-Encoder Reranking (`cross_encoder_rerank`)**: Scores `(query, chunk)` candidates using `cross-encoder/ms-marco-MiniLM-L-6-v2` and checks for numeric contradictions across documents.
6. **Evidence Sufficiency & Synthesis (`check_evidence_sufficiency` -> `generate_answer`)**: Routes off-topic/empty candidate sets to `abstain_response` (supporting 1 conditional retry); otherwise calls Gemini (`gemini-flash-latest`) or deterministic grounded extractive synthesis.
7. **5-Point Citation Verification (`verify_citations`)**: Verifies passage relevance, claim support rate, zero unsupported facts, SQLite chunk/page existence, and RBAC ownership before returning `finalize_response` or routing to `abstain_response`.

### Inputs & Outputs
- **Input (`RetrievalAnswerState`)**: `question`, `user` (`UserRecord`), `top_k`, `enable_graphrag`, optional `document_filter`.
- **Output (`AskResponse`)**: `question`, `answer`, `confidence`, `sources` (with document ID, filename, page number, snippet, verified flag), `is_grounded`, `verification_status` (`verified | abstained | refused`), `verification_checks`, `graph_evidence`, `contradictions`, `agent_run_id`, and `agent_trace`.

### Workflow Connections
```text
[START] -> understand_question --(injection)-----> finalize_response (refused) -> [END]
                |
                +--(incomplete)------------------> abstain_response -> finalize_response
                v
         verify_permissions --(no access/docs)---> finalize_response / abstain_response
                v
            embed_query --(model error)----------> abstain_response
                v
         faiss_l2_retrieve <--------------------------+
                | (0 chunks) -> abstain_response      | (1 conditional retry)
                v                                     |
       cross_encoder_rerank                           |
                v                                     |
   check_evidence_sufficiency --(insufficient)--------+---> abstain_response
                v (sufficient)                        |
         generate_answer (Gemini / Extractive)        |
                v                                     |
         verify_citations --(retry)-------------------+
                |
        +-------+-------+
        | (verified)    | (abstain)
        v               v
finalize_response   abstain_response -> finalize_response -> [END]
```
