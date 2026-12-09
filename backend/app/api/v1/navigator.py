"""
REST API Endpoints for Documents, LangGraph Validation Agent, Retrieval & Answer Agent,
Hybrid Search, Knowledge Graph, Agent Execution Monitoring, and Scenario Evaluation.
"""

import json
import os
import re
import shutil
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import List, Optional, Set, Dict, Any

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.core.logging import logger
from backend.app.models.user import UserRecord
from backend.app.models.document import (
    DocumentRecord, ChunkRecord, EntityRecord, RelationRecord,
    PendingUploadRecord, AgentExecutionRecord, ScenarioEvalRunRecord
)
from backend.app.api.v1.auth import (
    get_optional_current_user,
    get_current_user,
    check_document_access,
    enforce_capability_if_authenticated,
)
from backend.app.services.document_processor import document_processor
from backend.app.services.vector_index import vector_index_service, RetrievalEngineError
from backend.app.services.knowledge_graph import knowledge_graph_service
from backend.app.services.evaluation_service import evaluation_service
from backend.app.services.passage_extractor import extract_search_passage
from backend.app.services.agent_monitor import agent_monitor_service
from backend.app.services.notification_delivery import record_audit_log
from backend.app.agents.document_validation_agent import document_validation_agent
from backend.app.agents.retrieval_answer_agent import retrieval_answer_agent
from backend.app.schemas.navigator import (
    DocumentItem, DocumentListResponse, DocumentDetailResponse,
    ValidationReportResponse, ConfirmUploadRequest,
    SearchRequest, SearchResponse, AskRequest, AskResponse,
    GraphResponse, ScenarioEvalRunResponse,
    AgentActivityResponse, AgentExecutionItem, DashboardMetricsResponse
)

router = APIRouter()


def get_allowed_document_ids(db: Session, user: Optional[UserRecord], include_unindexed: bool = False) -> Set[str]:
    """Returns the set of document IDs that the given user is authorized to view/search."""
    q = db.query(DocumentRecord)
    if not include_unindexed:
        q = q.filter(DocumentRecord.status == "indexed")
    all_docs = q.all()
    allowed = set()
    for d in all_docs:
        val_st = getattr(d, "validation_status", "accepted") or "accepted"
        if not include_unindexed and val_st not in ("accepted", "validated"):
            continue
        if check_document_access(d, user, operation="view"):
            allowed.add(d.id)
    return allowed


def _sanitize_filename(raw_filename: Optional[str]) -> str:
    raw = raw_filename or "uploaded_document"
    clean_name = re.sub(r'[\x00/\\:*?"<>|]', '_', Path(raw).name)
    return clean_name.strip() or "uploaded_document"


def _ingest_validated_file(
    db: Session,
    staged_path: Path,
    safe_filename: str,
    ext: str,
    file_size: int,
    file_hash: str,
    access_level: str,
    allowed_roles: Optional[str],
    current_user: Optional[UserRecord],
    validation_report: Dict[str, Any],
    vlm_extracted_pages: Optional[List[Dict[str, Any]]] = None
) -> DocumentRecord:
    """
    Moves validated file to permanent RAW_DOCS_DIR, extracts text/chunks,
    updates vector index and Knowledge Graph, and persists DocumentRecord.
    """
    doc_id = f"doc_{str(uuid.uuid4())[:12]}"
    settings.RAW_DOCS_DIR.mkdir(parents=True, exist_ok=True)
    saved_path = settings.RAW_DOCS_DIR / f"{doc_id}_{safe_filename}"

    shutil.move(str(staged_path), str(saved_path))

    # Clean up any stale failed attempts with the same hash
    stale_failed = db.query(DocumentRecord).filter(
        DocumentRecord.content_hash == file_hash,
        DocumentRecord.status == "error"
    ).all()
    for failed_doc in stale_failed:
        db.delete(failed_doc)
    if stale_failed:
        db.commit()

    clean_level = access_level.lower().strip() if access_level else "internal"
    if clean_level not in ("public", "internal", "confidential", "restricted"):
        clean_level = "internal"

    clean_report_for_db = {k: v for k, v in validation_report.items() if k != "_vlm_extracted_pages"}

    doc_record = DocumentRecord(
        id=doc_id,
        filename=safe_filename,
        file_type=ext.replace(".", "").upper(),
        file_size_bytes=file_size,
        file_path=str(saved_path),
        content_hash=file_hash,
        status="processing",
        owner_id=current_user.id if current_user else None,
        access_level=clean_level,
        allowed_roles=allowed_roles,
        validation_status="accepted",
        validation_result_json=json.dumps(clean_report_for_db),
        rejection_reason=None,
        last_agent_run_id=validation_report.get("agent_run_id")
    )
    db.add(doc_record)
    db.commit()

    try:
        if vlm_extracted_pages:
            pages = vlm_extracted_pages
        else:
            pages = document_processor.extract_text(saved_path, ext)

        doc_record.page_count = len(pages)
        full_text = "\n\n".join(p["text"] for p in pages if p.get("text"))

        chunks_data = document_processor.chunk_document(pages, chunk_size=400, chunk_overlap=60)
        doc_record.chunk_count = len(chunks_data)

        for c in chunks_data:
            chunk_rec = ChunkRecord(
                id=f"{doc_id}_{c['chunk_index']}",
                document_id=doc_id,
                chunk_index=c["chunk_index"],
                page_number=c["page_number"],
                content=c["content"],
                token_count=c["token_count"]
            )
            db.add(chunk_rec)

        vector_index_service.add_document_chunks(
            doc_id,
            safe_filename,
            chunks_data,
            owner_id=doc_record.owner_id,
            access_level=doc_record.access_level or "internal",
            allowed_roles=doc_record.allowed_roles,
        )
        entity_count, relation_count = knowledge_graph_service.extract_and_store(db, doc_id, full_text)
        doc_record.entity_count = entity_count
        doc_record.status = "indexed"
        db.commit()

        record_audit_log(
            db=db,
            action="DOC_UPLOAD",
            resource_type="document",
            user_id=current_user.id if current_user else None,
            user_email=current_user.email if current_user else "System",
            resource_id=doc_id,
            details=f"Accepted & indexed '{safe_filename}' ({clean_level}, {len(chunks_data)} chunks, agent={validation_report.get('agent_run_id')})"
        )

        try:
            from backend.app.api.v1.workspace import create_system_notification
            create_system_notification(
                db=db,
                title="Document Validated & Ingested",
                message=f"'{doc_record.filename}' passed validation and was indexed ({doc_record.chunk_count} chunks, {doc_record.entity_count} entities).",
                category="ingestion"
            )
        except Exception as notif_err:
            logger.warning(f"Could not dispatch ingestion notification: {notif_err}")

    except Exception as e:
        logger.error(f"Error indexing validated document {safe_filename}: {e}")
        db.rollback()
        try:
            db.query(ChunkRecord).filter(ChunkRecord.document_id == doc_id).delete()
            doc_err = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
            if doc_err:
                db.delete(doc_err)
            db.commit()
        except Exception:
            db.rollback()
        vector_index_service.remove_document_chunks(doc_id)
        saved_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Failed to index validated document: {str(e)}"
        )

    db.refresh(doc_record)
    return doc_record


# ============================================================================
# 1. DOCUMENT VALIDATION AGENT & INGESTION WORKFLOW
# ============================================================================

@router.post("/documents/validate", response_model=ValidationReportResponse, summary="Validate Document with LangGraph Validation Agent")
async def validate_document_upload(
    file: UploadFile = File(...),
    access_level: str = Form("internal"),
    allowed_roles: Optional[str] = Form(None),
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """
    Runs the LangGraph Document Validation Agent BEFORE accepting a document into the repository.
    Stages valid/review files temporarily in TEMP_UPLOADS_DIR; immediately deletes rejected files.
    """
    enforce_capability_if_authenticated(
        current_user,
        db,
        "doc_ingestion",
        "Access denied: Your role does not have permission to upload or validate documents."
    )
    safe_filename = _sanitize_filename(file.filename)
    ext = Path(safe_filename).suffix.lower()

    validation_id = f"val_{uuid.uuid4().hex[:12]}"
    settings.TEMP_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    temp_path = settings.TEMP_UPLOADS_DIR / f"{validation_id}_{safe_filename}"

    try:
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        logger.error(f"Failed to stage temporary file for validation: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to read uploaded file.")

    file_size = temp_path.stat().st_size

    report = document_validation_agent.validate_file(
        db=db,
        file_path=temp_path,
        filename=safe_filename,
        declared_extension=ext,
        file_size_bytes=file_size,
        user_id=current_user.id if current_user else None,
        user_role=current_user.role if current_user else "guest"
    )

    decision = report["decision"]
    val_status = report["validation_status"]

    # If rejected or failed, delete temp file immediately so it never enters repository
    if decision == "REJECT":
        temp_path.unlink(missing_ok=True)
        stored_temp_path = None
        record_audit_log(
            db=db,
            action="DOC_VALIDATION_REJECTED",
            resource_type="document",
            user_id=current_user.id if current_user else None,
            user_email=current_user.email if current_user else "System",
            resource_id=validation_id,
            details=f"Rejected '{safe_filename}': {report['reason']}"
        )
    else:
        stored_temp_path = str(temp_path)

    clean_report = {k: v for k, v in report.items() if k != "_vlm_extracted_pages"}
    # Keep VLM extracted pages in PendingUploadRecord if any
    pending_payload = {**clean_report}
    if report.get("_vlm_extracted_pages"):
        pending_payload["_vlm_extracted_pages"] = report["_vlm_extracted_pages"]

    pending = PendingUploadRecord(
        id=validation_id,
        filename=safe_filename,
        file_type=report["file_type"],
        file_size_bytes=file_size,
        temp_file_path=stored_temp_path,
        content_hash=report.get("content_hash"),
        owner_id=current_user.id if current_user else None,
        access_level=(access_level or "internal").lower().strip(),
        allowed_roles=allowed_roles,
        decision=decision,
        validation_status=val_status,
        validation_result_json=json.dumps(pending_payload),
        rejection_reason=report["reason"] if decision != "ACCEPT" else None,
        agent_run_id=report["agent_run_id"],
        consumed=(decision == "REJECT"),
        created_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=2)
    )
    db.add(pending)
    db.commit()

    return ValidationReportResponse(
        validation_id=validation_id,
        agent_run_id=report["agent_run_id"],
        filename=report["filename"],
        file_type=report["file_type"],
        file_size_bytes=report["file_size_bytes"],
        page_count=report["page_count"],
        extracted_content_availability=report["extracted_content_availability"],
        blank_page_detection=report["blank_page_detection"],
        readability_result=report["readability_result"],
        duplicate_detection_result=report["duplicate_detection_result"],
        content_quality_result=report["content_quality_result"],
        vlm_analysis_result=report["vlm_analysis_result"],
        decision=decision,
        validation_status=val_status,
        reason=report["reason"],
        duration_ms=report["duration_ms"],
        trace_steps=report["trace_steps"],
        can_upload=(decision == "ACCEPT")
    )


@router.post("/documents/confirm-upload", response_model=DocumentItem, summary="Confirm & Index Validated Document")
def confirm_validated_upload(
    payload: ConfirmUploadRequest,
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """
    Completes ingestion ONLY for files validated as ACCEPT (or MANUAL_REVIEW explicitly approved
    by an authorized Admin). Rejected files are blocked and cannot enter the knowledge base.
    """
    enforce_capability_if_authenticated(
        current_user,
        db,
        "doc_ingestion",
        "Access denied: Your role does not have permission to ingest documents."
    )
    pending = db.query(PendingUploadRecord).filter(PendingUploadRecord.id == payload.validation_id).first()
    if not pending:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Validation session not found or expired.")

    if pending.decision == "REJECT":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Cannot upload rejected document: {pending.rejection_reason}"
        )

    if pending.consumed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This validation session has already been processed or discarded."
        )

    if pending.decision == "MANUAL_REVIEW":
        if not payload.review_override:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Manual review approval is required before indexing: {pending.rejection_reason}"
            )
        if not current_user or current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only an authorized Administrator can approve a MANUAL_REVIEW document."
            )
        record_audit_log(
            db=db,
            action="DOC_MANUAL_REVIEW_APPROVED",
            resource_type="document",
            user_id=current_user.id,
            user_email=current_user.email,
            resource_id=pending.id,
            details=f"Admin approved manual-review upload '{pending.filename}'."
        )

    temp_path = Path(pending.temp_file_path) if pending.temp_file_path else None
    if not temp_path or not temp_path.exists():
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Temporary staged file is missing or expired. Please validate again."
        )

    try:
        report_data = json.loads(pending.validation_result_json) if pending.validation_result_json else {}
    except Exception:
        report_data = {}

    vlm_pages = report_data.get("_vlm_extracted_pages")
    ext = Path(pending.filename).suffix.lower()
    file_hash = pending.content_hash or document_processor.compute_sha256(temp_path)

    # Re-check duplicate right before finalizing
    existing_doc = db.query(DocumentRecord).filter(
        DocumentRecord.content_hash == file_hash,
        DocumentRecord.status == "indexed"
    ).first()
    if existing_doc:
        temp_path.unlink(missing_ok=True)
        pending.consumed = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Duplicate document detected. Already indexed as '{existing_doc.filename}'."
        )

    pending.consumed = True
    db.commit()

    return _ingest_validated_file(
        db=db,
        staged_path=temp_path,
        safe_filename=pending.filename,
        ext=ext,
        file_size=pending.file_size_bytes,
        file_hash=file_hash,
        access_level=payload.access_level or pending.access_level,
        allowed_roles=payload.allowed_roles if payload.allowed_roles is not None else pending.allowed_roles,
        current_user=current_user,
        validation_report=report_data,
        vlm_extracted_pages=vlm_pages
    )


@router.post("/documents/{validation_id}/discard", summary="Discard Staged Document")
def discard_staged_upload(
    validation_id: str,
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """Deletes a temporary staged file (e.g. rejected/manual-review file cancelled by user/Admin)."""
    pending = db.query(PendingUploadRecord).filter(PendingUploadRecord.id == validation_id).first()
    if not pending:
        return {"success": True, "message": "Staged file already removed."}

    if pending.temp_file_path:
        Path(pending.temp_file_path).unlink(missing_ok=True)
    pending.consumed = True
    db.commit()
    return {"success": True, "message": f"Staged file '{pending.filename}' discarded safely."}


@router.post("/documents/upload", response_model=DocumentItem, summary="Direct Upload with Automated LangGraph Validation")
async def upload_document(
    file: UploadFile = File(...),
    access_level: str = Form("internal"),
    allowed_roles: Optional[str] = Form(None),
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """
    Runs the LangGraph Document Validation Agent prior to indexing.
    Rejects invalid, blank, corrupted, meaningless, or duplicate documents before
    entering the repository, vector index, or Knowledge Graph.
    """
    enforce_capability_if_authenticated(
        current_user,
        db,
        "doc_ingestion",
        "Access denied: Your role does not have permission to upload documents."
    )
    safe_filename = _sanitize_filename(file.filename)
    ext = Path(safe_filename).suffix.lower()

    if ext not in document_processor.SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Supported formats: PDF, DOCX, TXT."
        )

    temp_id = f"tmp_{uuid.uuid4().hex[:10]}"
    settings.TEMP_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    temp_path = settings.TEMP_UPLOADS_DIR / f"{temp_id}_{safe_filename}"

    try:
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        logger.error(f"Failed to stage uploaded file: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to store uploaded file.")

    file_size = temp_path.stat().st_size

    report = document_validation_agent.validate_file(
        db=db,
        file_path=temp_path,
        filename=safe_filename,
        declared_extension=ext,
        file_size_bytes=file_size,
        user_id=current_user.id if current_user else None,
        user_role=current_user.role if current_user else "guest"
    )

    decision = report["decision"]
    reason = report["reason"]

    if decision != "ACCEPT":
        # Safe temporary file cleanup; rejected/uncertain docs NEVER enter repository or index
        temp_path.unlink(missing_ok=True)
        dup_info = report.get("duplicate_detection_result") or {}
        if dup_info.get("is_duplicate") and dup_info.get("duplicate_type") == "exact_sha256":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=reason)
        if file_size == 0 or not report.get("content_quality_result") and "exceeds maximum" in reason.lower():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=reason)
        if "unsupported" in reason.lower():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=reason)
        # Preserve diagnostic clarity for zero-text / blank / corrupted PDFs
        detail_msg = reason
        if "no extractable text" not in detail_msg.lower() and report.get("blank_page_detection", {}).get("is_blank"):
            detail_msg = f"No extractable text: {reason}"
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail_msg)

    file_hash = report.get("content_hash") or document_processor.compute_sha256(temp_path)
    return _ingest_validated_file(
        db=db,
        staged_path=temp_path,
        safe_filename=safe_filename,
        ext=ext,
        file_size=file_size,
        file_hash=file_hash,
        access_level=access_level,
        allowed_roles=allowed_roles,
        current_user=current_user,
        validation_report=report,
        vlm_extracted_pages=report.get("_vlm_extracted_pages")
    )


@router.get("/documents", response_model=DocumentListResponse, summary="List Indexed Documents")
def list_documents(
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """Returns authorized enterprise documents with validation statuses and metadata."""
    docs = db.query(DocumentRecord).order_by(DocumentRecord.created_at.desc()).all()
    accessible = [d for d in docs if check_document_access(d, current_user, operation="view")]
    return DocumentListResponse(
        total_count=len(accessible),
        documents=accessible
    )


@router.get("/documents/{document_id}", response_model=DocumentDetailResponse, summary="Get Document Details")
def get_document_details(
    document_id: str,
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """Returns detailed metadata, chunk previews, and extracted entities for an authorized document."""
    doc = db.query(DocumentRecord).filter(DocumentRecord.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    if not check_document_access(doc, current_user, operation="view"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You do not have permission to access this document."
        )

    chunks = db.query(ChunkRecord).filter(ChunkRecord.document_id == document_id).limit(8).all()
    entities = db.query(EntityRecord).filter(EntityRecord.document_id == document_id).limit(10).all()

    return DocumentDetailResponse(
        document=doc,
        chunks_preview=[{
            "chunk_index": c.chunk_index,
            "page_number": c.page_number,
            "snippet": c.content[:250] + "..." if len(c.content) > 250 else c.content
        } for c in chunks],
        entities_sample=[{
            "name": e.name,
            "category": e.category,
            "mentions": e.mention_count
        } for e in entities]
    )


@router.delete("/documents/{document_id}", summary="Delete Document and Cleanup Indexes")
def delete_document(
    document_id: str,
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """Deletes document record, associated chunks, vector index entries, graph data, and file on disk with RBAC checks."""
    enforce_capability_if_authenticated(
        current_user,
        db,
        "doc_deletion",
        "Access denied: Your role does not have permission to delete documents."
    )
    doc = db.query(DocumentRecord).filter(DocumentRecord.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    # Strict RBAC: confidential/restricted/owned documents ALWAYS require authenticated authorized user
    if doc.access_level in ("confidential", "restricted") or doc.owner_id is not None:
        if not current_user or not check_document_access(doc, current_user, operation="delete"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Only the document owner or an administrator can delete this document."
            )
    elif current_user and not check_document_access(doc, current_user, operation="delete"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only an administrator can delete system documents."
        )

    file_path = Path(doc.file_path)
    if file_path.exists():
        file_path.unlink(missing_ok=True)

    vector_index_service.remove_document_chunks(document_id)
    filename_deleted = doc.filename
    db.delete(doc)
    db.commit()

    record_audit_log(
        db=db,
        action="DOC_DELETE",
        resource_type="document",
        user_id=current_user.id if current_user else None,
        user_email=current_user.email if current_user else "System",
        resource_id=document_id,
        details=f"Deleted document '{filename_deleted}' and purged chunks/vectors/graph."
    )

    knowledge_graph_service._export_graph_json(db)
    logger.info(f"Deleted document {document_id} and cleared associated indexes.")
    return {"success": True, "message": f"Document '{filename_deleted}' deleted and unindexed successfully."}


@router.post("/documents/{document_id}/reprocess", summary="Retry / Reprocess Ingestion for Document")
def reprocess_document(
    document_id: str,
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """
    Re-runs validation & extraction, chunking, vector indexing, and knowledge graph extraction
    for an existing document record with RBAC verification.
    """
    enforce_capability_if_authenticated(
        current_user,
        db,
        "doc_ingestion",
        "Access denied: Your role does not have permission to reprocess documents."
    )
    doc = db.query(DocumentRecord).filter(DocumentRecord.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    if not check_document_access(doc, current_user, operation="view"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    saved_path = Path(doc.file_path)
    if not saved_path.exists():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Original document file '{doc.filename}' is no longer present on disk."
        )

    ext = saved_path.suffix.lower()
    vector_index_service.remove_document_chunks(document_id)
    db.query(ChunkRecord).filter(ChunkRecord.document_id == document_id).delete()
    db.query(EntityRecord).filter(EntityRecord.document_id == document_id).delete()
    db.query(RelationRecord).filter(RelationRecord.document_id == document_id).delete()
    db.commit()

    try:
        pages = document_processor.extract_text(saved_path, ext)
        doc.page_count = len(pages)
        full_text = "\n\n".join(p["text"] for p in pages)

        chunks_data = document_processor.chunk_document(pages, chunk_size=400, chunk_overlap=60)
        doc.chunk_count = len(chunks_data)

        for c in chunks_data:
            chunk_rec = ChunkRecord(
                id=f"{document_id}_{c['chunk_index']}",
                document_id=document_id,
                chunk_index=c["chunk_index"],
                page_number=c["page_number"],
                content=c["content"],
                token_count=c["token_count"]
            )
            db.add(chunk_rec)

        vector_index_service.add_document_chunks(
            document_id,
            doc.filename,
            chunks_data,
            owner_id=doc.owner_id,
            access_level=doc.access_level or "internal",
            allowed_roles=doc.allowed_roles,
        )
        entity_count, relation_count = knowledge_graph_service.extract_and_store(db, document_id, full_text)
        doc.entity_count = entity_count
        doc.status = "indexed"
        doc.validation_status = "accepted"
        doc.error_message = None
        db.commit()

        return {
            "success": True,
            "message": f"Successfully reprocessed '{doc.filename}': {len(chunks_data)} chunks, {entity_count} entities extracted.",
            "document": doc
        }
    except Exception as e:
        db.rollback()
        doc.status = "error"
        doc.validation_status = "failed"
        doc.error_message = str(e)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Reprocessing failed: {str(e)}"
        )


@router.get("/documents/{document_id}/download", summary="Download Raw Document File")
def download_document_file(
    document_id: str,
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """Allows downloading the original ingested raw document file with permission verification."""
    doc = db.query(DocumentRecord).filter(DocumentRecord.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    if not check_document_access(doc, current_user, operation="view"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You do not have permission to download this document."
        )

    file_path = Path(doc.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Original document file not found on disk.")
    return FileResponse(file_path, filename=doc.filename)


@router.get("/documents/{document_id}/preview", summary="Preview Extracted Document Text")
def preview_document_text(
    document_id: str,
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """Returns the full text or extracted chunk passages for document preview with permission verification."""
    doc = db.query(DocumentRecord).filter(DocumentRecord.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    if not check_document_access(doc, current_user, operation="view"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You do not have permission to preview this document."
        )

    chunks = db.query(ChunkRecord).filter(ChunkRecord.document_id == document_id).order_by(ChunkRecord.chunk_index.asc()).all()
    preview_parts = []
    pages_dict = {}
    for c in chunks:
        preview_parts.append(f"--- [Page {c.page_number}] Section {c.chunk_index + 1} ---\n{c.content}")
        p_num = c.page_number or 1
        if p_num not in pages_dict:
            pages_dict[p_num] = []
        pages_dict[p_num].append(c.content)

    pages = []
    for p_num in sorted(pages_dict.keys()):
        pages.append({"page_number": p_num, "text": "\n\n".join(pages_dict[p_num])})
    if not pages:
        pages = [{"page_number": 1, "text": "No extracted text available."}]

    full_text = "\n\n".join(preview_parts)

    return {
        "id": doc.id,
        "document_id": doc.id,
        "filename": doc.filename,
        "file_type": doc.file_type,
        "file_size_bytes": doc.file_size_bytes,
        "sha256": getattr(doc, "content_hash", "") or getattr(doc, "sha256", "") or "",
        "page_count": doc.page_count or len(pages),
        "chunk_count": len(chunks),
        "pages": pages,
        "content_preview": full_text if full_text else "No extracted text available."
    }


# ============================================================================
# 2. HYBRID SEARCH & RETRIEVAL
# ============================================================================

@router.post("/search", response_model=SearchResponse, summary="Execute Semantic Embedding, FAISS L2, & Cross-Encoder Search")
def execute_search(
    payload: SearchRequest,
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """
    Executes neural vector retrieval restricted to authorized documents:
    - reranked (default): Sentence Transformer + FAISS L2 candidate retrieval + Cross-Encoder reranking
    - faiss_l2 / semantic: Sentence Transformer dense embeddings + FAISS IndexFlatL2 Euclidean search
    - exact: Case-insensitive exact token match ranked via Cross-Encoder
    """
    allowed_ids = get_allowed_document_ids(db, current_user)
    if payload.document_id and payload.document_id not in allowed_ids:
        return SearchResponse(query=payload.query, mode=payload.mode, total_found=0, results=[])

    mode = payload.mode.lower().strip()
    try:
        if mode in ("faiss_l2", "semantic"):
            results = vector_index_service.faiss_l2_search(
                query=payload.query,
                top_k=payload.top_k,
                document_id=payload.document_id,
                allowed_doc_ids=allowed_ids,
                mode_label=mode,
            )
        elif mode in ("exact", "keyword"):
            results = vector_index_service.exact_match_reranked_search(
                query=payload.query,
                top_k=payload.top_k,
                document_id=payload.document_id,
                allowed_doc_ids=allowed_ids,
            )
        else:
            results = vector_index_service.reranked_search(
                query=payload.query,
                top_k=payload.top_k,
                document_id=payload.document_id,
                allowed_doc_ids=allowed_ids,
            )
    except RetrievalEngineError as re_err:
        logger.error(f"Retrieval engine unavailable during search: {re_err}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(re_err),
        )

    formatted = []
    for r in results:
        content_text = r.get("content", "")
        passage_data = extract_search_passage(
            chunk_content=content_text,
            query=payload.query,
            matched_terms=r.get("matched_terms")
        )
        formatted.append({
            "chunk_id": r.get("chunk_id", ""),
            "document_id": r.get("document_id", ""),
            "filename": r.get("filename", ""),
            "page_number": r.get("page_number", 1),
            "chunk_index": r.get("chunk_index", 0),
            "content": content_text,
            "score": r.get("score", 0.0),
            "retrieval_mode": r.get("retrieval_mode", mode),
            "faiss_id": r.get("faiss_id"),
            "l2_distance": r.get("l2_distance"),
            "euclidean_distance": r.get("euclidean_distance"),
            "cross_encoder_score": r.get("cross_encoder_score"),
            "faiss_rank": r.get("faiss_rank"),
            "rerank_position": r.get("rerank_position"),
            "matched_terms": r.get("matched_terms"),
            "snippet": passage_data.get("snippet") or (content_text[:250] + "..." if len(content_text) > 250 else content_text),
            "section": passage_data.get("section"),
            "highlight_terms": passage_data.get("highlight_terms") or [],
        })

    # Log search history record scoped to user
    try:
        from backend.app.models.workspace_extras import SearchHistoryRecord
        sh_rec = SearchHistoryRecord(
            id=f"sh_{str(uuid.uuid4())[:12]}",
            user_id=current_user.id if current_user else None,
            query_text=payload.query,
            search_mode=mode,
            result_count=len(formatted),
            top_score=formatted[0]["score"] if formatted else 0.0,
            created_at=datetime.now(timezone.utc)
        )
        db.add(sh_rec)
        db.commit()
    except Exception as sh_err:
        logger.warning(f"Could not persist search history: {sh_err}")

    return SearchResponse(query=payload.query, mode=mode, total_found=len(formatted), results=formatted)


# ============================================================================
# 3. LANGGRAPH RETRIEVAL & ANSWER AGENT (WITH EVIDENCE VERIFICATION)
# ============================================================================

@router.post("/ask", response_model=AskResponse, summary="LangGraph Retrieval & Answer Agent Q&A")
def ask_question(
    payload: AskRequest,
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """
    Executes the LangGraph Retrieval & Answer Agent:
    intent understanding -> RBAC permissions -> hybrid/GraphRAG retrieval ->
    grounded generation -> 5-point evidence verification -> citation or abstention.
    """
    ans_data = retrieval_answer_agent.run(
        db=db,
        question=payload.question,
        user=current_user,
        top_k=payload.top_k,
        enable_graphrag=payload.enable_graphrag,
        document_filter=payload.document_filter
    )
    return AskResponse(**ans_data)


# ============================================================================
# 4. KNOWLEDGE GRAPH (PERMISSION-AWARE)
# ============================================================================

@router.get("/graph", response_model=GraphResponse, summary="Fetch Knowledge Graph Entities and Relations")
def get_knowledge_graph(
    category: Optional[str] = Query(None, description="Optional category filter (PERSON, ORG, TECH, PRODUCT, POLICY)"),
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """Returns interactive Knowledge Graph nodes and edges for exploration, filtered by authorized validated documents."""
    enforce_capability_if_authenticated(
        current_user,
        db,
        "knowledge_graph",
        "Access denied: Your role does not have Knowledge Graph exploration permission."
    )
    allowed_ids = get_allowed_document_ids(db, current_user)
    data = knowledge_graph_service.get_graph_data(db, filter_category=category, allowed_doc_ids=allowed_ids)
    return GraphResponse(**data)


# ============================================================================
# 5. AGENT EXECUTION MONITORING
# ============================================================================

@router.get("/agents/activity", response_model=AgentActivityResponse, summary="Get Live Agent Execution Monitoring Logs")
def get_agent_activity(
    workflow_type: Optional[str] = Query(None, description="Filter: document_validation or retrieval_answer"),
    limit: int = Query(30, ge=1, le=100),
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """Returns real LangGraph agent execution telemetry, step statuses, and outcomes."""
    is_admin = bool(current_user and current_user.role == "admin")
    user_id = current_user.id if current_user else None
    runs = agent_monitor_service.list_executions(
        db=db,
        workflow_type=workflow_type,
        user_id=user_id,
        is_admin=is_admin,
        limit=limit
    )
    return AgentActivityResponse(
        total_runs=len(runs),
        runs=[AgentExecutionItem(**r) for r in runs]
    )


# ============================================================================
# 6. SCENARIO-BASED EVALUATION SUITE
# ============================================================================

@router.post("/evaluate/scenarios", response_model=ScenarioEvalRunResponse, summary="Execute Scenario-Based Evaluation Suite")
@router.post("/evaluate/run", response_model=ScenarioEvalRunResponse, summary="Execute Scenario-Based Evaluation Suite")
def run_scenario_evaluation_suite(
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """
    Executes 10 practical end-to-end scenario tests covering answer retrieval,
    evidence relevance, document & page citations, abstention, RBAC protection,
    evidence verification, distractor handling, and incomplete query handling.
    """
    enforce_capability_if_authenticated(
        current_user,
        db,
        "evaluation",
        "Access denied: Your role does not have permission to run evaluation suites."
    )
    actor = current_user.email if current_user else "System"
    res = evaluation_service.run_scenario_evaluation(db, executed_by=actor)

    try:
        from backend.app.api.v1.workspace import create_system_notification
        create_system_notification(
            db=db,
            title="Scenario Evaluation Completed",
            message=f"Scenario suite finished: {res['passed_cases']}/{res['total_cases']} scenarios passed ({res['pass_rate']*100:.0f}%).",
            category="evaluation"
        )
    except Exception as ev_err:
        logger.warning(f"Could not dispatch evaluation notification: {ev_err}")

    return ScenarioEvalRunResponse(**res)


@router.get("/evaluate/history", summary="Get Scenario Evaluation History")
def get_evaluation_history(
    limit: int = Query(10, ge=1, le=50),
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """Returns historical scenario-based evaluation runs from SQLite."""
    enforce_capability_if_authenticated(
        current_user,
        db,
        "evaluation",
        "Access denied: Your role does not have permission to view evaluation history."
    )
    return evaluation_service.get_scenario_history(db, limit=limit)


# ============================================================================
# 7. DASHBOARD & SYSTEM METRICS
# ============================================================================

@router.get("/dashboard/metrics", response_model=DashboardMetricsResponse, summary="Get Live Dashboard Metrics")
def get_dashboard_metrics(
    current_user: Optional[UserRecord] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """Computes real-time system metrics from authorized records, scenario evaluation runs, and agent activity."""
    allowed_ids = get_allowed_document_ids(db, current_user, include_unindexed=True)
    allowed_indexed_ids = get_allowed_document_ids(db, current_user, include_unindexed=False)

    total_docs = len(allowed_ids)
    indexed_docs = len(allowed_indexed_ids)

    if allowed_indexed_ids:
        total_chunks = db.query(ChunkRecord).filter(ChunkRecord.document_id.in_(allowed_indexed_ids)).count()
        total_entities = db.query(EntityRecord).filter(EntityRecord.document_id.in_(allowed_indexed_ids)).count()
        total_relations = db.query(RelationRecord).filter(RelationRecord.document_id.in_(allowed_indexed_ids)).count()
    else:
        total_chunks = 0
        total_entities = 0
        total_relations = 0

    total_users = db.query(UserRecord).count()
    agent_runs_count = db.query(AgentExecutionRecord).count()
    latest_eval = db.query(ScenarioEvalRunRecord).order_by(ScenarioEvalRunRecord.run_timestamp.desc()).first()

    storage_bytes = 0
    if settings.RAW_DOCS_DIR.exists():
        for f in settings.RAW_DOCS_DIR.glob("*"):
            if f.is_file():
                storage_bytes += f.stat().st_size

    return DashboardMetricsResponse(
        total_documents=total_docs,
        indexed_documents=indexed_docs,
        total_chunks=total_chunks,
        total_entities=total_entities,
        total_relations=total_relations,
        storage_size_bytes=storage_bytes,
        latest_scenario_pass_rate=latest_eval.pass_rate if latest_eval else None,
        latest_eval_passed_cases=latest_eval.passed_cases if latest_eval else None,
        latest_eval_total_cases=latest_eval.total_cases if latest_eval else None,
        agent_runs_count=agent_runs_count,
        system_status="operational",
        total_users=total_users
    )
