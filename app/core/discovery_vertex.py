"""
Vertex AI-Powered Formula Discovery
Automatically detects ALL formulas in a PDF using Gemini 1.5 Pro
"""
import json
import time
import logging
from typing import List, Dict, Any
from datetime import datetime

try:
    from google.cloud import aiplatform
    from vertexai.preview.generative_models import GenerativeModel, GenerationConfig
    import vertexai
    VERTEX_AI_AVAILABLE = True
except ImportError:
    VERTEX_AI_AVAILABLE = False

from app.config import settings
from app.schemas.document import EnrichedChunk
from app.schemas.formula import FormulaCandidate

logger = logging.getLogger(__name__)


class VertexAIFormulaDiscovery:
    """Discovers ALL formulas in PDF using Vertex AI Gemini"""
    
    def __init__(self):
        self.model = None
        self.available = VERTEX_AI_AVAILABLE
        if self.available:
            self._initialize_vertex_ai()
    
    def _initialize_vertex_ai(self):
        """Initialize Vertex AI client"""
        try:
            if not settings.gcp_project_id:
                logger.warning("GCP_PROJECT_ID not set. Vertex AI discovery disabled.")
                self.available = False
                return
            
            # Initialize Vertex AI
            vertexai.init(
                project=settings.gcp_project_id,
                location=settings.gcp_location
            )
            
            # Use Gemini 1.5 Pro for discovery (better at complex analysis)
            self.model = GenerativeModel(
                model_name=settings.gcp_model,  # gemini-1.5-pro
                generation_config=GenerationConfig(
                    temperature=0.2,  # Slightly higher for better creativity in finding formulas
                    top_p=0.9,
                    top_k=40,
                    max_output_tokens=4096,  # More tokens for comprehensive discovery
                    response_mime_type="application/json"
                )
            )
            
            logger.info(f"✅ Vertex AI Discovery initialized: {settings.gcp_model}")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Vertex AI Discovery: {e}")
            self.model = None
            self.available = False
    
    def discover_formulas(
        self,
        doc_id: str,
        enriched_chunks: List[EnrichedChunk]
    ) -> List[FormulaCandidate]:
        """
        Discover ALL formulas in document using Vertex AI
        
        Returns:
            List of FormulaCandidate sorted by confidence
        """
        if not self.available or not self.model:
            logger.warning("Vertex AI not available, falling back to rule-based discovery")
            return []
        
        start_time = time.time()
        logger.info(f"🔍 Discovering formulas with Vertex AI Gemini for document {doc_id}")
        
        try:
            # Combine all chunks into a comprehensive context
            full_context = self._prepare_context(enriched_chunks)
            
            # Build discovery prompt
            prompt = self._build_discovery_prompt(full_context)
            
            # Generate with Gemini
            response = self.model.generate_content(prompt)
            raw_output = response.text
            
            # Parse JSON response
            parsed_json = json.loads(raw_output)
            
            # Build candidates
            candidates = self._build_candidates(
                doc_id,
                parsed_json,
                enriched_chunks
            )
            
            elapsed = time.time() - start_time
            logger.info(f"✅ Discovered {len(candidates)} formulas in {elapsed:.2f}s (Vertex AI)")
            
            return candidates
            
        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"❌ Vertex AI discovery failed: {e}")
            return []
    
    def _prepare_context(self, chunks: List[EnrichedChunk]) -> str:
        """Prepare document context for discovery"""
        
        # Sort chunks by page and position
        sorted_chunks = sorted(chunks, key=lambda c: (c.metadata.page, c.metadata.chunk_id))
        
        # Combine text with page markers
        context_parts = []
        current_page = None
        
        for chunk in sorted_chunks:
            if chunk.metadata.page != current_page:
                current_page = chunk.metadata.page
                context_parts.append(f"\n\n=== PAGE {current_page} ===\n")
            
            context_parts.append(chunk.metadata.text)
        
        # Limit total context to fit in model (keep most relevant parts)
        full_text = "\n".join(context_parts)
        
        # Gemini 1.5 Pro has 1M token context, but we'll be reasonable
        max_chars = 30000  # ~7500 tokens
        if len(full_text) > max_chars:
            # Prioritize chunks with calculation cues
            priority_chunks = [
                c for c in sorted_chunks
                if c.features.has_calculations or c.features.has_ratios
            ]
            
            if priority_chunks:
                context_parts = []
                for chunk in priority_chunks[:20]:  # Top 20 most relevant
                    context_parts.append(f"[Page {chunk.metadata.page}]\n{chunk.metadata.text}\n")
                full_text = "\n".join(context_parts)[:max_chars]
        
        return full_text
    
    def _build_discovery_prompt(self, context: str) -> str:
        """Build prompt for formula discovery"""
        
        prompt = f"""You are an expert financial document analyzer. Your task is to identify ALL financial formulas, calculations, and metrics defined in this document.

DOCUMENT TEXT:
{context}

TASK:
1. Read the entire document carefully
2. Identify EVERY formula, calculation, or metric that is defined or explained
3. For each formula found, extract:
   - Formula name (e.g., "DSCR", "Net Operating Income", "Loan-to-Value")
   - Category (e.g., "Debt Service", "Leverage", "Income", "Liquidity")
   - Confidence (0.0-1.0) - how certain you are this is a formula definition
   - Brief snippet showing where it was found
   - Page numbers where it appears
   - A 1-2 sentence description

IMPORTANT:
- Include ALL formulas, even if they seem simple
- Look for keywords like: "shall equal", "calculated as", "means", "defined as", "ratio of", "divided by"
- Include acronyms (DSCR, LTV, NOI) and full names
- Include both explicitly defined formulas AND implied calculations
- Be thorough - we want to find EVERYTHING

REQUIRED JSON OUTPUT FORMAT:
{{
  "total_formulas_found": <number>,
  "formulas": [
    {{
      "formula_name": "string",
      "category": "string",
      "confidence": <float 0.0-1.0>,
      "description": "string",
      "pages": [<int>],
      "snippet": "string (first 200 chars of defining text)",
      "keywords_found": ["list of relevant keywords"]
    }}
  ]
}}

Return ONLY the JSON object (no explanation, just JSON):"""
        
        return prompt
    
    def _build_candidates(
        self,
        doc_id: str,
        parsed_json: Dict[str, Any],
        chunks: List[EnrichedChunk]
    ) -> List[FormulaCandidate]:
        """Build FormulaCandidate objects from Vertex AI response"""
        
        candidates = []
        
        for formula_data in parsed_json.get("formulas", []):
            # Match to relevant chunks
            formula_name = formula_data["formula_name"]
            pages = formula_data.get("pages", [])
            
            # Find chunks that mention this formula
            relevant_chunks = self._find_relevant_chunks(
                formula_name,
                pages,
                chunks
            )
            
            # Create candidate
            candidate = FormulaCandidate(
                candidate_id=f"{doc_id}_{formula_name.replace(' ', '_').replace('/', '_')}",
                formula_name=formula_name,
                confidence=formula_data.get("confidence", 0.8),
                top_chunks=[c.metadata.chunk_id for c in relevant_chunks[:5]],
                pages=pages if pages else [c.metadata.page for c in relevant_chunks[:1]],
                snippet=formula_data.get("snippet", "")[:200],
                category=formula_data.get("category", "Other")
            )
            
            candidates.append(candidate)
        
        # Sort by confidence
        candidates.sort(key=lambda x: x.confidence, reverse=True)
        
        return candidates
    
    def _find_relevant_chunks(
        self,
        formula_name: str,
        pages: List[int],
        chunks: List[EnrichedChunk]
    ) -> List[EnrichedChunk]:
        """Find chunks most relevant to a formula"""
        
        formula_lower = formula_name.lower()
        relevant = []
        
        for chunk in chunks:
            # Filter by page if specified
            if pages and chunk.metadata.page not in pages:
                continue
            
            text_lower = chunk.metadata.text.lower()
            
            # Check for formula name or keywords
            if formula_lower in text_lower:
                relevant.append(chunk)
            elif any(keyword in text_lower for keyword in formula_name.lower().split()):
                relevant.append(chunk)
        
        # If no exact matches, use page-based matching
        if not relevant and pages:
            relevant = [c for c in chunks if c.metadata.page in pages]
        
        # Prioritize chunks with calculation features
        relevant.sort(
            key=lambda c: (
                c.features.has_calculations,
                c.features.has_ratios,
                len(c.features.keyword_features)
            ),
            reverse=True
        )
        
        return relevant[:10]  # Top 10


# Global instance
vertex_ai_discovery = VertexAIFormulaDiscovery()




