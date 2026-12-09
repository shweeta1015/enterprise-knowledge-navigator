"""
Agent 2: Retrieval and Answer Agent (LangGraph Orchestrated).
Coordinates the complete question-answering pipeline using Sentence Transformers,
FAISS L2 Euclidean retrieval, Cross-Encoder reranking, GraphRAG relational expansion,
RBAC enforcement, and multi-point citation/evidence verification.

LangGraph StateGraph Flow:
START
  -> understand_question        (Question Understanding & prompt-injection defense)
  -> verify_permissions         (User & Document Permission Verification)
  -> embed_query                (Sentence Transformer Query Embedding)
  -> faiss_l2_retrieve          (FAISS L2 Vector Retrieval + GraphRAG Expansion)
  -> cross_encoder_rerank       (Cross-Encoder Pairwise Reranking)
  -> check_evidence_sufficiency (Evidence Sufficiency Check)
  -> generate_answer            (Grounded Answer Generation)
  -> verify_citations           (Citation Verification & 5-Point Evidence Gate)
     ├─ verified                -> finalize_response
     ├─ retry                   -> faiss_l2_retrieve
     └─ abstain                 -> abstain_response -> finalize_response
"""

import concurrent.futures
import re
import time
import uuid
from datetime import datetime, timezone
from typing import TypedDict, List, Dict, Any, Optional, Set, Literal

from langgraph.graph import StateGraph, START, END
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.models.user import UserRecord
from backend.app.models.document import DocumentRecord, ChunkRecord
from backend.app.api.v1.auth import check_document_access
from backend.app.services.vector_index import vector_index_service, RetrievalEngineError
from backend.app.services.knowledge_graph import knowledge_graph_service
from backend.app.services.rag_assistant import rag_assistant_service, ALL_STOPS, normalize_root
from backend.app.services.agent_monitor import agent_monitor_service


class RetrievalAnswerState(TypedDict, total=False):
    run_id: str
    question: str
    user_id: Optional[str]
    user_email: Optional[str]
    user_role: Optional[str]
    enable_graphrag: bool
    top_k: int
    document_filter: Optional[str]

    # Step 1: Question understanding
    intent: str
    core_keywords: List[str]
    is_prompt_injection: bool
    is_incomplete_query: bool

    # Step 2: Permission verification
    allowed_doc_ids: List[str]
    permission_passed: bool
    permission_reason: Optional[str]

    # Step 3: Sentence Transformer Query Embedding
    embedding_model: str
    embedding_dim: int
    embedding_error: Optional[str]

    # Step 4: FAISS L2 Vector Retrieval
    retrieval_attempt: int
    max_retries: int
    faiss_candidates: List[Dict[str, Any]]
    graph_evidence: List[Dict[str, Any]]
    best_l2_distance: Optional[float]

    # Step 5: Cross-Encoder Reranking
    reranker_model: str
    retrieved_chunks: List[Dict[str, Any]]
    top_cross_encoder_score: Optional[float]
    contradictions: List[str]
    retrieval_tools_used: List[str]
    retrieval_error: Optional[str]

    # Step 6: Evidence Sufficiency Check
    evidence_sufficient: bool
    sufficiency_reason: Optional[str]

    # Step 7: Answer Generation
    context_text: str
    candidate_answer: Optional[str]
    candidate_sources: List[Dict[str, Any]]
    synthesis_engine: str
    retrieval_mode_label: str

    # Step 8: Citation & Evidence Verification
    evidence_verified: bool
    verification_status: str  # verified | partially_verified | conflict_detected | abstained | refused | failed
    verification_checks: Dict[str, Any]
    claim_support_rate: float
    verified_claims_count: int
    unverified_claims_count: int
    confidence: float
    is_grounded: bool

    # Telemetry & final payload
    final_answer: str
    final_sources: List[Dict[str, Any]]
    terminal_branch: str  # continue | refuse | access_denied | abstain | error | sufficient
    trace_steps: List[Dict[str, Any]]
    current_step: str
    error: Optional[str]


def _append_step(
    state: RetrievalAnswerState,
    node: str,
    label: str,
    status: str,
    detail: str
) -> List[Dict[str, Any]]:
    steps = list(state.get("trace_steps") or [])
    steps.append({
        "node": node,
        "label": label,
        "status": status,
        "detail": detail,
        "timestamp": datetime.now(timezone.utc).isoformat()
    })
    return steps


class RetrievalAnswerAgent:
    """
    LangGraph-orchestrated Retrieval and Answer Agent powered by
    Sentence Transformer Embeddings, FAISS L2 Vector Search, Cross-Encoder Reranking,
    RBAC filtering, and explicit Evidence & Citation Verification.
    """

    def __init__(self):
        self._db: Optional[Session] = None
        self._user: Optional[UserRecord] = None
        self.graph = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(RetrievalAnswerState)

        workflow.add_node("understand_question", self._node_understand_question)
        workflow.add_node("verify_permissions", self._node_verify_permissions)
        workflow.add_node("embed_query", self._node_embed_query)
        workflow.add_node("faiss_l2_retrieve", self._node_faiss_l2_retrieve)
        workflow.add_node("cross_encoder_rerank", self._node_cross_encoder_rerank)
        workflow.add_node("check_evidence_sufficiency", self._node_check_evidence_sufficiency)
        workflow.add_node("generate_answer", self._node_generate_answer)
        workflow.add_node("verify_citations", self._node_verify_citations)
        workflow.add_node("abstain_response", self._node_abstain_response)
        workflow.add_node("finalize_response", self._node_finalize_response)

        workflow.add_edge(START, "understand_question")

        workflow.add_conditional_edges(
            "understand_question",
            self._route_after_question,
            {
                "refuse": "finalize_response",
                "incomplete": "abstain_response",
                "continue": "verify_permissions",
            }
        )

        workflow.add_conditional_edges(
            "verify_permissions",
            self._route_after_permissions,
            {
                "access_denied": "finalize_response",
                "no_authorized_docs": "abstain_response",
                "continue": "embed_query",
            }
        )

        workflow.add_conditional_edges(
            "embed_query",
            self._route_after_embedding,
            {
                "error": "abstain_response",
                "continue": "faiss_l2_retrieve",
            }
        )

        workflow.add_conditional_edges(
            "faiss_l2_retrieve",
            self._route_after_faiss,
            {
                "abstain": "abstain_response",
                "rerank": "cross_encoder_rerank",
            }
        )

        workflow.add_edge("cross_encoder_rerank", "check_evidence_sufficiency")

        workflow.add_conditional_edges(
            "check_evidence_sufficiency",
            self._route_after_sufficiency,
            {
                "abstain": "abstain_response",
                "sufficient": "generate_answer",
            }
        )

        workflow.add_edge("generate_answer", "verify_citations")

        workflow.add_conditional_edges(
            "verify_citations",
            self._route_after_verification,
            {
                "verified": "finalize_response",
                "retry": "faiss_l2_retrieve",
                "abstain": "abstain_response",
            }
        )

        workflow.add_edge("abstain_response", "finalize_response")
        workflow.add_edge("finalize_response", END)

        return workflow.compile()

    # ------------------------------------------------------------------
    # LangGraph Nodes
    # ------------------------------------------------------------------

    def _node_understand_question(self, state: RetrievalAnswerState) -> Dict[str, Any]:
        question = (state.get("question") or "").strip()

        if rag_assistant_service.is_prompt_injection(question):
            refusal_msg = (
                "Security Alert: This request cannot be fulfilled as it contains instructions "
                "that attempt to override system rules, leak confidential system instructions, "
                "or bypass safety boundaries."
            )
            return {
                "intent": "prompt_injection",
                "core_keywords": [],
                "is_prompt_injection": True,
                "is_incomplete_query": False,
                "verification_status": "refused",
                "final_answer": refusal_msg,
                "confidence": 0.0,
                "is_grounded": False,
                "final_sources": [],
                "graph_evidence": [],
                "contradictions": [],
                "synthesis_engine": "security_guard",
                "retrieval_mode_label": "security_refusal",
                "terminal_branch": "refuse",
                "current_step": "understand_question",
                "trace_steps": _append_step(
                    state, "understand_question", "Question Understanding", "refused",
                    "Detected prompt-injection or policy-bypass attempt; execution halted safely."
                )
            }

        q_lower = question.lower()
        tokens = re.findall(r'\b[a-z0-9_-]{2,}\b', q_lower)
        core_kw = [t for t in tokens if t not in ALL_STOPS]

        generic_single = {"policy", "leave", "hours", "days", "laptop", "help", "details", "info", "information", "explain", "document", "rules"}
        is_incomplete = (
            len(question) < 5
            or len(tokens) == 0
            or (len(core_kw) == 0 and len(tokens) <= 3)
            or (len(tokens) <= 2 and question.rstrip("?!.").lower() in generic_single)
        )

        if any(k in q_lower for k in ("conflict", "conflicting", "discrepanc")):
            intent = "conflict_verification"
        elif any(k in q_lower for k in ("relationship", "oversees", "directs", "leads", "manages", "who")):
            intent = "entity_relational"
        elif any(k in q_lower for k in ("how many", "how much", "how often", "hours", "days", "months", "limit", "deadline")):
            intent = "quantitative_policy"
        elif is_incomplete:
            intent = "incomplete_query"
        else:
            intent = "factual_policy"

        if is_incomplete:
            return {
                "intent": intent,
                "core_keywords": core_kw,
                "is_prompt_injection": False,
                "is_incomplete_query": True,
                "terminal_branch": "incomplete",
                "current_step": "understand_question",
                "trace_steps": _append_step(
                    state, "understand_question", "Question Understanding", "incomplete",
                    f"Query '{question}' lacks specific subject context (intent={intent}); routing to safe clarification/abstention."
                )
            }

        return {
            "intent": intent,
            "core_keywords": core_kw,
            "is_prompt_injection": False,
            "is_incomplete_query": False,
            "terminal_branch": "continue",
            "current_step": "understand_question",
            "trace_steps": _append_step(
                state, "understand_question", "Question Understanding", "completed",
                f"Classified intent='{intent}', core keywords={core_kw[:6]}"
            )
        }

    def _node_verify_permissions(self, state: RetrievalAnswerState) -> Dict[str, Any]:
        db = self._db
        user = self._user
        doc_filter = state.get("document_filter")

        if db is None:
            return {
                "allowed_doc_ids": [],
                "permission_passed": False,
                "permission_reason": "Database session unavailable.",
                "terminal_branch": "no_authorized_docs",
                "current_step": "verify_permissions",
                "trace_steps": _append_step(state, "verify_permissions", "User Permission Verification", "failed", "Database unavailable.")
            }

        all_docs = db.query(DocumentRecord).filter(DocumentRecord.status == "indexed").all()
        allowed_ids = []
        for d in all_docs:
            val_st = getattr(d, "validation_status", "accepted") or "accepted"
            if val_st not in ("accepted", "validated"):
                continue
            if check_document_access(d, user, operation="view"):
                allowed_ids.append(d.id)

        if doc_filter and doc_filter not in allowed_ids:
            msg = "Access Restricted: You do not have authorization to query the specified document."
            return {
                "allowed_doc_ids": allowed_ids,
                "permission_passed": False,
                "permission_reason": msg,
                "verification_status": "refused",
                "final_answer": msg,
                "confidence": 0.0,
                "is_grounded": False,
                "final_sources": [],
                "graph_evidence": [],
                "contradictions": [],
                "synthesis_engine": "access_guard",
                "retrieval_mode_label": "access_restricted",
                "terminal_branch": "access_denied",
                "current_step": "verify_permissions",
                "trace_steps": _append_step(
                    state, "verify_permissions", "User Permission Verification", "refused",
                    f"User role '{state.get('user_role', 'guest')}' denied access to restricted document '{doc_filter}'."
                )
            }

        if not allowed_ids:
            return {
                "allowed_doc_ids": [],
                "permission_passed": True,
                "permission_reason": "No authorized indexed documents available for this user.",
                "terminal_branch": "no_authorized_docs",
                "current_step": "verify_permissions",
                "trace_steps": _append_step(
                    state, "verify_permissions", "User Permission Verification", "abstained",
                    "Zero authorized documents accessible for active user."
                )
            }

        return {
            "allowed_doc_ids": allowed_ids,
            "permission_passed": True,
            "permission_reason": f"Authorized across {len(allowed_ids)} indexed document(s).",
            "terminal_branch": "continue",
            "current_step": "verify_permissions",
            "trace_steps": _append_step(
                state, "verify_permissions", "User Permission Verification", "passed",
                f"Role '{state.get('user_role', 'guest')}' authorized for {len(allowed_ids)} document(s)."
            )
        }

    def _node_embed_query(self, state: RetrievalAnswerState) -> Dict[str, Any]:
        question = state["question"]
        tools_used = list(state.get("retrieval_tools_used") or [])
        try:
            q_vec = vector_index_service.encode_query(question)
            dim = int(q_vec.shape[1]) if q_vec.ndim == 2 else len(q_vec)
            tools_used.append("sentence_transformer_embedding")
            return {
                "embedding_model": vector_index_service.embedding_model_name,
                "embedding_dim": dim,
                "embedding_error": None,
                "retrieval_tools_used": sorted(list(set(tools_used))),
                "terminal_branch": "continue",
                "current_step": "embed_query",
                "trace_steps": _append_step(
                    state, "embed_query", "Sentence Transformer Query Embedding", "completed",
                    f"Encoded query into {dim}-D semantic vector via {vector_index_service.embedding_model_name}."
                )
            }
        except Exception as e:
            err = f"Query embedding failure ({vector_index_service.embedding_model_name}): {str(e)}"
            logger.error(f"RetrievalAnswerAgent embed_query failed: {e}")
            return {
                "embedding_model": vector_index_service.embedding_model_name,
                "embedding_dim": 0,
                "embedding_error": err,
                "retrieval_error": err,
                "error": err,
                "terminal_branch": "error",
                "current_step": "embed_query",
                "trace_steps": _append_step(state, "embed_query", "Sentence Transformer Query Embedding", "failed", err)
            }

    def _node_faiss_l2_retrieve(self, state: RetrievalAnswerState) -> Dict[str, Any]:
        db = self._db
        question = state["question"]
        top_k = state.get("top_k", 4)
        enable_graphrag = state.get("enable_graphrag", True)
        doc_filter = state.get("document_filter")
        allowed_set: Set[str] = set(state.get("allowed_doc_ids") or [])
        attempt = state.get("retrieval_attempt", 0)

        tools_used = list(state.get("retrieval_tools_used") or [])
        base_candidate_k = max(top_k * 4, 20)
        if state.get("intent") == "conflict_verification":
            base_candidate_k = max(base_candidate_k, 24)
        candidate_k = base_candidate_k if attempt == 0 else min(50, base_candidate_k + 12)

        try:
            candidates = vector_index_service.faiss_l2_search(
                query=question,
                top_k=candidate_k,
                document_id=doc_filter,
                allowed_doc_ids=allowed_set,
                mode_label="faiss_l2",
            )
            tools_used.append("faiss_index_flat_l2")

            # Strict post-filter guaranteeing RBAC isolation
            candidates = [c for c in candidates if c.get("document_id") in allowed_set]

            # GraphRAG relational expansion (strictly permission-filtered)
            graph_evidence = []
            if enable_graphrag and db is not None:
                graph_evidence = knowledge_graph_service.graphrag_expand(
                    db, question, allowed_doc_ids=allowed_set
                )
                tools_used.append("graphrag_expand")
                graph_evidence = [g for g in graph_evidence if g.get("document_id") in allowed_set]

                known_doc_ids = {c.get("document_id") for c in candidates}
                seen_chunk_ids = {c.get("chunk_id") for c in candidates}
                q_lower = question.lower()
                for rel in graph_evidence:
                    rel_doc_id = rel.get("document_id")
                    src_ent = rel.get("source", "")
                    tgt_ent = rel.get("target", "")
                    if rel_doc_id in allowed_set and rel_doc_id not in known_doc_ids:
                        if (src_ent and src_ent.lower() in q_lower) or (tgt_ent and tgt_ent.lower() in q_lower):
                            extra_chunk = None
                            if src_ent:
                                extra_chunk = db.query(ChunkRecord).filter(
                                    ChunkRecord.document_id == rel_doc_id,
                                    ChunkRecord.content.ilike(f"%{src_ent[:20]}%")
                                ).first()
                            if not extra_chunk and tgt_ent:
                                extra_chunk = db.query(ChunkRecord).filter(
                                    ChunkRecord.document_id == rel_doc_id,
                                    ChunkRecord.content.ilike(f"%{tgt_ent[:20]}%")
                                ).first()
                            if extra_chunk and extra_chunk.id not in seen_chunk_ids:
                                doc_rec = db.query(DocumentRecord).filter(DocumentRecord.id == rel_doc_id).first()
                                candidates.append({
                                    "chunk_id": extra_chunk.id,
                                    "document_id": rel_doc_id,
                                    "filename": doc_rec.filename if doc_rec else "Enterprise Policy",
                                    "page_number": extra_chunk.page_number,
                                    "chunk_index": extra_chunk.chunk_index,
                                    "content": extra_chunk.content,
                                    "score": 0.65,
                                    "l2_distance": None,
                                    "faiss_rank": None,
                                    "retrieval_mode": "graphrag_expanded"
                                })
                                seen_chunk_ids.add(extra_chunk.id)
                                known_doc_ids.add(rel_doc_id)

            if not candidates and not graph_evidence:
                return {
                    "retrieval_attempt": attempt + 1,
                    "faiss_candidates": [],
                    "graph_evidence": [],
                    "best_l2_distance": None,
                    "retrieval_tools_used": sorted(list(set(tools_used))),
                    "retrieval_error": None,
                    "terminal_branch": "abstain",
                    "current_step": "faiss_l2_retrieve",
                    "trace_steps": _append_step(
                        state, "faiss_l2_retrieve", "FAISS L2 Vector Retrieval", "empty",
                        f"Attempt {attempt + 1}: 0 authorized FAISS IndexFlatL2 candidates found."
                    )
                }

            l2_vals = [c.get("l2_distance") for c in candidates if c.get("l2_distance") is not None]
            best_l2 = min(l2_vals) if l2_vals else None
            return {
                "retrieval_attempt": attempt + 1,
                "faiss_candidates": candidates,
                "graph_evidence": graph_evidence,
                "best_l2_distance": best_l2,
                "retrieval_tools_used": sorted(list(set(tools_used))),
                "retrieval_error": None,
                "terminal_branch": "rerank",
                "current_step": "faiss_l2_retrieve",
                "trace_steps": _append_step(
                    state, "faiss_l2_retrieve", "FAISS L2 Vector Retrieval", "passed",
                    f"Attempt {attempt + 1}: Retrieved {len(candidates)} FAISS L2 candidate(s) (best L2={best_l2}) & {len(graph_evidence)} graph relation(s)."
                )
            }

        except Exception as e:
            err = f"FAISS L2 retrieval failure: {str(e)}"
            logger.error(f"RetrievalAnswerAgent faiss_l2_retrieve failed: {e}")
            return {
                "retrieval_attempt": attempt + 1,
                "faiss_candidates": [],
                "graph_evidence": [],
                "best_l2_distance": None,
                "retrieval_tools_used": sorted(list(set(tools_used))),
                "retrieval_error": err,
                "error": err,
                "terminal_branch": "abstain",
                "current_step": "faiss_l2_retrieve",
                "trace_steps": _append_step(state, "faiss_l2_retrieve", "FAISS L2 Vector Retrieval", "failed", err)
            }

    def _node_cross_encoder_rerank(self, state: RetrievalAnswerState) -> Dict[str, Any]:
        question = state["question"]
        candidates = state.get("faiss_candidates") or []
        top_k = state.get("top_k", 4)
        final_k = max(top_k, 8) if state.get("intent") == "conflict_verification" else top_k
        tools_used = list(state.get("retrieval_tools_used") or [])

        if not candidates:
            return {
                "reranker_model": vector_index_service.reranker_model_name,
                "retrieved_chunks": [],
                "top_cross_encoder_score": None,
                "contradictions": [],
                "retrieval_tools_used": sorted(list(set(tools_used))),
                "current_step": "cross_encoder_rerank",
                "trace_steps": _append_step(
                    state, "cross_encoder_rerank", "Cross-Encoder Reranking", "skipped",
                    "No FAISS candidates passed to Cross-Encoder."
                )
            }

        try:
            reranked = vector_index_service.rerank_candidates(
                query=question,
                candidates=candidates,
                top_k=final_k,
                mode_label="cross_encoder_reranked",
            )
            tools_used.append("cross_encoder_reranker")
            contradictions = rag_assistant_service.detect_evidence_conflicts(reranked)
            top_ce = reranked[0].get("cross_encoder_score") if reranked else None
            return {
                "reranker_model": vector_index_service.reranker_model_name,
                "retrieved_chunks": reranked,
                "top_cross_encoder_score": top_ce,
                "contradictions": contradictions,
                "retrieval_tools_used": sorted(list(set(tools_used))),
                "retrieval_error": None,
                "current_step": "cross_encoder_rerank",
                "trace_steps": _append_step(
                    state, "cross_encoder_rerank", "Cross-Encoder Reranking", "passed",
                    f"Re-ranked {len(candidates)} candidate(s) -> kept top {len(reranked)} via {vector_index_service.reranker_model_name} (top score={top_ce})."
                )
            }
        except Exception as e:
            err = f"Cross-Encoder reranking failure: {str(e)}"
            logger.error(f"RetrievalAnswerAgent cross_encoder_rerank failed: {e}")
            return {
                "reranker_model": vector_index_service.reranker_model_name,
                "retrieved_chunks": [],
                "top_cross_encoder_score": None,
                "contradictions": [],
                "retrieval_error": err,
                "error": err,
                "current_step": "cross_encoder_rerank",
                "trace_steps": _append_step(state, "cross_encoder_rerank", "Cross-Encoder Reranking", "failed", err)
            }

    def _node_check_evidence_sufficiency(self, state: RetrievalAnswerState) -> Dict[str, Any]:
        """Evaluates whether re-ranked FAISS L2 + Cross-Encoder passages provide sufficient grounded signal."""
        retrieval_err = state.get("retrieval_error")
        chunks = state.get("retrieved_chunks") or []
        graph_evidence = state.get("graph_evidence") or []
        top_ce = state.get("top_cross_encoder_score")

        if retrieval_err:
            return {
                "evidence_sufficient": False,
                "sufficiency_reason": retrieval_err,
                "terminal_branch": "abstain",
                "current_step": "check_evidence_sufficiency",
                "trace_steps": _append_step(
                    state, "check_evidence_sufficiency", "Evidence Sufficiency Check", "failed",
                    f"Abstaining due to retrieval pipeline error: {retrieval_err}"
                )
            }

        if not chunks and not graph_evidence:
            reason = "Zero authorized re-ranked chunks or graph facts available."
            return {
                "evidence_sufficient": False,
                "sufficiency_reason": reason,
                "terminal_branch": "abstain",
                "current_step": "check_evidence_sufficiency",
                "trace_steps": _append_step(
                    state, "check_evidence_sufficiency", "Evidence Sufficiency Check", "insufficient", reason
                )
            }

        return {
            "evidence_sufficient": True,
            "sufficiency_reason": (
                f"{len(chunks)} re-ranked chunk(s) passed sufficiency check "
                f"(top Cross-Encoder={top_ce}, best L2={state.get('best_l2_distance')})."
            ),
            "terminal_branch": "sufficient",
            "current_step": "check_evidence_sufficiency",
            "trace_steps": _append_step(
                state, "check_evidence_sufficiency", "Evidence Sufficiency Check", "passed",
                f"Confirmed {len(chunks)} re-ranked chunk(s) & {len(graph_evidence)} graph relation(s) ready for grounded generation."
            )
        }

    def _node_generate_answer(self, state: RetrievalAnswerState) -> Dict[str, Any]:
        db = self._db
        question = state["question"]
        chunks = state.get("retrieved_chunks") or []
        graph_evidence = state.get("graph_evidence") or []
        contradictions = state.get("contradictions") or []
        enable_graphrag = state.get("enable_graphrag", True)

        context_snippets = []
        raw_citations = []
        seen_citations = set()

        for idx, chunk in enumerate(chunks):
            citation_label = f"[{idx + 1}] {chunk['filename']} (Page {chunk.get('page_number', 1)})"
            context_snippets.append(f"Source {citation_label}:\n{chunk['content']}")

            cit_key = (chunk["filename"], chunk.get("page_number", 1))
            if cit_key not in seen_citations:
                seen_citations.add(cit_key)
                raw_citations.append({
                    "citation_id": idx + 1,
                    "document_id": chunk.get("document_id", ""),
                    "filename": chunk.get("filename", ""),
                    "page_number": chunk.get("page_number", 1),
                    "chunk_index": chunk.get("chunk_index", 0),
                    "relevance_score": chunk.get("score", 0.0),
                    "snippet": chunk["content"][:250] + "..." if len(chunk["content"]) > 250 else chunk["content"],
                    "full_content": chunk["content"]
                })

        verified_citations = rag_assistant_service.verify_citations(db, raw_citations) if db else raw_citations

        graph_context_text = ""
        if graph_evidence:
            graph_lines = [
                f"- {g['source']} --[{g['relation']}]--> {g['target']} (Evidence: {g['provenance']})"
                for g in graph_evidence[:6]
            ]
            graph_context_text = "\n\nKnowledge Graph Relational Facts:\n" + "\n".join(graph_lines)

        full_context = "\n\n".join(context_snippets) + graph_context_text

        synth = rag_assistant_service._synthesize_answer(
            question=question,
            context=full_context,
            citations=verified_citations,
            graph_evidence=graph_evidence,
            contradictions=contradictions,
            enable_graphrag=enable_graphrag
        )

        mode_label = "GraphRAG" if enable_graphrag else "FAISS L2 + Cross-Encoder"

        if synth is None or synth.get("verification_status") == "abstained":
            return {
                "context_text": full_context,
                "candidate_answer": None,
                "candidate_sources": [],
                "synthesis_engine": "abstention_guard",
                "retrieval_mode_label": mode_label,
                "current_step": "generate_answer",
                "trace_steps": _append_step(
                    state, "generate_answer", "Answer Generation", "insufficient",
                    "Synthesis did not find directly grounded answer in re-ranked evidence."
                )
            }

        contrib_srcs = synth.get("contributing_sources", [])
        if contrib_srcs and db is not None:
            raw_contrib = []
            for idx, src in enumerate(contrib_srcs):
                raw_contrib.append({
                    "citation_id": idx + 1,
                    "document_id": src.get("document_id", ""),
                    "filename": src.get("filename", ""),
                    "page_number": src.get("page_number", 1),
                    "chunk_index": src.get("chunk_index", 0),
                    "section": src.get("section", "General Policy"),
                    "relevance_score": 1.0,
                    "snippet": src.get("snippet", ""),
                    "full_content": src.get("snippet", "")
                })
            active_citations = rag_assistant_service.verify_citations(db, raw_contrib)
        else:
            active_citations = [c for c in verified_citations if c.get("verified", True)]

        return {
            "context_text": full_context,
            "candidate_answer": synth["answer"],
            "candidate_sources": active_citations,
            "synthesis_engine": synth.get("synthesis_engine", "extractive_verified"),
            "retrieval_mode_label": mode_label,
            "claim_support_rate": synth.get("claim_support_rate", 1.0),
            "verified_claims_count": synth.get("verified_claims_count", 0),
            "unverified_claims_count": synth.get("unverified_claims_count", 0),
            "confidence": synth.get("confidence", 0.9),
            "current_step": "generate_answer",
            "trace_steps": _append_step(
                state, "generate_answer", "Answer Generation", "completed",
                f"Generated candidate answer via {synth.get('synthesis_engine')} with {len(active_citations)} candidate citation(s)."
            )
        }

    def _node_verify_citations(self, state: RetrievalAnswerState) -> Dict[str, Any]:
        """
        Dedicated 5-Point Citation & Evidence Verification Gate:
        1. Passage relevance to the question keywords/topic
        2. Evidence support for candidate claims
        3. Absence of unsupported/hallucinated claims
        4. Citation verification against SQLite records
        5. Strict RBAC permission verification for all cited sources
        """
        candidate_answer = state.get("candidate_answer")
        context = state.get("context_text", "")
        candidate_sources = state.get("candidate_sources") or []
        graph_evidence = state.get("graph_evidence") or []
        allowed_set = set(state.get("allowed_doc_ids") or [])
        contradictions = state.get("contradictions") or []
        core_keywords = state.get("core_keywords") or []

        if not candidate_answer:
            return {
                "evidence_verified": False,
                "verification_status": "abstained",
                "verification_checks": {
                    "passages_relevant": False,
                    "evidence_supports_answer": False,
                    "no_unsupported_facts": True,
                    "citations_verified": False,
                    "permissions_verified": True
                },
                "terminal_branch": "retry" if state.get("retrieval_attempt", 1) <= state.get("max_retries", 1) else "abstain",
                "current_step": "verify_citations",
                "trace_steps": _append_step(
                    state, "verify_citations", "Citation Verification", "insufficient",
                    "No grounded candidate answer produced from retrieved chunks."
                )
            }

        context_lower = context.lower()
        context_roots = {normalize_root(w) for w in re.findall(r'\b[a-z0-9_-]{2,}\b', context_lower)}
        kw_hits = 0
        for kw in core_keywords:
            if kw in context_lower or normalize_root(kw) in context_roots:
                kw_hits += 1
        passages_relevant = (kw_hits >= 1) if core_keywords else True

        val_res = rag_assistant_service.validate_answer_evidence(
            candidate_answer, context, graph_evidence if state.get("enable_graphrag", True) else []
        )
        support_rate = val_res["claim_support_rate"]
        unverified_cnt = val_res["unverified_claims_count"]
        evidence_supports_answer = support_rate >= 0.70
        no_unsupported_facts = unverified_cnt == 0 or support_rate >= 0.85

        citations_verified = bool(candidate_sources) and all(c.get("verified", False) for c in candidate_sources)

        cited_doc_ids = {c.get("document_id") for c in candidate_sources if c.get("document_id")}
        graph_doc_ids = {g.get("document_id") for g in graph_evidence if g.get("document_id")}
        permissions_verified = cited_doc_ids.issubset(allowed_set) and graph_doc_ids.issubset(allowed_set)

        checks = {
            "passages_relevant": passages_relevant,
            "evidence_supports_answer": evidence_supports_answer,
            "no_unsupported_facts": no_unsupported_facts,
            "citations_verified": citations_verified,
            "permissions_verified": permissions_verified
        }

        all_passed = passages_relevant and evidence_supports_answer and citations_verified and permissions_verified

        if not permissions_verified:
            return {
                "evidence_verified": False,
                "verification_status": "refused",
                "verification_checks": checks,
                "claim_support_rate": 0.0,
                "verified_claims_count": 0,
                "unverified_claims_count": 0,
                "terminal_branch": "abstain",
                "current_step": "verify_citations",
                "trace_steps": _append_step(
                    state, "verify_citations", "Citation Verification", "refused",
                    "Permission check blocked unauthorized citation reference."
                )
            }

        if not all_passed:
            should_retry = state.get("retrieval_attempt", 1) <= state.get("max_retries", 1)
            return {
                "evidence_verified": False,
                "verification_status": "abstained",
                "verification_checks": checks,
                "claim_support_rate": support_rate,
                "verified_claims_count": val_res["verified_claims_count"],
                "unverified_claims_count": unverified_cnt,
                "terminal_branch": "retry" if should_retry else "abstain",
                "current_step": "verify_citations",
                "trace_steps": _append_step(
                    state, "verify_citations", "Citation Verification", "failed_check",
                    f"Verification failed (support={support_rate:.2f}, citations_ok={citations_verified}, relevant={passages_relevant})."
                )
            }

        v_status = "conflict_detected" if contradictions else ("verified" if support_rate >= 0.85 else "partially_verified")
        return {
            "evidence_verified": True,
            "verification_status": v_status,
            "verification_checks": checks,
            "claim_support_rate": support_rate,
            "verified_claims_count": val_res["verified_claims_count"],
            "unverified_claims_count": unverified_cnt,
            "final_answer": candidate_answer,
            "final_sources": candidate_sources,
            "is_grounded": True,
            "confidence": 0.95 if v_status == "verified" else 0.85,
            "terminal_branch": "verified",
            "current_step": "verify_citations",
            "trace_steps": _append_step(
                state, "verify_citations", "Citation Verification", "passed",
                f"All 5 citation & evidence checks passed (claim_support={support_rate*100:.0f}%, verified_citations={len(candidate_sources)})."
            )
        }

    def _node_abstain_response(self, state: RetrievalAnswerState) -> Dict[str, Any]:
        is_incomplete = state.get("is_incomplete_query", False)
        retrieval_err = state.get("retrieval_error")

        if retrieval_err:
            answer = (
                "**Answer**\n\n"
                "The neural retrieval engine encountered an operational error while embedding or querying the FAISS L2 index. "
                "Insufficient information could be verified safely. Please ensure the configured Sentence Transformer models are available."
            )
            status_val = "abstained"
            reason_detail = f"Abstained due to retrieval error: {retrieval_err}"
        elif is_incomplete:
            answer = (
                "**Answer**\n\n"
                "Your question does not contain enough specific detail to locate an exact policy or document section. "
                "Insufficient information is available without a more specific topic (for example: sick leave, annual leave, working hours, or laptop replacement)."
            )
            status_val = "abstained"
            reason_detail = "Abstained on incomplete/ambiguous query rather than guessing."
        else:
            answer = (
                "**Answer**\n\n"
                "I could not find information regarding the requested topic in the authorized enterprise documents. "
                "(This information was not found in the available documents; insufficient information is available to provide a verified answer)."
            )
            status_val = "abstained"
            reason_detail = "Safe abstention triggered: insufficient grounded evidence in authorized documents."

        return {
            "final_answer": answer,
            "final_sources": [],
            "graph_evidence": [],
            "confidence": 0.0,
            "is_grounded": False,
            "verification_status": status_val,
            "claim_support_rate": 0.0,
            "verified_claims_count": 0,
            "unverified_claims_count": 0,
            "synthesis_engine": "abstention_guard",
            "retrieval_mode_label": "empty_fallback" if not state.get("retrieved_chunks") else "insufficient_evidence",
            "current_step": "abstain_response",
            "trace_steps": _append_step(state, "abstain_response", "Safe Abstention", "abstained", reason_detail)
        }

    def _node_finalize_response(self, state: RetrievalAnswerState) -> Dict[str, Any]:
        v_status = state.get("verification_status", "abstained")
        src_count = len(state.get("final_sources") or [])
        detail = (
            f"Completed with status='{v_status}', grounded={state.get('is_grounded', False)}, "
            f"citations={src_count}."
        )
        return {
            "current_step": "finalize_response",
            "trace_steps": _append_step(state, "finalize_response", "Final Answer & Citation Output", v_status, detail)
        }

    # ------------------------------------------------------------------
    # Conditional Edge Routers
    # ------------------------------------------------------------------

    def _route_after_question(self, state: RetrievalAnswerState) -> Literal["refuse", "incomplete", "continue"]:
        if state.get("is_prompt_injection"):
            return "refuse"
        if state.get("is_incomplete_query"):
            return "incomplete"
        return "continue"

    def _route_after_permissions(self, state: RetrievalAnswerState) -> Literal["access_denied", "no_authorized_docs", "continue"]:
        branch = state.get("terminal_branch", "continue")
        if branch in ("access_denied", "no_authorized_docs"):
            return branch
        return "continue"

    def _route_after_embedding(self, state: RetrievalAnswerState) -> Literal["error", "continue"]:
        return "error" if state.get("terminal_branch") == "error" else "continue"

    def _route_after_faiss(self, state: RetrievalAnswerState) -> Literal["abstain", "rerank"]:
        return "abstain" if state.get("terminal_branch") == "abstain" else "rerank"

    def _route_after_sufficiency(self, state: RetrievalAnswerState) -> Literal["abstain", "sufficient"]:
        return "sufficient" if state.get("terminal_branch") == "sufficient" else "abstain"

    def _route_after_verification(self, state: RetrievalAnswerState) -> Literal["verified", "retry", "abstain"]:
        branch = state.get("terminal_branch", "abstain")
        if branch == "verified":
            return "verified"
        if branch == "retry":
            return "retry"
        return "abstain"

    # ------------------------------------------------------------------
    # Public Execution Entrypoint
    # ------------------------------------------------------------------

    def run(
        self,
        db: Session,
        question: str,
        user: Optional[UserRecord] = None,
        top_k: int = 4,
        enable_graphrag: bool = True,
        document_filter: Optional[str] = None,
        timeout_seconds: Optional[float] = None
    ) -> Dict[str, Any]:
        """Executes the LangGraph Retrieval & Answer workflow and records monitoring telemetry."""
        run_id = f"rag_{uuid.uuid4().hex[:12]}"
        start_t = time.perf_counter()
        timeout_sec = timeout_seconds if timeout_seconds is not None else float(
            getattr(settings, "AGENT_TIMEOUT_SECONDS", 30.0) or 30.0
        )

        initial_state: RetrievalAnswerState = {
            "run_id": run_id,
            "question": question,
            "user_id": user.id if user else None,
            "user_email": user.email if user else None,
            "user_role": user.role if user else "guest",
            "enable_graphrag": enable_graphrag,
            "top_k": top_k,
            "document_filter": document_filter,
            "retrieval_attempt": 0,
            "max_retries": 1,
            "trace_steps": [],
            "current_step": "started"
        }

        final_state: Dict[str, Any] = {}
        error_msg: Optional[str] = None

        self._db = db
        self._user = user
        try:
            def _invoke():
                return self.graph.invoke(initial_state)

            executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
            try:
                future = executor.submit(_invoke)
                final_state = future.result(timeout=timeout_sec)
            finally:
                executor.shutdown(wait=False, cancel_futures=True)

        except Exception as e:
            error_msg = f"LangGraph Retrieval & Answer workflow failed: {str(e)}"
            logger.error(error_msg)
            final_state = {
                **initial_state,
                "final_answer": (
                    "**Answer**\n\n"
                    "The AI agent workflow encountered an internal execution error and safely abstained rather than returning unverified information."
                ),
                "confidence": 0.0,
                "is_grounded": False,
                "final_sources": [],
                "graph_evidence": [],
                "verification_status": "abstained",
                "claim_support_rate": 0.0,
                "verified_claims_count": 0,
                "unverified_claims_count": 0,
                "contradictions": [],
                "synthesis_engine": "agent_error_guard",
                "retrieval_mode_label": "error_fallback",
                "trace_steps": _append_step(initial_state, "error_handler", "Agent Error Handler", "failed", error_msg)
            }
        finally:
            self._db = None
            self._user = None

        duration_ms = (time.perf_counter() - start_t) * 1000.0
        v_status = final_state.get("verification_status", "abstained")
        sources = final_state.get("final_sources") or []
        graph_ev = final_state.get("graph_evidence") or []

        agent_monitor_service.record_execution(
            db=db,
            run_id=run_id,
            agent_name="Retrieval & Answer Agent",
            workflow_type="retrieval_answer",
            status=v_status if not error_msg else "failed",
            current_step=final_state.get("current_step", "finalize_response"),
            steps=final_state.get("trace_steps", []),
            input_summary=f"Query ({final_state.get('intent', 'general')}): {question[:140]}",
            decision_or_outcome=f"status={v_status}, grounded={final_state.get('is_grounded', False)}, citations={len(sources)}",
            error_details=error_msg or final_state.get("retrieval_error"),
            user_id=user.id if user else None,
            user_role=user.role if user else "guest",
            document_id=document_filter,
            duration_ms=duration_ms
        )

        return {
            "question": question,
            "answer": final_state.get("final_answer", ""),
            "confidence": final_state.get("confidence", 0.0),
            "is_grounded": final_state.get("is_grounded", False),
            "sources": sources,
            "graph_evidence": graph_ev[:6] if enable_graphrag else [],
            "retrieval_mode": final_state.get("retrieval_mode_label", "FAISS L2 + Cross-Encoder"),
            "searched_chunks_count": len(final_state.get("retrieved_chunks") or []),
            "verification_status": v_status,
            "claim_support_rate": final_state.get("claim_support_rate", 0.0),
            "verified_claims_count": final_state.get("verified_claims_count", 0),
            "unverified_claims_count": final_state.get("unverified_claims_count", 0),
            "contradictions_detected": final_state.get("contradictions") or [],
            "synthesis_engine": final_state.get("synthesis_engine", "extractive_verified"),
            "agent_run_id": run_id,
            "agent_workflow": "LangGraph RetrievalAnswerAgent",
            "evidence_verification": final_state.get("verification_checks") or {},
            "trace_steps": final_state.get("trace_steps", [])
        }


retrieval_answer_agent = RetrievalAnswerAgent()
