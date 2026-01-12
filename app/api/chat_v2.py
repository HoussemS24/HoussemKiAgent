"""
Enhanced Chat API mit Validation und optionaler Execution
Phase 2: End-to-End Flow
"""

from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel
from typing import Optional, List, Dict
import logging

from app.core.router import IntentRouter
from app.core.retriever import HybridRetriever
from app.core.context_builder import ContextPackBuilder
from app.core.llm_adapter import OllamaAdapter
from app.core.validator import SpecValidator
from app.core.executor import ThingWorxExecutor

logger = logging.getLogger(__name__)

router = APIRouter()


class ChatV2Request(BaseModel):
    """Enhanced Chat Request Model"""
    message: str
    tenant_id: Optional[str] = None
    conversation_id: Optional[str] = None
    
    # Phase 2 Features
    validate_spec: bool = True
    execute_spec: bool = False
    dry_run: bool = True
    thingworx_url: Optional[str] = None


class ChatV2Response(BaseModel):
    """Enhanced Chat Response Model"""
    response: str
    intent: str
    rag_used: bool
    questions: List[str] = []
    spec: Optional[Dict] = None
    sources: List[Dict] = []
    usage: Dict = {}
    
    # Phase 2 Features
    validation: Optional[Dict] = None
    execution: Optional[Dict] = None


@router.post("/", response_model=ChatV2Response)
async def chat_v2(
    request: ChatV2Request,
    app_key: Optional[str] = Header(None, alias="X-ThingWorx-AppKey")
):
    """
    Enhanced Chat Endpoint mit Validation und Execution
    
    Flow:
    1. Router → Intent + RAG Decision
    2. (optional) Retriever → Chunks
    3. Context Pack Builder → Context
    4. LLM Adapter → Response + Spec
    5. (optional) Validator → Validate Spec
    6. (optional) Executor → Execute Spec
    """
    
    try:
        logger.info(f"Chat V2 request: message='{request.message[:50]}...', execute={request.execute_spec}")
        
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
            llm_adapter = OllamaAdapter()
            query_embedding = await llm_adapter.embed(request.message)
            
            if query_embedding:
                # Mock Chunks (echte DB-Connection in Production)
                chunks = []
                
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
- Halte dich an Guardrails: Nur Create/Update, kein Delete

{context}
"""
        
        # Strukturierte Output für Build-Intents
        spec = None
        validation_result = None
        execution_result = None
        
        if router_output.intent.value.startswith("build_"):
            output_schema = {
                "questions": ["list of clarifying questions if needed"],
                "spec": {
                    "actions": [
                        {
                            "type": "CreateThing | AddProperty | AddService | CreateMashup",
                            "params": {"name": "...", "...": "..."}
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
            spec = data.get("spec")
            
            # 4. Validation (optional)
            if spec and request.validate_spec:
                validator = SpecValidator()
                is_valid, errors = validator.validate(spec)
                
                validation_result = {
                    "valid": is_valid,
                    "errors": [
                        {
                            "field": e.field,
                            "message": e.message,
                            "severity": e.severity
                        }
                        for e in errors
                    ],
                    "formatted": validator.format_errors(errors)
                }
                
                logger.info(f"Validation: valid={is_valid}, errors={len(errors)}")
            
            # 5. Execution (optional)
            if spec and request.execute_spec and request.thingworx_url:
                if not app_key and not request.dry_run:
                    raise HTTPException(
                        status_code=401,
                        detail="X-ThingWorx-AppKey required for execution"
                    )
                
                executor = ThingWorxExecutor(
                    thingworx_url=request.thingworx_url,
                    app_key=app_key or "dummy-key",
                    dry_run=request.dry_run
                )
                
                try:
                    exec_results = await executor.execute_spec(spec)
                    
                    execution_result = {
                        "dry_run": request.dry_run,
                        "results": [
                            {
                                "success": r.success,
                                "action_type": r.action_type,
                                "entity_name": r.entity_name,
                                "message": r.message,
                                "error": r.error
                            }
                            for r in exec_results
                        ],
                        "summary": {
                            "total": len(exec_results),
                            "succeeded": sum(1 for r in exec_results if r.success),
                            "failed": sum(1 for r in exec_results if not r.success)
                        }
                    }
                    
                    logger.info(f"Execution: {execution_result['summary']}")
                
                finally:
                    await executor.close()
            
            return ChatV2Response(
                response=data.get("explanation", ""),
                intent=router_output.intent.value,
                rag_used=router_output.rag_needed,
                questions=data.get("questions", []),
                spec=spec,
                sources=sources,
                usage=result.get("usage", {}),
                validation=validation_result,
                execution=execution_result
            )
        
        else:
            # Normale Text-Antwort
            result = await llm_adapter.generate(
                prompt=request.message,
                system_prompt=system_prompt
            )
            
            return ChatV2Response(
                response=result.get("response", ""),
                intent=router_output.intent.value,
                rag_used=router_output.rag_needed,
                sources=sources,
                usage=result.get("usage", {})
            )
    
    except Exception as e:
        logger.error(f"Chat V2 error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def chat_v2_health():
    """Chat V2 Health Check"""
    return {"status": "healthy", "service": "chat_v2"}
