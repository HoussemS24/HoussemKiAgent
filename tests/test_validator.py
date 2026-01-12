"""
Tests für Spec Validator
"""

import pytest
from app.core.validator import SpecValidator


def test_validator_valid_spec():
    """Test: Valide Spec"""
    
    validator = SpecValidator()
    
    spec = {
        "actions": [
            {
                "type": "CreateThing",
                "params": {
                    "name": "Machine_X",
                    "properties": [
                        {"name": "temperature", "type": "NUMBER"}
                    ]
                }
            }
        ]
    }
    
    is_valid, errors = validator.validate(spec)
    
    assert is_valid is True
    assert len(errors) == 0


def test_validator_missing_actions():
    """Test: Fehlende actions"""
    
    validator = SpecValidator()
    
    spec = {}
    
    is_valid, errors = validator.validate(spec)
    
    assert is_valid is False
    assert any("Missing 'actions'" in e.message for e in errors)


def test_validator_forbidden_action():
    """Test: Verbotene Action (Delete)"""
    
    validator = SpecValidator()
    
    spec = {
        "actions": [
            {
                "type": "DeleteThing",
                "params": {"name": "Test"}
            }
        ]
    }
    
    is_valid, errors = validator.validate(spec)
    
    assert is_valid is False
    assert any("Forbidden action" in e.message for e in errors)


def test_validator_naming_standards():
    """Test: Naming Standards"""
    
    validator = SpecValidator()
    
    # Thing Name sollte CamelCase sein
    spec = {
        "actions": [
            {
                "type": "CreateThing",
                "params": {"name": "machine_x"}  # Falsch: lowercase
            }
        ]
    }
    
    is_valid, errors = validator.validate(spec)
    
    # Sollte Warning geben (nicht Error)
    warnings = [e for e in errors if e.severity == "warning"]
    assert len(warnings) > 0
    assert any("CamelCase" in e.message for e in warnings)


def test_validator_sql_injection():
    """Test: SQL Injection Detection"""
    
    validator = SpecValidator()
    
    spec = {
        "actions": [
            {
                "type": "CreateThing",
                "params": {
                    "name": "Test",
                    "description": "Test; DROP TABLE users;"
                }
            }
        ]
    }
    
    is_valid, errors = validator.validate(spec)
    
    assert is_valid is False
    assert any("SQL keyword" in e.message for e in errors)


def test_validator_permission_escalation():
    """Test: Permission Escalation Detection"""
    
    validator = SpecValidator()
    
    spec = {
        "actions": [
            {
                "type": "CreateThing",
                "params": {
                    "name": "Test",
                    "permissions": ["Administrator"]
                }
            }
        ]
    }
    
    is_valid, errors = validator.validate(spec)
    
    assert is_valid is False
    assert any("Administrator permissions" in e.message for e in errors)


def test_validator_format_errors():
    """Test: Error Formatting"""
    
    validator = SpecValidator()
    
    spec = {
        "actions": [
            {
                "type": "DeleteThing",
                "params": {"name": "test"}
            }
        ]
    }
    
    is_valid, errors = validator.validate(spec)
    formatted = validator.format_errors(errors)
    
    assert "❌" in formatted or "Validation failed" in formatted
