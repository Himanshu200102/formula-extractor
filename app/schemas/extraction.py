"""
Extraction-related schemas
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from .formula import FormulaSpec


class ContextComponent(BaseModel):
    """A single context component"""
    chunk_id: str
    text: str
    page: int
    relevance_score: float
    section: Optional[str] = None


class ContextPack(BaseModel):
    """Context package for extraction"""
    context_pack_id: str
    doc_id: str
    formula_name: str
    components: List[ContextComponent]
    total_tokens: int
    confidence: float


class ExtractionRequest(BaseModel):
    """Request for formula extraction"""
    doc_id: str
    formula_name: str
    context_pack_id: str
    max_tokens: int = 2048
    temperature: float = 0.1


class ExtractionResponse(BaseModel):
    """Response from formula extraction"""
    success: bool
    formula_spec: Optional[FormulaSpec] = None
    raw_llm_output: str
    parsed_json: Optional[Dict[str, Any]] = None
    validation_errors: List[str] = Field(default_factory=list)
    retry_count: int = 0
    extraction_time_seconds: float
    repaired: bool = False




