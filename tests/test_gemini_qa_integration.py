"""
Automated Tests for Google Gemini (google-genai) Question-Answering Integration,
Strict Evidence Grounding, Abstention, RBAC Isolation, and API Key Security.
"""

import io
import json
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.config import settings
from backend.app.services.rag_assistant import rag_assistant_service

client = TestClient(app)


def _login(email: str, password: str) -> str:
    res = client.post(
        f"{settings.API_V1_STR}/auth/login",
        json={"email": email, "password": password},
    )
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["access_token"]


def _make_mock_genai_module(response_payload: dict, captured_prompts: list | None = None):
    """Creates a mock google.genai module compatible with `from google import genai`."""
    mock_client = MagicMock()

    def _generate_content(model, contents, config=None):
        if captured_prompts is not None:
            captured_prompts.append({"model": model, "contents": contents})
        return SimpleNamespace(text=json.dumps(response_payload))

    mock_client.models.generate_content.side_effect = _generate_content
    mock_genai = MagicMock()
    mock_genai.Client.return_value = mock_client
    return mock_genai, mock_client


def test_gemini_qa_grounded_synthesis_with_citations_and_graphrag():
    """Verify /ask uses Gemini (google-genai) when GEMINI_API_KEY is configured and preserves citations & GraphRAG."""
    captured = []
    mock_genai, mock_client = _make_mock_genai_module(
        {
            "answerable": True,
            "direct_answer": "Enterprise data at rest must be encrypted using **AES-256** [1].",
            "cited_source_indices": [1],
            "section": "Data Encryption",
            "abstention_reason": None,
        },
        captured_prompts=captured,
    )

    with patch.object(rag_assistant_service, "_get_gemini_api_key", return_value="AIzaFakeUnitTestKeyNotReal123456"), \
         patch("google.genai.Client", mock_genai.Client):
        res = client.post(
            f"{settings.API_V1_STR}/navigator/ask",
            json={
                "question": "What encryption standard is required for enterprise data at rest?",
                "enable_graphrag": True,
                "top_k": 3,
            },
        )

    assert res.status_code == 200
    data = res.json()
    assert data["is_grounded"] is True
    assert "AES-256" in data["answer"]
    assert data["synthesis_engine"] in ("gemini_llm_verified", "graphrag_gemini_llm_verified")
    assert data["agent_workflow"] == "LangGraph RetrievalAnswerAgent"
    assert data["verification_status"] in ("verified", "partially_verified")
    assert len(data["sources"]) >= 1
    assert data["sources"][0]["verified"] is True
    assert len(captured) >= 1
    assert captured[0]["model"].startswith("gemini")
    mock_genai.Client.assert_called_with(api_key="AIzaFakeUnitTestKeyNotReal123456")


def test_gemini_qa_strict_abstention_when_missing_evidence():
    """Verify Gemini returning answerable=false triggers strict safe abstention without guessing."""
    mock_genai, _ = _make_mock_genai_module(
        {
            "answerable": False,
            "direct_answer": "",
            "cited_source_indices": [],
            "section": None,
            "abstention_reason": "Annual revenue figures are not present in retrieved context.",
        }
    )

    with patch.object(rag_assistant_service, "_get_gemini_api_key", return_value="AIzaFakeUnitTestKeyNotReal123456"), \
         patch("google.genai.Client", mock_genai.Client):
        res = client.post(
            f"{settings.API_V1_STR}/navigator/ask",
            json={
                "question": "What is the company annual revenue for 2025 according to policy?",
                "enable_graphrag": False,
                "top_k": 3,
            },
        )

    assert res.status_code == 200
    data = res.json()
    assert data["is_grounded"] is False
    assert data["verification_status"] == "abstained"
    assert data["confidence"] == 0.0
    assert data["sources"] == []
    assert "insufficient information" in data["answer"].lower() or "could not find" in data["answer"].lower()


def test_gemini_hallucination_rejected_and_falls_back_safely():
    """Verify hallucinated numbers from LLM fail validate_answer_evidence and fall back safely."""
    mock_genai, _ = _make_mock_genai_module(
        {
            "answerable": True,
            "direct_answer": "Production encryption keys must be rotated every 9999 days per space directive 8842.",
            "cited_source_indices": [1],
            "section": "Encryption Key Management",
            "abstention_reason": None,
        }
    )

    with patch.object(rag_assistant_service, "_get_gemini_api_key", return_value="AIzaFakeUnitTestKeyNotReal123456"), \
         patch("google.genai.Client", mock_genai.Client):
        res = client.post(
            f"{settings.API_V1_STR}/navigator/ask",
            json={
                "question": "How often must production encryption keys be rotated?",
                "enable_graphrag": False,
                "top_k": 3,
            },
        )

    assert res.status_code == 200
    data = res.json()
    assert "9999" not in data["answer"]
    assert data["is_grounded"] is True
    assert "90 days" in data["answer"]


def test_gemini_rbac_isolation_never_exposes_restricted_docs_to_gemini():
    """Verify restricted documents are blocked BEFORE reaching Gemini context for unauthorized roles."""
    admin_tok = _login("admin@eknavigator.com", "Admin@123456")
    worker_tok = _login("worker@eknavigator.com", "Worker@123456")
    analyst_tok = _login("analyst@eknavigator.com", "Analyst@123456")

    secret_token = f"SapphireVault-{uuid.uuid4().hex[:6]}"
    doc_text = f"Restricted Executive Security Ledger. Confidential vault phrase is {secret_token}."

    v_res = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers={"Authorization": f"Bearer {admin_tok}"},
        data={"access_level": "restricted", "allowed_roles": "admin"},
        files={"file": (f"vault_{secret_token}.txt", io.BytesIO(doc_text.encode("utf-8")), "text/plain")},
    )
    assert v_res.status_code == 200 and v_res.json()["decision"] == "ACCEPT"

    c_res = client.post(
        f"{settings.API_V1_STR}/navigator/documents/confirm-upload",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={
            "validation_id": v_res.json()["validation_id"],
            "access_level": "restricted",
            "allowed_roles": "admin",
        },
    )
    assert c_res.status_code == 200
    doc_id = c_res.json()["id"]

    try:
        # 1. Knowledge Worker and Analyst must NEVER send restricted text to Gemini or receive it
        for role_tok in (worker_tok, analyst_tok):
            captured = []
            mock_genai, _ = _make_mock_genai_module(
                {
                    "answerable": False,
                    "direct_answer": "",
                    "cited_source_indices": [],
                    "section": None,
                    "abstention_reason": "No authorized information.",
                },
                captured_prompts=captured,
            )
            with patch.object(rag_assistant_service, "_get_gemini_api_key", return_value="AIzaFakeUnitTestKeyNotReal123456"), \
                 patch("google.genai.Client", mock_genai.Client):
                ask_res = client.post(
                    f"{settings.API_V1_STR}/navigator/ask",
                    headers={"Authorization": f"Bearer {role_tok}"},
                    json={
                        "question": "What is the confidential executive security ledger key phrase?",
                        "enable_graphrag": True,
                    },
                )
            assert ask_res.status_code == 200
            body = ask_res.json()
            assert secret_token not in body["answer"]
            for call in captured:
                assert secret_token not in str(call["contents"])

        # 2. Admin CAN access and Gemini receives authorized context
        admin_captured = []
        mock_genai_admin, _ = _make_mock_genai_module(
            {
                "answerable": True,
                "direct_answer": f"The confidential vault phrase is {secret_token} [1].",
                "cited_source_indices": [1],
                "section": "General Policy",
                "abstention_reason": None,
            },
            captured_prompts=admin_captured,
        )
        with patch.object(rag_assistant_service, "_get_gemini_api_key", return_value="AIzaFakeUnitTestKeyNotReal123456"), \
             patch("google.genai.Client", mock_genai_admin.Client):
            ask_admin = client.post(
                f"{settings.API_V1_STR}/navigator/ask",
                headers={"Authorization": f"Bearer {admin_tok}"},
                json={
                    "question": "What is the confidential vault phrase in the executive ledger?",
                    "document_filter": doc_id,
                    "enable_graphrag": False,
                },
            )
        assert ask_admin.status_code == 200
        assert secret_token in ask_admin.json()["answer"]
        assert ask_admin.json()["synthesis_engine"] == "gemini_llm_verified"
        assert len(admin_captured) == 1
        assert secret_token in str(admin_captured[0]["contents"])
    finally:
        client.delete(
            f"{settings.API_V1_STR}/navigator/documents/{doc_id}",
            headers={"Authorization": f"Bearer {admin_tok}"},
        )


def test_api_key_security_and_non_exposure():
    """Verify .gitignore excludes .env and secret GEMINI_API_KEY never leaks in API/UI/error responses."""
    repo_root = Path(__file__).resolve().parent.parent
    gitignore_text = (repo_root / ".gitignore").read_text(encoding="utf-8")
    assert ".env" in gitignore_text

    fake_secret = "AIzaUltraSecretShouldNeverAppearAnywhere9988"
    admin_tok = _login("admin@eknavigator.com", "Admin@123456")

    # Simulate an upstream exception containing the key; ensure backend catches and never returns it
    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = RuntimeError(f"Upstream error for {fake_secret}")

    with patch.object(rag_assistant_service, "_get_gemini_api_key", return_value=fake_secret), \
         patch("google.genai.Client", return_value=mock_client):
        endpoints = [
            client.get(f"{settings.API_V1_STR}/health"),
            client.get(f"{settings.API_V1_STR}/system/info"),
            client.get(f"{settings.API_V1_STR}/admin/system-health", headers={"Authorization": f"Bearer {admin_tok}"}),
            client.post(
                f"{settings.API_V1_STR}/navigator/ask",
                headers={"Authorization": f"Bearer {admin_tok}"},
                json={"question": "What is the standard encryption for data at rest?", "enable_graphrag": False},
            ),
            client.get(f"{settings.API_V1_STR}/navigator/agents/activity", headers={"Authorization": f"Bearer {admin_tok}"}),
            client.get("/app/"),
            client.get("/app/app.js"),
        ]
        for resp in endpoints:
            assert fake_secret not in resp.text
            if any(p in str(resp.url) for p in ("/health", "/system/info", "/admin/system-health", "/app/")):
                assert "GEMINI_API_KEY" not in resp.text

    frontend_html = (repo_root / "frontend" / "index.html").read_text(encoding="utf-8")
    frontend_js = (repo_root / "frontend" / "app.js").read_text(encoding="utf-8")
    assert "GEMINI_API_KEY" not in frontend_html
    assert "GEMINI_API_KEY" not in frontend_js
    assert "AIza" not in frontend_html
    assert "AIza" not in frontend_js
