"""
Application configuration
"""
from pathlib import Path
from typing import List, Dict, Any
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    app_name: str = "Financial Formula Extractor"
    app_version: str = "2.0.0"
    debug: bool = True
    
    # Paths
    base_dir: Path = Path(__file__).parent.parent
    data_dir: Path = base_dir / "data"
    uploads_dir: Path = data_dir / "uploads"
    processed_dir: Path = data_dir / "processed"
    cache_dir: Path = data_dir / "cache"
    models_dir: Path = data_dir / "models"
    outputs_dir: Path = base_dir / "outputs"
    formulas_dir: Path = outputs_dir / "formulas"
    templates_dir: Path = outputs_dir / "templates"
    logs_dir: Path = base_dir / "logs"
    
    # Models
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    llm_model_path: str = str(models_dir / "llama-3-8b-instruct.Q4_K_M.gguf")
    
    # LLM Configuration
    llm_max_tokens: int = 2048
    llm_temperature: float = 0.1
    llm_top_p: float = 0.9
    llm_n_ctx: int = 4096
    llm_n_threads: int = 4
    
    # GCP Vertex AI Configuration
    gcp_project_id: str = ""
    gcp_location: str = "us-central1"
    gcp_model: str = "gemini-1.5-pro"  # Best model for accuracy
    
    # LLM Strategy: vertex_ai, gguf, hybrid
    llm_strategy: str = "vertex_ai"  # Use Vertex AI everywhere
    fallback_to_gguf: bool = True  # Fallback to GGUF if Vertex AI fails
    enable_formula_library: bool = False  # Use AI for everything
    
    # Cost Control
    max_cost_per_request: float = 0.10
    
    # Processing
    chunk_max_tokens: int = 512
    chunk_overlap: int = 50
    max_chunks_per_extraction: int = 3
    
    # Discovery
    discovery_top_k: int = 10
    discovery_min_confidence: float = 0.3
    
    # Extraction
    extraction_timeout: int = 45  # seconds (increased for complex formulas)
    extraction_max_retries: int = 3  # increased retries
    verification_timeout: int = 10  # increased verification time
    
    # Caching
    enable_cache: bool = True
    cache_ttl: int = 86400  # 24 hours
    
    # Financial Keywords & Ontology
    calculation_cues: List[str] = [
        "shall equal", "shall mean", "shall be", "is equal to",
        "calculated as", "computed as", "determined by",
        "divided by", "multiplied by", "times", "plus", "minus",
        "sum of", "product of", "ratio of", "average of",
        "minimum of", "maximum of", "lesser of", "greater of"
    ]
    
    financial_terms: List[str] = [
        "DSCR", "debt service coverage ratio", "debt service coverage",
        "LTV", "loan to value", "loan-to-value",
        "debt yield", "debt service", "net operating income", "NOI",
        "EBITDA", "gross income", "operating expenses",
        "principal", "interest", "amortization",
        "coverage ratio", "liquidity", "covenant"
    ]
    
    time_unit_hints: List[str] = [
        "annual", "annually", "monthly", "quarterly",
        "TTM", "trailing twelve months", "rolling",
        "YTD", "year to date", "period"
    ]
    
    numeric_indicators: List[str] = [
        "%", "percent", "percentage", "basis points", "bps",
        "million", "thousand", "MM", "K"
    ]
    
    section_priors: Dict[str, float] = {
        "definitions": 1.5,
        "covenants": 2.0,
        "financial covenants": 2.5,
        "reporting": 1.3,
        "calculations": 2.2,
        "schedules": 1.8,
        "exhibits": 1.5
    }
    
    # Operation Palette
    valid_operations: List[str] = [
        "ADD", "SUBTRACT", "MULTIPLY", "DIVIDE",
        "SUM", "AVERAGE", "MIN", "MAX",
        "IF", "GREATER_THAN", "LESS_THAN",
        "ROLLING_SUM", "ROLLING_AVG",
        "LAG", "ANNUALIZE"
    ]
    
    # Variable Types
    valid_var_types: List[str] = [
        "currency", "percentage", "ratio", "count",
        "time_period", "date", "boolean"
    ]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
settings = Settings()

# Ensure directories exist
for directory in [
    settings.uploads_dir,
    settings.processed_dir,
    settings.cache_dir,
    settings.models_dir,
    settings.formulas_dir,
    settings.templates_dir,
    settings.logs_dir
]:
    directory.mkdir(parents=True, exist_ok=True)

