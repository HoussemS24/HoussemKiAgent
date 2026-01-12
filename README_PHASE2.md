# HoussemKiAgent - Phase 2 Update 🚀

## Was ist neu in Phase 2?

Phase 2 erweitert den KI-Agenten um **Execution**, **Validation** und **Admin Features**. Der Agent kann jetzt nicht nur Specs generieren, sondern diese auch **direkt in ThingWorx ausführen**!

---

## 🎯 Neue Features

### 1. **Execution Layer** - ThingWorx Integration

Der Agent kann jetzt **direkt in ThingWorx** Things, Properties, Services und Mashups erstellen!

```bash
curl -X POST http://localhost:8000/api/v2/chat/ \
  -H "Content-Type: application/json" \
  -H "X-ThingWorx-AppKey: your-key" \
  -d '{
    "message": "Erstelle Thing Machine_X mit Property temperature",
    "execute_spec": true,
    "dry_run": false,
    "thingworx_url": "http://localhost:8080"
  }'
```

**Features:**
- ✅ Idempotent (existiert → update)
- ✅ Dry-Run Modus (Standard)
- ✅ Error Handling & Retry
- ✅ Vollständiges Logging

### 2. **Spec Validator** - Sicherheit & Guardrails

Automatische Validierung aller generierten Specs:

- ✅ Keine Delete-Operationen
- ✅ Naming Standards (CamelCase, camelCase)
- ✅ SQL Injection Detection
- ✅ Permission Escalation Prevention
- ✅ Action Allowlist

```bash
curl -X POST http://localhost:8000/api/v1/execute/validate \
  -H "Content-Type: application/json" \
  -d '{"actions": [...]}'
```

### 3. **Enhanced Chat API (V2)** - Alles in einem

Neue Chat API mit Validation und Execution:

```bash
POST /api/v2/chat/
```

**Request:**
```json
{
  "message": "Erstelle Thing Machine_X",
  "validate_spec": true,
  "execute_spec": true,
  "dry_run": true,
  "thingworx_url": "http://localhost:8080"
}
```

**Response:**
```json
{
  "response": "...",
  "intent": "build_thing",
  "spec": {...},
  "validation": {
    "valid": true,
    "errors": []
  },
  "execution": {
    "dry_run": true,
    "results": [...],
    "summary": {
      "succeeded": 1,
      "failed": 0
    }
  }
}
```

### 4. **Execute API** - Dedizierte Execution

Separater Endpoint für Spec-Execution:

```bash
POST /api/v1/execute/
```

Führt beliebige Specs aus (mit Validation).

### 5. **Admin Features V2** - Monitoring & Management

Neue Admin-Endpoints:

- `POST /api/v2/admin/usage/report` - Usage Reports
- `GET /api/v2/admin/usage/summary` - Quick Stats
- `GET /api/v2/admin/kb/stats` - Knowledge Base Stats
- `GET /api/v2/admin/system/health` - System Health
- `GET /api/v2/admin/debug/retrieval` - Debug Retrieval

---

## 📊 API Übersicht

### Phase 1 APIs (weiterhin verfügbar)
- `POST /api/v1/chat/` - Basic Chat
- `POST /api/v1/rag/retrieve` - RAG Retrieval
- `POST /api/v1/admin/ingest` - KB Ingestion

### Phase 2 APIs (neu)
- `POST /api/v2/chat/` - Enhanced Chat mit Execution
- `POST /api/v1/execute/` - Spec Execution
- `POST /api/v1/execute/validate` - Spec Validation
- `POST /api/v2/admin/usage/report` - Usage Report
- `GET /api/v2/admin/system/health` - System Health

---

## 🚀 Schnellstart mit Phase 2

### 1. Server starten (wie gehabt)

```bash
# Virtual Environment aktivieren
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/Mac

# Server starten
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Spec generieren und validieren

```bash
curl -X POST http://localhost:8000/api/v2/chat/ \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Erstelle Thing Machine_X mit Property temperature",
    "validate_spec": true
  }'
```

### 3. Dry-Run (simulieren ohne Änderungen)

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

### 4. Tatsächlich ausführen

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

---

## 🔒 Sicherheit

### Guardrails

**Erlaubt:**
- ✅ CreateProject, CreateThing
- ✅ AddProperty, AddService
- ✅ CreateMashup
- ✅ UpdateThing, UpdateProperty

**Verboten:**
- ❌ DeleteThing, DeleteProperty
- ❌ DeleteService, DeleteMashup
- ❌ DropTable, ExecuteSQL
- ❌ Administrator Permissions

### Dry-Run

- **Standard: true** (sicher)
- Simuliert Execution ohne Änderungen
- Zum Testen empfohlen

### AppKey

- Via Header: `X-ThingWorx-AppKey`
- Nur für echte Execution erforderlich
- Für Dry-Run optional

---

## 📖 Dokumentation

### Phase 2 Docs
- [docs/phase2.md](docs/phase2.md) - Vollständige Phase 2 Dokumentation
- [docs/examples/phase2_examples.md](docs/examples/phase2_examples.md) - Beispiele

### Bestehende Docs
- [README.md](README.md) - Hauptdokumentation
- [QUICKSTART.md](QUICKSTART.md) - Schnellstart
- [docs/architecture.md](docs/architecture.md) - Architektur

---

## 🧪 Tests

```bash
# Alle Tests
pytest

# Nur Phase 2 Tests
pytest tests/test_executor.py tests/test_validator.py

# Mit Coverage
pytest --cov=app tests/
```

**Neue Tests:**
- `tests/test_executor.py` - Executor Tests
- `tests/test_validator.py` - Validator Tests

---

## 🎯 Use-Cases

### 1. Thing erstellen

```
"Erstelle Thing Machine_X im Projekt MyProject 
mit Properties temperature (NUMBER) und status (STRING)"
```

### 2. Service hinzufügen

```
"Baue Service SetSpeed auf Thing Machine_X 
mit Parameter speed (NUMBER 0-100)"
```

### 3. Dashboard erstellen

```
"Baue Monitoring-Dashboard für Operator, 
die Machine_X.temperature im letzten 24h als Line-Chart zeigt"
```

### 4. Troubleshooting

```
"Fehler 403 Not Authorized beim Zugriff auf Service GetMachines"
```

---

## 🔄 Migration von Phase 1

### API Kompatibilität

Alle Phase 1 APIs funktionieren weiterhin:
- `/api/v1/chat/` - Unverändert
- `/api/v1/rag/retrieve` - Unverändert
- `/api/v1/admin/ingest` - Unverändert

### Neue Features nutzen

Einfach auf V2 APIs wechseln:
- `/api/v1/chat/` → `/api/v2/chat/` (mit Execution)
- `/api/v1/admin/stats` → `/api/v2/admin/usage/summary`

---

## 📈 Roadmap

### ✅ Phase 1 - Komplett
- RAG-Fundament
- Intent Router
- Hybrid Retriever
- Context Pack Builder
- Ollama Integration

### ✅ Phase 2 - Komplett (NEU!)
- Execution Layer
- Spec Validator
- Enhanced Chat API
- Execute API
- Admin Features V2

### 📋 Phase 3 - Geplant
- SSO/SAML Integration
- Audit Logs
- Live ThingWorx Context Connector
- Workflow Engine
- Marketplace

---

## 🌟 Highlights

### Was macht Phase 2 besonders?

1. **End-to-End Automation**
   - Von Anfrage bis Execution in einem Request
   - Kein manuelles Copy-Paste mehr

2. **Sicherheit First**
   - Automatische Validation
   - Guardrails
   - Dry-Run Standard

3. **Idempotent**
   - Existiert → Update statt Error
   - Wiederholbar ohne Probleme

4. **Produktionsreif**
   - Error Handling
   - Logging
   - Monitoring

---

## 💡 Tipps

### 1. Immer erst Dry-Run

```bash
# Erst testen
"dry_run": true

# Dann ausführen
"dry_run": false
```

### 2. Validation nutzen

```bash
# Immer validieren
"validate_spec": true
```

### 3. Browser-Docs nutzen

Öffne: **http://localhost:8000/docs**

Dort kannst du alle Endpoints interaktiv testen!

---

## 🆘 Support

### Probleme?

1. **Validation schlägt fehl**
   - Prüfe Naming Standards (CamelCase)
   - Keine Delete-Actions verwenden

2. **Execution schlägt fehl**
   - AppKey prüfen
   - ThingWorx URL prüfen
   - Dry-Run testen

3. **Connection refused**
   - ThingWorx läuft?
   - URL korrekt?

### Logs

```bash
# Server Logs ansehen
# Im Terminal wo uvicorn läuft
```

---

## 🎉 Zusammenfassung

**Phase 2 ist komplett!**

Du hast jetzt:
- ✅ Vollständigen KI-Agenten
- ✅ ThingWorx Integration
- ✅ Automatische Validation
- ✅ Execution Layer
- ✅ Admin Features
- ✅ Tests & Dokumentation

**Teste es jetzt:** http://localhost:8000/docs

---

**GitHub:** https://github.com/HoussemS24/HoussemKiAgent

**Dokumentation:** [docs/phase2.md](docs/phase2.md)

**Beispiele:** [docs/examples/phase2_examples.md](docs/examples/phase2_examples.md)
