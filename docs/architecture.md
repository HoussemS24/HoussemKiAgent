# HoussemKiAgent - Architektur

## Überblick

HoussemKiAgent ist ein KI-Agent für ThingWorx mit einem hybriden RAG-System (Retrieval-Augmented Generation). Das System nutzt lokale LLMs (Ollama) und ist vollständig produktionsreif.

## Systemarchitektur

### High-Level Architektur

```
┌─────────────┐
│   User App  │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│                    FastAPI Backend                       │
│                                                           │
│  ┌─────────────┐    ┌──────────────┐    ┌────────────┐ │
│  │   Router    │───▶│  Retriever   │───▶│  Context   │ │
│  │  (Intent)   │    │   (Hybrid)   │    │  Builder   │ │
│  └─────────────┘    └──────────────┘    └─────┬──────┘ │
│                                                 │        │
│                                                 ▼        │
│                                          ┌────────────┐ │
│                                          │    LLM     │ │
│                                          │  Adapter   │ │
│                                          └────────────┘ │
└─────────────────────────────────────────────────────────┘
       │                                          │
       ▼                                          ▼
┌─────────────┐                          ┌────────────┐
│  PostgreSQL │                          │   Ollama   │
│  + pgvector │                          │   (lokal)  │
└─────────────┘                          └────────────┘
```

## Komponenten

### 1. Router (Intent + RAG Decision)

**Verantwortlichkeit:**
- Intent-Erkennung (build_thing, build_service, troubleshooting, etc.)
- Entscheidung ob RAG benötigt wird
- Filter-Generierung für Retrieval
- Rückfragen-Modus Erkennung

**Implementierung:**
- Heuristisch (MVP): Keyword-basiert
- Später: Small-Model Router

**Output:**
```python
RouterOutput(
    intent=Intent.BUILD_SERVICE,
    rag_needed=True,
    retrieval_filters={
        "tenant_id": "tenant-123",
        "artifact_type": ["SERVICE_PATTERN", "SERVICE_DEFINITION"],
        "visibility": ["public", "tenant-private"]
    },
    question_mode=False,
    confidence=0.85
)
```

### 2. Hybrid Retriever

**Verantwortlichkeit:**
- Vector Search (Embeddings via pgvector)
- Keyword Search (PostgreSQL tsvector/trigram)
- Score Fusion

**Score Fusion Formel:**
```
finalScore = 0.7 * vectorScore + 0.3 * keywordScore
```

**Vorteile:**
- Vector Search: Gut für semantische Ähnlichkeit
- Keyword Search: Präzise für exakte Begriffe (Service-Namen, Fehlercodes)

### 3. Context Pack Builder

**Verantwortlichkeit:**
- Token Budget Management (max 2-4k Tokens)
- Strukturierung mit TYPE-Labels
- Deduplizierung
- Priorisierung nach Score

**Context Structure:**
```
-- CONTEXT START --

[SECTION: RULES]
Guardrails...

[SECTION: PATTERNS]
[CHUNK id=... score=0.85]
[TYPE: SERVICE_PATTERN]
...

[SECTION: EXAMPLES]
[CHUNK id=... score=0.78]
[TYPE: EXAMPLE_SPEC]
...

-- CONTEXT END --
```

### 4. LLM Adapter

**Verantwortlichkeit:**
- Provider-agnostische Schnittstelle
- Ollama Integration (lokal)
- Text Generation
- Strukturierte Output Generation (JSON)
- Embeddings

**Unterstützte Modelle:**
- LLM: llama3.1:8b
- Embeddings: nomic-embed-text

### 5. Ingestion Pipeline

**Verantwortlichkeit:**
- Parsing (Code, ThingWorx Exports, Seeds)
- Chunking (artefakt-spezifisch)
- Metadata Enrichment
- Embedding Generation
- Indexing (Vector + Keyword)

**Chunk-Typen:**
- `THING_DEFINITION`
- `PROPERTY_DEFINITION`
- `SERVICE_DEFINITION`
- `SERVICE_PATTERN`
- `MASHUP_SEED`
- `REST_API_SNIPPET`
- `ERROR_GUIDE`
- `NAMING_STANDARD`
- `EXAMPLE_SPEC`

## Datenmodell

### Chunks Table

```sql
CREATE TABLE chunks (
    id UUID PRIMARY KEY,
    content TEXT NOT NULL,
    
    -- Metadata
    tenant_id VARCHAR(255),
    visibility VARCHAR(50),
    artifact_type VARCHAR(100),
    entity_type VARCHAR(100),
    entity_name VARCHAR(255),
    version VARCHAR(100),
    tags TEXT[],
    
    -- Embeddings
    embedding vector(768),
    
    -- Full-Text Search
    content_tsvector tsvector,
    
    -- Source
    source_file TEXT,
    source_type VARCHAR(100),
    
    -- Timestamps
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    
    -- Additional
    metadata JSONB
);
```

**Indexes:**
- Vector Index: HNSW für schnelle Similarity Search
- Full-Text Index: GIN auf tsvector
- Trigram Index: GIN für Fuzzy Search
- Standard Indexes: tenant_id, artifact_type, entity_name

### Request Logs Table

```sql
CREATE TABLE request_logs (
    id UUID PRIMARY KEY,
    tenant_id VARCHAR(255),
    conversation_id VARCHAR(255),
    
    message TEXT,
    intent VARCHAR(100),
    rag_used BOOLEAN,
    
    response TEXT,
    spec JSONB,
    
    retrieved_chunk_ids UUID[],
    retrieval_filters JSONB,
    
    -- Usage
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    total_tokens INTEGER,
    embedding_tokens INTEGER,
    
    -- Latency
    router_latency_ms INTEGER,
    retrieval_latency_ms INTEGER,
    llm_latency_ms INTEGER,
    total_latency_ms INTEGER,
    
    created_at TIMESTAMP
);
```

## API Endpoints

### Chat API

```
POST /api/v1/chat/
```

**Request:**
```json
{
  "message": "Baue Monitoring-Dashboard für Operator...",
  "tenant_id": "tenant-123",
  "conversation_id": "conv-456"
}
```

**Response:**
```json
{
  "response": "Ich erstelle ein Monitoring-Dashboard...",
  "intent": "build_mashup",
  "rag_used": true,
  "questions": [],
  "spec": {
    "actions": [...]
  },
  "sources": [
    {
      "chunk_id": "...",
      "artifact_type": "MASHUP_SEED",
      "score": 0.85
    }
  ],
  "usage": {
    "prompt_tokens": 1234,
    "completion_tokens": 567,
    "total_tokens": 1801
  }
}
```

### RAG API

```
POST /api/v1/rag/retrieve
POST /api/v1/rag/embed
GET  /api/v1/rag/health
```

### Admin API

```
POST /api/v1/admin/ingest
GET  /api/v1/admin/stats
GET  /api/v1/admin/health
```

## Sicherheit & Multi-Tenancy

### Tenant Isolation

- Jeder Chunk hat `tenant_id`
- Visibility Levels: `public` / `tenant-private`
- Filter in allen Queries

### Guardrails

- Nur Create/Update (kein Delete)
- Keine Permission-Escalation
- Naming Standards
- Spec-Validator vor Execution

## Performance

### Retrieval Performance

- Vector Search: HNSW Index (< 100ms für 1M Chunks)
- Keyword Search: GIN Index (< 50ms)
- Hybrid Fusion: < 10ms

### LLM Performance

- Ollama lokal: 20-50 tokens/sec (abhängig von Hardware)
- Embedding: < 100ms pro Query

## Skalierung

### Horizontal Scaling

- FastAPI: Mehrere Worker/Replicas
- PostgreSQL: Read Replicas für Retrieval
- Ollama: Mehrere Instanzen mit Load Balancer

### Vertical Scaling

- PostgreSQL: Mehr RAM für Vector Index
- Ollama: GPU für schnellere Inference

## Monitoring & Observability

### Metriken

- Request Latency (Router, Retrieval, LLM)
- Token Usage (Prompt, Completion, Embeddings)
- Retrieval Hit Rate
- Error Rate

### Logging

- Structured Logging (JSON)
- Request/Response Logging
- Retrieval Debug Logs

## Deployment

### Docker Compose (Development)

```bash
docker-compose up -d
```

### Kubernetes (Production)

- FastAPI: Deployment + Service
- PostgreSQL: StatefulSet + PVC
- Ollama: Deployment mit GPU Node Selector

## Roadmap

### Phase 1 - Fundament ✅
- RAG Ingestion & Retrieval MVP
- Hybrid Search
- Context Pack Builder

### Phase 2 - Produktisierung 🚧
- End-to-End Flow
- Execution Layer
- Multi-Tenant Product Ready

### Phase 3 - Enterprise 📋
- SSO/SAML
- Audit Logs
- Live ThingWorx Connector
- Marketplace
