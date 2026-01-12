"""
Hybrid Retriever - Vector + Keyword Search
"""

from typing import List, Dict, Optional
import logging
import numpy as np

from app.core.config import settings
from app.models.chunk import Chunk

logger = logging.getLogger(__name__)


class HybridRetriever:
    """
    Hybrid Retriever kombiniert:
    - Vector Search (Embeddings)
    - Keyword Search (PostgreSQL tsvector/trigram)
    
    Score Fusion: finalScore = 0.7 * vectorScore + 0.3 * keywordScore
    """
    
    def __init__(self, db_session):
        self.db = db_session
        self.vector_weight = settings.HYBRID_VECTOR_WEIGHT
        self.keyword_weight = settings.HYBRID_KEYWORD_WEIGHT
        self.top_k = settings.TOP_K_RETRIEVAL
    
    async def retrieve(
        self,
        query: str,
        query_embedding: List[float],
        filters: Optional[Dict] = None,
        top_k: Optional[int] = None
    ) -> List[Dict]:
        """
        Hybrid Retrieval
        
        Args:
            query: Suchquery
            query_embedding: Query Embedding Vector
            filters: Filter (tenant_id, artifact_type, etc.)
            top_k: Anzahl Ergebnisse
            
        Returns:
            Liste von Chunks mit Scores
        """
        k = top_k or self.top_k
        
        # Vector Search
        vector_results = await self._vector_search(
            query_embedding,
            filters,
            k * 2  # Mehr holen für Fusion
        )
        
        # Keyword Search
        keyword_results = await self._keyword_search(
            query,
            filters,
            k * 2
        )
        
        # Merge & Score Fusion
        merged_results = self._merge_and_score(
            vector_results,
            keyword_results
        )
        
        # Top-K
        final_results = sorted(
            merged_results,
            key=lambda x: x["final_score"],
            reverse=True
        )[:k]
        
        logger.info(
            f"Retrieval: query='{query[:50]}...', "
            f"vector_results={len(vector_results)}, "
            f"keyword_results={len(keyword_results)}, "
            f"final_results={len(final_results)}"
        )
        
        return final_results
    
    async def _vector_search(
        self,
        embedding: List[float],
        filters: Optional[Dict],
        k: int
    ) -> List[Dict]:
        """Vector Search mit pgvector"""
        
        # SQL Query mit pgvector
        query = """
        SELECT 
            id,
            content,
            metadata,
            artifact_type,
            entity_name,
            1 - (embedding <=> $1::vector) as similarity
        FROM chunks
        WHERE 1=1
        """
        
        params = [embedding]
        
        # Filter anwenden
        if filters:
            if "tenant_id" in filters:
                query += " AND tenant_id = $2"
                params.append(filters["tenant_id"])
            
            if "artifact_type" in filters:
                query += f" AND artifact_type = ANY($3)"
                params.append(filters["artifact_type"])
            
            if "visibility" in filters:
                query += f" AND visibility = ANY($4)"
                params.append(filters["visibility"])
        
        query += f" ORDER BY embedding <=> $1::vector LIMIT {k}"
        
        # Execute
        try:
            results = await self.db.fetch(query, *params)
            
            return [
                {
                    "chunk_id": row["id"],
                    "content": row["content"],
                    "metadata": row["metadata"],
                    "artifact_type": row["artifact_type"],
                    "entity_name": row["entity_name"],
                    "vector_score": float(row["similarity"])
                }
                for row in results
            ]
        except Exception as e:
            logger.error(f"Vector search error: {e}")
            return []
    
    async def _keyword_search(
        self,
        query: str,
        filters: Optional[Dict],
        k: int
    ) -> List[Dict]:
        """Keyword Search mit PostgreSQL tsvector"""
        
        # SQL Query mit tsvector
        sql_query = """
        SELECT 
            id,
            content,
            metadata,
            artifact_type,
            entity_name,
            ts_rank(content_tsvector, plainto_tsquery('english', $1)) as rank
        FROM chunks
        WHERE content_tsvector @@ plainto_tsquery('english', $1)
        """
        
        params = [query]
        
        # Filter anwenden
        if filters:
            if "tenant_id" in filters:
                sql_query += " AND tenant_id = $2"
                params.append(filters["tenant_id"])
            
            if "artifact_type" in filters:
                sql_query += f" AND artifact_type = ANY($3)"
                params.append(filters["artifact_type"])
            
            if "visibility" in filters:
                sql_query += f" AND visibility = ANY($4)"
                params.append(filters["visibility"])
        
        sql_query += f" ORDER BY rank DESC LIMIT {k}"
        
        # Execute
        try:
            results = await self.db.fetch(sql_query, *params)
            
            return [
                {
                    "chunk_id": row["id"],
                    "content": row["content"],
                    "metadata": row["metadata"],
                    "artifact_type": row["artifact_type"],
                    "entity_name": row["entity_name"],
                    "keyword_score": float(row["rank"])
                }
                for row in results
            ]
        except Exception as e:
            logger.error(f"Keyword search error: {e}")
            return []
    
    def _merge_and_score(
        self,
        vector_results: List[Dict],
        keyword_results: List[Dict]
    ) -> List[Dict]:
        """
        Merge und Score Fusion
        finalScore = 0.7 * vectorScore + 0.3 * keywordScore
        """
        
        # Alle Chunk IDs sammeln
        all_chunk_ids = set()
        chunk_map = {}
        
        for result in vector_results:
            chunk_id = result["chunk_id"]
            all_chunk_ids.add(chunk_id)
            chunk_map[chunk_id] = result.copy()
            chunk_map[chunk_id]["vector_score_norm"] = result["vector_score"]
            chunk_map[chunk_id]["keyword_score_norm"] = 0.0
        
        for result in keyword_results:
            chunk_id = result["chunk_id"]
            all_chunk_ids.add(chunk_id)
            
            if chunk_id not in chunk_map:
                chunk_map[chunk_id] = result.copy()
                chunk_map[chunk_id]["vector_score_norm"] = 0.0
            
            chunk_map[chunk_id]["keyword_score_norm"] = result["keyword_score"]
        
        # Normalize Scores auf 0..1
        if vector_results:
            max_vector = max(r["vector_score"] for r in vector_results)
            if max_vector > 0:
                for chunk_id in chunk_map:
                    chunk_map[chunk_id]["vector_score_norm"] /= max_vector
        
        if keyword_results:
            max_keyword = max(r["keyword_score"] for r in keyword_results)
            if max_keyword > 0:
                for chunk_id in chunk_map:
                    if chunk_map[chunk_id]["keyword_score_norm"] > 0:
                        chunk_map[chunk_id]["keyword_score_norm"] /= max_keyword
        
        # Final Score berechnen
        merged = []
        for chunk_id, chunk in chunk_map.items():
            final_score = (
                self.vector_weight * chunk["vector_score_norm"] +
                self.keyword_weight * chunk["keyword_score_norm"]
            )
            
            chunk["final_score"] = final_score
            merged.append(chunk)
        
        return merged
