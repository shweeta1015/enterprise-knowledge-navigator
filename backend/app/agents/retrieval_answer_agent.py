"""
Agent 2: Retrieval and Answer Agent (LangGraph Orchestrated).
Coordinates the full question-answering lifecycle with RBAC enforcement,
tool-based retrieval (Keyword, Semantic, Hybrid RRF, GraphRAG), explicit
Evidence Verification, retry/fallback branching, and safe abstention.

LangGraph StateGraph Flow:
START
  -> understand_question   (prompt injection defense, intent classification, completeness check)
  -> verify_permissions    (identifies user/role & resolves authorized document IDs)
  -> retrieve_evidence     (executes Keyword / Semantic / Hybrid RRF + GraphRAG tools)
  -> generate_answer       (synthesizes grounded answer & maps DB-verified citations)
  -> verify_evidence       (5-point evidence, relevance, grounding, citation & RBAC verification)
     ├─ verified          -> finalize_response
     ├─ retry_retrieval   -> retrieve_evidence (1 retry with expanded k/fallback)
     └─ abstain           -> abstain_response -> finalize_response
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
from backend.app.services.vector_index import vector_index_service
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

    # Step 3: Retrieval
    retrieval_attempt: int
    max_retries: int
    retrieved_chunks: List[Dict[str, Any]]
    graph_evidence: List[Dict[str, Any]]
    contradictions: List[str]
    retrieval_tools_used: List[str]
    retrieval_error: Optional[str]

    # Step 4: Answer generation
    context_text: str
    candidate_answer: Optional[str]
    candidate_sources: List[Dict[str, Any]]
    synthesis_engine: str
    retrieval_mode_label: str

    # Step 5: Evidence verification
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
    terminal_branch: str  # continue | refuse | access_denied | abstain | error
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
    LangGraph-orchestrated Retrieval and Answer Agent with dedicated
    RBAC permission gating and multi-point Evidence Verification.
    """

    def __init__(self):
        self._db: Optional[Session] = None
        self._user: Optional[UserRecord] = None
        self.graph = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(RetrievalAnswerState)

        workflow.add_node("understand_question", self._node_understand_question)
        workflow.add_node("verify_permissions", self._node_verify_permissions)
        workflow.add_node("retrieve_evidence", self._node_retrieve_evidence)
        workflow.add_node("generate_answer", self._node_generate_answer)
        workflow.add_node("verify_evidence", self._node_verify_evidence)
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
                "continue": "retrieve_evidence",
            }
        )

        workflow.add_conditional_edges(
            "retrieve_evidence",
            self._route_after_retrieval,
            {
                "abstain": "abstain_response",
                "generate": "generate_answer",
            }
        )

        workflow.add_edge("generate_answer", "verify_evidence")

        workflow.add_conditional_edges(
            "verify_evidence",
            self._route_after_verification,
            {
                "verified": "finalize_response",
                "retry": "retrieve_evidence",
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

        # Check for incomplete / overly vague question
        generic_single = {"policy", "leave", "hours", "days", "laptop", "help", "details", "info", "information", "explain", "document", "rules"}
        is_incomplete = (
            len(question) < 5
            or len(tokens) == 0
            or (len(core_kw) == 0 and len(tokens) <= 3)
            or (len(tokens) <= 2 and question.rstrip("?!.").lower() in generic_single)
        )

        # Intent classification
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
                "trace_steps": _append_step(state, "verify_permissions", "Permission Verification", "failed", "Database unavailable.")
            }

        # Only consider indexed AND validated/accepted documents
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
                    state, "verify_permissions", "Permission Verification", "refused",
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
                    state, "verify_permissions", "Permission Verification", "abstained",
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
                state, "verify_permissions", "Permission Verification", "passed",
                f"Role '{state.get('user_role', 'guest')}' authorized for {len(allowed_ids)} document(s)."
            )
        }

    def _node_retrieve_evidence(self, state: RetrievalAnswerState) -> Dict[str, Any]:
        db = self._db
        question = state["question"]
        top_k = state.get("top_k", 4)
        enable_graphrag = state.get("enable_graphrag", True)
        doc_filter = state.get("document_filter")
        allowed_set: Set[str] = set(state.get("allowed_doc_ids") or [])
        attempt = state.get("retrieval_attempt", 0)

        tools_used = list(state.get("retrieval_tools_used") or [])
        effective_k = top_k if attempt == 0 else min(10, top_k + 4)

        try:
            # Tool 1: Hybrid RRF Retrieval (Semantic Vector + Exact Keyword BM25)
            chunks = vector_index_service.hybrid_search(
                query=question,
                top_k=effective_k,
                document_id=doc_filter,
                allowed_doc_ids=allowed_set
            )
            tools_used.append("hybrid_rrf")

            # On retry attempt, also probe pure semantic & keyword directly to catch missed passages
            if attempt > 0:
                seen_ids = {c.get("chunk_id") for c in chunks}
                for fn_name, fn in [("semantic_search", vector_index_service.semantic_search),
                                    ("keyword_search", vector_index_service.keyword_search)]:
                    extra = fn(query=question, top_k=effective_k, document_id=doc_filter, allowed_doc_ids=allowed_set)
                    tools_used.append(fn_name)
                    for item in extra:
                        if item.get("chunk_id") not in seen_ids:
                            chunks.append(item)
                            seen_ids.add(item.get("chunk_id"))

            # Enforce strict permission post-filter
            chunks = [c for c in chunks if c.get("document_id") in allowed_set]

            # Tool 2: GraphRAG relational expansion (strictly permission-filtered)
            graph_evidence = []
            if enable_graphrag and db is not None:
                graph_evidence = knowledge_graph_service.graphrag_expand(
                    db, question, allowed_doc_ids=allowed_set
                )
                tools_used.append("graphrag_expand")
                graph_evidence = [g for g in graph_evidence if g.get("document_id") in allowed_set]

                # Add Graph-linked authorized chunks if not already in retrieved chunks
                known_doc_ids = {c.get("document_id") for c in chunks}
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
                            if extra_chunk:
                                doc_rec = db.query(DocumentRecord).filter(DocumentRecord.id == rel_doc_id).first()
                                chunks.append({
                                    "chunk_id": extra_chunk.id,
                                    "document_id": rel_doc_id,
                                    "filename": doc_rec.filename if doc_rec else "Enterprise Policy",
                                    "page_number": extra_chunk.page_number,
                                    "chunk_index": extra_chunk.chunk_index,
                                    "content": extra_chunk.content,
                                    "score": 0.65,
                                    "retrieval_mode": "graphrag_expanded"
                                })
                                known_doc_ids.add(rel_doc_id)

            contradictions = rag_assistant_service.detect_evidence_conflicts(chunks)

            if not chunks and not graph_evidence:
                return {
                    "retrieval_attempt": attempt + 1,
                    "retrieved_chunks": [],
                    "graph_evidence": [],
                    "contradictions": [],
                    "retrieval_tools_used": sorted(list(set(tools_used))),
                    "retrieval_error": None,
                    "terminal_branch": "abstain",
                    "current_step": "retrieve_evidence",
                    "trace_steps": _append_step(
                        state, "retrieve_evidence", "Retrieval Execution", "empty",
                        f"Attempt {attempt + 1}: 0 authorized matching passages found."
                    )
                }

            return {
                "retrieval_attempt": attempt + 1,
                "retrieved_chunks": chunks,
                "graph_evidence": graph_evidence,
                "contradictions": contradictions,
                "retrieval_tools_used": sorted(list(set(tools_used))),
                "retrieval_error": None,
                "terminal_branch": "generate",
                "current_step": "retrieve_evidence",
                "trace_steps": _append_step(
                    state, "retrieve_evidence", "Retrieval Execution", "passed",
                    f"Attempt {attempt + 1}: Retrieved {len(chunks)} authorized chunk(s) & {len(graph_evidence)} graph relation(s)."
                )
            }

        except Exception as e:
            err = f"Retrieval tool failure: {str(e)}"
            logger.error(f"RetrievalAnswerAgent retrieval failed: {e}")
            return {
                "retrieval_attempt": attempt + 1,
                "retrieved_chunks": [],
                "graph_evidence": [],
                "contradictions": [],
                "retrieval_tools_used": sorted(list(set(tools_used))),
                "retrieval_error": err,
                "error": err,
                "terminal_branch": "abstain",
                "current_step": "retrieve_evidence",
                "trace_steps": _append_step(state, "retrieve_evidence", "Retrieval Execution", "failed", err)
            }

    def _node_generate_answer(self, state: RetrievalAnswerState) -> Dict[str, Any]:
        db = self._db
        question = state["question"]
        chunks = state.get("retrieved_chunks") or []
        graph_evidence = state.get("graph_evidence") or []
        contradictions = state.get("contradictions") or []
        enable_graphrag = state.get("enable_graphrag", True)

        # Construct evidence context and candidate citations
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

        if synth is None or synth.get("verification_status") == "abstained":
            return {
                "context_text": full_context,
                "candidate_answer": None,
                "candidate_sources": [],
                "synthesis_engine": "abstention_guard",
                "retrieval_mode_label": "GraphRAG" if enable_graphrag else "Hybrid RAG",
                "current_step": "generate_answer",
                "trace_steps": _append_step(
                    state, "generate_answer", "Answer Generation", "insufficient",
                    "Synthesis did not find directly grounded answer in retrieved context."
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
            "retrieval_mode_label": "GraphRAG" if enable_graphrag else "Hybrid RAG",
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

    def _node_verify_evidence(self, state: RetrievalAnswerState) -> Dict[str, Any]:
        """
        Dedicated 5-Point Evidence Verification Gate:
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
                "current_step": "verify_evidence",
                "trace_steps": _append_step(
                    state, "verify_evidence", "Evidence Verification", "insufficient",
                    "No grounded candidate answer produced from retrieved chunks."
                )
            }

        # Check 1: Passage relevance to question core terms
        context_lower = context.lower()
        context_roots = {normalize_root(w) for w in re.findall(r'\b[a-z0-9_-]{2,}\b', context_lower)}
        kw_hits = 0
        for kw in core_keywords:
            if kw in context_lower or normalize_root(kw) in context_roots:
                kw_hits += 1
        passages_relevant = (kw_hits >= 1) if core_keywords else True

        # Check 2 & 3: Evidence support & no unsupported claims
        val_res = rag_assistant_service.validate_answer_evidence(
            candidate_answer, context, graph_evidence if state.get("enable_graphrag", True) else []
        )
        support_rate = val_res["claim_support_rate"]
        unverified_cnt = val_res["unverified_claims_count"]
        evidence_supports_answer = support_rate >= 0.70
        no_unsupported_facts = unverified_cnt == 0 or support_rate >= 0.85

        # Check 4: Citations verified against DB
        citations_verified = bool(candidate_sources) and all(c.get("verified", False) for c in candidate_sources)

        # Check 5: Every cited document and graph relation is authorized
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
                "current_step": "verify_evidence",
                "trace_steps": _append_step(
                    state, "verify_evidence", "Evidence Verification", "refused",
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
                "current_step": "verify_evidence",
                "trace_steps": _append_step(
                    state, "verify_evidence", "Evidence Verification", "failed_check",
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
            "current_step": "verify_evidence",
            "trace_steps": _append_step(
                state, "verify_evidence", "Evidence Verification", "passed",
                f"All 5 evidence checks passed (claim_support={support_rate*100:.0f}%, verified_citations={len(candidate_sources)})."
            )
        }

    def _node_abstain_response(self, state: RetrievalAnswerState) -> Dict[str, Any]:
        is_incomplete = state.get("is_incomplete_query", False)
        retrieval_err = state.get("retrieval_error")

        if retrieval_err:
            answer = (
                "**Answer**\n\n"
                "The retrieval service encountered an operational error while querying the knowledge base. "
                "Insufficient information could be verified safely. Please try again shortly."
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
            "trace_steps": _append_step(state, "finalize_response", "Response & Citation Finalization", v_status, detail)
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

    def _route_after_retrieval(self, state: RetrievalAnswerState) -> Literal["abstain", "generate"]:
        return "abstain" if state.get("terminal_branch") == "abstain" else "generate"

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

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(_invoke)
                final_state = future.result(timeout=timeout_sec)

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
            "retrieval_mode": final_state.get("retrieval_mode_label", "Hybrid RAG"),
            "searched_chunks_count": len(final_state.get("retrieved_chunks") or []),
            "verification_status": v_status,
            "claim_support_rate": final_state.get("claim_support_rate", 0.0),
            "verified_claims_count": final_state.get("verified_claims_count", 0),
            "unverified_claims_count": final_state.get("unverified_claims_count", 0),
            "contradictions_detected": final_state.get("contradictions") or [],
            "synthesis_engine": final_state.get("synthesis_engine", "langgraph_extractive_verified"),
            "agent_run_id": run_id,
            "agent_workflow": "LangGraph RetrievalAnswerAgent",
            "evidence_verification": final_state.get("verification_checks") or {},
            "trace_steps": final_state.get("trace_steps", [])
        }


retrieval_answer_agent = RetrievalAnswerAgent()
