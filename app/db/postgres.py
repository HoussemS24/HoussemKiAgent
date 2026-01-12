"""
PostgreSQL Database Connection mit pgvector
"""

import asyncpg
import logging
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)

# Global Connection Pool
_pool: Optional[asyncpg.Pool] = None


async def init_db():
    """Initialisiert Database Connection Pool"""
    global _pool
    
    try:
        _pool = await asyncpg.create_pool(
            settings.DATABASE_URL,
            min_size=2,
            max_size=10,
            command_timeout=60
        )
        
        logger.info("✅ Database pool created")
        
        # pgvector Extension aktivieren
        async with _pool.acquire() as conn:
            await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            await conn.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
            logger.info("✅ pgvector + pg_trgm extensions enabled")
        
    except Exception as e:
        logger.error(f"Database init error: {e}", exc_info=True)
        raise


async def close_db():
    """Schließt Database Connection Pool"""
    global _pool
    
    if _pool:
        await _pool.close()
        logger.info("Database pool closed")


async def get_db():
    """Dependency für FastAPI"""
    if not _pool:
        await init_db()
    
    async with _pool.acquire() as conn:
        yield conn


async def create_tables():
    """Erstellt Database Tables"""
    
    if not _pool:
        await init_db()
    
    async with _pool.acquire() as conn:
        # Chunks Table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS chunks (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                content TEXT NOT NULL,
                
                -- Metadata
                tenant_id VARCHAR(255),
                visibility VARCHAR(50) NOT NULL DEFAULT 'public',
                artifact_type VARCHAR(100) NOT NULL,
                entity_type VARCHAR(100),
                entity_name VARCHAR(255),
                version VARCHAR(100),
                tags TEXT[],
                
                -- Embeddings
                embedding vector(768),
                
                -- Source Info
                source_file TEXT,
                source_type VARCHAR(100),
                
                -- Timestamps
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW(),
                
                -- Additional Metadata (JSONB)
                metadata JSONB DEFAULT '{}'::jsonb
            )
        """)
        
        # Indexes
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_chunks_tenant 
            ON chunks(tenant_id)
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_chunks_artifact_type 
            ON chunks(artifact_type)
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_chunks_entity_name 
            ON chunks(entity_name)
        """)
        
        # Vector Index (HNSW für schnelle Similarity Search)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_chunks_embedding 
            ON chunks USING hnsw (embedding vector_cosine_ops)
        """)
        
        # Full-Text Search Index (tsvector)
        await conn.execute("""
            ALTER TABLE chunks 
            ADD COLUMN IF NOT EXISTS content_tsvector tsvector 
            GENERATED ALWAYS AS (to_tsvector('english', content)) STORED
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_chunks_content_tsvector 
            ON chunks USING gin(content_tsvector)
        """)
        
        # Trigram Index für Fuzzy Search
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_chunks_content_trigram 
            ON chunks USING gin(content gin_trgm_ops)
        """)
        
        logger.info("✅ Database tables created")
        
        # Request Logs Table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS request_logs (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                tenant_id VARCHAR(255),
                conversation_id VARCHAR(255),
                
                -- Request
                message TEXT NOT NULL,
                intent VARCHAR(100),
                rag_used BOOLEAN DEFAULT FALSE,
                
                -- Response
                response TEXT,
                spec JSONB,
                
                -- Retrieval
                retrieved_chunk_ids UUID[],
                retrieval_filters JSONB,
                
                -- Usage
                prompt_tokens INTEGER DEFAULT 0,
                completion_tokens INTEGER DEFAULT 0,
                total_tokens INTEGER DEFAULT 0,
                embedding_tokens INTEGER DEFAULT 0,
                
                -- Latency
                router_latency_ms INTEGER,
                retrieval_latency_ms INTEGER,
                llm_latency_ms INTEGER,
                total_latency_ms INTEGER,
                
                -- Timestamps
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_request_logs_tenant 
            ON request_logs(tenant_id)
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_request_logs_created_at 
            ON request_logs(created_at DESC)
        """)
        
        logger.info("✅ Request logs table created")
