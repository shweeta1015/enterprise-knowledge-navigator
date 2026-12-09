"""
Agent 1: Document Validation Agent (LangGraph Orchestrated).
Automatically inspects uploaded files BEFORE acceptance or indexing into the repository,
vector index, or Knowledge Graph.

Nodes & Conditional Workflow:
1. file_inspection       -> Validates extension, file size, and binary/magic-byte file integrity.
2. duplicate_check       -> Verifies exact SHA-256 uniqueness against indexed documents.
3. content_extraction    -> Extracts text/pages cleanly without crashing on corrupted payloads.
4. vlm_visual_analysis   -> Uses pypdfium2 + Vision-Language Model (Gemini) for image-based PDFs
                            (no traditional OCR); safely routes to MANUAL_REVIEW if VLM unavailable.
5. quality_analysis      -> Checks blank pages, readability, meaningless/repeated/symbol text,
                            headings-only docs, and near-duplicate content similarity.
6. finalize_decision     -> Produces structured ACCEPT / REJECT / MANUAL_REVIEW decision & reason.
"""

import concurrent.futures
import re
import time
import uuid
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import TypedDict, List, Dict, Any, Optional, Literal

from langgraph.graph import StateGraph, START, END
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.models.document import DocumentRecord, ChunkRecord
from backend.app.services.document_processor import document_processor
from backend.app.services.vlm_service import vlm_service
from backend.app.services.agent_monitor import agent_monitor_service


class DocumentValidationState(TypedDict, total=False):
    run_id: str
    user_id: Optional[str]
    user_role: Optional[str]
    filename: str
    file_path: str
    declared_extension: str
    file_size_bytes: int

    # Inspection & format fields
    detected_format: str
    format_valid: bool
    format_detail: str
    content_hash: str

    # Duplicate detection fields
    is_exact_duplicate: bool
    duplicate_doc_name: Optional[str]
    likely_duplicate: bool
    duplicate_similarity: float
    duplicate_result: Dict[str, Any]

    # Extraction & page metrics
    page_count: int
    empty_page_count: int
    extracted_pages: List[Dict[str, Any]]
    extracted_text: str
    has_embedded_text: bool
    extraction_error: Optional[str]

    # VLM visual inspection fields
    needs_vlm: bool
    vlm_used: bool
    vlm_result: Optional[Dict[str, Any]]

    # Content checks
    blank_check_passed: bool
    blank_detection_result: Dict[str, Any]
    readability_status: str  # readable | partial | unreadable | uncertain
    readability_result: Dict[str, Any]
    content_quality_status: str  # meaningful | meaningless | irrelevant | uncertain
    content_quality_result: Dict[str, Any]

    # Decision & telemetry
    decision: str  # ACCEPT | REJECT | MANUAL_REVIEW
    validation_status: str  # accepted | rejected | manual_review | failed
    reason: str
    early_reject: bool
    trace_steps: List[Dict[str, Any]]
    current_step: str
    error: Optional[str]


def _append_step(
    state: DocumentValidationState,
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


def _detect_magic_format(file_path: Path, declared_ext: str) -> Dict[str, Any]:
    """Validates actual file header/structure against the declared file extension."""
    try:
        with open(file_path, "rb") as f:
            head = f.read(4096)
    except Exception as e:
        return {"valid": False, "detected": "unreadable", "reason": f"Cannot read uploaded file bytes: {e}"}

    if len(head) == 0:
        return {"valid": False, "detected": "empty", "reason": "Uploaded file is completely empty (0 bytes)."}

    ext = declared_ext.lower()

    if ext == ".pdf":
        # Check PDF header signature anywhere in first 1024 bytes
        if b"%PDF-" not in head[:1024]:
            return {
                "valid": False,
                "detected": "invalid_pdf_header",
                "reason": "File extension is .pdf, but valid PDF signature (%PDF-) was not found. The file may be corrupted or mislabeled."
            }
        return {"valid": True, "detected": "PDF", "reason": "Valid PDF binary signature verified."}

    if ext == ".docx":
        if not head.startswith(b"PK\x03\x04"):
            return {
                "valid": False,
                "detected": "invalid_docx_header",
                "reason": "File extension is .docx, but valid OOXML/ZIP header was not found. The file may be corrupted or mislabeled."
            }
        try:
            with zipfile.ZipFile(file_path, "r") as zf:
                names = set(zf.namelist())
                if "word/document.xml" not in names and "[Content_Types].xml" not in names:
                    return {
                        "valid": False,
                        "detected": "invalid_zip_not_docx",
                        "reason": "File is a ZIP archive but does not contain valid Word document XML structure."
                    }
        except zipfile.BadZipFile:
            return {
                "valid": False,
                "detected": "corrupted_docx",
                "reason": "DOCX archive structure is corrupted or truncated."
            }
        return {"valid": True, "detected": "DOCX", "reason": "Valid OOXML DOCX container verified."}

    if ext == ".txt":
        # Reject binary executables, images, archives masquerading as .txt
        binary_sigs = (b"%PDF-", b"PK\x03\x04", b"MZ", b"\x7fELF", b"\x89PNG", b"\xff\xd8\xff", b"GIF8")
        if any(head.startswith(sig) for sig in binary_sigs) or b"\x00" in head:
            return {
                "valid": False,
                "detected": "binary_masquerading_as_txt",
                "reason": "File extension is .txt, but binary content was detected."
            }
        # Verify text is decodable in UTF-8, Latin-1, or CP1252
        decoded = False
        for enc in ("utf-8", "cp1252", "latin-1"):
            try:
                head.decode(enc)
                decoded = True
                break
            except UnicodeDecodeError:
                continue
        if not decoded:
            return {
                "valid": False,
                "detected": "undecodable_txt",
                "reason": "TXT file could not be decoded using supported character encodings."
            }
        return {"valid": True, "detected": "TXT", "reason": "Valid plain-text file verified."}

    return {
        "valid": False,
        "detected": f"unsupported_{ext}",
        "reason": f"Unsupported file format '{ext}'. Supported formats: PDF, DOCX, TXT."
    }


def _evaluate_text_quality(text: str, pages: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Evaluates blank-content, readability, repeated/symbol noise, gibberish,
    and headings-only documents cleanly.
    """
    cleaned = document_processor.clean_text(text or "")
    if not cleaned:
        return {
            "is_blank": True,
            "blank_reason": "Document contains only whitespace or zero extractable characters.",
            "readability_status": "unreadable",
            "readability_reason": "No readable text found.",
            "quality_status": "meaningless",
            "quality_reason": "No content available."
        }

    # 1. Readability checks (replacement chars, garbled encoding artifacts)
    total_chars = len(cleaned)
    replacement_chars = cleaned.count("\ufffd")
    control_like = sum(1 for ch in cleaned if ord(ch) < 32 and ch not in ("\n", "\r", "\t"))
    bad_ratio = (replacement_chars + control_like) / max(1, total_chars)

    # Check non-printable / corrupted symbol concentration
    non_space_chars = [c for c in cleaned if not c.isspace()]
    alpha_chars = sum(1 for c in non_space_chars if c.isalpha())
    digit_chars = sum(1 for c in non_space_chars if c.isdigit())
    alnum_ratio = (alpha_chars + digit_chars) / max(1, len(non_space_chars))

    # Empty page ratio for multi-page documents
    page_count = max(1, len(pages))
    empty_pages = sum(1 for p in pages if len((p.get("text") or "").strip()) < 10)
    empty_page_ratio = empty_pages / page_count

    if bad_ratio > 0.20:
        return {
            "is_blank": False,
            "blank_reason": "Non-empty character stream present.",
            "readability_status": "unreadable",
            "readability_reason": f"Severe encoding corruption detected ({bad_ratio*100:.1f}% unreadable replacement/control characters).",
            "quality_status": "meaningless",
            "quality_reason": "Severely damaged text encoding cannot be reliably indexed."
        }

    # 2. Meaningful content checks: repeated chars, symbols, gibberish, headings-only
    if len(non_space_chars) == 0:
        return {
            "is_blank": True,
            "blank_reason": "Document contains only whitespace characters.",
            "readability_status": "unreadable",
            "readability_reason": "Whitespace only.",
            "quality_status": "meaningless",
            "quality_reason": "No meaningful content."
        }

    # Check if document is overwhelmingly symbols/punctuation
    if alnum_ratio < 0.35:
        return {
            "is_blank": False,
            "blank_reason": "Contains characters.",
            "readability_status": "unreadable" if alnum_ratio < 0.2 else "partial",
            "readability_reason": f"Text consists predominantly of non-alphanumeric symbols ({(1-alnum_ratio)*100:.0f}% symbols).",
            "quality_status": "meaningless",
            "quality_reason": "Document contains mostly random symbols or formatting punctuation without meaningful text."
        }

    # Check excessive single-character repetition (e.g. "aaaaaaaaaaaa...")
    char_counts = Counter(c.lower() for c in non_space_chars if c.isalnum())
    if char_counts and len(non_space_chars) >= 12:
        most_common_cnt = char_counts.most_common(1)[0][1]
        if (most_common_cnt / max(1, sum(char_counts.values()))) > 0.55 and len(char_counts) <= 5:
            return {
                "is_blank": False,
                "blank_reason": "Contains repeated characters.",
                "readability_status": "readable",
                "readability_reason": "Characters decoded cleanly, but content is repetitive.",
                "quality_status": "meaningless",
                "quality_reason": "Document contains repeated characters with no informational value."
            }

    # Extract words
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", cleaned)
    alpha_words = [w for w in words if any(ch.isalpha() for ch in w)]
    unique_words = {w.lower() for w in alpha_words}

    if len(words) < 3 or len(alpha_words) < 2:
        return {
            "is_blank": True if len(words) == 0 else False,
            "blank_reason": "Insufficient meaningful words extracted.",
            "readability_status": "partial",
            "readability_reason": f"Only {len(words)} token(s) found in document.",
            "quality_status": "meaningless",
            "quality_reason": "Document contains too little meaningful text to represent valid organizational knowledge."
        }

    # Repeated single-word spam check (e.g. "test test test test test test")
    if len(words) >= 8:
        word_counts = Counter(w.lower() for w in words)
        top_w, top_cnt = word_counts.most_common(1)[0]
        if (top_cnt / len(words)) > 0.70 and len(unique_words) <= 3:
            return {
                "is_blank": False,
                "blank_reason": "Repeated word stream.",
                "readability_status": "readable",
                "readability_reason": "Characters readable, but words are excessively repetitive.",
                "quality_status": "meaningless",
                "quality_reason": f"Document consists primarily of repeated token '{top_w}' without meaningful information."
            }

    # Gibberish detection: words with no vowels or extreme consonant runs (>=5 consecutive consonants) or long nonsense
    real_looking_words = 0
    for w in alpha_words:
        wl = w.lower()
        has_vowel = any(v in wl for v in "aeiouy")
        long_consonant_run = bool(re.search(r'[bcdfghjklmnpqrstvwxz]{6,}', wl))
        if (has_vowel or len(wl) <= 4) and not long_consonant_run:
            real_looking_words += 1

    real_word_ratio = real_looking_words / max(1, len(alpha_words))
    if len(alpha_words) >= 4 and real_word_ratio < 0.45:
        return {
            "is_blank": False,
            "blank_reason": "Text present.",
            "readability_status": "unreadable",
            "readability_reason": f"Text appears garbled or meaningless ({real_word_ratio*100:.0f}% recognizable linguistic tokens).",
            "quality_status": "meaningless",
            "quality_reason": "Document contains unreadable gibberish or damaged character streams."
        }

    # Check headings-only document without body sentences
    lines = [ln.strip() for ln in cleaned.split("\n") if ln.strip()]
    has_sentence_punctuation = bool(re.search(r'[A-Za-z]{2,}[.!?](?:\s|$)|:\s+\S', cleaned))
    heading_like_lines = sum(
        1 for ln in lines
        if re.match(r'^(?:chapter|section|title|heading|appendix|part|agenda|tbd|draft|n/a|overview|summary|introduction)\b', ln, re.I)
        or (len(ln.split()) <= 5 and not re.search(r'[A-Za-z]{2,}[.!?](?:\s|$)', ln))
    )
    if len(words) < 20 and not has_sentence_punctuation and heading_like_lines >= max(1, len(lines) - 1):
        return {
            "is_blank": False,
            "blank_reason": "Contains structural heading labels only.",
            "readability_status": "partial",
            "readability_reason": "Headings detected without explanatory body paragraphs.",
            "quality_status": "meaningless",
            "quality_reason": "Document contains only empty headings or labels without substantive content."
        }

    # Check partial readability / partially empty multi-page document
    if bad_ratio > 0.03 or (page_count >= 2 and empty_page_ratio >= 0.5):
        reason_parts = []
        if bad_ratio > 0.03:
            reason_parts.append(f"encoding artifacts ({bad_ratio*100:.1f}% replacement characters)")
        if page_count >= 2 and empty_page_ratio >= 0.5:
            reason_parts.append(f"{empty_pages} of {page_count} pages have no extractable text")
        return {
            "is_blank": False,
            "blank_reason": f"{empty_pages} empty page(s) out of {page_count}.",
            "readability_status": "partial",
            "readability_reason": "; ".join(reason_parts),
            "quality_status": "uncertain",
            "quality_reason": f"Document is only partially readable ({'; '.join(reason_parts)}) and requires manual review."
        }

    # Check short borderline content -> uncertain (manual review) if < 5 words without punctuation
    if len(words) < 5 and not has_sentence_punctuation:
        return {
            "is_blank": False,
            "blank_reason": "Minimal text detected.",
            "readability_status": "partial",
            "readability_reason": f"Only {len(words)} words extracted.",
            "quality_status": "uncertain",
            "quality_reason": "Document has very minimal text content; sent for manual review to verify completeness."
        }

    return {
        "is_blank": False,
        "blank_reason": f"Substantive content verified across {page_count} page(s) ({empty_pages} empty).",
        "readability_status": "readable",
        "readability_reason": f"Clean readable text ({len(words)} words, {len(unique_words)} unique terms).",
        "quality_status": "meaningful",
        "quality_reason": f"Document contains coherent, meaningful information ({len(words)} words)."
    }


def _check_near_duplicate_text(db: Session, text: str) -> Dict[str, Any]:
    """Computes token Jaccard similarity against existing indexed document texts to detect likely duplicates."""
    if not text or len(text.strip()) < 40:
        return {"likely_duplicate": False, "matched_doc": None, "similarity": 0.0}

    candidate_tokens = set(re.findall(r'\b[a-z0-9]{3,}\b', text.lower()))
    if len(candidate_tokens) < 8:
        return {"likely_duplicate": False, "matched_doc": None, "similarity": 0.0}

    docs = db.query(DocumentRecord).filter(DocumentRecord.status == "indexed").all()
    best_sim = 0.0
    best_doc = None

    for doc in docs:
        chunks = db.query(ChunkRecord).filter(ChunkRecord.document_id == doc.id).all()
        if not chunks:
            continue
        doc_text = " ".join(c.content for c in chunks)
        doc_tokens = set(re.findall(r'\b[a-z0-9]{3,}\b', doc_text.lower()))
        if not doc_tokens:
            continue
        inter = len(candidate_tokens.intersection(doc_tokens))
        union = len(candidate_tokens.union(doc_tokens))
        sim = inter / max(1, union)
        if sim > best_sim:
            best_sim = sim
            best_doc = doc.filename

    return {
        "likely_duplicate": best_sim >= 0.92,
        "matched_doc": best_doc if best_sim >= 0.92 else None,
        "similarity": round(best_sim, 3)
    }


class DocumentValidationAgent:
    """
    LangGraph-orchestrated Document Validation Agent.
    Builds and compiles a StateGraph with conditional branching for validation,
    VLM inspection, quality scoring, and final decisioning.
    """

    def __init__(self):
        self._db: Optional[Session] = None
        self.graph = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(DocumentValidationState)

        workflow.add_node("file_inspection", self._node_file_inspection)
        workflow.add_node("duplicate_check", self._node_duplicate_check)
        workflow.add_node("content_extraction", self._node_content_extraction)
        workflow.add_node("vlm_visual_analysis", self._node_vlm_visual_analysis)
        workflow.add_node("quality_analysis", self._node_quality_analysis)
        workflow.add_node("finalize_decision", self._node_finalize_decision)

        workflow.add_edge(START, "file_inspection")

        workflow.add_conditional_edges(
            "file_inspection",
            self._route_after_file_inspection,
            {
                "reject": "finalize_decision",
                "continue": "duplicate_check",
            }
        )

        workflow.add_conditional_edges(
            "duplicate_check",
            self._route_after_duplicate_check,
            {
                "reject": "finalize_decision",
                "continue": "content_extraction",
            }
        )

        workflow.add_conditional_edges(
            "content_extraction",
            self._route_after_extraction,
            {
                "reject": "finalize_decision",
                "vlm_inspect": "vlm_visual_analysis",
                "analyze": "quality_analysis",
            }
        )

        workflow.add_conditional_edges(
            "vlm_visual_analysis",
            self._route_after_vlm,
            {
                "finalize": "finalize_decision",
                "analyze": "quality_analysis",
            }
        )

        workflow.add_edge("quality_analysis", "finalize_decision")
        workflow.add_edge("finalize_decision", END)

        return workflow.compile()

    # ------------------------------------------------------------------
    # LangGraph Nodes
    # ------------------------------------------------------------------

    def _node_file_inspection(self, state: DocumentValidationState) -> Dict[str, Any]:
        file_path = Path(state["file_path"])
        ext = state.get("declared_extension", "").lower()
        size_bytes = state.get("file_size_bytes", 0)

        if ext not in document_processor.SUPPORTED_EXTENSIONS:
            reason = f"Unsupported file format '{ext}'. Supported formats: PDF, DOCX, TXT."
            return {
                "detected_format": ext.replace(".", "").upper() or "UNKNOWN",
                "format_valid": False,
                "format_detail": reason,
                "decision": "REJECT",
                "validation_status": "rejected",
                "reason": reason,
                "early_reject": True,
                "current_step": "file_inspection",
                "trace_steps": _append_step(state, "file_inspection", "File Inspection", "rejected", reason)
            }

        if size_bytes <= 0:
            reason = "Uploaded file is empty (0 bytes)."
            return {
                "detected_format": ext.replace(".", "").upper(),
                "format_valid": False,
                "format_detail": reason,
                "blank_check_passed": False,
                "blank_detection_result": {"is_blank": True, "reason": reason},
                "decision": "REJECT",
                "validation_status": "rejected",
                "reason": reason,
                "early_reject": True,
                "current_step": "file_inspection",
                "trace_steps": _append_step(state, "file_inspection", "File Inspection", "rejected", reason)
            }

        if size_bytes > document_processor.MAX_FILE_SIZE_BYTES:
            reason = f"File exceeds maximum {document_processor.MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB enterprise limit."
            return {
                "detected_format": ext.replace(".", "").upper(),
                "format_valid": False,
                "format_detail": reason,
                "decision": "REJECT",
                "validation_status": "rejected",
                "reason": reason,
                "early_reject": True,
                "current_step": "file_inspection",
                "trace_steps": _append_step(state, "file_inspection", "File Inspection", "rejected", reason)
            }

        magic = _detect_magic_format(file_path, ext)
        if not magic["valid"]:
            return {
                "detected_format": magic["detected"],
                "format_valid": False,
                "format_detail": magic["reason"],
                "readability_status": "unreadable",
                "readability_result": {"status": "unreadable", "reason": magic["reason"]},
                "decision": "REJECT",
                "validation_status": "rejected",
                "reason": magic["reason"],
                "early_reject": True,
                "current_step": "file_inspection",
                "trace_steps": _append_step(state, "file_inspection", "File Inspection", "rejected", magic["reason"])
            }

        file_hash = document_processor.compute_sha256(file_path)
        return {
            "detected_format": magic["detected"],
            "format_valid": True,
            "format_detail": magic["reason"],
            "content_hash": file_hash,
            "early_reject": False,
            "current_step": "file_inspection",
            "trace_steps": _append_step(
                state,
                "file_inspection",
                "File Inspection",
                "passed",
                f"Verified {magic['detected']} format ({size_bytes} bytes, SHA-256: {file_hash[:12]}...)"
            )
        }

    def _node_duplicate_check(self, state: DocumentValidationState) -> Dict[str, Any]:
        file_hash = state.get("content_hash", "")
        db = self._db
        existing_doc = None
        if db is not None and file_hash:
            existing_doc = db.query(DocumentRecord).filter(
                DocumentRecord.content_hash == file_hash,
                DocumentRecord.status == "indexed"
            ).first()

        if existing_doc:
            reason = f"Duplicate document detected. This exact file is already indexed as '{existing_doc.filename}'."
            return {
                "is_exact_duplicate": True,
                "duplicate_doc_name": existing_doc.filename,
                "likely_duplicate": True,
                "duplicate_similarity": 1.0,
                "duplicate_result": {
                    "is_duplicate": True,
                    "duplicate_type": "exact_sha256",
                    "matched_filename": existing_doc.filename,
                    "similarity": 1.0,
                    "detail": reason
                },
                "decision": "REJECT",
                "validation_status": "rejected",
                "reason": reason,
                "early_reject": True,
                "current_step": "duplicate_check",
                "trace_steps": _append_step(state, "duplicate_check", "Duplicate Detection", "rejected", reason)
            }

        return {
            "is_exact_duplicate": False,
            "duplicate_doc_name": None,
            "likely_duplicate": False,
            "duplicate_similarity": 0.0,
            "duplicate_result": {
                "is_duplicate": False,
                "duplicate_type": "none",
                "matched_filename": None,
                "similarity": 0.0,
                "detail": "No exact SHA-256 duplicate found in repository."
            },
            "current_step": "duplicate_check",
            "trace_steps": _append_step(
                state,
                "duplicate_check",
                "Duplicate Detection",
                "passed",
                "No exact duplicate hash found in indexed repository."
            )
        }

    def _node_content_extraction(self, state: DocumentValidationState) -> Dict[str, Any]:
        file_path = Path(state["file_path"])
        ext = state.get("declared_extension", "").lower()

        if ext == ".pdf":
            try:
                import pypdf as pdf_mod
            except ImportError:
                import PyPDF2 as pdf_mod

            try:
                with open(file_path, "rb") as f:
                    reader = pdf_mod.PdfReader(f)
                    num_pages = len(reader.pages)
                    if num_pages == 0:
                        reason = "Corrupted or empty PDF: document contains 0 pages."
                        return {
                            "page_count": 0,
                            "empty_page_count": 0,
                            "extracted_pages": [],
                            "extracted_text": "",
                            "has_embedded_text": False,
                            "needs_vlm": False,
                            "extraction_error": reason,
                            "blank_check_passed": False,
                            "blank_detection_result": {"is_blank": True, "reason": reason},
                            "decision": "REJECT",
                            "validation_status": "rejected",
                            "reason": reason,
                            "early_reject": True,
                            "current_step": "content_extraction",
                            "trace_steps": _append_step(state, "content_extraction", "Content Extraction", "rejected", reason)
                        }

                    pages = []
                    for idx, page in enumerate(reader.pages):
                        raw = page.extract_text() or ""
                        cleaned = document_processor.clean_text(raw)
                        pages.append({"page_number": idx + 1, "text": cleaned})

                full_text = "\n\n".join(p["text"] for p in pages if p["text"]).strip()
                empty_pages = sum(1 for p in pages if len((p.get("text") or "").strip()) < 10)
                has_embedded = len(full_text) >= 15

                if not has_embedded:
                    # PDF has 0 or negligible embedded text: invoke VLM inspection instead of rejecting blindly!
                    return {
                        "page_count": num_pages,
                        "empty_page_count": empty_pages,
                        "extracted_pages": pages,
                        "extracted_text": full_text,
                        "has_embedded_text": False,
                        "needs_vlm": True,
                        "current_step": "content_extraction",
                        "trace_steps": _append_step(
                            state,
                            "content_extraction",
                            "Content Extraction",
                            "needs_vlm",
                            f"PDF has {num_pages} page(s) with no embedded text stream; routing to Vision-Language inspection."
                        )
                    }

                return {
                    "page_count": num_pages,
                    "empty_page_count": empty_pages,
                    "extracted_pages": pages,
                    "extracted_text": full_text,
                    "has_embedded_text": True,
                    "needs_vlm": False,
                    "current_step": "content_extraction",
                    "trace_steps": _append_step(
                        state,
                        "content_extraction",
                        "Content Extraction",
                        "passed",
                        f"Extracted digital text across {num_pages} PDF page(s) ({len(full_text)} chars)."
                    )
                }
            except Exception as e:
                reason = f"Corrupted or unreadable PDF structure: {str(e)}"
                return {
                    "page_count": 0,
                    "empty_page_count": 0,
                    "extracted_pages": [],
                    "extracted_text": "",
                    "has_embedded_text": False,
                    "needs_vlm": False,
                    "extraction_error": reason,
                    "readability_status": "unreadable",
                    "readability_result": {"status": "unreadable", "reason": reason},
                    "decision": "REJECT",
                    "validation_status": "rejected",
                    "reason": reason,
                    "early_reject": True,
                    "current_step": "content_extraction",
                    "trace_steps": _append_step(state, "content_extraction", "Content Extraction", "rejected", reason)
                }

        # DOCX or TXT extraction
        try:
            pages = document_processor.extract_text(file_path, ext)
            full_text = "\n\n".join(p["text"] for p in pages if p["text"]).strip()
            empty_pages = sum(1 for p in pages if len((p.get("text") or "").strip()) < 10)
            return {
                "page_count": len(pages),
                "empty_page_count": empty_pages,
                "extracted_pages": pages,
                "extracted_text": full_text,
                "has_embedded_text": bool(full_text),
                "needs_vlm": False,
                "current_step": "content_extraction",
                "trace_steps": _append_step(
                    state,
                    "content_extraction",
                    "Content Extraction",
                    "passed",
                    f"Extracted {len(pages)} page(s)/section(s) ({len(full_text)} chars) from {ext.upper()}."
                )
            }
        except ValueError as ve:
            msg = str(ve)
            is_empty = "empty" in msg.lower() or "no extractable text" in msg.lower()
            reason = f"Document validation rejected file: {msg}"
            return {
                "page_count": 0,
                "empty_page_count": 0,
                "extracted_pages": [],
                "extracted_text": "",
                "has_embedded_text": False,
                "needs_vlm": False,
                "extraction_error": msg,
                "blank_check_passed": not is_empty,
                "blank_detection_result": {"is_blank": is_empty, "reason": msg},
                "readability_status": "unreadable",
                "readability_result": {"status": "unreadable", "reason": msg},
                "decision": "REJECT",
                "validation_status": "rejected",
                "reason": reason,
                "early_reject": True,
                "current_step": "content_extraction",
                "trace_steps": _append_step(state, "content_extraction", "Content Extraction", "rejected", reason)
            }
        except Exception as e:
            reason = f"Corrupted or unreadable {ext.upper()} file: {str(e)}"
            return {
                "page_count": 0,
                "empty_page_count": 0,
                "extracted_pages": [],
                "extracted_text": "",
                "has_embedded_text": False,
                "needs_vlm": False,
                "extraction_error": reason,
                "readability_status": "unreadable",
                "readability_result": {"status": "unreadable", "reason": reason},
                "decision": "REJECT",
                "validation_status": "rejected",
                "reason": reason,
                "early_reject": True,
                "current_step": "content_extraction",
                "trace_steps": _append_step(state, "content_extraction", "Content Extraction", "rejected", reason)
            }

    def _node_vlm_visual_analysis(self, state: DocumentValidationState) -> Dict[str, Any]:
        """Runs Vision-Language Model visual understanding (no traditional OCR) for image-only/non-text PDFs."""
        file_path = Path(state["file_path"])
        filename = state.get("filename", file_path.name)
        page_count = state.get("page_count", 1)

        vlm_res = vlm_service.analyze_visual_document(file_path=file_path, filename=filename)
        vlm_status = vlm_res.get("status", "")

        # Case 1: Visual pixel scan proved all pages are completely blank white
        if vlm_status == "visually_blank_confirmed" or vlm_res.get("is_blank") is True:
            reason = (
                f"Blank PDF rejected: no extractable text and visual inspection confirmed "
                f"all {page_count} page(s) contain blank/empty visual content."
            )
            return {
                "vlm_used": bool(vlm_res.get("vlm_used")),
                "vlm_result": vlm_res,
                "blank_check_passed": False,
                "blank_detection_result": {"is_blank": True, "reason": reason},
                "readability_status": "unreadable",
                "readability_result": {"status": "unreadable", "reason": reason},
                "content_quality_status": "meaningless",
                "content_quality_result": {"status": "meaningless", "reason": reason},
                "decision": "REJECT",
                "validation_status": "rejected",
                "reason": reason,
                "early_reject": True,
                "current_step": "vlm_visual_analysis",
                "trace_steps": _append_step(state, "vlm_visual_analysis", "VLM Visual Analysis", "rejected", reason)
            }

        # Case 2: VLM unavailable / API error / timeout -> NEVER pretend success -> MANUAL_REVIEW!
        if vlm_status in ("vlm_unavailable", "timeout", "vlm_error", "render_error"):
            reason = vlm_res.get("summary") or (
                "PDF contains image-based or visual pages without embedded text, and automated VLM inspection "
                "could not be completed. Sent for manual review."
            )
            return {
                "vlm_used": bool(vlm_res.get("vlm_used")),
                "vlm_result": vlm_res,
                "blank_check_passed": True,
                "blank_detection_result": {
                    "is_blank": False,
                    "reason": "Non-blank visual elements detected on rendered pages."
                },
                "readability_status": "uncertain",
                "readability_result": {
                    "status": "uncertain",
                    "reason": "Visual/image-based PDF; VLM unavailable or failed to complete analysis."
                },
                "content_quality_status": "uncertain",
                "content_quality_result": {
                    "status": "uncertain",
                    "reason": reason
                },
                "decision": "MANUAL_REVIEW",
                "validation_status": "manual_review",
                "reason": reason,
                "early_reject": True,
                "current_step": "vlm_visual_analysis",
                "trace_steps": _append_step(state, "vlm_visual_analysis", "VLM Visual Analysis", "manual_review", reason)
            }

        # Case 3: VLM succeeded! Evaluate its structured response
        if vlm_res.get("contains_meaningful_content") and vlm_res.get("relevance") != "irrelevant":
            vlm_pages = vlm_res.get("extracted_pages") or []
            if not vlm_pages and vlm_res.get("summary"):
                vlm_pages = [{"page_number": 1, "text": vlm_res["summary"]}]
            merged_text = "\n\n".join(p.get("text", "") for p in vlm_pages if p.get("text")).strip()
            if not merged_text:
                merged_text = vlm_res.get("summary", "")

            if vlm_res.get("readability") == "partial":
                reason = f"VLM inspection found partially readable visual content: {vlm_res.get('summary', '')}"
                return {
                    "vlm_used": True,
                    "vlm_result": vlm_res,
                    "extracted_pages": vlm_pages,
                    "extracted_text": merged_text,
                    "readability_status": "partial",
                    "readability_result": {"status": "partial", "reason": reason},
                    "content_quality_status": "uncertain",
                    "content_quality_result": {"status": "uncertain", "reason": reason},
                    "decision": "MANUAL_REVIEW",
                    "validation_status": "manual_review",
                    "reason": reason,
                    "early_reject": True,
                    "current_step": "vlm_visual_analysis",
                    "trace_steps": _append_step(state, "vlm_visual_analysis", "VLM Visual Analysis", "manual_review", reason)
                }

            return {
                "vlm_used": True,
                "vlm_result": vlm_res,
                "extracted_pages": vlm_pages,
                "extracted_text": merged_text,
                "current_step": "vlm_visual_analysis",
                "trace_steps": _append_step(
                    state,
                    "vlm_visual_analysis",
                    "VLM Visual Analysis",
                    "passed",
                    f"Gemini VLM confirmed meaningful visual content ({', '.join(vlm_res.get('content_types', []))})."
                )
            }

        # Case 4: VLM reported meaningless / irrelevant / unreadable visual document
        reason = f"VLM visual inspection rejected document: {vlm_res.get('summary', 'No meaningful enterprise content detected.')}"
        return {
            "vlm_used": True,
            "vlm_result": vlm_res,
            "blank_check_passed": False,
            "blank_detection_result": {"is_blank": bool(vlm_res.get("is_blank")), "reason": reason},
            "readability_status": vlm_res.get("readability", "unreadable"),
            "readability_result": {"status": vlm_res.get("readability", "unreadable"), "reason": reason},
            "content_quality_status": "meaningless",
            "content_quality_result": {"status": "meaningless", "reason": reason},
            "decision": "REJECT",
            "validation_status": "rejected",
            "reason": reason,
            "early_reject": True,
            "current_step": "vlm_visual_analysis",
            "trace_steps": _append_step(state, "vlm_visual_analysis", "VLM Visual Analysis", "rejected", reason)
        }

    def _node_quality_analysis(self, state: DocumentValidationState) -> Dict[str, Any]:
        extracted_text = state.get("extracted_text", "")
        pages = state.get("extracted_pages") or []
        db = self._db

        eval_res = _evaluate_text_quality(extracted_text, pages)

        blank_res = {
            "is_blank": eval_res["is_blank"],
            "empty_pages": state.get("empty_page_count", 0),
            "total_pages": state.get("page_count", 1),
            "reason": eval_res["blank_reason"]
        }
        read_res = {
            "status": eval_res["readability_status"],
            "reason": eval_res["readability_reason"]
        }
        qual_res = {
            "status": eval_res["quality_status"],
            "reason": eval_res["quality_reason"]
        }

        # Check near-duplicate similarity if content passed basic checks
        dup_res = dict(state.get("duplicate_result") or {})
        likely_dup = False
        dup_sim = 0.0
        if db is not None and not eval_res["is_blank"] and eval_res["quality_status"] == "meaningful":
            nd = _check_near_duplicate_text(db, extracted_text)
            likely_dup = nd["likely_duplicate"]
            dup_sim = nd["similarity"]
            if likely_dup:
                dup_res = {
                    "is_duplicate": True,
                    "duplicate_type": "likely_near_duplicate",
                    "matched_filename": nd["matched_doc"],
                    "similarity": dup_sim,
                    "detail": f"Content closely matches existing document '{nd['matched_doc']}' ({dup_sim*100:.0f}% token overlap)."
                }

        # Decision routing
        if eval_res["is_blank"] or eval_res["readability_status"] == "unreadable" or eval_res["quality_status"] == "meaningless":
            decision = "REJECT"
            val_status = "rejected"
            reason = eval_res["quality_reason"] if not eval_res["is_blank"] else eval_res["blank_reason"]
        elif eval_res["readability_status"] == "partial" or eval_res["quality_status"] == "uncertain":
            decision = "MANUAL_REVIEW"
            val_status = "manual_review"
            reason = eval_res["quality_reason"]
        elif likely_dup:
            decision = "MANUAL_REVIEW"
            val_status = "manual_review"
            reason = (
                f"Likely duplicate content detected ({dup_sim*100:.0f}% similarity with "
                f"'{dup_res.get('matched_filename')}'). Requires manual review before indexing."
            )
        else:
            decision = "ACCEPT"
            val_status = "accepted"
            reason = (
                f"Validated {state.get('detected_format', 'document')}: readable, meaningful content "
                f"across {state.get('page_count', 1)} page(s)."
            )

        return {
            "blank_check_passed": not eval_res["is_blank"],
            "blank_detection_result": blank_res,
            "readability_status": eval_res["readability_status"],
            "readability_result": read_res,
            "content_quality_status": eval_res["quality_status"],
            "content_quality_result": qual_res,
            "likely_duplicate": likely_dup,
            "duplicate_similarity": dup_sim,
            "duplicate_result": dup_res,
            "decision": decision,
            "validation_status": val_status,
            "reason": reason,
            "current_step": "quality_analysis",
            "trace_steps": _append_step(
                state,
                "quality_analysis",
                "Content & Quality Analysis",
                "passed" if decision == "ACCEPT" else val_status,
                reason
            )
        }

    def _node_finalize_decision(self, state: DocumentValidationState) -> Dict[str, Any]:
        decision = state.get("decision", "REJECT")
        val_status = state.get("validation_status", "rejected")
        reason = state.get("reason", "Validation completed.")

        return {
            "decision": decision,
            "validation_status": val_status,
            "reason": reason,
            "current_step": "finalize_decision",
            "trace_steps": _append_step(
                state,
                "finalize_decision",
                "Validation Decision",
                val_status,
                f"Final Agent Decision: {decision} — {reason}"
            )
        }

    # ------------------------------------------------------------------
    # Conditional Edge Routers
    # ------------------------------------------------------------------

    def _route_after_file_inspection(self, state: DocumentValidationState) -> Literal["reject", "continue"]:
        return "reject" if state.get("early_reject") else "continue"

    def _route_after_duplicate_check(self, state: DocumentValidationState) -> Literal["reject", "continue"]:
        return "reject" if state.get("early_reject") else "continue"

    def _route_after_extraction(self, state: DocumentValidationState) -> Literal["reject", "vlm_inspect", "analyze"]:
        if state.get("early_reject"):
            return "reject"
        if state.get("needs_vlm"):
            return "vlm_inspect"
        return "analyze"

    def _route_after_vlm(self, state: DocumentValidationState) -> Literal["finalize", "analyze"]:
        if state.get("early_reject"):
            return "finalize"
        return "analyze"

    # ------------------------------------------------------------------
    # Public Execution API
    # ------------------------------------------------------------------

    def validate_file(
        self,
        db: Session,
        file_path: Path,
        filename: str,
        declared_extension: str,
        file_size_bytes: int,
        user_id: Optional[str] = None,
        user_role: Optional[str] = None,
        timeout_seconds: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Executes the LangGraph Document Validation Agent workflow on a staged file,
        logs execution telemetry, and returns the structured validation report.
        """
        run_id = f"val_{uuid.uuid4().hex[:12]}"
        start_t = time.perf_counter()
        timeout_sec = timeout_seconds if timeout_seconds is not None else float(
            getattr(settings, "AGENT_TIMEOUT_SECONDS", 30.0) or 30.0
        )

        initial_state: DocumentValidationState = {
            "run_id": run_id,
            "user_id": user_id,
            "user_role": user_role,
            "filename": filename,
            "file_path": str(file_path),
            "declared_extension": declared_extension.lower(),
            "file_size_bytes": file_size_bytes,
            "needs_vlm": False,
            "vlm_used": False,
            "early_reject": False,
            "trace_steps": [],
            "current_step": "started"
        }

        final_state: Dict[str, Any] = {}
        error_msg: Optional[str] = None

        self._db = db
        try:
            def _run_graph():
                return self.graph.invoke(initial_state)

            executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
            try:
                future = executor.submit(_run_graph)
                final_state = future.result(timeout=timeout_sec)
            finally:
                executor.shutdown(wait=False, cancel_futures=True)

        except concurrent.futures.TimeoutError:
            error_msg = f"Document validation timed out after {timeout_sec:.1f}s."
            logger.error(f"{error_msg} (file={filename})")
            final_state = {
                **initial_state,
                "decision": "MANUAL_REVIEW",
                "validation_status": "failed",
                "reason": f"{error_msg} Manual review required.",
                "trace_steps": _append_step(
                    initial_state,
                    "timeout_guard",
                    "Validation Timeout",
                    "failed",
                    error_msg
                )
            }
        except Exception as e:
            error_msg = f"Agent execution error: {str(e)}"
            logger.error(f"DocumentValidationAgent failed on {filename}: {e}")
            final_state = {
                **initial_state,
                "decision": "REJECT",
                "validation_status": "failed",
                "reason": error_msg,
                "trace_steps": _append_step(
                    initial_state,
                    "error_handler",
                    "Validation Error",
                    "failed",
                    error_msg
                )
            }
        finally:
            self._db = None

        duration_ms = (time.perf_counter() - start_t) * 1000.0
        decision = final_state.get("decision", "REJECT")
        val_status = final_state.get("validation_status", "rejected")
        reason = final_state.get("reason", "Validation completed.")
        vlm_res = final_state.get("vlm_result")

        # Build complete 12-field structured validation report
        structured_report = {
            "agent_run_id": run_id,
            "filename": filename,
            "file_type": final_state.get("detected_format") or declared_extension.replace(".", "").upper(),
            "file_size_bytes": file_size_bytes,
            "page_count": final_state.get("page_count", 0),
            "content_hash": final_state.get("content_hash"),
            "extracted_content_availability": {
                "has_content": bool(final_state.get("extracted_text")),
                "char_count": len(final_state.get("extracted_text") or ""),
                "has_embedded_text": bool(final_state.get("has_embedded_text")),
                "extraction_error": final_state.get("extraction_error")
            },
            "blank_page_detection": final_state.get("blank_detection_result") or {
                "is_blank": False,
                "reason": "Checked"
            },
            "readability_result": final_state.get("readability_result") or {
                "status": final_state.get("readability_status", "unknown"),
                "reason": reason
            },
            "duplicate_detection_result": final_state.get("duplicate_result") or {
                "is_duplicate": False,
                "detail": "Not evaluated"
            },
            "content_quality_result": final_state.get("content_quality_result") or {
                "status": final_state.get("content_quality_status", "unknown"),
                "reason": reason
            },
            "vlm_analysis_result": vlm_res if vlm_res is not None else {
                "vlm_used": False,
                "vlm_available": vlm_service.is_vlm_configured(),
                "status": "not_required",
                "summary": "Native text extraction succeeded; Vision-Language inspection was not needed."
            },
            "decision": decision,
            "validation_status": val_status,
            "reason": reason,
            "duration_ms": round(duration_ms, 2),
            "trace_steps": final_state.get("trace_steps", []),
            # Keep extracted_pages internally for VLM-assisted PDFs when confirming upload
            "_vlm_extracted_pages": final_state.get("extracted_pages", []) if final_state.get("vlm_used") else None
        }

        agent_monitor_service.record_execution(
            db=db,
            run_id=run_id,
            agent_name="Document Validation Agent",
            workflow_type="document_validation",
            status=val_status,
            current_step=final_state.get("current_step", "finalize_decision"),
            steps=final_state.get("trace_steps", []),
            input_summary=f"File: {filename} ({declared_extension.upper()}, {file_size_bytes} bytes)",
            decision_or_outcome=f"{decision}: {reason}",
            error_details=error_msg,
            user_id=user_id,
            user_role=user_role,
            duration_ms=duration_ms
        )

        return structured_report


document_validation_agent = DocumentValidationAgent()
