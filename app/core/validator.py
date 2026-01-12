"""
Spec Validator - Validiert generierte Specs vor Execution
Phase 2: Guardrails & Safety
"""

from typing import Dict, List, Optional, Tuple
import re
import logging

logger = logging.getLogger(__name__)


class ValidationError:
    """Validation Error Model"""
    
    def __init__(self, field: str, message: str, severity: str = "error"):
        self.field = field
        self.message = message
        self.severity = severity  # error | warning


class SpecValidator:
    """
    Spec Validator prüft generierte Specs
    
    Prüfungen:
    - JSON Schema Validation
    - Guardrails (kein Delete, etc.)
    - Naming Standards
    - Permission Checks
    - Action Allowlist
    """
    
    # Erlaubte Actions
    ALLOWED_ACTIONS = [
        "CreateProject",
        "CreateThing",
        "AddProperty",
        "AddService",
        "CreateMashup",
        "UpdateThing",
        "UpdateProperty"
    ]
    
    # Verbotene Actions
    FORBIDDEN_ACTIONS = [
        "DeleteThing",
        "DeleteProperty",
        "DeleteService",
        "DeleteMashup",
        "DeleteProject",
        "DropTable",
        "ExecuteSQL"
    ]
    
    # Naming Patterns
    THING_NAME_PATTERN = r'^[A-Z][a-zA-Z0-9_]*$'  # CamelCase
    PROPERTY_NAME_PATTERN = r'^[a-z][a-zA-Z0-9_]*$'  # camelCase
    SERVICE_NAME_PATTERN = r'^[A-Z][a-zA-Z0-9_]*$'  # CamelCase
    
    def validate(self, spec: Dict) -> Tuple[bool, List[ValidationError]]:
        """
        Validiert komplette Spec
        
        Args:
            spec: Spec Dictionary
            
        Returns:
            (is_valid, errors)
        """
        
        errors = []
        
        # 1. Schema Validation
        errors.extend(self._validate_schema(spec))
        
        # 2. Guardrails
        errors.extend(self._validate_guardrails(spec))
        
        # 3. Naming Standards
        errors.extend(self._validate_naming(spec))
        
        # 4. Action Allowlist
        errors.extend(self._validate_actions(spec))
        
        # 5. Permission Checks
        errors.extend(self._validate_permissions(spec))
        
        # Nur Errors zählen (nicht Warnings)
        is_valid = not any(e.severity == "error" for e in errors)
        
        if not is_valid:
            logger.warning(f"Spec validation failed: {len(errors)} errors")
        
        return is_valid, errors
    
    def _validate_schema(self, spec: Dict) -> List[ValidationError]:
        """Validiert JSON Schema"""
        
        errors = []
        
        # Spec muss actions haben
        if "actions" not in spec:
            errors.append(ValidationError(
                field="spec",
                message="Missing 'actions' field",
                severity="error"
            ))
            return errors
        
        actions = spec.get("actions", [])
        
        if not isinstance(actions, list):
            errors.append(ValidationError(
                field="actions",
                message="'actions' must be a list",
                severity="error"
            ))
            return errors
        
        if len(actions) == 0:
            errors.append(ValidationError(
                field="actions",
                message="'actions' list is empty",
                severity="warning"
            ))
        
        # Jede Action validieren
        for i, action in enumerate(actions):
            if not isinstance(action, dict):
                errors.append(ValidationError(
                    field=f"actions[{i}]",
                    message="Action must be a dictionary",
                    severity="error"
                ))
                continue
            
            # Type erforderlich
            if "type" not in action:
                errors.append(ValidationError(
                    field=f"actions[{i}]",
                    message="Missing 'type' field",
                    severity="error"
                ))
            
            # Params erforderlich
            if "params" not in action:
                errors.append(ValidationError(
                    field=f"actions[{i}]",
                    message="Missing 'params' field",
                    severity="error"
                ))
            
            # Name in params erforderlich (meistens)
            params = action.get("params", {})
            if isinstance(params, dict) and "name" not in params:
                errors.append(ValidationError(
                    field=f"actions[{i}].params",
                    message="Missing 'name' in params",
                    severity="warning"
                ))
        
        return errors
    
    def _validate_guardrails(self, spec: Dict) -> List[ValidationError]:
        """Validiert Guardrails"""
        
        errors = []
        actions = spec.get("actions", [])
        
        for i, action in enumerate(actions):
            action_type = action.get("type", "")
            
            # Keine Delete-Operationen
            if any(forbidden in action_type for forbidden in self.FORBIDDEN_ACTIONS):
                errors.append(ValidationError(
                    field=f"actions[{i}].type",
                    message=f"Forbidden action: {action_type}",
                    severity="error"
                ))
            
            # Keine SQL Injection
            params = action.get("params", {})
            for key, value in params.items():
                if isinstance(value, str):
                    if any(sql_kw in value.upper() for sql_kw in ["DROP", "DELETE", "TRUNCATE"]):
                        errors.append(ValidationError(
                            field=f"actions[{i}].params.{key}",
                            message=f"Suspicious SQL keyword in value: {value}",
                            severity="error"
                        ))
        
        return errors
    
    def _validate_naming(self, spec: Dict) -> List[ValidationError]:
        """Validiert Naming Standards"""
        
        errors = []
        actions = spec.get("actions", [])
        
        for i, action in enumerate(actions):
            action_type = action.get("type", "")
            params = action.get("params", {})
            name = params.get("name", "")
            
            if not name:
                continue
            
            # Thing Namen: CamelCase
            if action_type in ["CreateThing", "UpdateThing"]:
                if not re.match(self.THING_NAME_PATTERN, name):
                    errors.append(ValidationError(
                        field=f"actions[{i}].params.name",
                        message=f"Thing name '{name}' should be CamelCase (e.g., Machine_X)",
                        severity="warning"
                    ))
            
            # Property Namen: camelCase
            elif action_type in ["AddProperty", "UpdateProperty"]:
                if not re.match(self.PROPERTY_NAME_PATTERN, name):
                    errors.append(ValidationError(
                        field=f"actions[{i}].params.name",
                        message=f"Property name '{name}' should be camelCase (e.g., temperature)",
                        severity="warning"
                    ))
            
            # Service Namen: CamelCase
            elif action_type == "AddService":
                if not re.match(self.SERVICE_NAME_PATTERN, name):
                    errors.append(ValidationError(
                        field=f"actions[{i}].params.name",
                        message=f"Service name '{name}' should be CamelCase (e.g., SetSpeed)",
                        severity="warning"
                    ))
        
        return errors
    
    def _validate_actions(self, spec: Dict) -> List[ValidationError]:
        """Validiert Action Allowlist"""
        
        errors = []
        actions = spec.get("actions", [])
        
        for i, action in enumerate(actions):
            action_type = action.get("type", "")
            
            if action_type not in self.ALLOWED_ACTIONS:
                errors.append(ValidationError(
                    field=f"actions[{i}].type",
                    message=f"Action type '{action_type}' not in allowlist",
                    severity="error"
                ))
        
        return errors
    
    def _validate_permissions(self, spec: Dict) -> List[ValidationError]:
        """Validiert Permissions"""
        
        errors = []
        actions = spec.get("actions", [])
        
        for i, action in enumerate(actions):
            params = action.get("params", {})
            
            # Keine Permission Escalation
            if "permissions" in params:
                perms = params["permissions"]
                if isinstance(perms, list):
                    if "Administrator" in perms:
                        errors.append(ValidationError(
                            field=f"actions[{i}].params.permissions",
                            message="Cannot grant Administrator permissions",
                            severity="error"
                        ))
        
        return errors
    
    def format_errors(self, errors: List[ValidationError]) -> str:
        """Formatiert Errors für Output"""
        
        if not errors:
            return "✅ Validation passed"
        
        output = []
        
        error_count = sum(1 for e in errors if e.severity == "error")
        warning_count = sum(1 for e in errors if e.severity == "warning")
        
        output.append(f"❌ Validation failed: {error_count} errors, {warning_count} warnings\n")
        
        for error in errors:
            icon = "❌" if error.severity == "error" else "⚠️"
            output.append(f"{icon} [{error.field}] {error.message}")
        
        return "\n".join(output)
