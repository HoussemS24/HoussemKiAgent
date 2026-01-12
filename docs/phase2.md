# Phase 2 - Produktisierung & Execution

## Überblick

Phase 2 erweitert den HoussemKiAgent um **Execution**, **Validation** und **Admin Features**. Der Agent kann jetzt nicht nur Specs generieren, sondern diese auch in ThingWorx ausführen.

---

## Neue Features

### 1. **Execution Layer** 🚀

Der Executor führt generierte Specs via ThingWorx REST API aus.

**Features:**
- ✅ Idempotent (existiert → update statt error)
- ✅ Dry-Run Modus (Standard)
- ✅ Logging pro Action
- ✅ Error Handling & Retry
- ✅ ThingWorx REST API Integration

**Unterstützte Actions:**
- `CreateProject`
- `CreateThing`
- `AddProperty`
- `AddService`
- `CreateMashup` (simplified)
- `UpdateThing`
- `UpdateProperty`

**Verwendung:**

```python
from app.core.executor import ThingWorxExecutor

executor = ThingWorxExecutor(
    thingworx_url="http://localhost:8080",
    app_key="your-app-key",
    dry_run=True  # Erst testen!
)

spec = {
    "actions": [
        {
            "type": "CreateThing",
            "params": {
                "name": "Machine_X",
                "template": "GenericThing",
                "properties": [
                    {"name": "temperature", "type": "NUMBER"}
                ]
            }
        }
    ]
}

results = await executor.execute_spec(spec)

for result in results:
    print(f"{result.action_type}: {result.message}")

await executor.close()
```

---

### 2. **Spec Validator** ✅

Der Validator prüft generierte Specs vor der Execution.

**Prüfungen:**
- ✅ JSON Schema Validation
- ✅ Guardrails (kein Delete!)
- ✅ Naming Standards (CamelCase, camelCase)
- ✅ Action Allowlist
- ✅ SQL Injection Detection
- ✅ Permission Escalation Detection

**Verwendung:**

```python
from app.core.validator import SpecValidator

validator = SpecValidator()

spec = { ... }

is_valid, errors = validator.validate(spec)

if not is_valid:
    print(validator.format_errors(errors))
else:
    print("✅ Spec is valid!")
```

**Beispiel Output:**

```
❌ Validation failed: 2 errors, 1 warnings

❌ [actions[0].type] Forbidden action: DeleteThing
⚠️ [actions[1].params.name] Thing name 'machine_x' should be CamelCase
```

---

### 3. **Enhanced Chat API (V2)** 💬

Die neue Chat API kombiniert alle Features:

**Endpoint:** `POST /api/v2/chat/`

**Features:**
- ✅ Spec Generation (wie V1)
- ✅ Automatische Validation
- ✅ Optionale Execution
- ✅ Dry-Run Support

**Request:**

```json
{
  "message": "Erstelle Thing Machine_X mit Property temperature",
  "tenant_id": "demo",
  "validate_spec": true,
  "execute_spec": true,
  "dry_run": true,
  "thingworx_url": "http://localhost:8080"
}
```

**Response:**

```json
{
  "response": "Ich erstelle ein Thing Machine_X...",
  "intent": "build_thing",
  "spec": {
    "actions": [...]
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
        "action_type": "CreateThing",
        "entity_name": "Machine_X",
        "message": "DRY-RUN: Would execute CreateThing"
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

### 4. **Execute API** ⚡

Dedizierter Endpoint für Spec-Execution.

**Endpoint:** `POST /api/v1/execute/`

**Headers:**
```
X-ThingWorx-AppKey: your-app-key
```

**Request:**

```json
{
  "spec": {
    "actions": [...]
  },
  "thingworx_url": "http://localhost:8080",
  "dry_run": false,
  "validate": true
}
```

**Validate Endpoint:** `POST /api/v1/execute/validate`

Validiert Spec ohne Execution.

---

### 5. **Admin Features (V2)** 📊

Erweiterte Admin-Funktionen für Monitoring und Management.

**Endpoints:**

#### Usage Report
```
POST /api/v2/admin/usage/report
```

Returns:
- Total Requests
- Total Tokens
- Breakdown by day/week/month
- Top Intents
- Top Users

#### Usage Summary
```
GET /api/v2/admin/usage/summary?tenant_id=demo
```

Returns:
- Today's stats
- This week's stats
- This month's stats
- All-time stats

#### KB Stats
```
GET /api/v2/admin/kb/stats?tenant_id=demo
```

Returns:
- Total Chunks
- By Artifact Type
- By Source Type
- By Visibility

#### System Health
```
GET /api/v2/admin/system/health
```

Returns:
- Database status
- Ollama status
- Component health

#### Debug Retrieval
```
GET /api/v2/admin/debug/retrieval?query=SetSpeed&tenant_id=demo
```

Returns:
- Retrieved chunks
- Scores
- Latency

---

## API Übersicht

### V1 APIs (Phase 1)
- `POST /api/v1/chat/` - Basic Chat
- `POST /api/v1/rag/retrieve` - RAG Retrieval
- `POST /api/v1/rag/embed` - Embeddings
- `POST /api/v1/admin/ingest` - KB Ingestion
- `GET /api/v1/admin/stats` - KB Stats

### V2 APIs (Phase 2)
- `POST /api/v2/chat/` - Enhanced Chat mit Validation & Execution
- `POST /api/v1/execute/` - Spec Execution
- `POST /api/v1/execute/validate` - Spec Validation
- `POST /api/v2/admin/usage/report` - Usage Report
- `GET /api/v2/admin/usage/summary` - Usage Summary
- `GET /api/v2/admin/kb/stats` - KB Statistics
- `GET /api/v2/admin/system/health` - System Health
- `GET /api/v2/admin/debug/retrieval` - Debug Retrieval

---

## Guardrails

### Erlaubte Actions
- `CreateProject`
- `CreateThing`
- `AddProperty`
- `AddService`
- `CreateMashup`
- `UpdateThing`
- `UpdateProperty`

### Verbotene Actions
- ❌ `DeleteThing`
- ❌ `DeleteProperty`
- ❌ `DeleteService`
- ❌ `DeleteMashup`
- ❌ `DeleteProject`
- ❌ `DropTable`
- ❌ `ExecuteSQL`

### Naming Standards
- **Things**: CamelCase (z.B. `Machine_X`)
- **Properties**: camelCase (z.B. `temperature`)
- **Services**: CamelCase (z.B. `SetSpeed`)

### Security Checks
- ✅ Keine SQL Injection
- ✅ Keine Permission Escalation
- ✅ Keine Administrator-Rechte
- ✅ Action Allowlist

---

## Verwendung

### 1. Spec generieren und validieren

```bash
curl -X POST http://localhost:8000/api/v2/chat/ \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Erstelle Thing Machine_X mit Property temperature",
    "validate_spec": true
  }'
```

### 2. Spec im Dry-Run ausführen

```bash
curl -X POST http://localhost:8000/api/v2/chat/ \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Erstelle Thing Machine_X",
    "execute_spec": true,
    "dry_run": true,
    "thingworx_url": "http://localhost:8080"
  }'
```

### 3. Spec tatsächlich ausführen

```bash
curl -X POST http://localhost:8000/api/v2/chat/ \
  -H "Content-Type: application/json" \
  -H "X-ThingWorx-AppKey: your-app-key" \
  -d '{
    "message": "Erstelle Thing Machine_X",
    "execute_spec": true,
    "dry_run": false,
    "thingworx_url": "http://localhost:8080"
  }'
```

### 4. Nur Execution (ohne Chat)

```bash
curl -X POST http://localhost:8000/api/v1/execute/ \
  -H "Content-Type: application/json" \
  -H "X-ThingWorx-AppKey: your-app-key" \
  -d '{
    "spec": {
      "actions": [
        {
          "type": "CreateThing",
          "params": {"name": "Machine_X"}
        }
      ]
    },
    "thingworx_url": "http://localhost:8080",
    "dry_run": false
  }'
```

---

## Tests

```bash
# Alle Tests
pytest

# Nur Phase 2 Tests
pytest tests/test_executor.py tests/test_validator.py

# Mit Coverage
pytest --cov=app tests/
```

**Test Coverage:**
- ✅ Executor (Dry-Run, Multiple Actions, Error Handling)
- ✅ Validator (Schema, Guardrails, Naming, Security)
- ✅ Integration Tests (geplant)

---

## Roadmap

### ✅ Phase 2 - Komplett
- Execution Layer
- Spec Validator
- Enhanced Chat API
- Execute API
- Admin Features V2
- Tests

### 📋 Phase 3 - Geplant
- SSO/SAML Integration
- Audit Logs
- Live ThingWorx Context Connector
- Workflow Engine mit Human-in-the-Loop
- Marketplace für Packs

---

## Sicherheit

### ThingWorx AppKey
- Wird via Header übergeben: `X-ThingWorx-AppKey`
- Nie im Code oder Logs speichern
- Für Dry-Run nicht erforderlich

### Dry-Run
- **Standard: true**
- Simuliert Execution ohne Änderungen
- Zum Testen empfohlen

### Validation
- **Standard: true**
- Prüft Spec vor Execution
- Verhindert gefährliche Actions

---

## Troubleshooting

### Execution schlägt fehl

**Problem:** `401 Unauthorized`

**Lösung:** AppKey prüfen
```bash
curl -H "X-ThingWorx-AppKey: your-key" \
  http://localhost:8080/Thingworx/Things
```

**Problem:** `Connection refused`

**Lösung:** ThingWorx URL prüfen
```bash
curl http://localhost:8080/Thingworx/
```

### Validation schlägt fehl

**Problem:** "Forbidden action: DeleteThing"

**Lösung:** Nur Create/Update Actions erlaubt

**Problem:** "Thing name should be CamelCase"

**Lösung:** Naming Standards beachten

---

## Beispiele

Siehe [examples/phase2_examples.md](examples/phase2_examples.md) für vollständige Beispiele.

---

**Phase 2 ist komplett!** 🎉

Nächster Schritt: Phase 3 - Enterprise Features
