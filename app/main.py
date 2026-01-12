"""
HoussemKiAgent - KI-Agent für ThingWorx
Hauptanwendung mit FastAPI
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
from typing import AsyncGenerator

from app.api import chat, rag, admin, execute, chat_v2, admin_v2
from app.core.config import settings
from app.db.postgres import init_db, close_db

# Logging Setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """Lifecycle Management für FastAPI"""
    logger.info("🚀 HoussemKiAgent startet...")
    
    # Datenbank initialisieren
    await init_db()
    logger.info("✅ Datenbank verbunden")
    
    # Ollama Connection prüfen
    try:
        from app.core.llm_adapter import OllamaAdapter
        adapter = OllamaAdapter()
        await adapter.health_check()
        logger.info("✅ Ollama verbunden")
    except Exception as e:
        logger.warning(f"⚠️ Ollama nicht erreichbar: {e}")
    
    yield
    
    # Cleanup
    logger.info("🛑 HoussemKiAgent wird heruntergefahren...")
    await close_db()


# FastAPI App
app = FastAPI(
    title="HoussemKiAgent",
    description="KI-Agent für ThingWorx mit RAG System (Ollama lokal)",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health Check
@app.get("/health")
async def health_check():
    """Health Check Endpoint"""
    return {
        "status": "healthy",
        "service": "HoussemKiAgent",
        "version": "1.0.0"
    }


# API Routers
app.include_router(chat.router, prefix="/api/v1/chat", tags=["Chat"])
app.include_router(rag.router, prefix="/api/v1/rag", tags=["RAG"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["Admin"])
app.include_router(execute.router, prefix="/api/v1/execute", tags=["Execute"])
app.include_router(chat_v2.router, prefix="/api/v2/chat", tags=["Chat V2"])
app.include_router(admin_v2.router, prefix="/api/v2/admin", tags=["Admin V2"])


# Error Handler
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc)
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
