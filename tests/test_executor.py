"""
Tests für ThingWorx Executor
"""

import pytest
from app.core.executor import ThingWorxExecutor, ActionType


@pytest.mark.asyncio
async def test_executor_dry_run():
    """Test: Executor im Dry-Run Modus"""
    
    executor = ThingWorxExecutor(
        thingworx_url="http://localhost:8080",
        app_key="test-key",
        dry_run=True
    )
    
    spec = {
        "actions": [
            {
                "type": "CreateThing",
                "params": {
                    "name": "TestThing",
                    "template": "GenericThing",
                    "properties": [
                        {"name": "temperature", "type": "NUMBER"}
                    ]
                }
            }
        ]
    }
    
    results = await executor.execute_spec(spec)
    
    assert len(results) == 1
    assert results[0].success is True
    assert results[0].action_type == ActionType.CREATE_THING
    assert "DRY-RUN" in results[0].message
    
    await executor.close()


@pytest.mark.asyncio
async def test_executor_multiple_actions():
    """Test: Mehrere Actions"""
    
    executor = ThingWorxExecutor(
        thingworx_url="http://localhost:8080",
        app_key="test-key",
        dry_run=True
    )
    
    spec = {
        "actions": [
            {
                "type": "CreateProject",
                "params": {"name": "TestProject"}
            },
            {
                "type": "CreateThing",
                "params": {"name": "TestThing"}
            },
            {
                "type": "AddProperty",
                "params": {
                    "thing_name": "TestThing",
                    "name": "status",
                    "type": "STRING"
                }
            }
        ]
    }
    
    results = await executor.execute_spec(spec)
    
    assert len(results) == 3
    assert all(r.success for r in results)
    
    await executor.close()


@pytest.mark.asyncio
async def test_executor_unknown_action():
    """Test: Unbekannte Action"""
    
    executor = ThingWorxExecutor(
        thingworx_url="http://localhost:8080",
        app_key="test-key",
        dry_run=True
    )
    
    spec = {
        "actions": [
            {
                "type": "UnknownAction",
                "params": {"name": "Test"}
            }
        ]
    }
    
    results = await executor.execute_spec(spec)
    
    assert len(results) == 1
    assert results[0].success is False
    assert "Unknown action type" in results[0].message
    
    await executor.close()
