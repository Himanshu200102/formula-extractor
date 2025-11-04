"""
Document-related schemas
"""
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class DocumentMetadata(BaseModel):
    """Metadata for an uploaded document"""
    doc_id: str
    filename: str
    upload_timestamp: datetime = Field(default_factory=datetime.now)
    total_pages: int
    total_chunks: int
    file_size: int
    file_hash: str
    processing_status: str = "pending"  # pending, processing, completed, failed
    

class ChunkMetadata(BaseModel):
    """Metadata for a document chunk"""
    chunk_id: str
    doc_id: str
    text: str
    page: int
    chunk_index: int
    section: Optional[str] = None
    heading: Optional[str] = None
    chunk_type: str = "text"  # text, table, heading, definition
    tokens: int
    char_start: int
    char_end: int


class FeatureVector(BaseModel):
    """Feature vector for a chunk"""
    # Dense embeddings
    dense_embedding: Optional[List[float]] = None
    text_stripped_embedding: Optional[List[float]] = None
    
    # Keyword features (cue → count)
    keyword_features: Dict[str, int] = Field(default_factory=dict)
    
    # Numeric flags
    has_numbers: bool = False
    has_operators: bool = False
    has_ratios: bool = False
    has_percentages: bool = False
    
    # Financial patterns
    has_calculations: bool = False
    has_covenants: bool = False
    has_exclusions: bool = False
    
    # Metadata
    section_prior: float = 1.0
    time_unit_hints: List[str] = Field(default_factory=list)
    numeric_indicators: List[str] = Field(default_factory=list)
    highlight_flag: bool = False
    ocr_confidence: float = 1.0


class EnrichedChunk(BaseModel):
    """Chunk with extracted features"""
    metadata: ChunkMetadata
    features: FeatureVector
    
    class Config:
        arbitrary_types_allowed = True




