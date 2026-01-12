"""
Chunk Datenmodell
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, List
from datetime import datetime
from enum import Enum


class ArtifactType(str, Enum):
    """Artifact Types für ThingWorx"""
    THING_DEFINITION = "THING_DEFINITION"
    PROPERTY_DEFINITION = "PROPERTY_DEFINITION"
    SERVICE_DEFINITION = "SERVICE_DEFINITION"
    SERVICE_PATTERN = "SERVICE_PATTERN"
    MASHUP_SEED = "MASHUP_SEED"
    REST_API_SNIPPET = "REST_API_SNIPPET"
    ERROR_GUIDE = "ERROR_GUIDE"
    NAMING_STANDARD = "NAMING_STANDARD"
    EXAMPLE_SPEC = "EXAMPLE_SPEC"


class Visibility(str, Enum):
    """Visibility Levels"""
    PUBLIC = "public"
    TENANT_PRIVATE = "tenant-private"


class Chunk(BaseModel):
    """
    Chunk Model für RAG System
    
    Pflichtfelder:
    - tenant_id: Tenant Isolation
    - visibility: public / tenant-private
    - artifact_type: Enum
    - entity_type + entity_name: z.B. Thing + Machine_X
    - version: KB Version oder Commit Hash
    - tags: z.B. ["grid", "infotable", "403"]
    """
    
    id: Optional[str] = None
    content: str = Field(..., description="Chunk Content")
    
    # Metadata
    tenant_id: Optional[str] = Field(None, description="Tenant ID für Isolation")
    visibility: Visibility = Field(Visibility.PUBLIC, description="Visibility Level")
    artifact_type: ArtifactType = Field(..., description="Artifact Type")
    
    entity_type: Optional[str] = Field(None, description="Entity Type (Thing, Service, etc.)")
    entity_name: Optional[str] = Field(None, description="Entity Name")
    
    version: Optional[str] = Field(None, description="KB Version oder Commit Hash")
    tags: List[str] = Field(default_factory=list, description="Tags für Filtering")
    
    # Embeddings
    embedding: Optional[List[float]] = Field(None, description="Vector Embedding")
    
    # Source Info
    source_file: Optional[str] = Field(None, description="Source File Path")
    source_type: Optional[str] = Field(None, description="Source Type (repo, export, seed)")
    
    # Timestamps
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    # Additional Metadata
    metadata: Dict = Field(default_factory=dict, description="Additional Metadata")
    
    class Config:
        use_enum_values = True


class ChunkCreate(BaseModel):
    """Chunk Creation Model"""
    content: str
    tenant_id: Optional[str] = None
    visibility: Visibility = Visibility.PUBLIC
    artifact_type: ArtifactType
    entity_type: Optional[str] = None
    entity_name: Optional[str] = None
    version: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    source_file: Optional[str] = None
    source_type: Optional[str] = None
    metadata: Dict = Field(default_factory=dict)


class ChunkQuery(BaseModel):
    """Chunk Query Model"""
    query: str
    tenant_id: Optional[str] = None
    artifact_types: Optional[List[ArtifactType]] = None
    visibility: Optional[List[Visibility]] = None
    tags: Optional[List[str]] = None
    top_k: int = 10
