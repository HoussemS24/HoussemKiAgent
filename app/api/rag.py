"""
RAG API Endpoints
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict
import logging

from app.core.llm_adapter import OllamaAdapter

logger = logging.getLogger(__name__)

router = APIRouter()


class RetrieveRequest(BaseModel):
    """Retrieve Request Model"""
    query: str
    tenant_id: Optional[str] = None
    filters: Optional[Dict] = None
    top_k: int = 10


class RetrieveResponse(BaseModel):
    """Retrieve Response Model"""
    chunks: List[Dict]
    query: str
    count: int


@router.post("/retrieve", response_model=RetrieveResponse)
async def retrieve(request: RetrieveRequest):
    """
    RAG Retrieval Endpoint (Debug-first)
    
    Returns:
        Top chunks mit scores + metadata
    """
    
    try:
        logger.info(f"Retrieve: query='{request.query[:50]}...', tenant={request.tenant_id}")
        
        # Embedding
        llm_adapter = OllamaAdapter()
        query_embedding = await llm_adapter.embed(request.query)
        
        if not query_embedding:
            raise HTTPException(status_code=500, detail="Embedding generation failed")
        
        # Retrieval (Mock - echte DB-Connection fehlt noch)
        # retriever = HybridRetriever(db_session)
        # chunks = await retriever.retrieve(
        #     query=request.query,
        #     query_embedding=query_embedding,
        #     filters=request.filters,
        #     top_k=request.top_k
        # )
        
        # Mock Chunks für Demo
        chunks = [
            {
                "chunk_id": "demo_chunk_1",
                "content": "Example ThingWorx Service Pattern...",
                "artifact_type": "SERVICE_PATTERN",
                "entity_name": "CreateInfoTable",
                "final_score": 0.85,
                "vector_score": 0.80,
                "keyword_score": 0.95
            }
        ]
        
        return RetrieveResponse(
            chunks=chunks,
            query=request.query,
            count=len(chunks)
        )
    
    except Exception as e:
        logger.error(f"Retrieve error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/embed")
async def embed_text(text: str):
    """
    Embedding Endpoint
    
    Returns:
        Embedding vector
    """
    
    try:
        llm_adapter = OllamaAdapter()
        embedding = await llm_adapter.embed(text)
        
        return {
            "embedding": embedding,
            "dimension": len(embedding),
            "model": llm_adapter.embedding_model
        }
    
    except Exception as e:
        logger.error(f"Embed error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def rag_health():
    """RAG Health Check"""
    
    # Ollama Check
    llm_adapter = OllamaAdapter()
    ollama_healthy = await llm_adapter.health_check()
    
    return {
        "status": "healthy" if ollama_healthy else "degraded",
        "ollama": ollama_healthy
    }
