"""
Execute API Endpoint - Führt Specs in ThingWorx aus
Phase 2: Execution Layer
"""

from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel
from typing import Optional, List, Dict
import logging

from app.core.executor import ThingWorxExecutor, ExecutionResult
from app.core.validator import SpecValidator

logger = logging.getLogger(__name__)

router = APIRouter()


class ExecuteRequest(BaseModel):
    """Execute Request Model"""
    spec: Dict
    thingworx_url: str
    dry_run: bool = True  # Default: Dry-Run
    validate: bool = True  # Default: Validieren


class ExecuteResponse(BaseModel):
    """Execute Response Model"""
    success: bool
    dry_run: bool
    validation_passed: bool
    validation_errors: List[str] = []
    results: List[Dict]
    summary: Dict


@router.post("/", response_model=ExecuteResponse)
async def execute_spec(
    request: ExecuteRequest,
    app_key: Optional[str] = Header(None, alias="X-ThingWorx-AppKey")
):
    """
    Führt Spec in ThingWorx aus
    
    Headers:
        X-ThingWorx-AppKey: ThingWorx Application Key
    
    Body:
        spec: Generierte Spec
        thingworx_url: ThingWorx URL (z.B. http://localhost:8080)
        dry_run: Nur simulieren (default: true)
        validate: Spec validieren (default: true)
    
    Returns:
        Execution Results
    """
    
    try:
        logger.info(f"Execute request: dry_run={request.dry_run}, validate={request.validate}")
        
        # 1. Validation (optional)
        validation_passed = True
        validation_errors = []
        
        if request.validate:
            validator = SpecValidator()
            is_valid, errors = validator.validate(request.spec)
            
            validation_passed = is_valid
            validation_errors = [
                f"[{e.field}] {e.message} ({e.severity})"
                for e in errors
            ]
            
            if not is_valid:
                logger.warning(f"Validation failed: {len(errors)} errors")
                
                # Bei Errors: Nicht ausführen
                return ExecuteResponse(
                    success=False,
                    dry_run=request.dry_run,
                    validation_passed=False,
                    validation_errors=validation_errors,
                    results=[],
                    summary={
                        "total_actions": len(request.spec.get("actions", [])),
                        "executed": 0,
                        "succeeded": 0,
                        "failed": 0
                    }
                )
        
        # 2. AppKey Check
        if not app_key and not request.dry_run:
            raise HTTPException(
                status_code=401,
                detail="X-ThingWorx-AppKey header required for non-dry-run execution"
            )
        
        # 3. Execution
        executor = ThingWorxExecutor(
            thingworx_url=request.thingworx_url,
            app_key=app_key or "dummy-key-for-dry-run",
            dry_run=request.dry_run
        )
        
        try:
            results = await executor.execute_spec(request.spec)
        finally:
            await executor.close()
        
        # 4. Summary
        succeeded = sum(1 for r in results if r.success)
        failed = sum(1 for r in results if not r.success)
        
        summary = {
            "total_actions": len(request.spec.get("actions", [])),
            "executed": len(results),
            "succeeded": succeeded,
            "failed": failed
        }
        
        # 5. Response
        return ExecuteResponse(
            success=(failed == 0),
            dry_run=request.dry_run,
            validation_passed=validation_passed,
            validation_errors=validation_errors,
            results=[
                {
                    "success": r.success,
                    "action_type": r.action_type,
                    "entity_name": r.entity_name,
                    "message": r.message,
                    "details": r.details,
                    "error": r.error
                }
                for r in results
            ],
            summary=summary
        )
    
    except Exception as e:
        logger.error(f"Execute error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/validate")
async def validate_spec(spec: Dict):
    """
    Validiert Spec ohne Execution
    
    Body:
        spec: Spec Dictionary
    
    Returns:
        Validation Result
    """
    
    try:
        validator = SpecValidator()
        is_valid, errors = validator.validate(spec)
        
        return {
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
    
    except Exception as e:
        logger.error(f"Validate error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def execute_health():
    """Execute Health Check"""
    return {"status": "healthy", "service": "execute"}
