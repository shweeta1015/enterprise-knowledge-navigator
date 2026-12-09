# Changelog

All notable changes to the **Enterprise Knowledge Navigator** project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased] - 2026-12-09 (Final Architecture, Login Role Cards & CI Release)

### Added & Upgraded
- **Modern Neural Retrieval Pipeline (`backend/app/services/vector_index.py`, `ml_engine.py`)**:
  - Replaced legacy retrieval with dense `SentenceTransformer` embeddings (`all-MiniLM-L6-v2`), SHA-256 chunk embedding caching (`embeddings_cache.pkl`), explicit `faiss.IndexFlatL2` Euclidean indexing, and pairwise `CrossEncoder` reranking (`ms-marco-MiniLM-L-6-v2`).
- **LangGraph Agent 1 – Document Validation Agent (`backend/app/agents/document_validation_agent.py`)**:
  - `StateGraph` workflow (`file_inspection` -> `duplicate_check` -> `content_extraction` -> `vlm_visual_analysis` -> `quality_analysis` -> `finalize_decision`) producing `ACCEPT` / `REJECT` / `MANUAL_REVIEW` decisions, plus safe temp/raw cleanup on failed indexing.
- **LangGraph Agent 2 – Retrieval & Answer Agent (`backend/app/agents/retrieval_answer_agent.py`)**:
  - `StateGraph` workflow (`understand_question` -> `verify_permissions` -> `embed_query` -> `faiss_l2_retrieve` -> `cross_encoder_rerank` -> `check_evidence_sufficiency` -> `generate_answer` -> `verify_citations`) with conditional retry, 5-point evidence verification gate, and safe abstention.
- **Google Gemini Integration (`google-genai`, `gemini-flash-latest`)**:
  - Configured grounded JSON Q&A (`rag_assistant.py`) and multimodal image-PDF visual inspection (`vlm_service.py`) using `gemini-flash-latest` with resilient error handling and deterministic synthesis fallback.
- **Login Page Interactive Role Cards (`frontend/index.html`, `style.css`, `app.js`)**:
  - Replaced plain role tabs with accessible, responsive **Choose Your Role** cards for Administrator, Knowledge Worker, and Analyst while preserving all authentication and RBAC flows.
- **Scenario-Based Evaluation & Telemetry (`backend/app/services/evaluation_service.py`, `agent_monitor.py`)**:
  - Replaced legacy `@K` ranking metrics with 10 live end-to-end scenarios verifying groundedness, citations, abstention, RBAC isolation, and latency, plus persistent LangGraph `agent_execution_logs`.
- **Repository & CI Finalization**:
  - Updated `requirements.txt` (`reportlab`), fixed clean-CI database test portability, added CPU PyTorch & JS syntax validation to `.github/workflows/ci.yml`, organized `docs/` (`ARCHITECTURE.md`, `TECH_STACK.md`, `SETUP_GUIDE.md`) and `data/sample_documents/`, and removed outdated/duplicate files.

## [0.2.0] - 2026-10-25 (Enterprise Full-Stack, RBAC & GraphRAG Milestone)
- Implemented JWT authentication, bcrypt hashing, custom roles, document ACLs, OTP password recovery, D3.js Knowledge Graph, collections, saved insights, notifications, and exports.

## [0.1.0] - 2026-10-06 (Sprint 1 Foundation)
- Initialized FastAPI backend, SQLAlchemy SQLite persistence, rotating logging, health diagnostics, and baseline SPA shell.
