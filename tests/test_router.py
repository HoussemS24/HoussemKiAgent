"""
Tests für Intent Router
"""

import pytest
from app.core.router import IntentRouter, Intent


def test_router_build_mashup():
    """Test: Build Mashup Intent"""
    router = IntentRouter()
    
    message = "Baue Monitoring-Dashboard für Operator"
    result = router.route(message)
    
    assert result.intent == Intent.BUILD_MASHUP
    assert result.rag_needed is True
    assert result.confidence > 0.5


def test_router_build_service():
    """Test: Build Service Intent"""
    router = IntentRouter()
    
    message = "Erstelle Service für SetTemperature"
    result = router.route(message)
    
    assert result.intent == Intent.BUILD_SERVICE
    assert result.rag_needed is True


def test_router_troubleshooting():
    """Test: Troubleshooting Intent"""
    router = IntentRouter()
    
    message = "Fehler 403 Not Authorized"
    result = router.route(message)
    
    assert result.intent == Intent.TROUBLESHOOTING
    assert result.rag_needed is True
    assert "ERROR_GUIDE" in result.retrieval_filters.get("artifact_type", [])


def test_router_general():
    """Test: General Intent"""
    router = IntentRouter()
    
    message = "Was ist ThingWorx?"
    result = router.route(message)
    
    assert result.intent == Intent.GENERAL
    assert result.rag_needed is False


def test_router_filters():
    """Test: Retrieval Filters"""
    router = IntentRouter()
    
    message = "Baue Thing mit Properties"
    result = router.route(message, tenant_id="tenant-123")
    
    assert result.retrieval_filters["tenant_id"] == "tenant-123"
    assert "public" in result.retrieval_filters["visibility"]
    assert "tenant-private" in result.retrieval_filters["visibility"]
