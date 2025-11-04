"""
Resolution-related schemas
"""
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from .formula import VariableType


class VariableValue(BaseModel):
    """Value of a variable"""
    variable_name: str
    value: Any
    var_type: VariableType
    unit: Optional[str] = None
    source: str  # "user_input", "calculated", "default"
    timestamp: datetime = Field(default_factory=datetime.now)


class ResolutionStep(BaseModel):
    """A single step in formula resolution"""
    step_number: int
    operation_id: str
    operation_type: str
    formula_expression: str
    inputs: Dict[str, Any]
    output_variable: str
    output_value: Any
    explanation: str


class ResolutionResult(BaseModel):
    """Result of formula resolution"""
    formula_id: str
    formula_name: str
    success: bool
    
    # Values
    variable_values: List[VariableValue]
    
    # Step-by-step trace
    resolution_steps: List[ResolutionStep]
    
    # Final result
    final_output_variable: str
    final_output_value: Optional[Any] = None
    
    # Metadata
    missing_inputs: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    resolution_time_seconds: float
    timestamp: datetime = Field(default_factory=datetime.now)




