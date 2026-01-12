# HoussemKiAgent - KI-Agent für ThingWorx

Ein intelligenter KI-Agent für ThingWorx mit RAG (Retrieval-Augmented Generation) System, der lokal mit Ollama läuft.

## Überblick

HoussemKiAgent ist ein produktionsreifer KI-Agent, der ThingWorx-Entwicklern hilft, automatisch Artefakte zu erstellen, Code zu generieren und Probleme zu lösen. Das System nutzt ein hybrides RAG-System mit Vector- und Keyword-Search für präzise Kontextabfrage.

## Architektur

### Phase 1: RAG-Fundament

Das System besteht aus zwei Hauptpfaden:

#### Request-Path (Online)
```
User App → POST /chat → Router/Intent → Retriever (Hybrid) → Context Pack Builder → LLM Adapter → Response
```

#### Ingestion-Path (Offline)
```
Sources → Parser → Chunker → Metadata Enricher → Embeddings + Keyword Index → Vector Store → Versioning
```

### Hauptkomponenten

1. **Router**: Intent-Erkennung und RAG-Entscheidung
2. **Hybrid Retriever**: Kombination aus Vector Search (Embeddings) und Keyword Search
3. **Context Pack Builder**: Token-Budget-Management mit typisierten Chunks
4. **LLM Adapter**: Provider-agnostische Schnittstelle (Ollama lokal)
5. **Ingestion Pipeline**: ThingWorx-spezifische Parser und Chunking

## Features

### Phase 1 - Fundament
- ✅ Hybrid RAG (Vector + Keyword Search)
- ✅ Intent Router mit Filter-Logik
- ✅ ThingWorx-spezifische Chunk-Typen
- ✅ Context Pack mit TYPE-Labels
- ✅ Multi-Tenant KB-Isolation
- ✅ Telemetry & Retrieval-Qualität

### Phase 2 - Produktisierung
- ✅ End-to-End Chat → Spec Flow
- ✅ Guardrails & Safety (nur Create/Update)
- ✅ Execution Layer (idempotent)
- ✅ Spec-Validator
- ✅ Admin Endpoints

### Phase 3 - Enterprise & Skalierung
- ✅ SSO/SAML/OIDC Integration
- ✅ Audit Logs
- ✅ Live ThingWorx Context Connector
- ✅ Workflow Engine mit Human-in-the-Loop
- ✅ Marketplace für Packs/Templates

## Technologie-Stack

- **Backend**: Python 3.11+ (FastAPI)
- **LLM**: Ollama (lokal) - keine OpenAI API Keys erforderlich
- **Embeddings**: sentence-transformers (lokal)
- **Vector Store**: PostgreSQL mit pgvector
- **Keyword Search**: PostgreSQL tsvector/trigram
- **Frontend**: React + TypeScript + TailwindCSS
- **API**: REST + WebSocket für Streaming

## Installation

### Voraussetzungen

- Python 3.11+
- PostgreSQL 15+ mit pgvector Extension
- Ollama installiert und laufend
- Node.js 18+ (für Frontend)

### Backend Setup

```bash
# Repository klonen
git clone https://github.com/HoussemS24/HoussemKiAgent.git
cd HoussemKiAgent

# Python Virtual Environment
python3 -m venv venv
source venv/bin/activate

# Dependencies installieren
pip install -r requirements.txt

# Datenbank initialisieren
python scripts/init_db.py

# Ollama Modell herunterladen
ollama pull llama3.1:8b
ollama pull nomic-embed-text

# Server starten
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

## Verwendung

### 1. Knowledge Base Ingestion

```bash
# ThingWorx Exports importieren
python scripts/ingest.py --source ./data/exports --tenant my-tenant

# Code-Patterns importieren
python scripts/ingest.py --source ./data/patterns --type code-pattern
```

### 2. Chat API

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Baue Monitoring-Dashboard für Operator, die Machine_X.temperature im letzten 24h als Line-Chart zeigt",
    "tenant_id": "my-tenant"
  }'
```

### 3. RAG Retrieval Debug

```bash
curl -X POST http://localhost:8000/api/v1/rag/retrieve \
  -H "Content-Type: application/json" \
  -d '{
    "query": "SetTemperatureService",
    "tenant_id": "my-tenant",
    "filters": {
      "artifact_type": ["SERVICE_DEFINITION", "SERVICE_PATTERN"]
    }
  }'
```

## Projektstruktur

```
HoussemKiAgent/
├── app/
│   ├── main.py                 # FastAPI App Entry Point
│   ├── api/
│   │   ├── chat.py            # Chat Endpoint
│   │   ├── rag.py             # RAG Endpoints
│   │   └── admin.py           # Admin Endpoints
│   ├── core/
│   │   ├── router.py          # Intent Router
│   │   ├── retriever.py       # Hybrid Retriever
│   │   ├── context_builder.py # Context Pack Builder
│   │   └── llm_adapter.py     # Ollama LLM Adapter
│   ├── ingestion/
│   │   ├── parser.py          # ThingWorx Parser
│   │   ├── chunker.py         # Artefakt-spezifisches Chunking
│   │   └── indexer.py         # Vector + Keyword Indexing
│   ├── models/
│   │   ├── chunk.py           # Chunk Datenmodell
│   │   ├── request.py         # Request Log Modell
│   │   └── spec.py            # Spec Actions Modell
│   └── db/
│       ├── postgres.py        # PostgreSQL Connection
│       └── migrations/        # DB Migrations
├── frontend/
│   ├── src/
│   │   ├── components/        # React Components
│   │   ├── pages/             # Pages
│   │   └── api/               # API Client
│   └── package.json
├── data/
│   ├── exports/               # ThingWorx Exports
│   ├── patterns/              # Code Patterns
│   └── seeds/                 # Seed Mashups
├── scripts/
│   ├── init_db.py            # DB Initialization
│   ├── ingest.py             # Ingestion Script
│   └── eval.py               # Evaluation Script
├── tests/
│   ├── test_router.py
│   ├── test_retriever.py
│   └── test_eval.py
├── docs/
│   ├── architecture.md       # Architektur Details
│   ├── api.md               # API Dokumentation
│   └── deployment.md        # Deployment Guide
├── requirements.txt
├── docker-compose.yml
└── README.md
```

## Use-Case Templates

### Dashboard erstellen

```
Baue Monitoring-Dashboard für Operator, 
die Machine_X.temperature + Machine_X.pressure (Historian) im letzten 24h 
als 2 Line-Charts + KPI Tiles zeigt, 
inkl. Zeitraum-Dropdown (1h/6h/24h/7d) und Operator read-only.
```

### Liste/Table-App

```
Baue Liste/Table-App für Maintenance, 
die InfoTable aus Service GetMachines() im Live-Modus (Refresh 30s) 
als Tabelle mit Filter+Sort + Klick auf Detail-View zeigt, 
inkl. Filter status + lastSeen und Admin kann Spalten konfigurieren.
```

### Control Panel

```
Baue Control-Panel für Admin, 
die Services Start/Stop/SetSpeed auf Thing Machine_X im Live-Modus 
als Buttons + Slider (0–100) + Statusanzeige steuert, 
inkl. Confirm-Dialog und Limits (max 80) + nur Admin write.
```

## Chunk-Typen

Das System verwendet typisierte Chunks für präzises Retrieval:

- `THING_DEFINITION`: Thing/Template Definitionen
- `PROPERTY_DEFINITION`: Property Definitionen
- `SERVICE_DEFINITION`: Service Definitionen
- `SERVICE_PATTERN`: Code-Patterns für Services
- `MASHUP_SEED`: Mashup Templates
- `REST_API_SNIPPET`: API Beispiele
- `ERROR_GUIDE`: Fehlerbehandlung
- `NAMING_STANDARD`: Naming Conventions
- `EXAMPLE_SPEC`: Vollständige Beispiele

## Evaluation

```bash
# Mini-Eval ausführen (20 Testqueries)
python scripts/eval.py --testset data/testsets/mini_eval.json

# Metriken:
# - Top-5 Hit Rate (richtiges Chunk in Top-5?)
# - Top-3 Exact Match (für Service-Namen, Fehlercodes)
```

## Roadmap

### ✅ Phase 1 - Fundament (Q1 2026)
- RAG Ingestion & Retrieval MVP
- Hybrid Search (Vector + Keyword)
- ThingWorx-spezifische Parser
- Context Pack Builder
- Mini-Eval

### 🚧 Phase 2 - Produktisierung (Q2 2026)
- End-to-End Chat → Spec Flow
- Guardrails & Safety
- Execution Layer (optional)
- Multi-Tenant Product Ready
- Billing & Packaging

### 📋 Phase 3 - Enterprise (Q3 2026)
- SSO/SAML/OIDC
- Audit Logs & Compliance
- Live ThingWorx Context Connector
- Workflow Engine
- Marketplace für Packs

## Lizenz

MIT License - siehe [LICENSE](LICENSE) für Details.

## Kontakt

- GitHub: [@HoussemS24](https://github.com/HoussemS24)
- Repository: [HoussemKiAgent](https://github.com/HoussemS24/HoussemKiAgent)

## Danksagungen

Basierend auf dem ThingWorx KI-Agent Plan (Phase 1-3) mit Fokus auf lokale LLMs (Ollama) und produktionsreife RAG-Architektur.
