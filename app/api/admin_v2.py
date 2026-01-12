"""
Enhanced Admin API mit Usage Reporting und KB Management
Phase 2: Admin Features
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


class UsageReportRequest(BaseModel):
    """Usage Report Request"""
    tenant_id: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    group_by: str = "day"  # day | week | month


class UsageReportResponse(BaseModel):
    """Usage Report Response"""
    tenant_id: Optional[str]
    period: Dict
    total_requests: int
    total_tokens: int
    total_embeddings: int
    breakdown: List[Dict]
    top_intents: List[Dict]
    top_users: List[Dict]


@router.post("/usage/report", response_model=UsageReportResponse)
async def get_usage_report(request: UsageReportRequest):
    """
    Usage Report für Tenant
    
    Returns:
        - Total Requests
        - Total Tokens (Prompt + Completion)
        - Total Embeddings
        - Breakdown by day/week/month
        - Top Intents
        - Top Users
    """
    
    try:
        # Default: Letzte 30 Tage
        end_date = request.end_date or datetime.now()
        start_date = request.start_date or (end_date - timedelta(days=30))
        
        logger.info(f"Usage report: tenant={request.tenant_id}, period={start_date} to {end_date}")
        
        # TODO: Query DB für Usage Stats
        # SELECT COUNT(*), SUM(total_tokens), SUM(embedding_tokens)
        # FROM request_logs
        # WHERE tenant_id = ? AND created_at BETWEEN ? AND ?
        
        # Mock Data
        return UsageReportResponse(
            tenant_id=request.tenant_id,
            period={
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            },
            total_requests=0,
            total_tokens=0,
            total_embeddings=0,
            breakdown=[],
            top_intents=[],
            top_users=[]
        )
    
    except Exception as e:
        logger.error(f"Usage report error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/usage/summary")
async def get_usage_summary(tenant_id: Optional[str] = None):
    """
    Usage Summary (Quick Stats)
    
    Returns:
        - Today's requests
        - This week's requests
        - This month's requests
        - Total tokens used
    """
    
    try:
        # TODO: Query DB
        
        return {
            "tenant_id": tenant_id,
            "today": {
                "requests": 0,
                "tokens": 0
            },
            "this_week": {
                "requests": 0,
                "tokens": 0
            },
            "this_month": {
                "requests": 0,
                "tokens": 0
            },
            "all_time": {
                "requests": 0,
                "tokens": 0
            }
        }
    
    except Exception as e:
        logger.error(f"Usage summary error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/kb/stats")
async def get_kb_stats(tenant_id: Optional[str] = None):
    """
    Knowledge Base Statistics
    
    Returns:
        - Total Chunks
        - Chunks by Artifact Type
        - Chunks by Source Type
        - Latest Ingestion
    """
    
    try:
        # TODO: Query DB
        # SELECT COUNT(*), artifact_type FROM chunks
        # WHERE tenant_id = ? OR visibility = 'public'
        # GROUP BY artifact_type
        
        return {
            "tenant_id": tenant_id,
            "total_chunks": 0,
            "by_artifact_type": {},
            "by_source_type": {},
            "by_visibility": {
                "public": 0,
                "tenant-private": 0
            },
            "latest_ingestion": None
        }
    
    except Exception as e:
        logger.error(f"KB stats error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/kb/chunks")
async def delete_chunks(
    tenant_id: str,
    source_type: Optional[str] = None,
    confirm: bool = False
):
    """
    Löscht Chunks aus Knowledge Base
    
    Params:
        tenant_id: Tenant ID (required)
        source_type: Optional filter by source type
        confirm: Must be true to actually delete
    
    Returns:
        Deleted count
    """
    
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Must set confirm=true to delete chunks"
        )
    
    try:
        logger.warning(f"Deleting chunks: tenant={tenant_id}, source_type={source_type}")
        
        # TODO: DELETE FROM chunks WHERE tenant_id = ? AND ...
        
        return {
            "deleted": 0,
            "tenant_id": tenant_id,
            "source_type": source_type
        }
    
    except Exception as e:
        logger.error(f"Delete chunks error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/system/health")
async def get_system_health():
    """
    System Health Check
    
    Returns:
        - Database status
        - Ollama status
        - Disk usage
        - Memory usage
    """
    
    try:
        # TODO: Check DB connection
        db_healthy = True
        
        # TODO: Check Ollama
        from app.core.llm_adapter import OllamaAdapter
        adapter = OllamaAdapter()
        ollama_healthy = await adapter.health_check()
        await adapter.close()
        
        return {
            "status": "healthy" if (db_healthy and ollama_healthy) else "degraded",
            "components": {
                "database": "healthy" if db_healthy else "unhealthy",
                "ollama": "healthy" if ollama_healthy else "unhealthy"
            },
            "timestamp": datetime.now().isoformat()
        }
    
    except Exception as e:
        logger.error(f"System health error: {e}", exc_info=True)
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


@router.get("/debug/retrieval")
async def debug_retrieval(
    query: str,
    tenant_id: Optional[str] = None,
    top_k: int = 10
):
    """
    Debug Retrieval
    
    Returns:
        - Retrieved chunks
        - Scores
        - Filters applied
        - Latency
    """
    
    try:
        import time
        start = time.time()
        
        # TODO: Actual retrieval
        from app.core.llm_adapter import OllamaAdapter
        adapter = OllamaAdapter()
        embedding = await adapter.embed(query)
        await adapter.close()
        
        latency_ms = int((time.time() - start) * 1000)
        
        return {
            "query": query,
            "tenant_id": tenant_id,
            "top_k": top_k,
            "chunks": [],
            "latency_ms": latency_ms,
            "embedding_dim": len(embedding) if embedding else 0
        }
    
    except Exception as e:
        logger.error(f"Debug retrieval error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def admin_v2_health():
    """Admin V2 Health Check"""
    return {"status": "healthy", "service": "admin_v2"}
