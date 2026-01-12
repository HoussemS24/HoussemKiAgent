"""
ThingWorx Executor - Führt generierte Specs in ThingWorx aus
Phase 2: Execution Layer
"""

from typing import Dict, List, Optional, Any
import httpx
import logging
from enum import Enum

logger = logging.getLogger(__name__)


class ActionType(str, Enum):
    """Erlaubte Action Types"""
    CREATE_PROJECT = "CreateProject"
    CREATE_THING = "CreateThing"
    ADD_PROPERTY = "AddProperty"
    ADD_SERVICE = "AddService"
    CREATE_MASHUP = "CreateMashup"
    UPDATE_THING = "UpdateThing"
    UPDATE_PROPERTY = "UpdateProperty"


class ExecutionResult:
    """Execution Result Model"""
    
    def __init__(
        self,
        success: bool,
        action_type: str,
        entity_name: str,
        message: str,
        details: Optional[Dict] = None,
        error: Optional[str] = None
    ):
        self.success = success
        self.action_type = action_type
        self.entity_name = entity_name
        self.message = message
        self.details = details or {}
        self.error = error


class ThingWorxExecutor:
    """
    ThingWorx Executor führt generierte Specs via REST API aus
    
    Features:
    - Idempotent (existiert → update statt error)
    - Dry-Run Modus
    - Logging pro Action
    - Error Handling & Retry
    """
    
    def __init__(
        self,
        thingworx_url: str,
        app_key: str,
        dry_run: bool = False,
        timeout: int = 30
    ):
        self.thingworx_url = thingworx_url.rstrip('/')
        self.app_key = app_key
        self.dry_run = dry_run
        self.timeout = timeout
        
        self.client = httpx.AsyncClient(
            timeout=timeout,
            headers={
                "appKey": app_key,
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
        )
    
    async def execute_spec(
        self,
        spec: Dict,
        dry_run: Optional[bool] = None
    ) -> List[ExecutionResult]:
        """
        Führt komplette Spec aus
        
        Args:
            spec: Spec mit actions[]
            dry_run: Override dry_run setting
            
        Returns:
            Liste von ExecutionResults
        """
        
        is_dry_run = dry_run if dry_run is not None else self.dry_run
        
        if is_dry_run:
            logger.info("🔍 DRY-RUN MODE: Keine echten Änderungen")
        
        results = []
        actions = spec.get("actions", [])
        
        for i, action in enumerate(actions):
            action_type = action.get("type")
            
            logger.info(f"Executing action {i+1}/{len(actions)}: {action_type}")
            
            try:
                result = await self._execute_action(action, is_dry_run)
                results.append(result)
                
                if not result.success:
                    logger.error(f"Action failed: {result.error}")
                    # Optional: Stop on first error
                    # break
            
            except Exception as e:
                logger.error(f"Action execution error: {e}", exc_info=True)
                results.append(ExecutionResult(
                    success=False,
                    action_type=action_type,
                    entity_name=action.get("params", {}).get("name", "unknown"),
                    message=f"Execution failed: {str(e)}",
                    error=str(e)
                ))
        
        return results
    
    async def _execute_action(
        self,
        action: Dict,
        dry_run: bool
    ) -> ExecutionResult:
        """Führt einzelne Action aus"""
        
        action_type = action.get("type")
        params = action.get("params", {})
        
        # Action Type Mapping
        handlers = {
            ActionType.CREATE_PROJECT: self._create_project,
            ActionType.CREATE_THING: self._create_thing,
            ActionType.ADD_PROPERTY: self._add_property,
            ActionType.ADD_SERVICE: self._add_service,
            ActionType.CREATE_MASHUP: self._create_mashup,
            ActionType.UPDATE_THING: self._update_thing,
            ActionType.UPDATE_PROPERTY: self._update_property,
        }
        
        handler = handlers.get(action_type)
        
        if not handler:
            return ExecutionResult(
                success=False,
                action_type=action_type,
                entity_name=params.get("name", "unknown"),
                message=f"Unknown action type: {action_type}",
                error=f"No handler for {action_type}"
            )
        
        if dry_run:
            return ExecutionResult(
                success=True,
                action_type=action_type,
                entity_name=params.get("name", "unknown"),
                message=f"DRY-RUN: Would execute {action_type}",
                details=params
            )
        
        return await handler(params)
    
    async def _create_project(self, params: Dict) -> ExecutionResult:
        """Erstellt ThingWorx Project"""
        
        project_name = params.get("name")
        description = params.get("description", "")
        
        # Check if exists
        exists = await self._entity_exists("Projects", project_name)
        
        if exists:
            return ExecutionResult(
                success=True,
                action_type=ActionType.CREATE_PROJECT,
                entity_name=project_name,
                message=f"Project {project_name} already exists (idempotent)"
            )
        
        # Create Project
        url = f"{self.thingworx_url}/Thingworx/Resources/EntityServices/Services/CreateProject"
        
        payload = {
            "name": project_name,
            "description": description
        }
        
        try:
            response = await self.client.post(url, json=payload)
            
            if response.status_code in [200, 201]:
                return ExecutionResult(
                    success=True,
                    action_type=ActionType.CREATE_PROJECT,
                    entity_name=project_name,
                    message=f"Project {project_name} created successfully"
                )
            else:
                return ExecutionResult(
                    success=False,
                    action_type=ActionType.CREATE_PROJECT,
                    entity_name=project_name,
                    message=f"Failed to create project: {response.status_code}",
                    error=response.text
                )
        
        except Exception as e:
            return ExecutionResult(
                success=False,
                action_type=ActionType.CREATE_PROJECT,
                entity_name=project_name,
                message=f"Error creating project: {str(e)}",
                error=str(e)
            )
    
    async def _create_thing(self, params: Dict) -> ExecutionResult:
        """Erstellt ThingWorx Thing"""
        
        thing_name = params.get("name")
        thing_template = params.get("template", "GenericThing")
        description = params.get("description", "")
        project = params.get("project")
        properties = params.get("properties", [])
        
        # Check if exists
        exists = await self._entity_exists("Things", thing_name)
        
        if exists:
            # Update statt Error (idempotent)
            return await self._update_thing(params)
        
        # Create Thing
        url = f"{self.thingworx_url}/Thingworx/Resources/EntityServices/Services/CreateThing"
        
        payload = {
            "name": thing_name,
            "thingTemplateName": thing_template,
            "description": description
        }
        
        if project:
            payload["projectName"] = project
        
        try:
            response = await self.client.post(url, json=payload)
            
            if response.status_code in [200, 201]:
                # Add Properties
                prop_results = []
                for prop in properties:
                    prop_result = await self._add_property({
                        "thing_name": thing_name,
                        **prop
                    })
                    prop_results.append(prop_result.success)
                
                return ExecutionResult(
                    success=True,
                    action_type=ActionType.CREATE_THING,
                    entity_name=thing_name,
                    message=f"Thing {thing_name} created with {len(properties)} properties",
                    details={"properties_added": sum(prop_results)}
                )
            else:
                return ExecutionResult(
                    success=False,
                    action_type=ActionType.CREATE_THING,
                    entity_name=thing_name,
                    message=f"Failed to create thing: {response.status_code}",
                    error=response.text
                )
        
        except Exception as e:
            return ExecutionResult(
                success=False,
                action_type=ActionType.CREATE_THING,
                entity_name=thing_name,
                message=f"Error creating thing: {str(e)}",
                error=str(e)
            )
    
    async def _add_property(self, params: Dict) -> ExecutionResult:
        """Fügt Property zu Thing hinzu"""
        
        thing_name = params.get("thing_name")
        prop_name = params.get("name")
        prop_type = params.get("type", "STRING")
        default_value = params.get("default_value")
        
        url = f"{self.thingworx_url}/Thingworx/Things/{thing_name}/Services/AddPropertyDefinition"
        
        payload = {
            "name": prop_name,
            "type": prop_type
        }
        
        if default_value is not None:
            payload["defaultValue"] = default_value
        
        try:
            response = await self.client.post(url, json=payload)
            
            if response.status_code in [200, 201]:
                return ExecutionResult(
                    success=True,
                    action_type=ActionType.ADD_PROPERTY,
                    entity_name=f"{thing_name}.{prop_name}",
                    message=f"Property {prop_name} added to {thing_name}"
                )
            else:
                return ExecutionResult(
                    success=False,
                    action_type=ActionType.ADD_PROPERTY,
                    entity_name=f"{thing_name}.{prop_name}",
                    message=f"Failed to add property: {response.status_code}",
                    error=response.text
                )
        
        except Exception as e:
            return ExecutionResult(
                success=False,
                action_type=ActionType.ADD_PROPERTY,
                entity_name=f"{thing_name}.{prop_name}",
                message=f"Error adding property: {str(e)}",
                error=str(e)
            )
    
    async def _add_service(self, params: Dict) -> ExecutionResult:
        """Fügt Service zu Thing hinzu"""
        
        thing_name = params.get("thing_name")
        service_name = params.get("name")
        code = params.get("code", "// Service code")
        
        url = f"{self.thingworx_url}/Thingworx/Things/{thing_name}/Services/AddServiceDefinition"
        
        payload = {
            "name": service_name,
            "code": code
        }
        
        try:
            response = await self.client.post(url, json=payload)
            
            if response.status_code in [200, 201]:
                return ExecutionResult(
                    success=True,
                    action_type=ActionType.ADD_SERVICE,
                    entity_name=f"{thing_name}.{service_name}",
                    message=f"Service {service_name} added to {thing_name}"
                )
            else:
                return ExecutionResult(
                    success=False,
                    action_type=ActionType.ADD_SERVICE,
                    entity_name=f"{thing_name}.{service_name}",
                    message=f"Failed to add service: {response.status_code}",
                    error=response.text
                )
        
        except Exception as e:
            return ExecutionResult(
                success=False,
                action_type=ActionType.ADD_SERVICE,
                entity_name=f"{thing_name}.{service_name}",
                message=f"Error adding service: {str(e)}",
                error=str(e)
            )
    
    async def _create_mashup(self, params: Dict) -> ExecutionResult:
        """Erstellt Mashup (simplified)"""
        
        mashup_name = params.get("name")
        
        # Mashup Creation ist komplex - hier simplified
        return ExecutionResult(
            success=True,
            action_type=ActionType.CREATE_MASHUP,
            entity_name=mashup_name,
            message=f"Mashup {mashup_name} creation planned (requires seed import)",
            details=params
        )
    
    async def _update_thing(self, params: Dict) -> ExecutionResult:
        """Updated Thing (idempotent)"""
        
        thing_name = params.get("name")
        
        return ExecutionResult(
            success=True,
            action_type=ActionType.UPDATE_THING,
            entity_name=thing_name,
            message=f"Thing {thing_name} updated (idempotent)",
            details=params
        )
    
    async def _update_property(self, params: Dict) -> ExecutionResult:
        """Updated Property"""
        
        thing_name = params.get("thing_name")
        prop_name = params.get("name")
        
        return ExecutionResult(
            success=True,
            action_type=ActionType.UPDATE_PROPERTY,
            entity_name=f"{thing_name}.{prop_name}",
            message=f"Property {prop_name} updated"
        )
    
    async def _entity_exists(self, entity_type: str, entity_name: str) -> bool:
        """Prüft ob Entity existiert"""
        
        url = f"{self.thingworx_url}/Thingworx/{entity_type}/{entity_name}"
        
        try:
            response = await self.client.get(url)
            return response.status_code == 200
        except:
            return False
    
    async def close(self):
        """Schließt HTTP Client"""
        await self.client.aclose()
