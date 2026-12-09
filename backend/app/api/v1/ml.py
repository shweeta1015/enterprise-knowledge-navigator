"""
API Endpoints for Machine Learning Services.
Provides endpoints for Sentence Transformer L2 Distance Ranking and K-Means Clustering.
"""

from fastapi import APIRouter, HTTPException, status
from backend.app.services.ml_engine import ml_engine
from backend.app.schemas.ml import (
    SimilarityRequest,
    SimilarityResponse,
    ClusterRequest,
    ClusterResponse
)
from backend.app.core.logging import logger

router = APIRouter()


@router.post("/similarity", response_model=SimilarityResponse, summary="Compute Sentence Transformer L2 Distance Ranking")
def compute_text_similarity(payload: SimilarityRequest):
    """
    Computes semantic relevance scores and Euclidean (L2) distances using
    Sentence Transformer dense embeddings (all-MiniLM-L6-v2).
    """
    try:
        ranked_results = ml_engine.compute_similarity(payload.query, payload.documents)
        return SimilarityResponse(
            query=payload.query,
            total_evaluated=len(payload.documents),
            results=ranked_results
        )
    except Exception as e:
        logger.error(f"Error computing neural L2 similarity: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Sentence Transformer L2 ranking failed: {str(e)}"
        )


@router.post("/cluster", response_model=ClusterResponse, summary="Perform Unsupervised Neural Embedding K-Means Clustering")
def perform_clustering(payload: ClusterRequest):
    """
    Performs unsupervised K-Means clustering over Sentence Transformer embeddings.
    Returns cluster groups and representative terms.
    """
    try:
        cluster_data = ml_engine.cluster_documents(payload.documents, payload.num_clusters)
        return ClusterResponse(**cluster_data)
    except Exception as e:
        logger.error(f"Error executing K-Means clustering: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"K-Means clustering failed: {str(e)}"
        )
