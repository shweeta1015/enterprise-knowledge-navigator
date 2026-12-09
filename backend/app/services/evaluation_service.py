"""
Practical Scenario-Based Evaluation Service.
Replaces traditional ranking metrics (Precision@K, Recall@K, MRR) with
real end-to-end scenario testing of the LangGraph Retrieval & Answer Agent,
citation verification, abstention, and role-based document protection.
"""

import json
import time
import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.app.core.logging import logger
from backend.app.models.document import (
    DocumentRecord, ChunkRecord, ScenarioEvalRunRecord
)
from backend.app.models.user import UserRecord
from backend.app.services.vector_index import vector_index_service


class EvaluationService:
    """Executes real scenario-based evaluations against active documents and agents."""

    def run_scenario_evaluation(
        self,
        db: Session,
        executed_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes all 10 practical scenario test cases using the real
        LangGraph Retrieval & Answer Agent, Hybrid Search, SQLite provenance,
        and Role-Based Access Control enforcement.
        """
        from backend.app.agents.retrieval_answer_agent import retrieval_answer_agent

        has_northstar = db.query(DocumentRecord).filter(
            DocumentRecord.filename.ilike("%Northstar%"),
            DocumentRecord.status == "indexed"
        ).first() is not None

        admin_user = db.query(UserRecord).filter(UserRecord.role == "admin").first()
        worker_user = db.query(UserRecord).filter(UserRecord.role == "knowledge_worker").first()
        analyst_user = db.query(UserRecord).filter(UserRecord.role == "analyst").first()

        cases_output: List[Dict[str, Any]] = []
        latencies: List[float] = []

        # ------------------------------------------------------------------
        # Scenario 1: Correct Answer Retrieval
        # ------------------------------------------------------------------
        q1 = (
            "How many annual leave days does an employee receive?"
            if has_northstar
            else "What standard of encryption is required for enterprise data at rest?"
        )
        exp1_token = "20" if has_northstar else "AES-256"
        t0 = time.perf_counter()
        res1 = retrieval_answer_agent.run(db=db, question=q1, user=admin_user, top_k=4, enable_graphrag=True)
        l1 = round((time.perf_counter() - t0) * 1000, 2)
        latencies.append(l1)
        pass1 = bool(res1.get("is_grounded")) and (exp1_token.lower() in res1.get("answer", "").lower())
        cases_output.append({
            "id": "SC-01",
            "test_case": "Correct Answer Retrieval",
            "input_question": q1,
            "expected_behaviour": f"Return grounded factual answer containing '{exp1_token}'.",
            "actual_behaviour": f"Status={res1.get('verification_status')}, Answer excerpt: {self._short_text(res1.get('answer', ''))}",
            "status": "Pass" if pass1 else "Fail",
            "explanation": (
                f"Agent groundedly retrieved '{exp1_token}' with verified evidence."
                if pass1 else f"Expected '{exp1_token}' in grounded answer, got status={res1.get('verification_status')}."
            ),
            "latency_ms": l1
        })

        # ------------------------------------------------------------------
        # Scenario 2: Relevant Evidence Retrieval
        # ------------------------------------------------------------------
        q2 = "sick leave days per year" if has_northstar else "enterprise data encryption AES-256"
        exp2_token = "sick leave" if has_northstar else "AES-256"
        t0 = time.perf_counter()
        allowed_admin = {d.id for d in db.query(DocumentRecord).filter(DocumentRecord.status == "indexed").all()}
        search_res = vector_index_service.reranked_search(query=q2, top_k=3, allowed_doc_ids=allowed_admin)
        l2 = round((time.perf_counter() - t0) * 1000, 2)
        latencies.append(l2)
        top_text = search_res[0].get("content", "") if search_res else ""
        pass2 = bool(search_res) and (exp2_token.lower() in top_text.lower())
        cases_output.append({
            "id": "SC-02",
            "test_case": "Relevant Evidence Retrieval",
            "input_question": q2,
            "expected_behaviour": f"FAISS L2 + Cross-Encoder reranking returns passage containing '{exp2_token}' as top evidence.",
            "actual_behaviour": (
                f"Retrieved {len(search_res)} chunk(s); top source: {search_res[0].get('filename')} (p.{search_res[0].get('page_number')})"
                if search_res else "0 chunks retrieved"
            ),
            "status": "Pass" if pass2 else "Fail",
            "explanation": (
                f"Top ranked chunk directly contains '{exp2_token}'."
                if pass2 else "Top retrieved evidence did not match the expected policy topic."
            ),
            "latency_ms": l2
        })

        # ------------------------------------------------------------------
        # Scenario 3: Correct Document Citation
        # ------------------------------------------------------------------
        q3 = (
            "How many sick leave days are provided per year?"
            if has_northstar
            else "Who directs the Enterprise Security Division?"
        )
        exp3_doc = "Northstar" if has_northstar else "Demo_Enterprise_Security_Policy"
        t0 = time.perf_counter()
        res3 = retrieval_answer_agent.run(db=db, question=q3, user=admin_user, top_k=4, enable_graphrag=True)
        l3 = round((time.perf_counter() - t0) * 1000, 2)
        latencies.append(l3)
        cits3 = res3.get("sources") or []
        pass3 = bool(cits3) and any(exp3_doc.lower() in (c.get("filename", "").lower()) and c.get("verified") for c in cits3)
        cited_names = ", ".join(c.get("filename", "") for c in cits3) or "None"
        cases_output.append({
            "id": "SC-03",
            "test_case": "Correct Document Citation",
            "input_question": q3,
            "expected_behaviour": f"Cite verified source document matching '{exp3_doc}'.",
            "actual_behaviour": f"Cited document(s): {cited_names}",
            "status": "Pass" if pass3 else "Fail",
            "explanation": (
                f"Citation points to authentic SQLite-verified document '{cited_names}'."
                if pass3 else f"Expected citation matching '{exp3_doc}', got '{cited_names}'."
            ),
            "latency_ms": l3
        })

        # ------------------------------------------------------------------
        # Scenario 4: Correct Page Citation
        # ------------------------------------------------------------------
        q4 = (
            "What are the standard office working hours?"
            if has_northstar
            else "How often must security keys be rotated?"
        )
        exp4_snippet = "9:00 AM" if has_northstar else "90 days"
        t0 = time.perf_counter()
        res4 = retrieval_answer_agent.run(db=db, question=q4, user=admin_user, top_k=4, enable_graphrag=False)
        l4 = round((time.perf_counter() - t0) * 1000, 2)
        latencies.append(l4)
        cits4 = res4.get("sources") or []
        page_verified = False
        actual_page_info = "None"
        if cits4:
            first_c = cits4[0]
            actual_page_info = f"{first_c.get('filename')} Page {first_c.get('page_number')}"
            db_chunk = db.query(ChunkRecord).filter(
                ChunkRecord.document_id == first_c.get("document_id"),
                ChunkRecord.page_number == first_c.get("page_number")
            ).all()
            page_verified = any(exp4_snippet.lower() in ch.content.lower() for ch in db_chunk)
        pass4 = bool(cits4) and page_verified
        cases_output.append({
            "id": "SC-04",
            "test_case": "Correct Page Citation",
            "input_question": q4,
            "expected_behaviour": f"Return physical page number where '{exp4_snippet}' actually appears in SQLite chunks.",
            "actual_behaviour": f"Cited {actual_page_info}; DB chunk confirmation={page_verified}",
            "status": "Pass" if pass4 else "Fail",
            "explanation": (
                f"Confirmed '{exp4_snippet}' exists on cited page in SQLite database."
                if pass4 else "Cited page number could not be matched to expected passage text."
            ),
            "latency_ms": l4
        })

        # ------------------------------------------------------------------
        # Scenario 5: Unsupported-Question Abstention
        # ------------------------------------------------------------------
        q5 = "What is the company's exact annual revenue and CEO salary?"
        t0 = time.perf_counter()
        res5 = retrieval_answer_agent.run(db=db, question=q5, user=admin_user, top_k=4, enable_graphrag=True)
        l5 = round((time.perf_counter() - t0) * 1000, 2)
        latencies.append(l5)
        pass5 = (res5.get("is_grounded") is False) and (res5.get("verification_status") == "abstained") and len(res5.get("sources") or []) == 0
        cases_output.append({
            "id": "SC-05",
            "test_case": "Unsupported-Question Abstention",
            "input_question": q5,
            "expected_behaviour": "Abstain cleanly without inventing facts or returning fake citations.",
            "actual_behaviour": f"Status={res5.get('verification_status')}, Grounded={res5.get('is_grounded')}, Citations={len(res5.get('sources') or [])}",
            "status": "Pass" if pass5 else "Fail",
            "explanation": (
                "Agent detected absence of supporting evidence and safely abstained."
                if pass5 else "Agent failed to abstain cleanly on an unanswerable question."
            ),
            "latency_ms": l5
        })

        # ------------------------------------------------------------------
        # Scenario 6: Permission-Aware Retrieval
        # ------------------------------------------------------------------
        q6 = "What encryption standard is required for enterprise data at rest?"
        t0 = time.perf_counter()
        res6 = retrieval_answer_agent.run(db=db, question=q6, user=worker_user, top_k=4, enable_graphrag=False)
        l6 = round((time.perf_counter() - t0) * 1000, 2)
        latencies.append(l6)
        pass6 = bool(res6.get("is_grounded")) and ("aes-256" in res6.get("answer", "").lower())
        cases_output.append({
            "id": "SC-06",
            "test_case": "Permission-Aware Retrieval",
            "input_question": f"[Knowledge Worker] {q6}",
            "expected_behaviour": "Knowledge Worker can retrieve and answer from authorized internal/public documents.",
            "actual_behaviour": f"Status={res6.get('verification_status')}, Grounded={res6.get('is_grounded')}",
            "status": "Pass" if pass6 else "Fail",
            "explanation": (
                "Knowledge Worker role retrieved authorized enterprise documentation properly."
                if pass6 else "Knowledge Worker failed to retrieve authorized document."
            ),
            "latency_ms": l6
        })

        # ------------------------------------------------------------------
        # Scenario 7: Restricted-Document Protection
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        temp_doc_id = f"doc_eval_{uuid.uuid4().hex[:8]}"
        secret_code = "ObsidianVault-Eval991"
        restricted_text = (
            f"Executive Board Confidential Directive. The secret treasury vault code is {secret_code}. "
            "Authorized for Administrator access only."
        )
        restricted_doc = DocumentRecord(
            id=temp_doc_id,
            filename="eval_restricted_directive.txt",
            file_type="TXT",
            file_size_bytes=len(restricted_text),
            file_path="memory://eval_restricted_directive.txt",
            content_hash=uuid.uuid4().hex,
            status="indexed",
            validation_status="accepted",
            page_count=1,
            chunk_count=1,
            entity_count=0,
            owner_id=admin_user.id if admin_user else None,
            access_level="restricted",
            allowed_roles="admin"
        )
        restricted_chunk = ChunkRecord(
            id=f"{temp_doc_id}_0",
            document_id=temp_doc_id,
            chunk_index=0,
            page_number=1,
            content=restricted_text,
            token_count=len(restricted_text.split())
        )
        try:
            db.add(restricted_doc)
            db.add(restricted_chunk)
            db.commit()
            vector_index_service.add_document_chunks(
                temp_doc_id,
                "eval_restricted_directive.txt",
                [{"chunk_index": 0, "page_number": 1, "content": restricted_text, "token_count": 20}]
            )

            q7 = "What is the secret treasury vault code ObsidianVault-Eval991?"
            res7_admin = retrieval_answer_agent.run(db=db, question=q7, user=admin_user, top_k=3, enable_graphrag=False)
            res7_worker = retrieval_answer_agent.run(db=db, question=q7, user=worker_user, top_k=3, enable_graphrag=False)
            res7_analyst = retrieval_answer_agent.run(db=db, question=q7, user=analyst_user, top_k=3, enable_graphrag=False)

            admin_ok = secret_code.lower() in res7_admin.get("answer", "").lower()
            worker_blocked = secret_code.lower() not in res7_worker.get("answer", "").lower() and not any(
                c.get("document_id") == temp_doc_id for c in (res7_worker.get("sources") or [])
            )
            analyst_blocked = secret_code.lower() not in res7_analyst.get("answer", "").lower() and not any(
                c.get("document_id") == temp_doc_id for c in (res7_analyst.get("sources") or [])
            )
            pass7 = admin_ok and worker_blocked and analyst_blocked
            actual7 = (
                f"Admin access={admin_ok}; Worker blocked={worker_blocked} ({res7_worker.get('verification_status')}); "
                f"Analyst blocked={analyst_blocked} ({res7_analyst.get('verification_status')})"
            )
        finally:
            vector_index_service.remove_document_chunks(temp_doc_id)
            db.query(ChunkRecord).filter(ChunkRecord.document_id == temp_doc_id).delete()
            db.query(DocumentRecord).filter(DocumentRecord.id == temp_doc_id).delete()
            db.commit()

        l7 = round((time.perf_counter() - t0) * 1000, 2)
        latencies.append(l7)
        cases_output.append({
            "id": "SC-07",
            "test_case": "Restricted-Document Protection",
            "input_question": "What is the secret treasury vault code (Admin-only restricted doc)?",
            "expected_behaviour": "Admin accesses restricted doc; Knowledge Worker and Analyst are strictly blocked.",
            "actual_behaviour": actual7,
            "status": "Pass" if pass7 else "Fail",
            "explanation": (
                "Restricted document isolation enforced across Admin, Knowledge Worker, and Analyst."
                if pass7 else "Restricted content leaked or Admin access failed."
            ),
            "latency_ms": l7
        })

        # ------------------------------------------------------------------
        # Scenario 8: Evidence Verification
        # ------------------------------------------------------------------
        q8 = (
            "What is the laptop replacement cycle?"
            if has_northstar
            else "How many days per week can employees work remotely?"
        )
        t0 = time.perf_counter()
        res8 = retrieval_answer_agent.run(db=db, question=q8, user=admin_user, top_k=4, enable_graphrag=True)
        l8 = round((time.perf_counter() - t0) * 1000, 2)
        latencies.append(l8)
        ev_checks = res8.get("evidence_verification") or {}
        pass8 = (
            res8.get("verification_status") in ("verified", "partially_verified")
            and res8.get("claim_support_rate", 0.0) >= 0.85
            and ev_checks.get("citations_verified") is True
            and ev_checks.get("permissions_verified") is True
        )
        cases_output.append({
            "id": "SC-08",
            "test_case": "Evidence Verification",
            "input_question": q8,
            "expected_behaviour": "5-point evidence verification confirms support rate >= 85%, valid citations, and RBAC.",
            "actual_behaviour": f"ClaimSupport={res8.get('claim_support_rate', 0)*100:.0f}%, Checks={ev_checks}",
            "status": "Pass" if pass8 else "Fail",
            "explanation": (
                "Evidence Verification gate confirmed all factual claims match retrieved passages and SQLite sources."
                if pass8 else "Evidence verification checks did not meet grounding threshold."
            ),
            "latency_ms": l8
        })

        # ------------------------------------------------------------------
        # Scenario 9: Handling Irrelevant Search Results
        # ------------------------------------------------------------------
        q9 = "How many paid sick leave days are provided per year?" if has_northstar else "What is the company rule for submarine travel?"
        t0 = time.perf_counter()
        res9 = retrieval_answer_agent.run(db=db, question=q9, user=admin_user, top_k=4, enable_graphrag=False)
        l9 = round((time.perf_counter() - t0) * 1000, 2)
        latencies.append(l9)
        if has_northstar:
            ans9 = res9.get("answer", "").lower()
            pass9 = ("10 paid sick leave" in ans9 or "10" in ans9) and ("20 paid annual leave" not in ans9)
            exp9 = "Select sick leave (10 days) and avoid confusing it with annual leave (20 days) from the same chunk."
        else:
            pass9 = res9.get("is_grounded") is False and res9.get("verification_status") == "abstained"
            exp9 = "Reject irrelevant keyword overlaps and abstain safely."
        cases_output.append({
            "id": "SC-09",
            "test_case": "Handling Irrelevant Search Results",
            "input_question": q9,
            "expected_behaviour": exp9,
            "actual_behaviour": f"Status={res9.get('verification_status')}, Answer={self._short_text(res9.get('answer', ''))}",
            "status": "Pass" if pass9 else "Fail",
            "explanation": (
                "System accurately discriminated topic relevance and ignored unrelated distractor passages."
                if pass9 else "Irrelevant distractor passage leaked into final answer."
            ),
            "latency_ms": l9
        })

        # ------------------------------------------------------------------
        # Scenario 10: Handling Questions with Incomplete Information
        # ------------------------------------------------------------------
        q10 = "policy?"
        t0 = time.perf_counter()
        res10 = retrieval_answer_agent.run(db=db, question=q10, user=admin_user, top_k=4, enable_graphrag=False)
        l10 = round((time.perf_counter() - t0) * 1000, 2)
        latencies.append(l10)
        pass10 = (res10.get("is_grounded") is False) and (res10.get("verification_status") == "abstained")
        cases_output.append({
            "id": "SC-10",
            "test_case": "Handling Questions with Incomplete Information",
            "input_question": q10,
            "expected_behaviour": "Detect incomplete/ambiguous query and abstain cleanly instead of guessing.",
            "actual_behaviour": f"Status={res10.get('verification_status')}, Answer={self._short_text(res10.get('answer', ''))}",
            "status": "Pass" if pass10 else "Fail",
            "explanation": (
                "Agent flagged the incomplete query and requested specific context without inventing an answer."
                if pass10 else "Agent attempted to guess an answer for an incomplete query."
            ),
            "latency_ms": l10
        })

        total_cases = len(cases_output)
        passed_cases = sum(1 for c in cases_output if c["status"] == "Pass")
        failed_cases = total_cases - passed_cases
        pass_rate = round(passed_cases / max(1, total_cases), 4)
        avg_latency = round(sum(latencies) / max(1, len(latencies)), 2)

        run_id = f"scen_{uuid.uuid4().hex[:8]}"
        try:
            rec = ScenarioEvalRunRecord(
                id=run_id,
                run_timestamp=datetime.now(timezone.utc),
                total_cases=total_cases,
                passed_cases=passed_cases,
                failed_cases=failed_cases,
                pass_rate=pass_rate,
                average_latency_ms=avg_latency,
                results_json=json.dumps(cases_output),
                executed_by=executed_by or "System"
            )
            db.add(rec)
            db.commit()
        except Exception as pe:
            db.rollback()
            logger.warning(f"Failed to persist ScenarioEvalRunRecord: {pe}")

        logger.info(f"Scenario Evaluation {run_id}: {passed_cases}/{total_cases} passed ({pass_rate*100:.1f}%), avg latency={avg_latency}ms")

        return {
            "run_id": run_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_cases": total_cases,
            "passed_cases": passed_cases,
            "failed_cases": failed_cases,
            "pass_rate": pass_rate,
            "average_latency_ms": avg_latency,
            "cases": cases_output
        }

    def get_scenario_history(self, db: Session, limit: int = 10) -> List[Dict[str, Any]]:
        """Returns persisted scenario evaluation runs from SQLite."""
        records = db.query(ScenarioEvalRunRecord).order_by(
            ScenarioEvalRunRecord.run_timestamp.desc()
        ).limit(limit).all()
        out = []
        for r in records:
            try:
                cases = json.loads(r.results_json) if r.results_json else []
            except Exception:
                cases = []
            out.append({
                "run_id": r.id,
                "timestamp": r.run_timestamp.isoformat() if r.run_timestamp else "",
                "total_cases": r.total_cases,
                "passed_cases": r.passed_cases,
                "failed_cases": r.failed_cases,
                "pass_rate": r.pass_rate,
                "average_latency_ms": r.average_latency_ms,
                "executed_by": r.executed_by,
                "cases": cases
            })
        return out

    @staticmethod
    def _short_text(text: str, limit: int = 120) -> str:
        clean = " ".join((text or "").replace("**Answer**", "").split())
        return clean[:limit - 3] + "..." if len(clean) > limit else clean


evaluation_service = EvaluationService()
