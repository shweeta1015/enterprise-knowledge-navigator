# Enterprise Knowledge Navigator – Retrieval & LangGraph Architecture Documentation

## 1. Retrieval Architecture Overview

The retrieval engine has been modernized to remove statistical bag-of-words techniques (`TF-IDF`, `BM25`), `cosine similarity`, and legacy `RRF` fusion, replacing them with a three-component neural pipeline optimized for CPU-based Windows machines:

1. **Dense Semantic Embeddings (`sentence-transformers/all-MiniLM-L6-v2`)**
2. **FAISS Euclidean Vector Indexing (`faiss.IndexFlatL2`)**
3. **Cross-Encoder Relevance Reranking (`cross-encoder/ms-marco-MiniLM-L-6-v2`)**

---

## 2. Algorithmic Justification

### A. Sentence Transformer Embeddings
- **Why**: Traditional sparse bag-of-words methods fail when users ask questions with synonyms or paraphrased phrasing (for example, *"telecommuting"* vs *"work from home"* or *"hardware refresh"* vs *"laptop replacement"*).
- **How**: `SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")` maps both document chunks and user questions into 384-dimensional dense semantic vectors.
- **Caching**: Every chunk vector is cached in `data/vector_store/embeddings_cache.pkl` keyed by its SHA-256 `content_hash`. Adding or deleting one document reuses all unchanged cached vectors without re-running transformer inference.

### B. FAISS `IndexFlatL2` (Euclidean / L2 Distance)
- **Why**: Provides exact C++ nearest-neighbor vector search with predictable memory usage and millisecond query speed on CPU.
- **Explicit Metric**: Vectors are stored **unnormalized** (`normalize_embeddings=False`) inside an explicitly configured **`faiss.IndexFlatL2`** index (`metric_type = faiss.METRIC_L2`), computing Euclidean distance $\|q - d\|_2^2$ (no cosine similarity, no normalized inner-product search).
- **Metadata Mapping & RBAC**: Ordered `chunks_metadata.json` maps `faiss_id` (`0..N-1`) directly to `chunk_id`, `document_id`, `owner_id`, `access_level`, `allowed_roles`, `filename`, `page_number`, and `content`. Search pre-filters authorized `faiss_id`s from `allowed_doc_ids` before returning any candidate.

### C. Cross-Encoder Reranking
- **Why**: A bi-encoder embeds the query and passage separately, which is fast for retrieval but cannot model word-by-word cross-attention between the question and fine-grained policy clauses (e.g., *sick leave* vs *annual leave*).
- **How**: Stage 1 fetches the top `max(top_k * 4, 20)` authorized candidates via FAISS `IndexFlatL2`. Stage 2 passes `(query, chunk_content)` pairs into `CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")` to compute exact pairwise relevance logits, deduplicates overlapping chunks, and selects the top evidence passages.

---

## 3. LangGraph Retrieval & Answer Workflow

Implemented in `backend/app/agents/retrieval_answer_agent.py` using `langgraph.graph.StateGraph`:

```
User Question
    │
    ▼
understand_question ──(prompt injection)──► finalize_response (Refused)
    │
    ├──(incomplete)──► abstain_response
    ▼
verify_permissions  ──(unauthorized)──────► finalize_response (Refused)
    │
    ▼ (authorized doc IDs)
embed_query (SentenceTransformer all-MiniLM-L6-v2)
    │
    ├──(model error)──► abstain_response
    ▼
faiss_l2_retrieve ◄────────────────────────┐
(FAISS IndexFlatL2 + GraphRAG expansion)   │ (1 conditional retry)
    │                                      │
    ├──(0 candidates)──► abstain_response  │
    ▼                                      │
cross_encoder_rerank                       │
(ms-marco-MiniLM-L-6-v2)                   │
    │                                      │
    ▼                                      │
check_evidence_sufficiency ─(insufficient)─┼──► abstain_response
    │                                      │
    ▼ (sufficient)                         │
generate_answer (Gemini / Extractive)      │
    │                                      │
    ▼                                      │
verify_citations ──(retry)─────────────────┘
(5-Point Verification: Relevance, Support, No Hallucinations, DB Citations, RBAC)
    │
    ├──(verified)──► finalize_response
    └──(abstain)───► abstain_response ──► finalize_response
```

---

## 4. Failure Modes & Persistence Synchronization

- **No Silent Fallback**: If `SentenceTransformer` or `CrossEncoder` fails to load or weights are unavailable offline, `VectorIndexService` raises `RetrievalEngineError`, search APIs return HTTP `503 Service Unavailable`, and the LangGraph agent abstains while recording the error in `agent_execution_logs`.
- **Upload / Delete / Restart Sync**:
  - Validated uploads add new chunk embeddings to `embeddings_cache.pkl` and rebuild `faiss_l2.index`.
  - Document deletions purge document chunks, prune unreferenced cache hashes, and rewrite `faiss_l2.index`.
  - On application startup or `sync_with_database(db)`, persisted `faiss_l2.index`, `chunks_metadata.json`, and `embeddings_cache.pkl` are loaded or synchronized cleanly against SQLite `documents` (`status == 'indexed'`).
