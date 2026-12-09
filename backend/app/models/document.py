"""
SQLAlchemy models for persistent storage of documents, chunks, graph entities,
relationships, search/query history, and evaluation runs.
"""

from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from backend.app.core.database import Base


class DocumentRecord(Base):
    """Stores metadata, extraction details, and processing status for ingested documents."""
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    file_path = Column(String(500), nullable=False)
    content_hash = Column(String(64), nullable=True, index=True) # SHA-256 for duplicate detection
    status = Column(String(50), default="uploaded", index=True) # uploaded, processing, indexed, error
    page_count = Column(Integer, default=1)
    chunk_count = Column(Integer, default=0)
    entity_count = Column(Integer, default=0)
    owner_id = Column(String(36), nullable=True, index=True)
    access_level = Column(String(50), default="internal", index=True)  # public, internal, confidential, restricted
    allowed_roles = Column(String(255), nullable=True)  # comma-separated roles permitted if restricted
    validation_status = Column(String(50), default="accepted", index=True)  # validated, accepted, rejected, manual_review, failed
    validation_result_json = Column(Text, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    last_agent_run_id = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    error_message = Column(Text, nullable=True)

    # Relationships
    chunks = relationship("ChunkRecord", back_populates="document", cascade="all, delete-orphan")
    entities = relationship("EntityRecord", back_populates="document", cascade="all, delete-orphan")
    relations = relationship("RelationRecord", back_populates="document", cascade="all, delete-orphan")


class ChunkRecord(Base):
    """Stores segmented document chunks with page offsets and text representations."""
    __tablename__ = "document_chunks"

    id = Column(String(64), primary_key=True, index=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    page_number = Column(Integer, default=1)
    content = Column(Text, nullable=False)
    token_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    document = relationship("DocumentRecord", back_populates="chunks")


class EntityRecord(Base):
    """Stores extracted named entities from documents for Knowledge Graph navigation."""
    __tablename__ = "graph_entities"

    id = Column(String(64), primary_key=True, index=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False, index=True)
    category = Column(String(100), nullable=False, index=True) # PERSON, ORG, TECH, PRODUCT, CONCEPT, POLICY
    mention_count = Column(Integer, default=1)
    source_context = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    document = relationship("DocumentRecord", back_populates="entities")


class RelationRecord(Base):
    """Stores extracted semantic relationships (triples) connecting knowledge entities."""
    __tablename__ = "graph_relations"

    id = Column(String(64), primary_key=True, index=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    source_entity = Column(String(255), nullable=False, index=True)
    relation_type = Column(String(100), nullable=False, index=True) # MANAGES, DEVELOPS, OPERATES_IN, GOVERNS, INTEGRATES
    target_entity = Column(String(255), nullable=False, index=True)
    provenance_text = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    document = relationship("DocumentRecord", back_populates="relations")


class EvaluationRunRecord(Base):
    """Stores persistent quantitative evaluation runs and quality telemetry."""
    __tablename__ = "evaluation_runs"

    id = Column(String(36), primary_key=True, index=True)
    run_timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    query_count = Column(Integer, nullable=False)
    precision_at_k = Column(Float, nullable=False)
    recall_at_k = Column(Float, nullable=False)
    mrr_score = Column(Float, nullable=False) # Mean Reciprocal Rank
    groundedness_score = Column(Float, nullable=False)
    average_latency_ms = Column(Float, nullable=False)
    summary_notes = Column(Text, nullable=True)


class SystemLogRecord(Base):
    """Stores operational events and audit logs."""
    __tablename__ = "system_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    level = Column(String(20), nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class PendingUploadRecord(Base):
    """Stores staged files awaiting confirmation after Document Validation Agent inspection."""
    __tablename__ = "pending_validation_uploads"

    id = Column(String(64), primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    temp_file_path = Column(String(500), nullable=True)
    content_hash = Column(String(64), nullable=True, index=True)
    owner_id = Column(String(36), nullable=True, index=True)
    access_level = Column(String(50), default="internal")
    allowed_roles = Column(String(255), nullable=True)
    decision = Column(String(30), nullable=False, index=True)  # ACCEPT, REJECT, MANUAL_REVIEW
    validation_status = Column(String(50), nullable=False, index=True)  # accepted, rejected, manual_review, failed
    validation_result_json = Column(Text, nullable=False)
    rejection_reason = Column(Text, nullable=True)
    agent_run_id = Column(String(64), nullable=True, index=True)
    consumed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    expires_at = Column(DateTime, nullable=True)


class AgentExecutionRecord(Base):
    """Stores sanitized execution traces and statuses for LangGraph AI agents."""
    __tablename__ = "agent_execution_logs"

    id = Column(String(64), primary_key=True, index=True)
    agent_name = Column(String(100), nullable=False, index=True)  # Document Validation Agent / Retrieval & Answer Agent
    workflow_type = Column(String(50), nullable=False, index=True)  # document_validation / retrieval_answer
    status = Column(String(50), nullable=False, index=True)  # running, accepted, rejected, manual_review, completed, abstained, refused, failed
    current_step = Column(String(100), nullable=False)
    steps_json = Column(Text, default="[]", nullable=False)
    input_summary = Column(String(500), nullable=True)
    decision_or_outcome = Column(String(500), nullable=True)
    error_details = Column(Text, nullable=True)
    user_id = Column(String(36), nullable=True, index=True)
    user_role = Column(String(50), nullable=True)
    document_id = Column(String(64), nullable=True, index=True)
    duration_ms = Column(Float, default=0.0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    completed_at = Column(DateTime, nullable=True)


class ScenarioEvalRunRecord(Base):
    """Stores practical scenario-based evaluation suite execution outcomes."""
    __tablename__ = "scenario_evaluation_runs"

    id = Column(String(36), primary_key=True, index=True)
    run_timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    total_cases = Column(Integer, nullable=False)
    passed_cases = Column(Integer, nullable=False)
    failed_cases = Column(Integer, nullable=False)
    pass_rate = Column(Float, nullable=False)
    average_latency_ms = Column(Float, nullable=False)
    results_json = Column(Text, default="[]", nullable=False)
    executed_by = Column(String(100), nullable=True)
