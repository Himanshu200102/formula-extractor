"""
Vertex AI Gemini-based Formula Extraction
Fast, reliable, cloud-based extraction using Google's Gemini models
"""
import json
import time
import logging
from typing import Dict, Any, Optional
from datetime import datetime

try:
    from google.cloud import aiplatform
    from vertexai.preview.generative_models import GenerativeModel, GenerationConfig
    import vertexai
    VERTEX_AI_AVAILABLE = True
except ImportError:
    VERTEX_AI_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("Vertex AI libraries not installed. Run: pip install google-cloud-aiplatform")

from app.config import settings
from app.schemas.extraction import ExtractionRequest, ExtractionResponse, ContextPack
from app.schemas.formula import FormulaSpec, Variable, Operation, Provenance, VariableType, OperationType

logger = logging.getLogger(__name__)


class VertexAIExtractor:
    """Extracts formulas using Vertex AI Gemini"""
    
    def __init__(self):
        self.model = None
        self.available = VERTEX_AI_AVAILABLE
        if self.available:
            self._initialize_vertex_ai()
    
    def _initialize_vertex_ai(self):
        """Initialize Vertex AI client"""
        try:
            if not settings.gcp_project_id:
                logger.info("GCP_PROJECT_ID not set. Vertex AI extraction disabled. Set it in .env to enable.")
                self.available = False
                return
            
            # Initialize Vertex AI
            vertexai.init(
                project=settings.gcp_project_id,
                location=settings.gcp_location
            )
            
            # Create generative model with JSON mode
            self.model = GenerativeModel(
                model_name=settings.gcp_model,
                generation_config=GenerationConfig(
                    temperature=0.1,  # Low for structured output
                    top_p=0.9,
                    top_k=40,
                    max_output_tokens=2048,
                    response_mime_type="application/json"  # Force JSON output
                )
            )
            
            logger.info(f"✅ Vertex AI initialized: {settings.gcp_model} in {settings.gcp_location}")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Vertex AI: {e}")
            logger.info("💡 To enable Vertex AI:")
            logger.info("   1. Set GCP_PROJECT_ID in .env")
            logger.info("   2. Run: gcloud auth application-default login")
            logger.info("   3. Install: pip install google-cloud-aiplatform")
            self.model = None
            self.available = False
    
    def extract(
        self,
        request: ExtractionRequest,
        context_pack: ContextPack
    ) -> ExtractionResponse:
        """Extract formula using Vertex AI"""
        
        if not self.available or not self.model:
            raise ValueError("Vertex AI not initialized")
        
        start_time = time.time()
        logger.info(f"🔍 Extracting {request.formula_name} with Vertex AI Gemini...")
        
        # Build prompt
        prompt = self._build_extraction_prompt(request.formula_name, context_pack)
        
        try:
            # Generate with Gemini
            response = self.model.generate_content(prompt)
            raw_output = response.text
            
            # Parse JSON (should already be valid JSON from response_mime_type)
            parsed_json = json.loads(raw_output)
            
            # Build FormulaSpec
            formula_spec = self._validate_and_build_spec(
                parsed_json,
                request,
                context_pack
            )
            
            elapsed = time.time() - start_time
            
            logger.info(f"✅ Extraction successful in {elapsed:.2f}s (Vertex AI)")
            
            return ExtractionResponse(
                success=True,
                formula_spec=formula_spec,
                raw_llm_output=raw_output,
                parsed_json=parsed_json,
                retry_count=0,
                extraction_time_seconds=elapsed
            )
            
        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"❌ Vertex AI extraction failed: {e}")
            
            return ExtractionResponse(
                success=False,
                formula_spec=None,
                raw_llm_output="",
                parsed_json=None,
                validation_errors=[str(e)],
                extraction_time_seconds=elapsed
            )
    
    def _build_extraction_prompt(self, formula_name: str, context_pack: ContextPack) -> str:
        """Build extraction prompt optimized for Gemini"""
        
        # Combine context
        context_text = "\n\n".join([
            f"[Page {comp.page}] {comp.text}"
            for comp in context_pack.components
        ])[:3000]
        
        # Get example structure
        example = self._get_formula_example(formula_name)
        
        prompt = f"""You are a financial formula extractor. Extract the formula structure from the document text and return it as JSON.

FORMULA TO EXTRACT: {formula_name}

DOCUMENT TEXT:
{context_text}

INSTRUCTIONS:
1. Find the formula definition in the text above
2. Identify ALL variables mentioned (inputs and outputs)
3. Determine the mathematical operation (SUBTRACT, DIVIDE, MULTIPLY, ADD, etc.)
4. Return ONLY valid JSON following the schema below

REQUIRED JSON SCHEMA:
{example}

Return the JSON object now (no explanation, just JSON):"""
        
        return prompt
    
    def _get_formula_example(self, formula_name: str) -> str:
        """Get example JSON schema for the formula"""
        
        return json.dumps({
            "formula_name": "string",
            "description": "string",
            "category": "string",
            "variables": [
                {
                    "name": "string",
                    "description": "string",
                    "var_type": "currency|ratio|percentage|count",
                    "unit": "string (optional)",
                    "is_input": "boolean"
                }
            ],
            "operations": [
                {
                    "operation_id": "string",
                    "operation_type": "ADD|SUBTRACT|MULTIPLY|DIVIDE",
                    "output_variable": "string",
                    "dependencies": ["string"],
                    "formula_expression": "string"
                }
            ],
            "final_output_variable": "string"
        }, indent=2)
    
    def _validate_and_build_spec(
        self,
        parsed_json: Dict[str, Any],
        request: ExtractionRequest,
        context_pack: ContextPack
    ) -> FormulaSpec:
        """Build FormulaSpec from parsed JSON"""
        
        # Build provenance
        provenance = Provenance(
            doc_id=request.doc_id,
            chunk_ids=[comp.chunk_id for comp in context_pack.components],
            pages=[comp.page for comp in context_pack.components],
            confidence_score=context_pack.confidence,
            extraction_timestamp=datetime.now()
        )
        
        # Build variables
        variables = []
        for var_data in parsed_json.get("variables", []):
            variables.append(Variable(
                name=var_data["name"],
                description=var_data.get("description", ""),
                var_type=VariableType(var_data["var_type"]),
                unit=var_data.get("unit"),
                is_input=var_data.get("is_input", True),
                default_value=var_data.get("default_value")
            ))
        
        # Build operations
        operations = []
        for op_data in parsed_json.get("operations", []):
            operations.append(Operation(
                operation_id=op_data["operation_id"],
                operation_type=OperationType(op_data["operation_type"]),
                output_variable=op_data["output_variable"],
                dependencies=op_data["dependencies"],
                formula_expression=op_data.get("formula_expression", "")
            ))
        
        # Build DAG
        dag = {}
        for op in operations:
            dag[op.operation_id] = []
            for dep in op.dependencies:
                for other_op in operations:
                    if other_op.output_variable == dep:
                        dag[op.operation_id].append(other_op.operation_id)
        
        return FormulaSpec(
            formula_id=f"{request.doc_id}_{request.formula_name.replace(' ', '_')}",
            formula_name=parsed_json.get("formula_name", request.formula_name),
            description=parsed_json.get("description", ""),
            category=parsed_json.get("category"),
            variables=variables,
            operations=operations,
            dag=dag,
            final_output_variable=parsed_json.get("final_output_variable", ""),
            provenance=provenance
        )


# Global instance
vertex_ai_extractor = VertexAIExtractor()

