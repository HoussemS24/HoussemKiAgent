# Phase 2 - Beispiele

## 1. Thing erstellen (mit Execution)

### Request

```bash
curl -X POST http://localhost:8000/api/v2/chat/ \
  -H "Content-Type: application/json" \
  -H "X-ThingWorx-AppKey: your-app-key" \
  -d '{
    "message": "Erstelle Thing Machine_X im Projekt MyProject mit Properties temperature (NUMBER) und status (STRING)",
    "tenant_id": "demo",
    "validate_spec": true,
    "execute_spec": true,
    "dry_run": false,
    "thingworx_url": "http://localhost:8080"
  }'
```

### Response

```json
{
  "response": "Ich erstelle ein Thing Machine_X mit den gewünschten Properties...",
  "intent": "build_thing",
  "spec": {
    "actions": [
      {
        "type": "CreateThing",
        "params": {
          "name": "Machine_X",
          "project": "MyProject",
          "template": "GenericThing",
          "properties": [
            {"name": "temperature", "type": "NUMBER"},
            {"name": "status", "type": "STRING"}
          ]
        }
      }
    ]
  },
  "validation": {
    "valid": true,
    "errors": []
  },
  "execution": {
    "dry_run": false,
    "results": [
      {
        "success": true,
        "action_type": "CreateThing",
        "entity_name": "Machine_X",
        "message": "Thing Machine_X created with 2 properties"
      }
    ],
    "summary": {
      "total": 1,
      "succeeded": 1,
      "failed": 0
    }
  }
}
```

---

## 2. Service hinzufügen (Dry-Run)

### Request

```bash
curl -X POST http://localhost:8000/api/v2/chat/ \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Baue Service SetSpeed auf Thing Machine_X mit Parameter speed (NUMBER 0-100)",
    "tenant_id": "demo",
    "validate_spec": true,
    "execute_spec": true,
    "dry_run": true,
    "thingworx_url": "http://localhost:8080"
  }'
```

### Response

```json
{
  "response": "Ich erstelle einen Service SetSpeed...",
  "intent": "build_service",
  "spec": {
    "actions": [
      {
        "type": "AddService",
        "params": {
          "thing_name": "Machine_X",
          "name": "SetSpeed",
          "code": "// Service SetSpeed\nvar speed = /* SPEED */;\nif (speed >= 0 && speed <= 100) {\n  me.speed = speed;\n  logger.info('Speed set to: ' + speed);\n} else {\n  logger.error('Invalid speed: ' + speed);\n}"
        }
      }
    ]
  },
  "validation": {
    "valid": true,
    "errors": []
  },
  "execution": {
    "dry_run": true,
    "results": [
      {
        "success": true,
        "action_type": "AddService",
        "entity_name": "Machine_X.SetSpeed",
        "message": "DRY-RUN: Would execute AddService"
      }
    ],
    "summary": {
      "total": 1,
      "succeeded": 1,
      "failed": 0
    }
  }
}
```

---

## 3. Validation Fehler

### Request

```bash
curl -X POST http://localhost:8000/api/v1/execute/validate \
  -H "Content-Type: application/json" \
  -d '{
    "actions": [
      {
        "type": "DeleteThing",
        "params": {"name": "Machine_X"}
      }
    ]
  }'
```

### Response

```json
{
  "valid": false,
  "errors": [
    {
      "field": "actions[0].type",
      "message": "Forbidden action: DeleteThing",
      "severity": "error"
    }
  ],
  "formatted": "❌ Validation failed: 1 errors, 0 warnings\n\n❌ [actions[0].type] Forbidden action: DeleteThing"
}
```

---

## 4. Naming Standards Warning

### Request

```bash
curl -X POST http://localhost:8000/api/v1/execute/validate \
  -H "Content-Type: application/json" \
  -d '{
    "actions": [
      {
        "type": "CreateThing",
        "params": {"name": "machine_x"}
      }
    ]
  }'
```

### Response

```json
{
  "valid": true,
  "errors": [
    {
      "field": "actions[0].params.name",
      "message": "Thing name 'machine_x' should be CamelCase (e.g., Machine_X)",
      "severity": "warning"
    }
  ],
  "formatted": "❌ Validation failed: 0 errors, 1 warnings\n\n⚠️ [actions[0].params.name] Thing name 'machine_x' should be CamelCase"
}
```

---

## 5. Usage Report

### Request

```bash
curl -X POST http://localhost:8000/api/v2/admin/usage/report \
  -H "Content-Type: application/json" \
  -d '{
    "tenant_id": "demo",
    "group_by": "day"
  }'
```

### Response

```json
{
  "tenant_id": "demo",
  "period": {
    "start": "2026-01-01T00:00:00",
    "end": "2026-01-31T23:59:59"
  },
  "total_requests": 1234,
  "total_tokens": 567890,
  "total_embeddings": 890,
  "breakdown": [
    {
      "date": "2026-01-12",
      "requests": 45,
      "tokens": 23456
    }
  ],
  "top_intents": [
    {"intent": "build_thing", "count": 234},
    {"intent": "build_service", "count": 123}
  ],
  "top_users": [
    {"user_id": "user1", "requests": 456}
  ]
}
```

---

## 6. System Health

### Request

```bash
curl http://localhost:8000/api/v2/admin/system/health
```

### Response

```json
{
  "status": "healthy",
  "components": {
    "database": "healthy",
    "ollama": "healthy"
  },
  "timestamp": "2026-01-12T16:30:00"
}
```

---

## 7. Debug Retrieval

### Request

```bash
curl "http://localhost:8000/api/v2/admin/debug/retrieval?query=SetSpeed&tenant_id=demo&top_k=5"
```

### Response

```json
{
  "query": "SetSpeed",
  "tenant_id": "demo",
  "top_k": 5,
  "chunks": [
    {
      "chunk_id": "abc123",
      "artifact_type": "SERVICE_PATTERN",
      "score": 0.89,
      "content": "Service SetSpeed pattern..."
    }
  ],
  "latency_ms": 45,
  "embedding_dim": 768
}
```

---

## 8. PowerShell Beispiele (Windows)

### Thing erstellen

```powershell
$bodyObj = @{
  message = "Erstelle Thing Machine_X mit Property temperature"
  tenant_id = "demo"
  validate_spec = $true
  execute_spec = $true
  dry_run = $true
  thingworx_url = "http://localhost:8080"
}

$json = $bodyObj | ConvertTo-Json -Compress
$bytes = [System.Text.Encoding]::UTF8.GetBytes($json)

$response = Invoke-RestMethod "http://localhost:8000/api/v2/chat/" `
  -Method Post `
  -ContentType "application/json" `
  -Body $bytes

$response | ConvertTo-Json -Depth 10
```

### Validation

```powershell
$spec = @{
  actions = @(
    @{
      type = "CreateThing"
      params = @{
        name = "Machine_X"
      }
    }
  )
} | ConvertTo-Json -Depth 10

Invoke-RestMethod "http://localhost:8000/api/v1/execute/validate" `
  -Method Post `
  -ContentType "application/json" `
  -Body $spec
```

---

## 9. Python Beispiele

### Thing erstellen

```python
import requests

response = requests.post(
    "http://localhost:8000/api/v2/chat/",
    json={
        "message": "Erstelle Thing Machine_X mit Property temperature",
        "tenant_id": "demo",
        "validate_spec": True,
        "execute_spec": True,
        "dry_run": True,
        "thingworx_url": "http://localhost:8080"
    }
)

result = response.json()
print(f"Intent: {result['intent']}")
print(f"Validation: {result['validation']['valid']}")
print(f"Execution: {result['execution']['summary']}")
```

### Execution mit AppKey

```python
import requests

headers = {
    "X-ThingWorx-AppKey": "your-app-key"
}

response = requests.post(
    "http://localhost:8000/api/v1/execute/",
    headers=headers,
    json={
        "spec": {
            "actions": [
                {
                    "type": "CreateThing",
                    "params": {"name": "Machine_X"}
                }
            ]
        },
        "thingworx_url": "http://localhost:8080",
        "dry_run": False,
        "validate": True
    }
)

result = response.json()
print(f"Success: {result['success']}")
print(f"Results: {result['results']}")
```

---

## 10. Komplexes Beispiel: Dashboard erstellen

### Request

```bash
curl -X POST http://localhost:8000/api/v2/chat/ \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Baue Monitoring-Dashboard für Operator, die Machine_X.temperature im letzten 24h als Line-Chart zeigt mit KPI-Tile für aktuellen Wert",
    "tenant_id": "demo",
    "validate_spec": true,
    "execute_spec": true,
    "dry_run": true,
    "thingworx_url": "http://localhost:8080"
  }'
```

### Response

```json
{
  "response": "Ich erstelle ein Monitoring-Dashboard mit Line-Chart und KPI-Tile...",
  "intent": "build_mashup",
  "spec": {
    "actions": [
      {
        "type": "CreateMashup",
        "params": {
          "name": "Machine_X_Monitoring",
          "widgets": [
            {
              "type": "LineChart",
              "datasource": "Machine_X.temperature",
              "timeRange": "24h"
            },
            {
              "type": "KPITile",
              "datasource": "Machine_X.temperature",
              "label": "Current Temperature"
            }
          ],
          "permissions": "operator_readonly"
        }
      }
    ]
  },
  "validation": {
    "valid": true,
    "errors": []
  },
  "execution": {
    "dry_run": true,
    "results": [
      {
        "success": true,
        "action_type": "CreateMashup",
        "entity_name": "Machine_X_Monitoring",
        "message": "Mashup Machine_X_Monitoring creation planned"
      }
    ]
  }
}
```

---

**Weitere Beispiele:** Siehe [QUICKSTART.md](../QUICKSTART.md)
