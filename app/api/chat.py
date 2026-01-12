"""
Chat API Endpoint
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, List, Dict
import logging

from app.core.router import IntentRouter
from app.core.retriever import HybridRetriever
from app.core.context_builder import ContextPackBuilder
from app.core.llm_adapter import OllamaAdapter

logger = logging.getLogger(__name__)

router = APIRouter()


class ChatRequest(BaseModel):
    """Chat Request Model"""
    message: str
    tenant_id: Optional[str] = None
    conversation_id: Optional[str] = None


class ChatResponse(BaseModel):
    """Chat Response Model"""
    response: str
    intent: str
    rag_used: bool
    questions: List[str] = []
    spec: Optional[Dict] = None
    sources: List[Dict] = []
    usage: Dict = {}


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Chat Endpoint - End-to-End Flow
    
    Flow:
    1. Router → Intent + RAG Decision
    2. (optional) Retriever → Chunks
    3. Context Pack Builder → Context
    4. LLM Adapter → Response
    """
    
    try:
        logger.info(f"Chat request: message='{request.message[:50]}...', tenant={request.tenant_id}")
        
        # 1. Router
        intent_router = IntentRouter()
        router_output = intent_router.route(
            message=request.message,
            tenant_id=request.tenant_id
        )
        
        logger.info(f"Intent: {router_output.intent.value}, RAG needed: {router_output.rag_needed}")
        
        # 2. RAG (falls benötigt)
        context = ""
        sources = []
        
        if router_output.rag_needed:
            # Embedding für Query
            llm_adapter = OllamaAdapter()
            query_embedding = await llm_adapter.embed(request.message)
            
            if not query_embedding:
                logger.warning("Embedding failed, continuing without RAG")
            else:
                # Retrieval (Mock - echte DB-Connection fehlt noch)
                # retriever = HybridRetriever(db_session)
                # chunks = await retriever.retrieve(
                #     query=request.message,
                #     query_embedding=query_embedding,
                #     filters=router_output.retrieval_filters
                # )
                
                # Mock Chunks für Demo
                chunks = []
                
                # Context Pack Builder
                context_builder = ContextPackBuilder()
                context = context_builder.build(
                    chunks=chunks,
                    intent=router_output.intent.value,
                    include_troubleshooting=(
                        router_output.intent.value == "troubleshooting"
                    )
                )
                
                sources = [
                    {
                        "chunk_id": c.get("chunk_id"),
                        "artifact_type": c.get("artifact_type"),
                        "score": c.get("final_score")
                    }
                    for c in chunks[:5]
                ]
        
        # 3. LLM Generation
        llm_adapter = OllamaAdapter()
        
        system_prompt = f"""Du bist ein KI-Agent für ThingWorx Entwicklung.

Intent: {router_output.intent.value}

Aufgabe:
- Beantworte die Frage des Users präzise
- Nutze den bereitgestellten Context
- Wenn Informationen fehlen, stelle gezielte Rückfragen
- Generiere bei Build-Anfragen eine strukturierte Spec (JSON)

{context}
"""
        
        # Strukturierte Output für Build-Intents
        if router_output.intent.value.startswith("build_"):
            output_schema = {
                "questions": ["list of clarifying questions"],
                "spec": {
                    "actions": [
                        {
                            "type": "CreateThing | AddProperty | AddService | CreateMashup",
                            "params": {}
                        }
                    ]
                },
                "explanation": "explanation of the spec"
            }
            
            result = await llm_adapter.generate_structured(
                prompt=request.message,
                system_prompt=system_prompt,
                output_schema=output_schema
            )
            
            data = result.get("data", {})
            
            return ChatResponse(
                response=data.get("explanation", ""),
                intent=router_output.intent.value,
                rag_used=router_output.rag_needed,
                questions=data.get("questions", []),
                spec=data.get("spec"),
                sources=sources,
                usage=result.get("usage", {})
            )
        
        else:
            # Normale Text-Antwort
            result = await llm_adapter.generate(
                prompt=request.message,
                system_prompt=system_prompt
            )
            
            return ChatResponse(
                response=result.get("response", ""),
                intent=router_output.intent.value,
                rag_used=router_output.rag_needed,
                sources=sources,
                usage=result.get("usage", {})
            )
    
    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def chat_health():
    """Chat Health Check"""
    return {"status": "healthy", "service": "chat"}
