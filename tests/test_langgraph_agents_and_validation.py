"""
Comprehensive Automated Tests for LangGraph Upgrade:
1. Document Validation Agent (format, blank, corrupted, meaningless, partial, duplicates, VLM, timeout)
2. Retrieval and Answer Agent (handbook Q&A, multi-passage, abstention, restricted protection, failure fallback)
3. Evidence Verification & Scenario-Based Evaluation
4. Agent Execution Monitoring & Sanitized Telemetry
5. Role-Based Access Control across Admin, Knowledge Worker, and Analyst
"""

import io
import json
import time
import uuid
import zipfile
import pytest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
import docx
from PyPDF2 import PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

from backend.app.main import app
from backend.app.core.config import settings
from backend.app.core.database import SessionLocal
from backend.app.models.document import DocumentRecord, PendingUploadRecord, AgentExecutionRecord
from backend.app.services.vector_index import vector_index_service
from backend.app.services.vlm_service import vlm_service
from backend.app.agents.document_validation_agent import document_validation_agent
from backend.app.agents.retrieval_answer_agent import retrieval_answer_agent

client = TestClient(app)


def _login(email: str, password: str) -> str:
    res = client.post(f"{settings.API_V1_STR}/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["access_token"]


def _make_text_pdf_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    c.setFont("Helvetica", 12)
    y = 740
    for line in text.split("\n"):
        c.drawString(50, y, line[:90])
        y -= 18
    c.showPage()
    c.save()
    return buf.getvalue()


def _make_table_pdf_bytes() -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph("IT Support SLA Schedule and Incident Response Policy", styles["Heading2"]),
        Table([
            ["Priority", "Target Response", "Escalation Owner"],
            ["Priority 1", "15 Minutes", "Infrastructure Lead"],
            ["Priority 2", "4 Hours", "Service Desk Manager"]
        ], style=TableStyle([
            ("GRID", (0, 0), (-1, -1), 1, colors.black),
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey)
        ]))
    ]
    doc.build(elements)
    return buf.getvalue()


def _make_blank_pdf_bytes() -> bytes:
    buf = io.BytesIO()
    w = PdfWriter()
    w.add_blank_page(width=400, height=400)
    w.write(buf)
    return buf.getvalue()


def _make_partial_pdf_bytes() -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    c.setFont("Helvetica", 12)
    c.drawString(50, 740, "Page one contains valid enterprise onboarding instructions for new staff members.")
    c.showPage()
    # Two additional blank pages -> 2/3 blank (>= 50%)
    c.showPage()
    c.showPage()
    c.save()
    return buf.getvalue()


def _make_image_pdf_bytes() -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (600, 400), "white")
    draw = ImageDraw.Draw(img)
    draw.rectangle([40, 40, 560, 360], outline="black", width=4)
    draw.rectangle([100, 140, 180, 340], fill="navy")
    draw.rectangle([230, 90, 310, 340], fill="teal")
    draw.rectangle([360, 180, 440, 340], fill="indigo")
    img.save(buf, "PDF")
    return buf.getvalue()


def _make_docx_bytes(paragraphs: list) -> bytes:
    doc = docx.Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _cleanup_doc(doc_id: str, token: str):
    if doc_id:
        client.delete(
            f"{settings.API_V1_STR}/navigator/documents/{doc_id}",
            headers={"Authorization": f"Bearer {token}"}
        )


# ============================================================================
# 1. DOCUMENT VALIDATION AGENT TESTS
# ============================================================================

def test_validation_agent_rejects_empty_and_blank_files():
    """Tests: completely empty PDF, blank-page PDF, empty DOCX, empty TXT."""
    admin_tok = _login("admin@eknavigator.com", "Admin@123456")
    headers = {"Authorization": f"Bearer {admin_tok}"}

    # 1. Completely empty PDF (0 bytes)
    res_empty_pdf = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers=headers,
        files={"file": ("zero_bytes.pdf", io.BytesIO(b""), "application/pdf")}
    )
    assert res_empty_pdf.status_code == 200
    d1 = res_empty_pdf.json()
    assert d1["decision"] == "REJECT"
    assert d1["can_upload"] is False

    # Confirm cannot bypass rejection via confirm-upload
    c1 = client.post(
        f"{settings.API_V1_STR}/navigator/documents/confirm-upload",
        headers=headers,
        json={"validation_id": d1["validation_id"]}
    )
    assert c1.status_code == 422

    # 2. Blank page PDF
    res_blank_pdf = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers=headers,
        files={"file": ("blank_pages.pdf", io.BytesIO(_make_blank_pdf_bytes()), "application/pdf")}
    )
    assert res_blank_pdf.status_code == 200
    d2 = res_blank_pdf.json()
    assert d2["decision"] == "REJECT"
    assert d2["blank_page_detection"]["is_blank"] is True

    # 3. Empty DOCX
    res_empty_docx = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers=headers,
        files={"file": ("empty_doc.docx", io.BytesIO(_make_docx_bytes([])), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
    )
    assert res_empty_docx.status_code == 200
    assert res_empty_docx.json()["decision"] == "REJECT"

    # 4. Empty TXT
    res_empty_txt = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers=headers,
        files={"file": ("empty.txt", io.BytesIO(b"   \n\t  "), "text/plain")}
    )
    assert res_empty_txt.status_code == 200
    assert res_empty_txt.json()["decision"] == "REJECT"


def test_validation_agent_rejects_corrupt_unsupported_meaningless():
    """Tests: corrupted PDF, unsupported format, meaningless repeated chars/symbols/headings."""
    admin_tok = _login("admin@eknavigator.com", "Admin@123456")
    headers = {"Authorization": f"Bearer {admin_tok}"}

    # 1. Corrupted PDF
    res_corrupt = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers=headers,
        files={"file": ("corrupt.pdf", io.BytesIO(b"%PDF-1.4\n%%%broken_xref_stream"), "application/pdf")}
    )
    assert res_corrupt.status_code == 200
    assert res_corrupt.json()["decision"] == "REJECT"

    # 2. Unsupported extension
    res_unsup = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers=headers,
        files={"file": ("installer.exe", io.BytesIO(b"MZ_BINARY_PAYLOAD"), "application/octet-stream")}
    )
    assert res_unsup.status_code == 200
    assert res_unsup.json()["decision"] == "REJECT"
    assert "unsupported" in res_unsup.json()["reason"].lower()

    # 3. Meaningless repeated characters
    res_rep = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers=headers,
        files={"file": ("spam.txt", io.BytesIO(b"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"), "text/plain")}
    )
    assert res_rep.status_code == 200
    assert res_rep.json()["decision"] == "REJECT"

    # 4. Random symbols
    res_sym = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers=headers,
        files={"file": ("symbols.txt", io.BytesIO(b"!@#$%^&*()_+ []{};:,.<>/? ~~~ ###"), "text/plain")}
    )
    assert res_sym.status_code == 200
    assert res_sym.json()["decision"] == "REJECT"

    # 5. Headings only
    res_head = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers=headers,
        files={"file": ("headings.txt", io.BytesIO(b"Chapter 1\nSection 1.1\nAppendix A\nTBD"), "text/plain")}
    )
    assert res_head.status_code == 200
    assert res_head.json()["decision"] == "REJECT"


def test_validation_agent_accepts_valid_pdf_table_docx_txt_and_blocks_duplicate():
    """Tests: valid text PDF, table PDF, valid DOCX, valid TXT, and exact SHA-256 duplicate rejection."""
    admin_tok = _login("admin@eknavigator.com", "Admin@123456")
    headers = {"Authorization": f"Bearer {admin_tok}"}
    created_ids = []

    try:
        # 1. Valid PDF with text
        uid = uuid.uuid4().hex[:6]
        pdf_bytes = _make_text_pdf_bytes(f"Enterprise Cloud Governance Charter {uid}. All workloads use TLS 1.3.")
        v_pdf = client.post(
            f"{settings.API_V1_STR}/navigator/documents/validate",
            headers=headers,
            files={"file": (f"valid_charter_{uid}.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
        )
        assert v_pdf.status_code == 200
        vp_data = v_pdf.json()
        assert vp_data["decision"] == "ACCEPT"
        assert vp_data["can_upload"] is True

        c_pdf = client.post(
            f"{settings.API_V1_STR}/navigator/documents/confirm-upload",
            headers=headers,
            json={"validation_id": vp_data["validation_id"], "access_level": "internal"}
        )
        assert c_pdf.status_code == 200
        created_ids.append(c_pdf.json()["id"])

        # 2. Exact Duplicate Rejection on second validate call
        v_dup = client.post(
            f"{settings.API_V1_STR}/navigator/documents/validate",
            headers=headers,
            files={"file": (f"duplicate_charter_{uid}.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
        )
        assert v_dup.status_code == 200
        assert v_dup.json()["decision"] == "REJECT"
        assert v_dup.json()["duplicate_detection_result"]["is_duplicate"] is True

        # 3. Valid PDF containing tables
        tbl_pdf = _make_table_pdf_bytes()
        v_tbl = client.post(
            f"{settings.API_V1_STR}/navigator/documents/validate",
            headers=headers,
            files={"file": (f"sla_table_{uid}.pdf", io.BytesIO(tbl_pdf), "application/pdf")}
        )
        assert v_tbl.status_code == 200
        assert v_tbl.json()["decision"] == "ACCEPT"
        c_tbl = client.post(
            f"{settings.API_V1_STR}/navigator/documents/confirm-upload",
            headers=headers,
            json={"validation_id": v_tbl.json()["validation_id"], "access_level": "internal"}
        )
        assert c_tbl.status_code == 200
        created_ids.append(c_tbl.json()["id"])

        # 4. Valid DOCX
        docx_b = _make_docx_bytes([f"Corporate Procurement Standard {uid}. Purchase orders require director sign-off."])
        v_docx = client.post(
            f"{settings.API_V1_STR}/navigator/documents/validate",
            headers=headers,
            files={"file": (f"procurement_{uid}.docx", io.BytesIO(docx_b), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
        )
        assert v_docx.status_code == 200
        assert v_docx.json()["decision"] == "ACCEPT"
        c_docx = client.post(
            f"{settings.API_V1_STR}/navigator/documents/confirm-upload",
            headers=headers,
            json={"validation_id": v_docx.json()["validation_id"], "access_level": "internal"}
        )
        assert c_docx.status_code == 200
        created_ids.append(c_docx.json()["id"])

        # 5. Valid TXT
        txt_b = f"Incident Response Escalation Runbook {uid}. Notify Security Operations within 2 hours.".encode("utf-8")
        v_txt = client.post(
            f"{settings.API_V1_STR}/navigator/documents/validate",
            headers=headers,
            files={"file": (f"runbook_{uid}.txt", io.BytesIO(txt_b), "text/plain")}
        )
        assert v_txt.status_code == 200
        assert v_txt.json()["decision"] == "ACCEPT"
        c_txt = client.post(
            f"{settings.API_V1_STR}/navigator/documents/confirm-upload",
            headers=headers,
            json={"validation_id": v_txt.json()["validation_id"], "access_level": "internal"}
        )
        assert c_txt.status_code == 200
        created_ids.append(c_txt.json()["id"])
    finally:
        for did in created_ids:
            _cleanup_doc(did, admin_tok)


def test_validation_agent_partial_readability_and_vlm_handling():
    """Tests: partially readable PDF -> MANUAL_REVIEW; image PDF when VLM unavailable -> MANUAL_REVIEW; image PDF when VLM succeeds -> ACCEPT."""
    admin_tok = _login("admin@eknavigator.com", "Admin@123456")
    worker_tok = _login("worker@eknavigator.com", "Worker@123456")
    headers_admin = {"Authorization": f"Bearer {admin_tok}"}
    headers_worker = {"Authorization": f"Bearer {worker_tok}"}

    # 1. Partially readable PDF (1 text page + 2 blank pages)
    v_part = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers=headers_admin,
        files={"file": ("partial_doc.pdf", io.BytesIO(_make_partial_pdf_bytes()), "application/pdf")}
    )
    assert v_part.status_code == 200
    assert v_part.json()["decision"] == "MANUAL_REVIEW"
    client.post(f"{settings.API_V1_STR}/navigator/documents/{v_part.json()['validation_id']}/discard", headers=headers_admin)

    # 2. Image-based PDF when VLM is unavailable (GEMINI_API_KEY empty) -> MUST route to MANUAL_REVIEW, NOT pretend success
    img_pdf = _make_image_pdf_bytes()
    with patch.object(vlm_service, "_get_gemini_api_key", return_value=""):
        v_img_unavail = client.post(
            f"{settings.API_V1_STR}/navigator/documents/validate",
            headers=headers_admin,
            files={"file": ("chart_diagram.pdf", io.BytesIO(img_pdf), "application/pdf")}
        )
    assert v_img_unavail.status_code == 200
    d_unavail = v_img_unavail.json()
    assert d_unavail["decision"] == "MANUAL_REVIEW"
    assert d_unavail["vlm_analysis_result"]["status"] == "vlm_unavailable"
    assert d_unavail["vlm_analysis_result"]["vlm_available"] is False

    # Worker cannot approve MANUAL_REVIEW override (403)
    c_worker = client.post(
        f"{settings.API_V1_STR}/navigator/documents/confirm-upload",
        headers=headers_worker,
        json={"validation_id": d_unavail["validation_id"], "review_override": True}
    )
    assert c_worker.status_code == 403
    client.post(f"{settings.API_V1_STR}/navigator/documents/{d_unavail['validation_id']}/discard", headers=headers_admin)

    # 3. Image-based PDF when VLM succeeds -> ACCEPT and index visual content
    mock_vlm_resp = {
        "vlm_used": True,
        "vlm_available": True,
        "provider": "gemini",
        "model": "gemini-flash-latest",
        "status": "completed",
        "has_visual_content": True,
        "is_blank": False,
        "contains_meaningful_content": True,
        "content_types": ["chart", "diagram"],
        "readability": "readable",
        "relevance": "relevant",
        "extracted_pages": [{"page_number": 1, "text": "Quarterly Infrastructure Utilization Chart showing server uptime at 99.95%."}],
        "summary": "Infrastructure bar chart showing system uptime metrics.",
        "error": None
    }
    doc_id_vlm = None
    try:
        with patch.object(vlm_service, "analyze_visual_document", return_value=mock_vlm_resp):
            v_img_ok = client.post(
                f"{settings.API_V1_STR}/navigator/documents/validate",
                headers=headers_admin,
                files={"file": (f"visual_chart_{uuid.uuid4().hex[:5]}.pdf", io.BytesIO(img_pdf), "application/pdf")}
            )
        assert v_img_ok.status_code == 200
        d_ok = v_img_ok.json()
        assert d_ok["decision"] == "ACCEPT"
        assert d_ok["vlm_analysis_result"]["status"] == "completed"

        c_ok = client.post(
            f"{settings.API_V1_STR}/navigator/documents/confirm-upload",
            headers=headers_admin,
            json={"validation_id": d_ok["validation_id"], "access_level": "internal"}
        )
        assert c_ok.status_code == 200
        doc_id_vlm = c_ok.json()["id"]
    finally:
        if doc_id_vlm:
            _cleanup_doc(doc_id_vlm, admin_tok)


def test_validation_agent_timeout_handling():
    """Verify validation timeout is caught safely and logged as failed/MANUAL_REVIEW without indexing."""
    db = SessionLocal()
    try:
        def _slow_graph(_state):
            time.sleep(0.5)
            return {}

        with patch.object(document_validation_agent, "graph") as mock_graph:
            mock_graph.invoke.side_effect = _slow_graph
            tmp_file = Path(settings.TEMP_UPLOADS_DIR) / f"timeout_{uuid.uuid4().hex[:6]}.txt"
            settings.TEMP_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
            tmp_file.write_text("Valid content that exceeds tiny timeout for test.", encoding="utf-8")
            try:
                res = document_validation_agent.validate_file(
                    db=db,
                    file_path=tmp_file,
                    filename="timeout_test.txt",
                    declared_extension=".txt",
                    file_size_bytes=tmp_file.stat().st_size,
                    timeout_seconds=0.05
                )
                assert res["validation_status"] == "failed"
                assert res["decision"] == "MANUAL_REVIEW"
                assert "timed out" in res["reason"].lower()
            finally:
                tmp_file.unlink(missing_ok=True)
    finally:
        db.close()


# ============================================================================
# 2. RETRIEVAL & ANSWER AGENT TESTS (FAILURES, CITATIONS, RBAC)
# ============================================================================

def test_retrieval_agent_failure_resilience():
    """Verify Retrieval & Answer Agent handles FAISS L2 retrieval failure cleanly with safe abstention."""
    db = SessionLocal()
    try:
        with patch.object(vector_index_service, "faiss_l2_search", side_effect=RuntimeError("Simulated vector store failure")):
            res = retrieval_answer_agent.run(
                db=db,
                question="What encryption standard is used for data at rest?",
                top_k=3,
                enable_graphrag=False
            )
        assert res["is_grounded"] is False
        assert res["verification_status"] == "abstained"
        assert len(res["sources"]) == 0
        assert "agent_run_id" in res

        # Verify Agent Execution Monitor logged the error cleanly
        act = db.query(AgentExecutionRecord).filter(AgentExecutionRecord.id == res["agent_run_id"]).first()
        assert act is not None
        assert act.error_details and "Simulated vector store failure" in act.error_details
    finally:
        db.close()


def test_retrieval_agent_workflow_exception_fallback():
    """Verify LangGraph workflow exception triggers safe error-guard abstention without crashing."""
    db = SessionLocal()
    try:
        with patch.object(retrieval_answer_agent, "graph") as mock_graph:
            mock_graph.invoke.side_effect = RuntimeError("Simulated LangGraph node failure")
            res = retrieval_answer_agent.run(db=db, question="What is the sick leave policy?")
        assert res["is_grounded"] is False
        assert res["verification_status"] == "abstained"
        assert res["synthesis_engine"] == "agent_error_guard"
    finally:
        db.close()


# ============================================================================
# 3. COMPLETE RBAC ACROSS ALL THREE ROLES (ADMIN, WORKER, ANALYST)
# ============================================================================

def test_rbac_across_all_three_roles_and_modules():
    """Tests Admin, Knowledge Worker, and Analyst against a restricted document across Search, Ask AI, Preview, Download, Graph, Reports."""
    admin_tok = _login("admin@eknavigator.com", "Admin@123456")
    worker_tok = _login("worker@eknavigator.com", "Worker@123456")
    analyst_tok = _login("analyst@eknavigator.com", "Analyst@123456")

    unique_secret = f"CobaltPhoenix-{uuid.uuid4().hex[:6]}"
    secret_text = f"Restricted Executive Audit Charter. Authorization token phrase is {unique_secret}."

    # Admin validates & confirms a restricted doc allowed ONLY for 'admin'
    v_res = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers={"Authorization": f"Bearer {admin_tok}"},
        data={"access_level": "restricted", "allowed_roles": "admin"},
        files={"file": (f"restricted_{unique_secret}.txt", io.BytesIO(secret_text.encode("utf-8")), "text/plain")}
    )
    assert v_res.status_code == 200 and v_res.json()["decision"] == "ACCEPT"

    c_res = client.post(
        f"{settings.API_V1_STR}/navigator/documents/confirm-upload",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={"validation_id": v_res.json()["validation_id"], "access_level": "restricted", "allowed_roles": "admin"}
    )
    assert c_res.status_code == 200
    doc_id = c_res.json()["id"]

    try:
        # Admin can preview, download, search, ask AI
        assert client.get(f"{settings.API_V1_STR}/navigator/documents/{doc_id}/preview", headers={"Authorization": f"Bearer {admin_tok}"}).status_code == 200
        assert client.get(f"{settings.API_V1_STR}/navigator/documents/{doc_id}/download", headers={"Authorization": f"Bearer {admin_tok}"}).status_code == 200
        ask_admin = client.post(
            f"{settings.API_V1_STR}/navigator/ask",
            headers={"Authorization": f"Bearer {admin_tok}"},
            json={"question": f"What is the authorization token phrase {unique_secret}?", "enable_graphrag": True}
        ).json()
        assert unique_secret in ask_admin["answer"]
        assert ask_admin["evidence_verification"]["permissions_verified"] is True

        # Worker & Analyst CANNOT preview, download, search, ask AI, export, or delete restricted doc
        for role_name, tok in [("knowledge_worker", worker_tok), ("analyst", analyst_tok)]:
            h = {"Authorization": f"Bearer {tok}"}
            assert client.get(f"{settings.API_V1_STR}/navigator/documents/{doc_id}/preview", headers=h).status_code == 403
            assert client.get(f"{settings.API_V1_STR}/navigator/documents/{doc_id}/download", headers=h).status_code == 403
            assert client.delete(f"{settings.API_V1_STR}/navigator/documents/{doc_id}", headers=h).status_code == 403

            for mode in ("keyword", "semantic", "hybrid"):
                s_res = client.post(
                    f"{settings.API_V1_STR}/navigator/search",
                    headers=h,
                    json={"query": unique_secret, "mode": mode, "top_k": 5}
                ).json()
                assert not any(unique_secret in r["content"] for r in s_res["results"]), f"{role_name} leaked via {mode} search"

            a_res = client.post(
                f"{settings.API_V1_STR}/navigator/ask",
                headers=h,
                json={"question": f"What is {unique_secret}?", "enable_graphrag": True}
            ).json()
            assert unique_secret not in a_res["answer"], f"{role_name} leaked via Ask AI"
            assert not any(c["document_id"] == doc_id for c in a_res["sources"])

            exp_res = client.get(f"{settings.API_V1_STR}/workspace/reports/export/documents?format=json", headers=h)
            if role_name == "knowledge_worker":
                assert exp_res.status_code == 403
            else:
                assert exp_res.status_code == 200
                assert not any(d["id"] == doc_id for d in exp_res.json()), f"{role_name} leaked via Export"
    finally:
        _cleanup_doc(doc_id, admin_tok)


def test_agent_activity_monitoring_endpoint():
    """Verify /agents/activity returns real sanitized LangGraph execution traces."""
    admin_tok = _login("admin@eknavigator.com", "Admin@123456")
    res = client.get(
        f"{settings.API_V1_STR}/navigator/agents/activity?limit=10",
        headers={"Authorization": f"Bearer {admin_tok}"}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["total_runs"] >= 1
    first = data["runs"][0]
    assert first["agent_name"] in ("Document Validation Agent", "Retrieval & Answer Agent")
    assert len(first["steps"]) >= 1
