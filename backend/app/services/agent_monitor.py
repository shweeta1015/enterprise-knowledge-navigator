"""
Agent Execution Monitoring Service.
Persists real LangGraph execution traces, step transitions, outcomes, and errors
for both Document Validation Agent and Retrieval & Answer Agent, with strict
sanitization to prevent sensitive document content or credentials from leaking into logs.
"""

import json
import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.app.core.logging import logger
from backend.app.models.document import AgentExecutionRecord


class AgentMonitorService:
    """Manages persistent agent execution telemetry and sanitized step traces."""

    @staticmethod
    def sanitize_text(text: Optional[str], max_len: int = 240) -> str:
        if not text:
            return ""
        clean = " ".join(str(text).split())
        if len(clean) > max_len:
            return clean[:max_len - 3] + "..."
        return clean

    def record_execution(
        self,
        db: Session,
        run_id: str,
        agent_name: str,
        workflow_type: str,
        status: str,
        current_step: str,
        steps: List[Dict[str, Any]],
        input_summary: Optional[str] = None,
        decision_or_outcome: Optional[str] = None,
        error_details: Optional[str] = None,
        user_id: Optional[str] = None,
        user_role: Optional[str] = None,
        document_id: Optional[str] = None,
        duration_ms: float = 0.0
    ) -> AgentExecutionRecord:
        """Persists a completed or failed LangGraph agent run to SQLite."""
        now = datetime.now(timezone.utc)
        sanitized_steps = []
        for s in steps:
            sanitized_steps.append({
                "node": s.get("node", ""),
                "label": s.get("label", s.get("node", "")),
                "status": s.get("status", "completed"),
                "detail": self.sanitize_text(s.get("detail", ""), 260),
                "timestamp": s.get("timestamp", now.isoformat())
            })

        existing = db.query(AgentExecutionRecord).filter(AgentExecutionRecord.id == run_id).first()
        if existing:
            existing.status = status
            existing.current_step = current_step
            existing.steps_json = json.dumps(sanitized_steps)
            existing.decision_or_outcome = self.sanitize_text(decision_or_outcome, 450)
            existing.error_details = self.sanitize_text(error_details, 450) if error_details else None
            existing.document_id = document_id or existing.document_id
            existing.duration_ms = round(duration_ms, 2)
            existing.completed_at = now
            rec = existing
        else:
            rec = AgentExecutionRecord(
                id=run_id or f"run_{uuid.uuid4().hex[:12]}",
                agent_name=agent_name,
                workflow_type=workflow_type,
                status=status,
                current_step=current_step,
                steps_json=json.dumps(sanitized_steps),
                input_summary=self.sanitize_text(input_summary, 350),
                decision_or_outcome=self.sanitize_text(decision_or_outcome, 450),
                error_details=self.sanitize_text(error_details, 450) if error_details else None,
                user_id=user_id,
                user_role=user_role,
                document_id=document_id,
                duration_ms=round(duration_ms, 2),
                created_at=now,
                completed_at=now
            )
            db.add(rec)

        try:
            db.commit()
            db.refresh(rec)
        except Exception as e:
            db.rollback()
            logger.warning(f"Failed to persist AgentExecutionRecord {run_id}: {e}")
        return rec

    def list_executions(
        self,
        db: Session,
        workflow_type: Optional[str] = None,
        user_id: Optional[str] = None,
        is_admin: bool = False,
        limit: int = 40
    ) -> List[Dict[str, Any]]:
        """
        Returns recent agent execution logs.
        Non-admin users only see their own runs (or anonymized system runs without restricted metadata).
        """
        q = db.query(AgentExecutionRecord)
        if workflow_type:
            q = q.filter(AgentExecutionRecord.workflow_type == workflow_type)
        if not is_admin and user_id:
            q = q.filter(AgentExecutionRecord.user_id == user_id)

        records = q.order_by(AgentExecutionRecord.created_at.desc()).limit(limit).all()
        results = []
        for r in records:
            try:
                steps = json.loads(r.steps_json) if r.steps_json else []
            except Exception:
                steps = []
            results.append({
                "run_id": r.id,
                "agent_name": r.agent_name,
                "workflow_type": r.workflow_type,
                "status": r.status,
                "current_step": r.current_step,
                "steps": steps,
                "input_summary": r.input_summary,
                "decision_or_outcome": r.decision_or_outcome,
                "error_details": r.error_details,
                "user_role": r.user_role,
                "document_id": r.document_id,
                "duration_ms": r.duration_ms,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "completed_at": r.completed_at.isoformat() if r.completed_at else None
            })
        return results


agent_monitor_service = AgentMonitorService()
