"""
Machine Learning Core Service for Enterprise Knowledge Navigator.
Implements modern neural NLP and unsupervised Machine Learning:
- Dense Semantic Embeddings (Sentence Transformers: all-MiniLM-L6-v2)
- Euclidean L2 Distance Ranking (FAISS-compatible L2 geometry)
- Unsupervised Neural Embedding Clustering (scikit-learn KMeans)
"""

from typing import List, Dict, Any
import math
import numpy as np
from sklearn.cluster import KMeans

from backend.app.core.logging import logger
from backend.app.services.vector_index import vector_index_service


class MachineLearningEngine:
    """Core ML service performing Sentence Transformer embeddings, L2 distance scoring, and clustering."""

    def __init__(self):
        logger.info("MachineLearningEngine initialized with Sentence Transformer embeddings & Euclidean L2 geometry.")

    def compute_similarity(self, query: str, documents: List[str]) -> List[Dict[str, Any]]:
        """
        Computes Euclidean (L2) distance and bounded relevance score between a query
        and candidate documents using pretrained Sentence Transformer embeddings.
        """
        if not documents:
            return []

        model = vector_index_service.get_embedding_model()
        q_vec = model.encode([query], convert_to_numpy=True, normalize_embeddings=False)[0].astype(np.float32)
        doc_vecs = model.encode(documents, convert_to_numpy=True, normalize_embeddings=False).astype(np.float32)

        results = []
        for idx, (doc, d_vec) in enumerate(zip(documents, doc_vecs)):
            l2_sq = float(np.sum((q_vec - d_vec) ** 2))
            euclidean_dist = math.sqrt(max(0.0, l2_sq))
            relevance_score = round(1.0 / (1.0 + euclidean_dist), 4)
            results.append({
                "document_index": idx,
                "text": doc,
                "similarity_score": relevance_score,
                "l2_distance": round(l2_sq, 4),
            })

        # Rank documents by smallest Euclidean L2 distance (highest bounded score)
        results.sort(key=lambda x: x["l2_distance"])
        return results

    def cluster_documents(self, documents: List[str], num_clusters: int = 2) -> Dict[str, Any]:
        """
        Groups document texts using scikit-learn KMeans unsupervised clustering
        over Sentence Transformer dense embeddings and extracts representative topic keywords.
        """
        if len(documents) < num_clusters:
            num_clusters = max(1, len(documents))

        model = vector_index_service.get_embedding_model()
        doc_vecs = model.encode(documents, convert_to_numpy=True, normalize_embeddings=False).astype(np.float32)

        kmeans = KMeans(n_clusters=num_clusters, random_state=42, n_init="auto")
        kmeans.fit(doc_vecs)
        labels = kmeans.labels_.tolist()

        clusters_info = []
        stop_words = {"the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "into", "must", "use"}

        for i in range(num_clusters):
            cluster_members = [
                {"index": idx, "text": documents[idx]}
                for idx, cluster_id in enumerate(labels)
                if cluster_id == i
            ]
            # Derive representative descriptive terms directly from member texts
            freq: Dict[str, int] = {}
            for m in cluster_members:
                for tok in m["text"].lower().split():
                    cleaned = "".join(ch for ch in tok if ch.isalnum() or ch == "-")
                    if len(cleaned) >= 3 and cleaned not in stop_words:
                        freq[cleaned] = freq.get(cleaned, 0) + 1
            top_keywords = [w for w, _ in sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:4]]

            clusters_info.append({
                "cluster_id": i,
                "top_keywords": top_keywords,
                "member_count": len(cluster_members),
                "documents": cluster_members
            })

        return {
            "algorithm": "K-Means on Sentence Transformer Embeddings",
            "clusters_count": num_clusters,
            "clusters": clusters_info
        }


ml_engine = MachineLearningEngine()
