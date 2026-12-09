# Enterprise Knowledge Navigator — Verified Technology Stack

Every component listed below reflects active source code and verified runtime behavior:

## Backend & API
- **Python 3.11+**: Core runtime (tested cleanly in CI on Python 3.11 and locally on Python 3.14).
- **FastAPI & Uvicorn**: Asynchronous REST API, OpenAPI (`/docs`), ReDoc (`/redoc`), static SPA hosting, and ASGI lifespan initialization (`backend/app/main.py`).
- **Pydantic v2 & `pydantic-settings`**: Request/response contract validation and typed `.env` configuration (`backend/app/core/config.py`, `backend/app/schemas/`).

## AI Agents, Retrieval & LLM/VLM
- **LangGraph (`langgraph`, `langchain-core`)**: Stateful graph orchestration (`StateGraph`, `TypedDict`, conditional routing edges) for both `DocumentValidationAgent` and `RetrievalAnswerAgent`.
- **Sentence Transformers (`sentence-transformers/all-MiniLM-L6-v2`)**: CPU-friendly 384-dimensional dense semantic bi-encoder for documents and queries (`backend/app/services/vector_index.py`).
- **FAISS (`faiss-cpu`)**: Exact Euclidean vector index (`faiss.IndexFlatL2`, `faiss.METRIC_L2`) persisted to `data/vector_store/faiss_l2.index`.
- **Cross-Encoder (`cross-encoder/ms-marco-MiniLM-L-6-v2`)**: Pairwise cross-attention reranking over authorized FAISS L2 candidates.
- **Google Gemini (`google-genai`, `gemini-flash-latest`)**: Evidence-grounded JSON answer synthesis (`backend/app/services/rag_assistant.py`) and multimodal image-PDF visual understanding (`backend/app/services/vlm_service.py`), paired with deterministic extractive synthesis fallback and strict abstention.
- **Unsupervised ML Analytics (`scikit-learn` KMeans)**: Semantic document clustering endpoint (`/api/v1/ml/cluster`) in `backend/app/services/ml_engine.py`.

## Document Parsing & Visual Inspection
- **`pypdf` & `PyPDF2`**: PDF page extraction and structural validation.
- **`python-docx`**: DOCX paragraph and table text extraction.
- **`pypdfium2` & `Pillow`**: High-resolution PDF page rendering and pixel/ink-density visual screening without legacy OCR.

## Data Persistence & Security
- **SQLite & SQLAlchemy 2.0 ORM**: 14+ relational tables (`users`, `roles`, `documents`, `document_chunks`, `graph_entities`, `graph_relations`, `pending_validation_uploads`, `agent_execution_logs`, `scenario_evaluation_runs`, collections, saved answers, search history, notifications, audit logs, password recovery OTPs).
- **Security**: `passlib[bcrypt]` password hashing, `PyJWT` / `python-jose` Bearer JWT signing, role & document ACL enforcement, filename sanitization, and rotating audit/application logs (`logs/app.log`).

## Frontend & DevOps
- **Frontend**: Semantic HTML5, CSS3 design system, Vanilla ES6+ JavaScript (`frontend/app.js`), and **D3.js v7** force-directed Knowledge Graph visualization. No Node build bundler is required.
- **Testing & CI**: `pytest`, `pytest-asyncio`, `reportlab` (synthetic PDF fixture generation in tests), `node --check`, GitHub Actions (`.github/workflows/ci.yml`), Docker, Docker Compose, Nginx, and Caddy configurations.
