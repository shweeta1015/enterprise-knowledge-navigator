"""
Persistent Vector Index & Hybrid Retrieval Service.
Implements:
- Okapi BM25 Lexical Inverted Index with Length Normalization & Exact Phrase Matching
- Dense Concept Vector Space via Latent Semantic Analysis (TruncatedSVD + Sublinear TF-IDF)
- Reciprocal Rank Fusion (RRF) Hybrid Search with Rank & Score Provenance Tracking
- Top-K Filtering by Document Scope & RBAC Permissions
- Disk Persistence in data/vector_store/
"""

import json
import math
import pickle
import re
from collections import Counter
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Set

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity

from backend.app.core.config import settings
from backend.app.core.logging import logger


class BM25Index:
    """
    Okapi BM25 Lexical Inverted Index with document length normalization
    and exact phrase matching.
    """

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.doc_count = 0
        self.avgdl = 0.0
        self.doc_lengths: List[int] = []
        self.doc_tokens: List[List[str]] = []
        self.doc_freqs: Dict[str, int] = {}
        self.idf: Dict[str, float] = {}

    def fit(self, corpus: List[str]):
        self.doc_count = len(corpus)
        if self.doc_count == 0:
            self.avgdl = 0.0
            self.doc_lengths = []
            self.doc_tokens = []
            self.doc_freqs = {}
            self.idf = {}
            return

        self.doc_lengths = []
        self.doc_tokens = []
        self.doc_freqs = {}

        for doc in corpus:
            tokens = self._tokenize(doc)
            self.doc_tokens.append(tokens)
            self.doc_lengths.append(len(tokens))
            unique_tokens = set(tokens)
            for t in unique_tokens:
                self.doc_freqs[t] = self.doc_freqs.get(t, 0) + 1

        self.avgdl = sum(self.doc_lengths) / max(self.doc_count, 1)

        # Standard BM25 IDF formula: ln((N - n + 0.5) / (n + 0.5) + 1.0)
        self.idf = {}
        for term, df in self.doc_freqs.items():
            self.idf[term] = math.log((self.doc_count - df + 0.5) / (df + 0.5) + 1.0)

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        # Preserve alphanumerics and hyphens (e.g. aes-256, sha-256, tls-1.2, wfh, hr)
        clean_text = text.lower().replace('/', ' ').replace('\\', ' ')
        raw_tokens = re.findall(r'[a-zA-Z0-9_\-]+', clean_text)
        return [t.strip('-') for t in raw_tokens if len(t.strip('-')) >= 2]

    def score_query(self, query: str, doc_idx: int, raw_doc_text: str) -> Tuple[float, List[str]]:
        if doc_idx >= len(self.doc_tokens):
            return 0.0, []

        tokens = self.doc_tokens[doc_idx]
        dl = self.doc_lengths[doc_idx]
        if dl == 0:
            return 0.0, []

        q_tokens = self._tokenize(query)
        if not q_tokens:
            return 0.0, []

        content_tokens = [t for t in q_tokens if t not in ENGLISH_STOP_WORDS]
        active_tokens = content_tokens if content_tokens else q_tokens

        doc_tf = Counter(tokens)
        score = 0.0
        matched_terms = []

        for qt in active_tokens:
            if qt in doc_tf:
                tf = doc_tf[qt]
                idf = self.idf.get(qt, 0.5)
                num = tf * (self.k1 + 1.0)
                denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / max(self.avgdl, 1.0)))
                score += idf * (num / denom)
                matched_terms.append(qt)

        # Coverage scaling: prioritize chunks that cover more distinct content terms from the query
        if active_tokens and matched_terms:
            coverage = len(matched_terms) / len(active_tokens)
            score *= (0.6 + 0.6 * coverage)

        # Exact phrase bonus: consecutive query tokens appearing in chunk text
        clean_doc = raw_doc_text.lower()
        if len(q_tokens) >= 2:
            exact_q = " ".join(q_tokens)
            if exact_q in clean_doc:
                score += 5.0 + len(q_tokens) * 0.5
            else:
                for i in range(len(q_tokens) - 1):
                    bigram = f"{q_tokens[i]} {q_tokens[i+1]}"
                    if bigram in clean_doc:
                        score += 1.5

        return score, list(set(matched_terms))


class DenseSemanticModel:
    """
    Dense Semantic Concept Space using Latent Semantic Analysis (TruncatedSVD on TF-IDF n-grams).
    Enables semantic conceptual retrieval even when query terms differ lexically.
    """

    def __init__(self, n_components: int = 40):
        self.n_components = n_components
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.svd: Optional[TruncatedSVD] = None
        self.dense_matrix: Optional[np.ndarray] = None

    def fit(self, corpus: List[str]):
        if not corpus:
            self.vectorizer = None
            self.svd = None
            self.dense_matrix = None
            return

        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
            max_features=25000
        )
        tfidf_mat = self.vectorizer.fit_transform(corpus)

        n_samples, n_features = tfidf_mat.shape
        n_comp = min(self.n_components, n_samples - 1, n_features - 1)
        if n_comp >= 2:
            self.svd = TruncatedSVD(n_components=n_comp, random_state=42)
            dense_mat = self.svd.fit_transform(tfidf_mat)
            norms = np.linalg.norm(dense_mat, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            self.dense_matrix = dense_mat / norms
        else:
            self.svd = None
            self.dense_matrix = tfidf_mat

    def score_query(self, query: str) -> np.ndarray:
        if self.vectorizer is None or self.dense_matrix is None:
            return np.array([])

        try:
            q_tfidf = self.vectorizer.transform([query])
            if self.svd is not None:
                q_dense = self.svd.transform(q_tfidf)
                norm = np.linalg.norm(q_dense)
                if norm > 0:
                    q_dense = q_dense / norm
                    sims = np.dot(self.dense_matrix, q_dense.T).flatten()
                    return np.clip(sims, -1.0, 1.0)
                else:
                    return np.zeros(self.dense_matrix.shape[0])
            else:
                sims = cosine_similarity(q_tfidf, self.dense_matrix).flatten()
                return np.clip(sims, 0.0, 1.0)
        except Exception as e:
            logger.warning(f"Dense semantic scoring exception: {e}")
            return np.zeros(self.dense_matrix.shape[0] if hasattr(self.dense_matrix, "shape") else 0)


class VectorIndexService:
    """Manages document chunk embeddings, vector store persistence, and hybrid search."""

    def __init__(self):
        self.store_dir = settings.VECTOR_STORE_DIR
        self.index_file = self.store_dir / "hybrid_index.pkl"
        self.chunks_meta_file = self.store_dir / "chunks_metadata.json"

        self.vectorizer: Optional[TfidfVectorizer] = None
        self.tfidf_matrix = None
        self.bm25_model = BM25Index()
        self.dense_model = DenseSemanticModel()
        self.chunks: List[Dict[str, Any]] = []
        self.load_index()

    def load_index(self):
        """Loads persistent vector index and metadata from disk if available."""
        try:
            if self.index_file.exists() and self.chunks_meta_file.exists():
                with open(self.index_file, "rb") as f:
                    data = pickle.load(f)
                    self.vectorizer = data.get("vectorizer")
                    self.tfidf_matrix = data.get("tfidf_matrix")
                    self.dense_model = data.get("dense_model") or DenseSemanticModel()
                    self.bm25_model = data.get("bm25_model") or BM25Index()

                with open(self.chunks_meta_file, "r", encoding="utf-8") as f:
                    self.chunks = json.load(f)

                # Rebuild if models were not previously saved or lack matrix
                if self.chunks and (self.dense_model.dense_matrix is None or self.bm25_model.doc_count == 0):
                    self._rebuild_index()

                logger.info(f"Loaded {len(self.chunks)} persistent chunks into vector search index.")
            else:
                self.chunks = []
                self.vectorizer = None
                self.tfidf_matrix = None
                self.bm25_model = BM25Index()
                self.dense_model = DenseSemanticModel()
        except Exception as e:
            logger.error(f"Failed to load vector index: {e}. Initializing fresh index.")
            self.chunks = []
            self.vectorizer = None
            self.tfidf_matrix = None
            self.bm25_model = BM25Index()
            self.dense_model = DenseSemanticModel()

    def save_index(self):
        """Persists current vector matrix and chunk metadata to disk."""
        try:
            self.store_dir.mkdir(parents=True, exist_ok=True)
            with open(self.index_file, "wb") as f:
                pickle.dump({
                    "vectorizer": self.vectorizer,
                    "tfidf_matrix": self.tfidf_matrix,
                    "dense_model": self.dense_model,
                    "bm25_model": self.bm25_model
                }, f)

            with open(self.chunks_meta_file, "w", encoding="utf-8") as f:
                json.dump(self.chunks, f, indent=2, default=str)
            logger.info(f"Persisted vector index with {len(self.chunks)} chunks to {self.store_dir}")
        except Exception as e:
            logger.error(f"Failed to save vector index to disk: {e}")

    def sync_with_database(self, db):
        """
        Synchronizes vector index chunks directly with active indexed documents in SQLite.
        Purges any orphaned chunks whose document_id does not exist in the database with status 'indexed'.
        """
        try:
            from backend.app.models.document import DocumentRecord, ChunkRecord
            active_docs = {d.id: d.filename for d in db.query(DocumentRecord).filter(DocumentRecord.status == "indexed").all()}
            if not active_docs:
                self.chunks = []
                self._rebuild_index()
                self.save_index()
                return

            db_chunks = db.query(ChunkRecord).filter(ChunkRecord.document_id.in_(active_docs.keys())).all()
            synced_chunks = []
            for c in db_chunks:
                synced_chunks.append({
                    "chunk_id": c.id,
                    "document_id": c.document_id,
                    "filename": active_docs.get(c.document_id, "unknown"),
                    "chunk_index": c.chunk_index,
                    "page_number": c.page_number,
                    "content": c.content,
                    "token_count": c.token_count
                })

            self.chunks = synced_chunks
            self._rebuild_index()
            self.save_index()
            logger.info(f"Synchronized vector index with active database: {len(self.chunks)} chunks.")
        except Exception as e:
            logger.error(f"Failed to synchronize vector index with database: {e}")

    def add_document_chunks(self, document_id: str, filename: str, chunks_data: List[Dict[str, Any]]):
        """Adds or updates chunks for a document and rebuilds the vector index."""
        self.chunks = [c for c in self.chunks if c.get("document_id") != document_id]

        for c in chunks_data:
            self.chunks.append({
                "chunk_id": c.get("chunk_id", f"{document_id}_{c['chunk_index']}"),
                "document_id": document_id,
                "filename": filename,
                "chunk_index": c["chunk_index"],
                "page_number": c.get("page_number", 1),
                "content": c["content"],
                "token_count": c.get("token_count", len(c["content"].split()))
            })

        self._rebuild_index()
        self.save_index()

    def remove_document_chunks(self, document_id: str):
        """Removes all chunks associated with a deleted document and updates the index."""
        initial_len = len(self.chunks)
        self.chunks = [c for c in self.chunks if c.get("document_id") != document_id]
        if len(self.chunks) != initial_len:
            self._rebuild_index()
            self.save_index()

    def _rebuild_index(self):
        """Rebuilds both the BM25 lexical index and the dense semantic concept vector space."""
        if not self.chunks:
            self.vectorizer = None
            self.tfidf_matrix = None
            self.bm25_model = BM25Index()
            self.dense_model = DenseSemanticModel()
            return

        corpus = [c["content"] for c in self.chunks]
        self.bm25_model.fit(corpus)
        self.dense_model.fit(corpus)
        self.vectorizer = self.dense_model.vectorizer
        self.tfidf_matrix = self.dense_model.dense_matrix

        logger.info(f"Rebuilt BM25 index and Dense Concept Vector Space with {len(self.chunks)} chunks.")

    def _expand_query(self, query: str) -> Tuple[str, List[str]]:
        """Extracts morphological stems and domain synonyms for conceptual semantic matching."""
        tokens = [t.lower().strip(".,;:?!'\"()[]{}") for t in query.split() if t.strip(".,;:?!'\"()[]{}")]
        roots = set()
        for t in tokens:
            if t.endswith("ing") and len(t) > 5:
                roots.add(t[:-3])
            elif t.endswith("ly") and len(t) > 4:
                roots.add(t[:-2])
            elif t.endswith("ies") and len(t) > 4:
                roots.add(t[:-3] + "y")
            elif t.endswith("es") and len(t) > 4:
                roots.add(t[:-2])
            elif t.endswith("s") and not t.endswith("ss") and len(t) > 3:
                roots.add(t[:-1])

        synonyms = set()
        q_lower = query.lower()
        if "telecommut" in q_lower or "work from home" in q_lower or "wfh" in q_lower:
            synonyms.update(["remote", "work"])
        if "healthcare" in q_lower or "medical care" in q_lower or "perks" in q_lower:
            synonyms.update(["health", "insurance", "medical", "benefits"])
        if "container" in q_lower:
            synonyms.update(["docker", "containerization"])
        if "database" in q_lower:
            synonyms.update(["postgresql", "redis"])
        if "protect" in q_lower or "security" in q_lower or "confidential" in q_lower:
            synonyms.update(["encryption", "security", "protect", "tls", "aes"])
        if "network" in q_lower or "transit" in q_lower:
            synonyms.update(["transit", "network", "transmission", "tls"])

        expansion_terms = list(roots.union(synonyms))
        expanded_query = f"{query} {' '.join(expansion_terms)}" if expansion_terms else query
        return expanded_query, expansion_terms

    def semantic_search(
        self,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
        allowed_doc_ids: Optional[Set[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Dense semantic concept search comparing query meaning with document chunks
        in dense concept vector space. Returns cosine similarity.
        """
        if not query or not query.strip() or not self.chunks or self.dense_model.dense_matrix is None:
            return []

        # Conceptual query alignment expands domain synonyms for dense vector projection
        expanded_query, _ = self._expand_query(query)
        sims = self.dense_model.score_query(expanded_query)
        if len(sims) == 0 or np.all(sims <= 0):
            sims = self.dense_model.score_query(query)

        scored = []
        for idx, score in enumerate(sims):
            chunk = self.chunks[idx]
            if document_id and chunk.get("document_id") != document_id:
                continue
            if allowed_doc_ids is not None and chunk.get("document_id") not in allowed_doc_ids:
                continue
            if score > 0.01:
                scored.append({
                    **chunk,
                    "score": round(float(score), 4),
                    "semantic_score": round(float(score), 4),
                    "retrieval_mode": "semantic"
                })

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]

    def keyword_search(
        self,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
        allowed_doc_ids: Optional[Set[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Exact lexical term matching using BM25 ranking, term frequency, document length normalization,
        and exact phrase bonus. Does NOT perform synonym expansion.
        """
        if not query or not query.strip() or not self.chunks:
            return []

        q_clean = query.strip()
        q_tokens = self.bm25_model._tokenize(q_clean)
        if not q_tokens:
            return []

        scored = []
        for idx, chunk in enumerate(self.chunks):
            if document_id and chunk.get("document_id") != document_id:
                continue
            if allowed_doc_ids is not None and chunk.get("document_id") not in allowed_doc_ids:
                continue

            bm25_score, matched_terms = self.bm25_model.score_query(q_clean, idx, chunk["content"])
            if bm25_score > 0.05 and matched_terms:
                max_expected = max(4.0, len(q_tokens) * 2.8)
                norm_score = min(0.9999, bm25_score / max_expected)
                scored.append({
                    **chunk,
                    "score": round(float(norm_score), 4),
                    "keyword_score": round(float(bm25_score), 4),
                    "matched_terms": matched_terms,
                    "retrieval_mode": "keyword"
                })

        scored.sort(key=lambda x: x["keyword_score"], reverse=True)
        return scored[:top_k]

    def hybrid_search(
        self,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
        allowed_doc_ids: Optional[Set[str]] = None,
        semantic_weight: float = 0.5,
        keyword_weight: float = 0.5
    ) -> List[Dict[str, Any]]:
        """
        Hybrid retrieval combining semantic vector similarity and keyword search
        using Reciprocal Rank Fusion (RRF), preserving provenance ranks, and deduplicating passages.
        """
        if not query or not query.strip() or not self.chunks:
            return []

        fetch_k = max(top_k * 3, 10)
        semantic_results = self.semantic_search(
            query, top_k=fetch_k, document_id=document_id, allowed_doc_ids=allowed_doc_ids
        )
        keyword_results = self.keyword_search(
            query, top_k=fetch_k, document_id=document_id, allowed_doc_ids=allowed_doc_ids
        )

        fused: Dict[str, Dict[str, Any]] = {}
        rrf_k = 60

        for rank, res in enumerate(semantic_results):
            cid = res["chunk_id"]
            if cid not in fused:
                fused[cid] = {
                    **res,
                    "semantic_score": res.get("semantic_score", res["score"]),
                    "keyword_score": None,
                    "semantic_rank": rank + 1,
                    "keyword_rank": None,
                    "matched_terms": [],
                    "rrf_raw": 0.0
                }
            fused[cid]["semantic_rank"] = rank + 1
            fused[cid]["semantic_score"] = res.get("semantic_score", res["score"])
            fused[cid]["rrf_raw"] += semantic_weight * (1.0 / (rrf_k + rank + 1))

        for rank, res in enumerate(keyword_results):
            cid = res["chunk_id"]
            if cid not in fused:
                fused[cid] = {
                    **res,
                    "semantic_score": None,
                    "keyword_score": res.get("keyword_score", res["score"]),
                    "semantic_rank": None,
                    "keyword_rank": rank + 1,
                    "matched_terms": res.get("matched_terms", []),
                    "rrf_raw": 0.0
                }
            else:
                fused[cid]["keyword_rank"] = rank + 1
                fused[cid]["keyword_score"] = res.get("keyword_score", res["score"])
                fused[cid]["matched_terms"] = res.get("matched_terms", [])
            fused[cid]["rrf_raw"] += keyword_weight * (1.0 / (rrf_k + rank + 1))

        # Tiebreaker: small bonus for exact query occurrence in chunk text
        q_lower = query.lower().strip("?.,!")
        for item in fused.values():
            if q_lower and q_lower in item["content"].lower():
                item["rrf_raw"] += 0.001

        max_rrf = (semantic_weight + keyword_weight) / (rrf_k + 1)
        final_list = list(fused.values())
        for item in final_list:
            norm_score = min(0.9999, item["rrf_raw"] / max_rrf)
            item["score"] = round(float(norm_score), 4)
            item["retrieval_mode"] = "hybrid_rrf"

        final_list.sort(key=lambda x: x["score"], reverse=True)

        # Deduplicate identical or near-identical passages (> 88% token overlap)
        deduped: List[Dict[str, Any]] = []
        for item in final_list:
            item_words = set(item["content"].lower().split())
            is_duplicate = False
            for kept in deduped:
                kept_words = set(kept["content"].lower().split())
                intersection = len(item_words.intersection(kept_words))
                union = len(item_words.union(kept_words))
                if union > 0 and (intersection / union) > 0.88:
                    is_duplicate = True
                    break
            if not is_duplicate:
                deduped.append(item)
            if len(deduped) >= top_k:
                break

        return deduped

    def get_chunk_count(self) -> int:
        return len(self.chunks)


vector_index_service = VectorIndexService()
