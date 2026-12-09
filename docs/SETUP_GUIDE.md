# Enterprise Knowledge Navigator — Setup, Running & Verification Guide

## 1. Local Installation

```bash
git clone https://github.com/shweeta1015/enterprise-knowledge-navigator.git
cd enterprise-knowledge-navigator
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell)**: `.\.venv\Scripts\Activate.ps1`
- **Linux / macOS**: `source .venv/bin/activate`

Install dependencies:
```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> **Tip for CPU-only Linux environments**: Add `--extra-index-url https://download.pytorch.org/whl/cpu` before `-r requirements.txt` to avoid downloading unnecessary GPU CUDA binaries.

---

## 2. Environment Configuration (`.env`)

Copy the template file and edit secrets locally (`.env` is gitignored and never committed):
```bash
cp .env.example .env
```

Key settings in `.env`:
- `SECRET_KEY`: Random string (minimum 32 characters required when `ENVIRONMENT=production`).
- `ENABLE_DEMO_ACCOUNTS`: `true` in development/testing to seed demo Admin, Knowledge Worker, and Analyst users (`false` in production).
- `GEMINI_API_KEY`: Optional Google AI Studio API key enabling Gemini (`gemini-flash-latest`) answer synthesis and multimodal PDF inspection. When omitted, grounded extractive synthesis handles Q&A cleanly and non-blank image PDFs route safely to `MANUAL_REVIEW`.
- `EMBEDDING_MODEL` / `RERANKER_MODEL`: Default to `sentence-transformers/all-MiniLM-L6-v2` and `cross-encoder/ms-marco-MiniLM-L-6-v2` (can be set to local directory paths for offline runs).

---

## 3. Running Locally

Start both backend API and mounted frontend SPA on port `8000`:
```bash
python run.py
```

Access in your browser:
- **Public Landing & Web App**: `http://127.0.0.1:8000/`
- **Login Page (Role Cards)**: `http://127.0.0.1:8000/login`
- **Swagger / OpenAPI Docs**: `http://127.0.0.1:8000/docs`
- **Health Endpoint**: `http://127.0.0.1:8000/api/v1/health`

---

## 4. Running with Docker

```bash
cp .env.example .env
docker compose up --build
```

---

## 5. Running Tests & Verification

```bash
# Full automated test suite (91 tests across 13 suites)
python -m pytest tests -v --tb=short

# End-to-end API, RBAC & database integrity audit (29 checks)
python scripts/comprehensive_final_audit.py

# Frontend JavaScript syntax check
node --check frontend/app.js
```

---

## 6. Sample Demonstration Flow

Sample files live in `data/sample_documents/`:
- `Northstar_Employee_Policy_Handbook.pdf`
- `Demo_Questions_and_Expected_Answers.docx`

Default seeded development credentials (only when `ENABLE_DEMO_ACCOUNTS=true`):
- **Administrator**: `admin@eknavigator.com` / `Admin@123456`
- **Knowledge Worker**: `worker@eknavigator.com` / `Worker@123456`
- **Analyst**: `analyst@eknavigator.com` / `Analyst@123456`
