"""
Formula-related schemas
"""
from datetime import datetime
from typing import List, Dict, Any, Optional
from enum import Enum
from pydantic import BaseModel, Field


class VariableType(str, Enum):
    """Types of variables"""
    CURRENCY = "currency"
    PERCENTAGE = "percentage"
    RATIO = "ratio"
    COUNT = "count"
    TIME_PERIOD = "time_period"
    DATE = "date"
    BOOLEAN = "boolean"


class OperationType(str, Enum):
    """Types of operations"""
    ADD = "ADD"
    SUBTRACT = "SUBTRACT"
    MULTIPLY = "MULTIPLY"
    DIVIDE = "DIVIDE"
    SUM = "SUM"
    AVERAGE = "AVERAGE"
    MIN = "MIN"
    MAX = "MAX"
    IF = "IF"
    GREATER_THAN = "GREATER_THAN"
    LESS_THAN = "LESS_THAN"
    ROLLING_SUM = "ROLLING_SUM"
    ROLLING_AVG = "ROLLING_AVG"
    LAG = "LAG"
    ANNUALIZE = "ANNUALIZE"


class Variable(BaseModel):
    """Variable definition"""
    name: str
    description: str
    var_type: VariableType
    unit: Optional[str] = None
    is_input: bool = True  # True if user must provide, False if calculated
    default_value: Optional[Any] = None
    constraints: Optional[Dict[str, Any]] = None  # e.g., {"min": 0, "max": 100}


class Operation(BaseModel):
    """Operation definition"""
    operation_id: str
    operation_type: OperationType
    output_variable: str
    dependencies: List[str]  # Variable names this operation depends on
    formula_expression: str  # Human-readable formula
    parameters: Optional[Dict[str, Any]] = None  # For operations like ROLLING (window_size)


class Provenance(BaseModel):
    """Provenance information"""
    doc_id: str
    chunk_ids: List[str]
    pages: List[int]
    extraction_timestamp: datetime = Field(default_factory=datetime.now)
    confidence_score: float
    model_version: str = "2.0.0"


class FormulaSpec(BaseModel):
    """Complete formula specification"""
    formula_id: str
    formula_name: str
    description: str
    category: Optional[str] = None  # e.g., "Debt Service", "Liquidity", "Leverage"
    
    # Core components
    variables: List[Variable]
    operations: List[Operation]
    
    # DAG representation (operation_id → [dependent_operation_ids])
    dag: Dict[str, List[str]] = Field(default_factory=dict)
    
    # Final output
    final_output_variable: str
    
    # Metadata
    provenance: Provenance
    tags: List[str] = Field(default_factory=list)
    
    class Config:
        use_enum_values = True


class FormulaCandidate(BaseModel):
    """Formula candidate discovered in document"""
    candidate_id: str
    formula_name: str
    confidence: float
    top_chunks: List[str]  # Chunk IDs
    pages: List[int]
    snippet: str
    category: Optional[str] = None




