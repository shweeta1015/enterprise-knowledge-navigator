# Enterprise Knowledge Navigator — Retrieval & Grounded Generation Pipeline

Implemented in `backend/app/services/vector_index.py`, `backend/app/services/passage_extractor.py`, `backend/app/services/knowledge_graph.py`, and `backend/app/services/rag_assistant.py`.

---

## 1. Design Principles
- **Neural Semantic Stack Only**: Uses `SentenceTransformer` dense bi-encoder embeddings, `faiss.IndexFlatL2` (Euclidean L2 distance), and `CrossEncoder` pairwise reranking. Legacy lexical/sparse engines (`TF-IDF`, `BM25`, `Cosine Similarity`, `RRF`, `TruncatedSVD`) and `@K` ranking metrics (`Precision@K`, `Recall@K`, `MRR@K`) are completely excluded from active code.
- **Strict Error Transparency**: If the embedding or reranker model cannot load, `RetrievalEngineError` is raised (`HTTP 503 Service Unavailable` on `/api/v1/navigator/search` and safe abstention inside `RetrievalAnswerAgent`), with zero silent fallback.
- **Backend RBAC Filtering First**: Retrieval candidate sets are restricted to caller-authorized `document_id`s before scoring or generation.

---

## 2. Two-Stage Retrieval Architecture

### Stage 1: Sentence Transformer Embeddings + FAISS `IndexFlatL2`
- **Model**: `sentence-transformers/all-MiniLM-L6-v2` (384-dimensional unnormalized `float32` embeddings on CPU).
- **Content-Hashed Cache**: Chunk embeddings are keyed by SHA-256 `content_hash` in `data/vector_store/embeddings_cache.pkl` so unchanged chunks avoid redundant inference during restarts or partial deletions.
- **Vector Index**: Stored in `faiss.IndexFlatL2` (`faiss.METRIC_L2`) persisted at `data/vector_store/faiss_l2.index`, paired with `data/vector_store/chunks_metadata.json`.
- **Search Modes** (`/api/v1/navigator/search`):
  - `reranked` *(default)*: FAISS L2 retrieves up to `max(top_k * 4, 20)` authorized candidates -> Cross-Encoder reranks -> deduplicates adjacent chunk overlaps.
  - `faiss_l2` / `semantic`: Exact Euclidean L2 search bounded score `1 / (1 + sqrt(L2^2))`.
  - `exact`: Case-insensitive token match over authorized chunks ranked via Cross-Encoder.

### Stage 2: Cross-Encoder Pairwise Reranking
- **Model**: `cross-encoder/ms-marco-MiniLM-L-6-v2` scores `(query, chunk_text)` pairs jointly.
- Resolves fine-grained policy distinctions (such as *annual leave* vs. *sick leave* within the same handbook) that bi-encoders or lexical counts alone can conflate.
- Concise 1–3 sentence focused snippets, inferred section headers, and query highlight tokens are formatted by `passage_extractor.py`, while full chunks remain available via **View Full Passage**.

---

## 3. GraphRAG & Grounded Answer Generation

### Knowledge Graph Expansion (`knowledge_graph.py`)
- Extracts entities (`PERSON`, `ORG`, `TECH`, `POLICY`, `PRODUCT`) and relationships (`MANAGES`, `DEVELOPS`, `OPERATES_IN`, `GOVERNS`, `INTEGRATES_WITH`) during document ingestion.
- At query time (`enable_graphrag=True`), queries only edges tied to authorized `document_id`s so restricted entities never leak across roles.

### Gemini Integration & Citation Gate (`rag_assistant.py`)
- Uses official `google-genai` (`gemini-flash-latest`, `temperature=0.05`, structured JSON schema) strictly grounded in retrieved chunks and authorized GraphRAG relations, with deterministic extractive synthesis fallback when Gemini is unconfigured or unreachable.
- Enforces the 5-point evidence verification gate inside `RetrievalAnswerAgent` (`verify_citations`), safely abstaining whenever retrieved context does not support a claim.

---

## 4. Index Synchronization on Delete & Startup
- Deleting a document (`DELETE /api/v1/navigator/documents/{id}`) deletes disk files, SQLite `documents`/`chunks`/`entities`/`relations` records, removes its vectors, and rebuilds `faiss_l2.index` cleanly from cached embeddings.
- On FastAPI startup (`lifespan` + module init), `vector_index_service.sync_with_database()` reconciles `chunks_metadata.json` and `faiss_l2.index` with SQLite so restarts remain 100% consistent.
