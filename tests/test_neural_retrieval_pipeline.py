"""
Comprehensive Verification Suite for the Upgraded Neural Retrieval Engine:
- Sentence Transformer Embeddings (all-MiniLM-L6-v2) & Persistent SHA-256 Caching
- Explicit FAISS IndexFlatL2 (Euclidean / L2 Distance) Vector Retrieval
- Cross-Encoder Pairwise Reranking (ms-marco-MiniLM-L-6-v2)
- LangGraph Retrieval & Answer Agent Node Pipeline & Abstention
- RBAC Document/User Permission Exclusion
- Document Deletion Synchronization & Restart Index Persistence
- Explicit Error Handling (No Silent Fallback to TF-IDF, BM25, or Cosine)
- Removal Verification of Deprecated Retrieval Techniques
"""

import io
import uuid
from pathlib import Path
from unittest.mock import patch

import faiss
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.config import settings
from backend.app.core.database import SessionLocal
from backend.app.services.vector_index import VectorIndexService, vector_index_service, RetrievalEngineError
from backend.app.agents.retrieval_answer_agent import retrieval_answer_agent

client = TestClient(app)


def _login(email: str, password: str) -> str:
    res = client.post(
        f"{settings.API_V1_STR}/auth/login",
        json={"email": email, "password": password},
    )
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_1_document_embedding_and_caching():
    """Verify SentenceTransformer embeds chunks cleanly and caches unchanged chunks."""
    svc = vector_index_service
    assert svc.get_chunk_count() >= 1
    assert svc.faiss_index is not None
    assert isinstance(svc.faiss_index, faiss.IndexFlatL2)
    assert svc.faiss_index.metric_type == faiss.METRIC_L2

    sample_chunks = [
        {"chunk_index": 0, "page_number": 1, "content": "Employees receive 20 annual leave days each calendar year."}
    ]
    vec_mat1 = svc._encode_chunks_cached(list(sample_chunks))
    assert vec_mat1.shape == (1, svc.faiss_index.d)

    # Unchanged content must be served from cache without calling model.encode again
    with patch.object(svc.get_embedding_model(), "encode", side_effect=AssertionError("Should use cache!")):
        vec_mat2 = svc._encode_chunks_cached(list(sample_chunks))
    assert vec_mat2.shape == vec_mat1.shape


def test_2_query_embedding_generation():
    """Verify user question is encoded into a float32 query vector matching FAISS dimension."""
    q_vec = vector_index_service.encode_query("How many sick leave days do employees get?")
    assert q_vec.shape == (1, vector_index_service.faiss_index.d)
    assert q_vec.dtype.name == "float32"


def test_3_and_4_faiss_l2_and_cross_encoder_reranking():
    """Verify explicit FAISS L2 retrieval and Cross-Encoder pairwise reranking work end-to-end."""
    faiss_results = vector_index_service.faiss_l2_search(
        query="How many sick leave days are provided per year?",
        top_k=5,
    )
    assert len(faiss_results) >= 1
    assert faiss_results[0]["retrieval_mode"] == "faiss_l2"
    assert faiss_results[0]["l2_distance"] is not None
    assert faiss_results[0]["faiss_id"] is not None
    # Verify monotonic Euclidean L2 distance ordering
    l2_vals = [r["l2_distance"] for r in faiss_results]
    assert l2_vals == sorted(l2_vals)

    reranked = vector_index_service.reranked_search(
        query="How many sick leave days are provided per year?",
        top_k=3,
    )
    assert len(reranked) >= 1
    assert reranked[0]["retrieval_mode"] == "cross_encoder_reranked"
    assert reranked[0]["cross_encoder_score"] is not None
    assert reranked[0]["rerank_position"] == 1
    # Confirm descending Cross-Encoder relevance ordering
    ce_vals = [r["cross_encoder_score"] for r in reranked]
    assert ce_vals == sorted(ce_vals, reverse=True)


def test_5_and_6_correct_source_and_relevant_chunks():
    """Verify semantically phrased query retrieves relevant source chunk and document metadata."""
    admin_tok = _login("admin@eknavigator.com", "Admin@123456")
    hw_text = (
        f"IT Hardware Lifecycle Policy ({uuid.uuid4().hex[:6]}): "
        "Corporate laptops assigned to staff members are replaced every 36 months under normal usage."
    )
    v_res = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers={"Authorization": f"Bearer {admin_tok}"},
        files={"file": (f"laptop_lifecycle_{uuid.uuid4().hex[:6]}.txt", io.BytesIO(hw_text.encode("utf-8")), "text/plain")},
    )
    assert v_res.status_code == 200 and v_res.json()["decision"] == "ACCEPT", v_res.text
    c_res = client.post(
        f"{settings.API_V1_STR}/navigator/documents/confirm-upload",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={"validation_id": v_res.json()["validation_id"], "access_level": "internal"},
    )
    assert c_res.status_code == 200, c_res.text
    doc_id = c_res.json()["id"]
    try:
        res = client.post(
            f"{settings.API_V1_STR}/navigator/search",
            headers={"Authorization": f"Bearer {admin_tok}"},
            json={
                "query": "How long do staff members keep company laptops before hardware replacement?",
                "mode": "reranked",
                "top_k": 3,
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["total_found"] >= 1
        top = data["results"][0]
        assert "36 months" in top["content"] or "laptop" in top["content"].lower()
        assert top["filename"]
        assert top["page_number"] >= 1
    finally:
        client.delete(
            f"{settings.API_V1_STR}/navigator/documents/{doc_id}",
            headers={"Authorization": f"Bearer {admin_tok}"},
        )


def test_7_unauthorized_document_exclusion():
    """Verify restricted document is excluded from FAISS L2 & Cross-Encoder results for Worker & Analyst."""
    admin_tok = _login("admin@eknavigator.com", "Admin@123456")
    worker_tok = _login("worker@eknavigator.com", "Worker@123456")
    analyst_tok = _login("analyst@eknavigator.com", "Analyst@123456")

    secret = f"OmegaVault-{uuid.uuid4().hex[:6]}"
    text = f"Board Executive Only Protocol. Secret clearance code is {secret}."
    v_res = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers={"Authorization": f"Bearer {admin_tok}"},
        data={"access_level": "restricted", "allowed_roles": "admin"},
        files={"file": (f"board_{secret}.txt", io.BytesIO(text.encode("utf-8")), "text/plain")},
    )
    assert v_res.status_code == 200 and v_res.json()["decision"] == "ACCEPT"
    c_res = client.post(
        f"{settings.API_V1_STR}/navigator/documents/confirm-upload",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={"validation_id": v_res.json()["validation_id"], "access_level": "restricted", "allowed_roles": "admin"},
    )
    assert c_res.status_code == 200
    doc_id = c_res.json()["id"]

    try:
        for tok in (worker_tok, analyst_tok):
            for mode in ("reranked", "faiss_l2", "semantic"):
                s_res = client.post(
                    f"{settings.API_V1_STR}/navigator/search",
                    headers={"Authorization": f"Bearer {tok}"},
                    json={"query": f"Secret clearance code {secret}", "mode": mode, "top_k": 5},
                )
                assert s_res.status_code == 200
                assert not any(secret in r["content"] for r in s_res.json()["results"])
    finally:
        client.delete(
            f"{settings.API_V1_STR}/navigator/documents/{doc_id}",
            headers={"Authorization": f"Bearer {admin_tok}"},
        )


def test_8_empty_index_handling(tmp_path):
    """Verify empty index handles FAISS L2 & reranked search cleanly without errors."""
    empty_svc = VectorIndexService.__new__(VectorIndexService)
    empty_svc.store_dir = tmp_path
    empty_svc.faiss_index_file = tmp_path / "faiss_l2.index"
    empty_svc.chunks_meta_file = tmp_path / "chunks_metadata.json"
    empty_svc.embeddings_cache_file = tmp_path / "embeddings_cache.pkl"
    empty_svc.legacy_index_file = tmp_path / "hybrid_index.pkl"
    empty_svc.embedding_model_name = settings.EMBEDDING_MODEL
    empty_svc.reranker_model_name = settings.RERANKER_MODEL
    empty_svc._model_lock = vector_index_service._model_lock
    empty_svc._embedding_model = None
    empty_svc._cross_encoder = None
    empty_svc._embedding_load_error = None
    empty_svc._reranker_load_error = None
    empty_svc.faiss_index = None
    empty_svc.embedding_cache = {}
    empty_svc.chunks = []
    empty_svc._needs_faiss_rebuild = False

    assert empty_svc.faiss_l2_search("annual leave") == []
    assert empty_svc.reranked_search("annual leave") == []


def test_9_and_10_deletion_sync_and_restart_persistence():
    """Verify document deletion purges FAISS L2 vectors and app restart reloads persisted FAISS L2 index."""
    admin_tok = _login("admin@eknavigator.com", "Admin@123456")
    uid = uuid.uuid4().hex[:6]
    marker = f"QuantumArchiveMarker-{uid}"
    doc_bytes = f"Organizational Archive Standard {uid}. Primary archival reference is {marker}.".encode("utf-8")

    before_count = vector_index_service.faiss_index.ntotal
    v_res = client.post(
        f"{settings.API_V1_STR}/navigator/documents/validate",
        headers={"Authorization": f"Bearer {admin_tok}"},
        files={"file": (f"archive_{uid}.txt", io.BytesIO(doc_bytes), "text/plain")},
    )
    assert v_res.status_code == 200
    c_res = client.post(
        f"{settings.API_V1_STR}/navigator/documents/confirm-upload",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={"validation_id": v_res.json()["validation_id"], "access_level": "internal"},
    )
    assert c_res.status_code == 200
    doc_id = c_res.json()["id"]

    try:
        assert vector_index_service.faiss_index.ntotal == before_count + 1

        # Simulate restart by instantiating a fresh VectorIndexService reading from disk
        restarted_svc = VectorIndexService()
        assert restarted_svc.faiss_index is not None
        assert restarted_svc.faiss_index.ntotal == before_count + 1
        assert any(marker in c["content"] for c in restarted_svc.chunks)
    finally:
        del_res = client.delete(
            f"{settings.API_V1_STR}/navigator/documents/{doc_id}",
            headers={"Authorization": f"Bearer {admin_tok}"},
        )
        assert del_res.status_code == 200

    assert vector_index_service.faiss_index.ntotal == before_count
    assert not any(c.get("document_id") == doc_id for c in vector_index_service.chunks)


def test_11_and_12_langgraph_pipeline_citations_and_abstention():
    """Verify full LangGraph node flow (embed -> faiss_l2 -> cross_encoder -> sufficiency -> answer -> verify) and abstention."""
    res_ok = client.post(
        f"{settings.API_V1_STR}/navigator/ask",
        json={"question": "What encryption standard is required for enterprise data at rest?", "enable_graphrag": True},
    )
    assert res_ok.status_code == 200
    d_ok = res_ok.json()
    assert d_ok["is_grounded"] is True
    assert "AES-256" in d_ok["answer"]
    assert len(d_ok["sources"]) >= 1
    node_names = [step["node"] for step in d_ok["trace_steps"]]
    for expected_node in (
        "understand_question",
        "verify_permissions",
        "embed_query",
        "faiss_l2_retrieve",
        "cross_encoder_rerank",
        "check_evidence_sufficiency",
        "generate_answer",
        "verify_citations",
        "finalize_response",
    ):
        assert expected_node in node_names

    # Missing evidence must abstain cleanly
    res_abs = client.post(
        f"{settings.API_V1_STR}/navigator/ask",
        json={"question": "What is the exact compensation package for executive directors on Mars?", "enable_graphrag": False},
    )
    assert res_abs.status_code == 200
    d_abs = res_abs.json()
    assert d_abs["is_grounded"] is False
    assert d_abs["verification_status"] == "abstained"
    assert d_abs["sources"] == []


def test_13_explicit_error_when_models_unavailable_and_old_techniques_removed():
    """Verify no silent fallback occurs on model errors and old TF-IDF/BM25/Cosine/RRF techniques are absent."""
    repo_root = Path(__file__).resolve().parent.parent
    for rel_path in (
        "backend/app/services/vector_index.py",
        "backend/app/services/ml_engine.py",
        "backend/app/agents/retrieval_answer_agent.py",
    ):
        src = (repo_root / rel_path).read_text(encoding="utf-8").lower()
        for forbidden in ("tfidfvectorizer", "bm25", "cosine_similarity", "truncatedsvd", "rrf_k"):
            assert forbidden not in src, f"Prohibited retrieval technique '{forbidden}' still found in {rel_path}"

    # Verify /search explicitly returns 503 if embedding model is unavailable (never silently falls back)
    with patch.object(
        vector_index_service,
        "get_embedding_model",
        side_effect=RetrievalEngineError("Model missing offline"),
    ):
        err_res = client.post(
            f"{settings.API_V1_STR}/navigator/search",
            json={"query": "annual leave policy", "mode": "reranked"},
        )
        assert err_res.status_code == 503
        assert "model missing offline" in err_res.json()["detail"].lower()
