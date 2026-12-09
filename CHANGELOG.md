# Changelog

All notable changes to the **Enterprise Knowledge Navigator** project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased] - 2026-12-09

### Added
- **LangGraph Agent 1 – Document Validation Agent (`backend/app/agents/document_validation_agent.py`)**:
  - Multi-node `StateGraph` workflow (`file_inspection` -> `duplicate_check` -> `content_extraction` -> `vlm_visual_analysis` -> `quality_analysis` -> `finalize_decision`).
  - Magic-byte and OOXML/PDF/TXT structural integrity checks, exact SHA-256 duplicate blocking, near-duplicate Jaccard similarity warning, blank-page detection, and readability/gibberish/headings-only analysis.
  - Two-stage upload validation API (`/api/v1/navigator/documents/validate`, `/api/v1/navigator/documents/confirm-upload`, `/api/v1/navigator/documents/{validation_id}/discard`) plus automatic validation enforcement on `/api/v1/navigator/documents/upload`.
- **LangGraph Agent 2 – Retrieval & Answer Agent (`backend/app/agents/retrieval_answer_agent.py`)**:
  - Multi-node `StateGraph` workflow (`understand_question` -> `verify_permissions` -> `retrieve_evidence` -> `generate_answer` -> `verify_evidence` with conditional retry and safe `abstain_response`).
  - Prompt injection defense, incomplete query handling, strict RBAC document authorization, Hybrid RRF + GraphRAG retrieval, and a **5-point Evidence Verification Gate** (passage relevance, claim-to-evidence support, unsupported-fact prevention, SQLite citation verification, and RBAC provenance validation).
- **Vision-Language Model (VLM) Integration (`backend/app/services/vlm_service.py`)**:
  - Renders PDF pages with `pypdfium2` and `Pillow` for ink-density/pixel-variance blank detection without legacy OCR.
  - Invokes Google Gemini multimodal VLM (`gemini-2.5-flash` via `google-genai`) when `GEMINI_API_KEY` is configured, with configurable `VLM_PROVIDER`, `VLM_MODEL`, and `VLM_TIMEOUT_SECONDS`.
  - Safely routes image-based PDFs to `MANUAL_REVIEW` when `GEMINI_API_KEY` is missing or VLM calls time out/fail.
- **Agent Activity Monitoring (`backend/app/services/agent_monitor.py`)**:
  - Persists sanitized LangGraph node traces, statuses, outcomes, and execution latencies into `agent_execution_logs`.
  - Exposed via `/api/v1/navigator/agents/activity` and a dedicated **Agent Activity** monitoring view in the web UI, alongside expandable step traces in Ask AI.
- **Extractive Passage Extraction (`backend/app/services/passage_extractor.py`)**:
  - Extracts focused 1–3 sentence snippets, infers section headings, highlights query terms, and supports expandable full-passage inspection in Search results.
- **Practical Scenario-Based Evaluation (`backend/app/services/evaluation_service.py`)**:
  - Replaces traditional ranking metrics with 10 end-to-end live scenarios covering answer retrieval, evidence relevance, document/page citations, unsupported-question abstention, permission-aware retrieval, restricted-document protection, evidence verification, irrelevant search handling, and incomplete-query handling.
  - Exposed via `/api/v1/navigator/evaluate/scenarios` (alias `/evaluate/run`) and persisted in `scenario_evaluation_runs`.
- **Database Schema & Safe Migrations (`backend/app/core/database.py`, `backend/app/models/document.py`)**:
  - Added `ensure_database_schema_upgrades(engine)` to safely upgrade existing SQLite tables (`users`, `documents`) without data loss.
  - Added `pending_validation_uploads`, `agent_execution_logs`, and `scenario_evaluation_runs` tables.
- **Automated Tests (`tests/test_langgraph_agents_and_validation.py`)**:
  - Added comprehensive tests for Document Validation Agent, VLM fallback/timeout handling, Retrieval & Answer Agent resilience, RBAC across all roles, and Agent Activity telemetry (76 total tests passing).

### Changed
- **Hybrid Retrieval & GraphRAG (`backend/app/services/vector_index.py`, `backend/app/services/rag_assistant.py`)**: Enhanced BM25 + TF-IDF dense vector Reciprocal Rank Fusion (RRF), chunk deduplication, and RBAC-filtered GraphRAG synthesis.
- **Role-Based Access Control (`backend/app/api/v1/auth.py`, `backend/app/api/v1/workspace.py`, `backend/app/api/v1/navigator.py`)**: Enforced document-level ACL isolation across search, Q&A, Knowledge Graph, collections, saved answers, agent execution logs, and exports.
- **Frontend UI (`frontend/index.html`, `frontend/app.js`)**: Added two-stage Validate -> Confirm Upload workflow, VLM inspection badges, Agent Activity view, expandable Ask AI agent step traces, and Scenario-Based Evaluation results table.
- **Configuration & Documentation (`README.md`, `.env.example`, `requirements.txt`, `backend/app/core/config.py`)**: Added LangGraph, `pypdfium2`, `pillow`, `google-genai`, and `groq` dependencies; added `VLM_*`, `AGENT_TIMEOUT_SECONDS`, and `TEMP_UPLOADS_DIR` settings; updated README architecture and setup docs.

## [0.2.0] - 2026-10-25 (Enterprise Full-Stack, RBAC & GraphRAG Milestone)

### Added
- **Multi-Mode Search & Knowledge Graph**: Implemented BM25 exact keyword search, TF-IDF cosine semantic search, Hybrid RRF fusion, and D3.js Knowledge Graph with GraphRAG multi-hop traversal.
- **Authentication & Role-Based Access Control**: Implemented JWT authentication, bcrypt password hashing, Admin / Knowledge Worker / Knowledge Analyst built-in roles, custom admin-defined roles, document ACL isolation (`public`, `internal`, `confidential`, `restricted`), OTP password recovery, and tamper-evident audit logs.
- **Workspace Features**: Added document collections, saved Q&A bookmarks, search history, notifications, user profile preferences, and CSV/JSON export endpoints.

## [0.1.0] - 2026-10-06 (Sprint 1 Milestone)

### Added
- **Repository Architecture**: Initialized enterprise-grade continuous repository layout (`backend/`, `frontend/`, `data/`, `docs/`, `tests/`, `config/`, `evaluation/`).
- **Core Backend Framework**: Configured FastAPI application with asynchronous lifespan handlers, dynamic CORS middleware, and OpenAPI documentation endpoints (`/docs`, `/redoc`).
- **Configuration Management**: Created `backend.app.core.config.Settings` backed by `pydantic-settings` with type safety and automatic directory verification.
- **Environment Management**: Added `.env.example` with standard defaults and secure exclusion of `.env` in `.gitignore`.
- **Structured Logging System**: Implemented rotating file logging (`logs/app.log`) and formatted console logging with debug level control.
- **Relational Persistence**: Added SQLAlchemy connection engine and ORM declarative models (`DocumentRecord`, `SystemLogRecord`) for SQLite database (`data/knowledge_navigator.db`).
- **Health Probing API**: Added `/api/v1/health`, `/api/v1/system/info`, and `/api/v1/ping` endpoints verifying live database connectivity and storage directory status.
- **Frontend Dashboard**: Created modern single-page dashboard (`frontend/index.html`, `style.css`, `app.js`) mounted at `/app/` with live API probe metrics, timeline roadmap, and architecture blueprint.
- **Automated Test Suite**: Implemented pytest suite (`tests/test_foundation.py`) verifying all endpoints, DB connectivity, and static mounts.
- **Sprint 1 Report**: Published comprehensive milestone documentation in `docs/sprint-01.md`.
