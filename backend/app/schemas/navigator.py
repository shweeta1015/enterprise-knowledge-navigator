"""
Pydantic Schemas for Document, Validation Agent, Search, RAG Agent, Graph,
Agent Monitoring, and Scenario-Based Evaluation APIs.
"""

from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


# Document Schemas
class DocumentItem(BaseModel):
    id: str
    filename: str
    file_type: str
    file_size_bytes: int
    status: str
    page_count: int
    chunk_count: int
    entity_count: int
    owner_id: Optional[str] = None
    access_level: Optional[str] = "internal"
    allowed_roles: Optional[str] = None
    validation_status: Optional[str] = "accepted"
    rejection_reason: Optional[str] = None
    last_agent_run_id: Optional[str] = None
    created_at: datetime
    error_message: Optional[str] = None

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    total_count: int
    documents: List[DocumentItem]


class DocumentDetailResponse(BaseModel):
    document: DocumentItem
    chunks_preview: List[Dict[str, Any]]
    entities_sample: List[Dict[str, Any]]


class ValidationReportResponse(BaseModel):
    validation_id: str
    agent_run_id: str
    filename: str
    file_type: str
    file_size_bytes: int
    page_count: int
    extracted_content_availability: Dict[str, Any]
    blank_page_detection: Dict[str, Any]
    readability_result: Dict[str, Any]
    duplicate_detection_result: Dict[str, Any]
    content_quality_result: Dict[str, Any]
    vlm_analysis_result: Dict[str, Any]
    decision: str  # ACCEPT | REJECT | MANUAL_REVIEW
    validation_status: str  # accepted | rejected | manual_review | failed
    reason: str
    duration_ms: float
    trace_steps: List[Dict[str, Any]] = []
    can_upload: bool = False


class ConfirmUploadRequest(BaseModel):
    validation_id: str
    access_level: str = Field(default="internal")
    allowed_roles: Optional[str] = None
    review_override: bool = False


# Search Schemas
class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Search query string")
    mode: str = Field(
        default="reranked",
        description="retrieval mode: reranked (SentenceTransformer + FAISS L2 + CrossEncoder), faiss_l2, semantic"
    )
    top_k: int = Field(default=5, ge=1, le=20)
    document_id: Optional[str] = None


class SearchResultItem(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    page_number: int
    chunk_index: int
    content: str
    score: float
    retrieval_mode: str
    faiss_id: Optional[int] = None
    l2_distance: Optional[float] = None
    euclidean_distance: Optional[float] = None
    cross_encoder_score: Optional[float] = None
    faiss_rank: Optional[int] = None
    rerank_position: Optional[int] = None
    matched_terms: Optional[List[str]] = None
    snippet: Optional[str] = None
    section: Optional[str] = None
    highlight_terms: Optional[List[str]] = None


class SearchResponse(BaseModel):
    query: str
    mode: str
    total_found: int
    results: List[SearchResultItem]


# RAG Assistant & Retrieval Agent Schemas
class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, description="Natural language question")
    enable_graphrag: bool = Field(default=True, description="Expand retrieval context using Knowledge Graph")
    top_k: int = Field(default=4, ge=1, le=10)
    document_filter: Optional[str] = None


class CitationItem(BaseModel):
    citation_id: int
    document_id: str
    filename: str
    page_number: int
    chunk_index: int
    relevance_score: float
    snippet: str
    verified: bool = True
    verified_match_ratio: float = 1.0


class AskResponse(BaseModel):
    question: str
    answer: str
    confidence: float
    is_grounded: bool
    sources: List[CitationItem]
    graph_evidence: List[Dict[str, Any]]
    retrieval_mode: str
    searched_chunks_count: int
    verification_status: str = "verified"
    claim_support_rate: float = 1.0
    verified_claims_count: int = 0
    unverified_claims_count: int = 0
    contradictions_detected: List[str] = []
    synthesis_engine: str = "extractive_verified"
    agent_run_id: Optional[str] = None
    agent_workflow: Optional[str] = "LangGraph RetrievalAnswerAgent"
    evidence_verification: Dict[str, Any] = {}
    trace_steps: List[Dict[str, Any]] = []


# Graph Schemas
class GraphNode(BaseModel):
    id: str
    label: str
    category: str
    mentions: int
    context: Optional[str] = None


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    relation: str
    provenance: Optional[str] = None


class GraphResponse(BaseModel):
    node_count: int
    edge_count: int
    nodes: List[GraphNode]
    edges: List[GraphEdge]


# Scenario-Based Evaluation Schemas
class ScenarioEvalCaseItem(BaseModel):
    id: str
    test_case: str
    input_question: str
    expected_behaviour: str
    actual_behaviour: str
    status: str  # Pass | Fail
    explanation: str
    latency_ms: float = 0.0


class ScenarioEvalRunResponse(BaseModel):
    run_id: str
    timestamp: str
    total_cases: int
    passed_cases: int
    failed_cases: int
    pass_rate: float
    average_latency_ms: float
    cases: List[ScenarioEvalCaseItem]


# Agent Activity Schemas
class AgentExecutionItem(BaseModel):
    run_id: str
    agent_name: str
    workflow_type: str
    status: str
    current_step: str
    steps: List[Dict[str, Any]]
    input_summary: Optional[str] = None
    decision_or_outcome: Optional[str] = None
    error_details: Optional[str] = None
    user_role: Optional[str] = None
    document_id: Optional[str] = None
    duration_ms: float = 0.0
    created_at: Optional[str] = None
    completed_at: Optional[str] = None


class AgentActivityResponse(BaseModel):
    total_runs: int
    runs: List[AgentExecutionItem]


class DashboardMetricsResponse(BaseModel):
    total_documents: int
    indexed_documents: int
    total_chunks: int
    total_entities: int
    total_relations: int
    storage_size_bytes: int
    latest_scenario_pass_rate: Optional[float] = None
    latest_eval_passed_cases: Optional[int] = None
    latest_eval_total_cases: Optional[int] = None
    agent_runs_count: int = 0
    system_status: str
    total_users: Optional[int] = None
