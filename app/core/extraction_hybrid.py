"""
Hybrid Formula Extraction
Smart routing: Vertex AI → Library → GGUF fallback (Vertex AI primary as per user request)
"""
import logging
from typing import Optional

from app.config import settings
from app.schemas.extraction import ExtractionRequest, ExtractionResponse, ContextPack
from app.core.extraction import formula_extractor as gguf_extractor

# Try to import Vertex AI extractor (may not be available)
try:
    from app.core.extraction_vertex import vertex_ai_extractor
    VERTEX_AVAILABLE = vertex_ai_extractor.available
except Exception:
    VERTEX_AVAILABLE = False
    vertex_ai_extractor = None

logger = logging.getLogger(__name__)


class HybridExtractor:
    """Smart routing between extraction methods for optimal speed and cost"""
    
    # Known formulas that can use library (instant, free)
    LIBRARY_FORMULAS = {
        "dscr", "debt service coverage ratio", "debt service coverage",
        "noi", "net operating income",
        "ltv", "loan to value", "loan-to-value",
        "interest coverage",
        "gross income"
    }
    
    def __init__(self):
        self.vertex_available = VERTEX_AVAILABLE
        logger.info("🔄 Hybrid Extractor initialized")
        logger.info(f"   📚 Formula Library: {'✅ Enabled' if settings.enable_formula_library else '❌ Disabled'}")
        logger.info(f"   ☁️  Vertex AI: {'✅ Available' if self.vertex_available else '❌ Not configured'}")
        logger.info(f"   💻 Local GGUF: {'✅ Available' if gguf_extractor.llm else '❌ Not loaded'}")
    
    def extract(
        self,
        request: ExtractionRequest,
        context_pack: ContextPack
    ) -> ExtractionResponse:
        """Extract using best available method"""
        
        formula_lower = request.formula_name.lower()
        
        # ═══════════════════════════════════════════════════════
        # Strategy: Vertex AI First (as per user request)
        # User wants Vertex AI for everything, no hardcoded library
        # ═══════════════════════════════════════════════════════
        if settings.llm_strategy == "vertex_ai" and self.vertex_available:
            try:
                logger.info(f"☁️  Using Vertex AI ({settings.gcp_model}) for {request.formula_name}...")
                response = vertex_ai_extractor.extract(request, context_pack)
                
                if response.success:
                    logger.info(f"✅ Vertex AI extraction successful ({response.extraction_time_seconds:.2f}s)")
                    return response
                else:
                    logger.warning(f"⚠️  Vertex AI extraction failed: {response.validation_errors}")
                    
            except Exception as e:
                logger.error(f"❌ Vertex AI error: {e}")
        
        # ═══════════════════════════════════════════════════════
        # Fallback 1: Formula Library (if enabled)
        # ═══════════════════════════════════════════════════════
        elif settings.enable_formula_library and self._is_library_formula(formula_lower):
            logger.info(f"📚 Using formula library for {request.formula_name} (instant, $0)")
            return gguf_extractor._create_fallback_response(
                request, context_pack, "Using formula library", 0.001
            )
        
        # ═══════════════════════════════════════════════════════
        # Fallback 2: Vertex AI (if hybrid mode)
        # ═══════════════════════════════════════════════════════
        elif settings.llm_strategy == "hybrid" and self.vertex_available:
            try:
                logger.info(f"☁️  Trying Vertex AI for {request.formula_name}...")
                response = vertex_ai_extractor.extract(request, context_pack)
                
                if response.success:
                    logger.info(f"✅ Vertex AI extraction successful ({response.extraction_time_seconds:.2f}s)")
                    return response
                else:
                    logger.warning(f"⚠️  Vertex AI extraction failed, trying fallback...")
                    
            except Exception as e:
                logger.error(f"❌ Vertex AI error: {e}")
        
        # ═══════════════════════════════════════════════════════
        # Fallback 3: Local GGUF (if enabled)
        # ═══════════════════════════════════════════════════════
        if settings.fallback_to_gguf and gguf_extractor.llm:
            logger.info(f"💻 Using local GGUF for {request.formula_name} (slow but free)")
            return gguf_extractor.extract(request, context_pack)
        
        # ═══════════════════════════════════════════════════════
        # Last Resort: Error
        # ═══════════════════════════════════════════════════════
        logger.error(f"❌ All extraction methods failed for {request.formula_name}")
        return ExtractionResponse(
            success=False,
            formula_spec=None,
            raw_llm_output="",
            parsed_json=None,
            validation_errors=["No extraction method available"],
            extraction_time_seconds=0.0
        )
    
    def _is_library_formula(self, formula_name: str) -> bool:
        """Check if formula is in library"""
        return any(known in formula_name for known in self.LIBRARY_FORMULAS)
    
    def get_status(self) -> dict:
        """Get status of all extraction methods"""
        return {
            "formula_library": {
                "available": settings.enable_formula_library,
                "formulas": list(self.LIBRARY_FORMULAS),
                "speed": "instant",
                "cost": "$0"
            },
            "vertex_ai": {
                "available": self.vertex_available,
                "model": settings.gcp_model if self.vertex_available else None,
                "speed": "0.5-2s",
                "cost": "$0.001-0.005"
            },
            "local_gguf": {
                "available": gguf_extractor.llm is not None,
                "model": "llama-3-8b-instruct" if gguf_extractor.llm else None,
                "speed": "5-30s",
                "cost": "$0"
            },
            "strategy": settings.llm_strategy
        }


# Global instance
hybrid_extractor = HybridExtractor()

