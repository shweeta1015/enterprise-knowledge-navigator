"""
Persistent Neural Retrieval Engine using Sentence Transformers, FAISS L2, and Cross-Encoder Reranking.
Implements:
- Dense Semantic Embeddings via SentenceTransformer (sentence-transformers/all-MiniLM-L6-v2)
- Persistent SHA-256 Content-Hashed Embedding Cache to avoid redundant re-embedding
- Explicit Euclidean / L2 Distance Vector Indexing via FAISS (faiss.IndexFlatL2)
- Pairwise Cross-Encoder Relevance Reranking (cross-encoder/ms-marco-MiniLM-L-6-v2)
- Strict RBAC Document & User Permission Filtering
"""

import contextlib
import hashlib
import io
import json
import math
import os
import pickle
import re
import threading
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Set

os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("TQDM_DISABLE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import faiss
import numpy as np

from backend.app.core.config import settings
from backend.app.core.logging import logger


class RetrievalEngineError(RuntimeError):
    """Raised when SentenceTransformer, FAISS L2, or Cross-Encoder fails explicitly (no silent fallback)."""


_HIGHLIGHT_STOPS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "into", "what", "when", "where", "which", "who", "how", "why", "many", "much",
    "does", "can", "could", "should", "must", "per", "about", "there", "their"
}


def _compute_content_hash(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def _extract_highlight_terms(query: str, content: str) -> List[str]:
    """Extracts lowercase query token overlaps strictly for UI passage highlighting (non-scoring)."""
    q_tokens = re.findall(r'[a-zA-Z0-9_\-]{2,}', (query or "").lower())
    c_lower = (content or "").lower()
    matched = []
    for tok in q_tokens:
        clean_tok = tok.strip("-")
        if len(clean_tok) >= 2 and clean_tok not in _HIGHLIGHT_STOPS and clean_tok in c_lower:
            if clean_tok not in matched:
                matched.append(clean_tok)
    return matched


class VectorIndexService:
    """Manages Sentence Transformer embeddings, persistent FAISS L2 index, and Cross-Encoder reranking."""

    def __init__(self):
        self.store_dir = settings.VECTOR_STORE_DIR
        self.faiss_index_file = self.store_dir / "faiss_l2.index"
        self.chunks_meta_file = self.store_dir / "chunks_metadata.json"
        self.embeddings_cache_file = self.store_dir / "embeddings_cache.pkl"
        self.legacy_index_file = self.store_dir / "hybrid_index.pkl"

        self.embedding_model_name = (
            getattr(settings, "EMBEDDING_MODEL", "") or "sentence-transformers/all-MiniLM-L6-v2"
        )
        self.reranker_model_name = (
            getattr(settings, "RERANKER_MODEL", "") or "cross-encoder/ms-marco-MiniLM-L-6-v2"
        )

        self._model_lock = threading.RLock()
        self._embedding_model = None
        self._cross_encoder = None
        self._embedding_load_error: Optional[str] = None
        self._reranker_load_error: Optional[str] = None

        self.faiss_index: Optional[faiss.IndexFlatL2] = None
        self.embedding_cache: Dict[str, np.ndarray] = {}
        self.chunks: List[Dict[str, Any]] = []
        self._needs_faiss_rebuild = False

        self.load_index()

    # ------------------------------------------------------------------
    # Model Lifecycle (Lazy CPU Loading with Explicit Error Reporting)
    # ------------------------------------------------------------------

    @staticmethod
    def _configure_cpu_model_env():
        """Prevents Windows console/DEVNULL tqdm [Errno 22] errors during weight loading."""
        os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
        os.environ["TQDM_DISABLE"] = "1"
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
        try:
            from transformers.utils import logging as hf_logging
            hf_logging.disable_progress_bar()
            hf_logging.set_verbosity_error()
        except Exception:
            pass

    def get_embedding_model(self):
        """Loads and caches the Sentence Transformer bi-encoder model on CPU."""
        if self._embedding_model is not None:
            return self._embedding_model
        with self._model_lock:
            if self._embedding_model is not None:
                return self._embedding_model
            try:
                self._configure_cpu_model_env()
                from sentence_transformers import SentenceTransformer

                sink_out, sink_err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(sink_out), contextlib.redirect_stderr(sink_err):
                    try:
                        model = SentenceTransformer(self.embedding_model_name, device="cpu", local_files_only=True)
                    except Exception:
                        model = SentenceTransformer(self.embedding_model_name, device="cpu")
                self._embedding_model = model
                self._embedding_load_error = None
                logger.info(f"Loaded SentenceTransformer model '{self.embedding_model_name}' on CPU.")
                return self._embedding_model
            except Exception as e:
                self._embedding_load_error = f"Failed to load SentenceTransformer model '{self.embedding_model_name}': {e}"
                logger.error(self._embedding_load_error)
                raise RetrievalEngineError(self._embedding_load_error) from e

    def get_cross_encoder(self):
        """Loads and caches the Sentence Transformers Cross-Encoder reranking model on CPU."""
        if self._cross_encoder is not None:
            return self._cross_encoder
        with self._model_lock:
            if self._cross_encoder is not None:
                return self._cross_encoder
            try:
                self._configure_cpu_model_env()
                from sentence_transformers import CrossEncoder

                sink_out, sink_err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(sink_out), contextlib.redirect_stderr(sink_err):
                    try:
                        reranker = CrossEncoder(self.reranker_model_name, device="cpu", local_files_only=True)
                    except Exception:
                        reranker = CrossEncoder(self.reranker_model_name, device="cpu")
                self._cross_encoder = reranker
                self._reranker_load_error = None
                logger.info(f"Loaded CrossEncoder model '{self.reranker_model_name}' on CPU.")
                return self._cross_encoder
            except Exception as e:
                self._reranker_load_error = f"Failed to load CrossEncoder model '{self.reranker_model_name}': {e}"
                logger.error(self._reranker_load_error)
                raise RetrievalEngineError(self._reranker_load_error) from e

    def preload_models(self) -> Dict[str, Any]:
        """Explicitly preloads both SentenceTransformer and CrossEncoder models."""
        self.get_embedding_model()
        self.get_cross_encoder()
        return self.get_engine_status()

    def get_engine_status(self) -> Dict[str, Any]:
        return {
            "embedding_model": self.embedding_model_name,
            "embedding_loaded": self._embedding_model is not None,
            "embedding_error": self._embedding_load_error,
            "reranker_model": self.reranker_model_name,
            "reranker_loaded": self._cross_encoder is not None,
            "reranker_error": self._reranker_load_error,
            "faiss_index_type": "faiss.IndexFlatL2",
            "distance_metric": "Euclidean (L2)",
            "indexed_chunks": len(self.chunks),
            "faiss_vectors": int(self.faiss_index.ntotal) if self.faiss_index is not None else 0,
            "cached_embeddings": len(self.embedding_cache),
        }

    # ------------------------------------------------------------------
    # Disk Persistence & Caching
    # ------------------------------------------------------------------

    def load_index(self):
        """Loads persisted FAISS L2 index, chunk metadata, and embedding cache from disk."""
        try:
            if self.embeddings_cache_file.exists():
                with open(self.embeddings_cache_file, "rb") as f:
                    loaded_cache = pickle.load(f)
                    if isinstance(loaded_cache, dict):
                        self.embedding_cache = loaded_cache

            if self.chunks_meta_file.exists():
                with open(self.chunks_meta_file, "r", encoding="utf-8") as f:
                    self.chunks = json.load(f)
            else:
                self.chunks = []

            if self.faiss_index_file.exists() and self.chunks:
                loaded_idx = faiss.read_index(str(self.faiss_index_file))
                if int(loaded_idx.ntotal) == len(self.chunks):
                    self.faiss_index = loaded_idx
                    self._needs_faiss_rebuild = False
                else:
                    logger.warning(
                        f"FAISS L2 vector count ({loaded_idx.ntotal}) differs from metadata count ({len(self.chunks)}); "
                        "marking index for rebuild."
                    )
                    self.faiss_index = None
                    self._needs_faiss_rebuild = True
            elif self.chunks:
                self.faiss_index = None
                self._needs_faiss_rebuild = True
            else:
                self.faiss_index = None
                self._needs_faiss_rebuild = False

            logger.info(
                f"Loaded {len(self.chunks)} chunk metadata record(s), "
                f"{len(self.embedding_cache)} cached embedding(s), "
                f"FAISS L2 vectors={int(self.faiss_index.ntotal) if self.faiss_index is not None else 0}."
            )
        except Exception as e:
            logger.error(f"Failed to load FAISS L2 index from disk: {e}. Initializing clean index state.")
            self.chunks = []
            self.faiss_index = None
            self.embedding_cache = {}
            self._needs_faiss_rebuild = False

    def save_index(self):
        """Persists FAISS L2 index, chunk metadata, and embedding cache to disk."""
        try:
            self.store_dir.mkdir(parents=True, exist_ok=True)
            if self.faiss_index is not None:
                faiss.write_index(self.faiss_index, str(self.faiss_index_file))
            elif self.faiss_index_file.exists():
                self.faiss_index_file.unlink(missing_ok=True)

            with open(self.chunks_meta_file, "w", encoding="utf-8") as f:
                json.dump(self.chunks, f, indent=2, default=str)

            with open(self.embeddings_cache_file, "wb") as f:
                pickle.dump(self.embedding_cache, f)

            if self.legacy_index_file.exists():
                self.legacy_index_file.unlink(missing_ok=True)

            logger.info(
                f"Persisted FAISS IndexFlatL2 ({int(self.faiss_index.ntotal) if self.faiss_index else 0} vectors) "
                f"and {len(self.chunks)} metadata record(s) to {self.store_dir}."
            )
        except Exception as e:
            msg = f"Failed to persist FAISS L2 index to disk: {e}"
            logger.error(msg)
            raise RetrievalEngineError(msg) from e

    # ------------------------------------------------------------------
    # Embedding Generation with Persistent Caching
    # ------------------------------------------------------------------

    def _encode_chunks_cached(self, chunks: List[Dict[str, Any]]) -> np.ndarray:
        """Generates unnormalized SentenceTransformer embeddings using SHA-256 content caching."""
        if not chunks:
            return np.empty((0, 0), dtype=np.float32)

        texts_to_encode: List[str] = []
        hashes_to_encode: List[str] = []
        missing_seen: Set[str] = set()

        for c in chunks:
            content = c.get("content", "")
            chash = c.get("content_hash") or _compute_content_hash(content)
            c["content_hash"] = chash
            if chash not in self.embedding_cache and chash not in missing_seen:
                missing_seen.add(chash)
                hashes_to_encode.append(chash)
                texts_to_encode.append(content)

        if texts_to_encode:
            model = self.get_embedding_model()
            sink_out, sink_err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(sink_out), contextlib.redirect_stderr(sink_err):
                new_vecs = model.encode(
                    texts_to_encode,
                    batch_size=32,
                    show_progress_bar=False,
                    convert_to_numpy=True,
                    normalize_embeddings=False,
                )
            new_vecs = np.asarray(new_vecs, dtype=np.float32)
            for h, vec in zip(hashes_to_encode, new_vecs):
                self.embedding_cache[h] = vec.astype(np.float32)
            logger.info(f"Encoded {len(texts_to_encode)} new chunk(s) with SentenceTransformer (cache hits={len(chunks) - len(texts_to_encode)}).")

        ordered = [self.embedding_cache[c["content_hash"]] for c in chunks]
        return np.ascontiguousarray(np.vstack(ordered), dtype=np.float32)

    def encode_query(self, query: str) -> np.ndarray:
        """Converts a user question into an unnormalized SentenceTransformer query embedding."""
        if not query or not query.strip():
            raise ValueError("Query must be a non-empty string.")
        model = self.get_embedding_model()
        sink_out, sink_err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(sink_out), contextlib.redirect_stderr(sink_err):
            q_vec = model.encode(
                [query.strip()],
                show_progress_bar=False,
                convert_to_numpy=True,
                normalize_embeddings=False,
            )
        return np.ascontiguousarray(np.asarray(q_vec, dtype=np.float32))

    # ------------------------------------------------------------------
    # Index Construction & Synchronization
    # ------------------------------------------------------------------

    def _rebuild_index(self):
        """Rebuilds the explicit FAISS IndexFlatL2 (Euclidean L2) vector index from active chunks."""
        if not self.chunks:
            self.faiss_index = None
            self._needs_faiss_rebuild = False
            return

        vectors = self._encode_chunks_cached(self.chunks)
        dim = int(vectors.shape[1])
        index = faiss.IndexFlatL2(dim)
        index.add(vectors)
        for faiss_id, chunk in enumerate(self.chunks):
            chunk["faiss_id"] = faiss_id

        self.faiss_index = index
        self._needs_faiss_rebuild = False
        logger.info(f"Rebuilt FAISS IndexFlatL2 (dim={dim}, metric=L2) with {index.ntotal} chunk vectors.")

    def _ensure_faiss_index(self):
        """Guarantees the FAISS L2 index is built and synchronized with self.chunks."""
        if not self.chunks:
            self.faiss_index = None
            self._needs_faiss_rebuild = False
            return
        if self.faiss_index is None or self._needs_faiss_rebuild or int(self.faiss_index.ntotal) != len(self.chunks):
            self._rebuild_index()
            self.save_index()

    def sync_with_database(self, db):
        """
        Synchronizes FAISS L2 vectors and metadata with all 'indexed' accepted documents in SQLite.
        Reuses cached embeddings for unchanged documents and cleans orphaned chunks.
        """
        from backend.app.models.document import DocumentRecord, ChunkRecord

        active_docs = {
            d.id: d
            for d in db.query(DocumentRecord).filter(DocumentRecord.status == "indexed").all()
            if (getattr(d, "validation_status", "accepted") or "accepted") in ("accepted", "validated")
        }
        if not active_docs:
            self.chunks = []
            self._rebuild_index()
            self.save_index()
            return

        db_chunks = (
            db.query(ChunkRecord)
            .filter(ChunkRecord.document_id.in_(active_docs.keys()))
            .order_by(ChunkRecord.document_id.asc(), ChunkRecord.chunk_index.asc())
            .all()
        )
        synced_chunks: List[Dict[str, Any]] = []
        for idx, c in enumerate(db_chunks):
            doc = active_docs[c.document_id]
            synced_chunks.append({
                "faiss_id": idx,
                "chunk_id": c.id,
                "document_id": c.document_id,
                "filename": doc.filename,
                "owner_id": doc.owner_id,
                "access_level": doc.access_level or "internal",
                "allowed_roles": doc.allowed_roles,
                "chunk_index": c.chunk_index,
                "page_number": c.page_number,
                "content": c.content,
                "content_hash": _compute_content_hash(c.content),
                "token_count": c.token_count,
            })

        self.chunks = synced_chunks
        self._rebuild_index()
        self.save_index()
        logger.info(f"Synchronized FAISS L2 vector store with SQLite: {len(self.chunks)} chunks.")

    def add_document_chunks(
        self,
        document_id: str,
        filename: str,
        chunks_data: List[Dict[str, Any]],
        owner_id: Optional[str] = None,
        access_level: str = "internal",
        allowed_roles: Optional[str] = None,
    ):
        """Adds or updates chunks for a document, encodes new chunks, rebuilds FAISS L2, and persists."""
        self.chunks = [c for c in self.chunks if c.get("document_id") != document_id]

        for c in chunks_data:
            content = c["content"]
            self.chunks.append({
                "faiss_id": len(self.chunks),
                "chunk_id": c.get("chunk_id", f"{document_id}_{c['chunk_index']}"),
                "document_id": document_id,
                "filename": filename,
                "owner_id": owner_id,
                "access_level": access_level or "internal",
                "allowed_roles": allowed_roles,
                "chunk_index": c["chunk_index"],
                "page_number": c.get("page_number", 1),
                "content": content,
                "content_hash": _compute_content_hash(content),
                "token_count": c.get("token_count", len(content.split())),
            })

        self._rebuild_index()
        self.save_index()

    def remove_document_chunks(self, document_id: str):
        """Removes all chunks and FAISS vectors associated with a deleted document and persists."""
        initial_len = len(self.chunks)
        removed_hashes = {
            c.get("content_hash")
            for c in self.chunks
            if c.get("document_id") == document_id and c.get("content_hash")
        }
        self.chunks = [c for c in self.chunks if c.get("document_id") != document_id]
        if len(self.chunks) != initial_len:
            remaining_hashes = {c.get("content_hash") for c in self.chunks if c.get("content_hash")}
            for obsolete_hash in removed_hashes - remaining_hashes:
                self.embedding_cache.pop(obsolete_hash, None)
            self._rebuild_index()
            self.save_index()

    # ------------------------------------------------------------------
    # Retrieval Stage 1: FAISS L2 Vector Search (with RBAC Filtering)
    # ------------------------------------------------------------------

    def faiss_l2_search(
        self,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
        allowed_doc_ids: Optional[Set[str]] = None,
        mode_label: str = "faiss_l2",
    ) -> List[Dict[str, Any]]:
        """
        Retrieves chunks using Sentence Transformer query embedding and
        explicit FAISS IndexFlatL2 (Euclidean L2 distance), enforcing document/user permissions.
        """
        if not query or not query.strip() or not self.chunks:
            return []

        eligible_indices: Set[int] = set()
        for idx, chunk in enumerate(self.chunks):
            doc_id = chunk.get("document_id")
            if document_id and doc_id != document_id:
                continue
            if allowed_doc_ids is not None and doc_id not in allowed_doc_ids:
                continue
            eligible_indices.add(idx)

        if not eligible_indices:
            return []

        self._ensure_faiss_index()
        if self.faiss_index is None or self.faiss_index.ntotal == 0:
            return []

        q_vec = self.encode_query(query)
        search_k = int(self.faiss_index.ntotal)
        distances, indices = self.faiss_index.search(q_vec, search_k)

        results: List[Dict[str, Any]] = []
        for faiss_idx, l2_sq in zip(indices[0], distances[0]):
            if faiss_idx < 0 or faiss_idx not in eligible_indices:
                continue
            chunk = self.chunks[int(faiss_idx)]
            l2_sq_val = max(0.0, float(l2_sq))
            euclid_dist = math.sqrt(l2_sq_val)
            bounded_score = round(1.0 / (1.0 + euclid_dist), 4)
            results.append({
                **chunk,
                "faiss_id": int(faiss_idx),
                "l2_distance": round(l2_sq_val, 4),
                "euclidean_distance": round(euclid_dist, 4),
                "score": bounded_score,
                "faiss_rank": len(results) + 1,
                "cross_encoder_score": None,
                "rerank_position": None,
                "matched_terms": _extract_highlight_terms(query, chunk.get("content", "")),
                "retrieval_mode": mode_label,
            })
            if len(results) >= top_k:
                break

        return results

    # ------------------------------------------------------------------
    # Retrieval Stage 2: Cross-Encoder Reranking
    # ------------------------------------------------------------------

    def rerank_candidates(
        self,
        query: str,
        candidates: List[Dict[str, Any]],
        top_k: int = 5,
        mode_label: str = "cross_encoder_reranked",
    ) -> List[Dict[str, Any]]:
        """
        Re-ranks candidate chunks using the Sentence Transformers Cross-Encoder model
        on (query, passage) pairs and deduplicates near-identical passages.
        """
        if not candidates or not query or not query.strip():
            return []

        reranker = self.get_cross_encoder()
        pairs = [(query.strip(), c.get("content", "")) for c in candidates]
        sink_out, sink_err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(sink_out), contextlib.redirect_stderr(sink_err):
            raw_logits = reranker.predict(pairs, show_progress_bar=False)

        reranked: List[Dict[str, Any]] = []
        for cand, raw_score in zip(candidates, raw_logits):
            logit = float(raw_score)
            clamped = max(-20.0, min(20.0, logit))
            prob_score = round(1.0 / (1.0 + math.exp(-clamped)), 4)
            reranked.append({
                **cand,
                "cross_encoder_score": round(logit, 4),
                "score": prob_score,
                "retrieval_mode": mode_label,
            })

        reranked.sort(key=lambda x: x["cross_encoder_score"], reverse=True)

        deduped: List[Dict[str, Any]] = []
        for item in reranked:
            item_words = set(item.get("content", "").lower().split())
            is_duplicate = False
            for kept in deduped:
                kept_words = set(kept.get("content", "").lower().split())
                union_sz = len(item_words.union(kept_words))
                if union_sz > 0 and (len(item_words.intersection(kept_words)) / union_sz) > 0.90:
                    is_duplicate = True
                    break
            if not is_duplicate:
                item["rerank_position"] = len(deduped) + 1
                deduped.append(item)
            if len(deduped) >= top_k:
                break

        return deduped

    def reranked_search(
        self,
        query: str,
        top_k: int = 5,
        candidate_k: Optional[int] = None,
        document_id: Optional[str] = None,
        allowed_doc_ids: Optional[Set[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Full two-stage neural retrieval pipeline:
        1. Sentence Transformer Query Embedding + FAISS L2 Vector Retrieval (candidate generation)
        2. Cross-Encoder Pairwise Reranking (precision ranking)
        """
        if not query or not query.strip() or not self.chunks:
            return []

        fetch_k = candidate_k if candidate_k is not None else max(top_k * 4, 20)
        candidates = self.faiss_l2_search(
            query=query,
            top_k=fetch_k,
            document_id=document_id,
            allowed_doc_ids=allowed_doc_ids,
            mode_label="faiss_l2",
        )
        if not candidates:
            return []

        return self.rerank_candidates(
            query=query,
            candidates=candidates,
            top_k=top_k,
            mode_label="cross_encoder_reranked",
        )

    def semantic_search(
        self,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
        allowed_doc_ids: Optional[Set[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Semantic Embedding Retrieval via Sentence Transformer + FAISS IndexFlatL2."""
        return self.faiss_l2_search(
            query=query,
            top_k=top_k,
            document_id=document_id,
            allowed_doc_ids=allowed_doc_ids,
            mode_label="faiss_l2",
        )

    def hybrid_search(
        self,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
        allowed_doc_ids: Optional[Set[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Primary Neural Retrieval Pipeline: Sentence Transformer + FAISS L2 + Cross-Encoder Reranking."""
        return self.reranked_search(
            query=query,
            top_k=top_k,
            document_id=document_id,
            allowed_doc_ids=allowed_doc_ids,
        )

    def exact_match_reranked_search(
        self,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
        allowed_doc_ids: Optional[Set[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Filters authorized chunks matching exact case-insensitive query tokens and ranks
        candidates using the Cross-Encoder neural relevance model.
        """
        if not query or not query.strip() or not self.chunks:
            return []

        tokens = [
            t.strip("-")
            for t in re.findall(r'[a-zA-Z0-9_\-]{2,}', query.lower())
            if len(t.strip("-")) >= 2 and t.strip("-") not in _HIGHLIGHT_STOPS
        ]
        if not tokens:
            tokens = [t.strip("-") for t in re.findall(r'[a-zA-Z0-9_\-]{2,}', query.lower()) if len(t.strip("-")) >= 2]
        if not tokens:
            return []

        matched_candidates: List[Dict[str, Any]] = []
        for idx, chunk in enumerate(self.chunks):
            doc_id = chunk.get("document_id")
            if document_id and doc_id != document_id:
                continue
            if allowed_doc_ids is not None and doc_id not in allowed_doc_ids:
                continue
            c_lower = chunk.get("content", "").lower()
            hits = [t for t in tokens if t in c_lower]
            if hits:
                matched_candidates.append({
                    **chunk,
                    "faiss_id": chunk.get("faiss_id", idx),
                    "l2_distance": None,
                    "euclidean_distance": None,
                    "faiss_rank": None,
                    "matched_terms": hits,
                })

        if not matched_candidates:
            return []

        return self.rerank_candidates(
            query=query,
            candidates=matched_candidates,
            top_k=top_k,
            mode_label="exact_cross_encoder",
        )

    def get_chunk_count(self) -> int:
        return len(self.chunks)


vector_index_service = VectorIndexService()
