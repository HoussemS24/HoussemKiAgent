# HoussemKiAgent - Quick Start Guide

## 🚀 Schnellstart in 5 Minuten

### Voraussetzungen

1. **Python 3.11+** installiert
2. **PostgreSQL 15+** mit pgvector Extension
3. **Ollama** installiert und laufend

### Schritt 1: Ollama Setup

```bash
# Ollama installieren (falls noch nicht vorhanden)
# macOS/Linux:
curl -fsSL https://ollama.com/install.sh | sh

# Modelle herunterladen
ollama pull llama3.1:8b
ollama pull nomic-embed-text

# Ollama Server starten (läuft automatisch im Hintergrund)
ollama serve
```

### Schritt 2: PostgreSQL Setup

```bash
# Mit Docker (empfohlen):
docker-compose up -d postgres

# Oder lokal installieren und pgvector Extension aktivieren:
# psql -U postgres
# CREATE DATABASE houssemkiagent;
# \c houssemkiagent
# CREATE EXTENSION vector;
# CREATE EXTENSION pg_trgm;
```

### Schritt 3: Repository klonen

```bash
git clone https://github.com/HoussemS24/HoussemKiAgent.git
cd HoussemKiAgent
```

### Schritt 4: Python Environment

```bash
# Virtual Environment erstellen
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Dependencies installieren
pip install -r requirements.txt
```

### Schritt 5: Konfiguration

```bash
# .env Datei erstellen
cp .env.example .env

# .env anpassen (falls nötig)
# DATABASE_URL=postgresql://postgres:postgres@localhost:5432/houssemkiagent
# OLLAMA_BASE_URL=http://localhost:11434
```

### Schritt 6: Datenbank initialisieren

```bash
python scripts/init_db.py
```

### Schritt 7: Server starten

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Schritt 8: Testen

```bash
# Health Check
curl http://localhost:8000/health

# RAG Health Check
curl http://localhost:8000/api/v1/rag/health

# Chat Test
curl -X POST http://localhost:8000/api/v1/chat/ \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Baue Monitoring-Dashboard für Operator, die Machine_X.temperature im letzten 24h als Line-Chart zeigt",
    "tenant_id": "demo-tenant"
  }'
```

## 📊 API Dokumentation

Nach dem Start ist die interaktive API-Dokumentation verfügbar unter:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🧪 Tests ausführen

```bash
# Alle Tests
pytest

# Mit Coverage
pytest --cov=app tests/

# Nur Router Tests
pytest tests/test_router.py -v
```

## 📝 Erste Schritte

### 1. Knowledge Base befüllen

```bash
# Code Patterns importieren
python scripts/ingest.py --source ./data/patterns --type code-pattern

# ThingWorx Exports importieren
python scripts/ingest.py --source ./data/exports --type export --tenant my-tenant
```

### 2. Chat verwenden

```python
import requests

response = requests.post(
    "http://localhost:8000/api/v1/chat/",
    json={
        "message": "Baue Service für SetTemperature mit Parameter temp (NUMBER)",
        "tenant_id": "my-tenant"
    }
)

print(response.json())
```

### 3. RAG Retrieval testen

```python
import requests

response = requests.post(
    "http://localhost:8000/api/v1/rag/retrieve",
    json={
        "query": "SetTemperatureService",
        "tenant_id": "my-tenant",
        "filters": {
            "artifact_type": ["SERVICE_DEFINITION", "SERVICE_PATTERN"]
        },
        "top_k": 5
    }
)

print(response.json())
```

## 🐛 Troubleshooting

### Ollama nicht erreichbar

```bash
# Prüfen ob Ollama läuft
ollama list

# Ollama neu starten
ollama serve
```

### PostgreSQL Connection Error

```bash
# Docker Container prüfen
docker ps | grep postgres

# Logs prüfen
docker logs houssemkiagent_postgres

# Connection testen
psql -U postgres -h localhost -d houssemkiagent
```

### Import Errors

```bash
# Virtual Environment aktivieren
source venv/bin/activate

# Dependencies neu installieren
pip install -r requirements.txt --upgrade
```

## 📚 Nächste Schritte

1. **Dokumentation lesen**: [docs/architecture.md](docs/architecture.md)
2. **Use-Cases ansehen**: [README.md#use-case-templates](README.md#use-case-templates)
3. **Code erkunden**: Starte mit `app/main.py` und `app/core/router.py`
4. **Tests erweitern**: Füge eigene Tests in `tests/` hinzu

## 🆘 Hilfe & Support

- **GitHub Issues**: https://github.com/HoussemS24/HoussemKiAgent/issues
- **Dokumentation**: [README.md](README.md)
- **Architektur**: [docs/architecture.md](docs/architecture.md)

## 🎯 Use-Case Beispiele

### Dashboard erstellen

```json
{
  "message": "Baue Monitoring-Dashboard für Operator, die Machine_X.temperature + Machine_X.pressure (Historian) im letzten 24h als 2 Line-Charts + KPI Tiles zeigt, inkl. Zeitraum-Dropdown (1h/6h/24h/7d) und Operator read-only.",
  "tenant_id": "my-tenant"
}
```

### Service erstellen

```json
{
  "message": "Baue Service SetSpeed auf Thing Machine_X mit Parameter speed (NUMBER 0-100) und Validation, inkl. Error Handling",
  "tenant_id": "my-tenant"
}
```

### Troubleshooting

```json
{
  "message": "Fehler 403 Not Authorized beim Zugriff auf Service GetMachines",
  "tenant_id": "my-tenant"
}
```

Viel Erfolg! 🚀
