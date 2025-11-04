"""
Formula API endpoints
Handles formula extraction, resolution, and export
"""
import logging
import pickle
from pathlib import Path
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import io

from app.config import settings
from app.schemas.extraction import ExtractionRequest, ExtractionResponse, ContextPack, ContextComponent
from app.schemas.formula import FormulaSpec
from app.schemas.resolution import ResolutionResult
from app.core.extraction_hybrid import hybrid_extractor
from app.core.resolver import formula_resolver
from app.core.exporter import template_exporter

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/status")
async def get_extraction_status():
    """
    Get status of all extraction methods
    
    Shows which extraction methods are available and their performance characteristics
    """
    status = hybrid_extractor.get_status()
    
    return {
        "extraction_methods": status,
        "current_strategy": status["strategy"],
        "recommendations": _get_recommendations(status)
    }


def _get_recommendations(status: dict) -> list:
    """Generate recommendations based on status"""
    recommendations = []
    
    if not status["vertex_ai"]["available"]:
        recommendations.append({
            "priority": "high",
            "title": "Enable Vertex AI for 10-30x faster extraction",
            "description": "Run: bash /home/himanshu/financial-new/setup_gcp.sh",
            "benefit": "DSCR extraction: 30s → 0.8s"
        })
    
    if not status["formula_library"]["available"]:
        recommendations.append({
            "priority": "medium",
            "title": "Enable formula library for instant known formulas",
            "description": "Set ENABLE_FORMULA_LIBRARY=true in .env",
            "benefit": "Instant extraction for DSCR, NOI, LTV, etc."
        })
    
    if status["vertex_ai"]["available"] and status["formula_library"]["available"]:
        recommendations.append({
            "priority": "low",
            "title": "System optimally configured",
            "description": "All extraction methods available",
            "benefit": "Best performance and reliability"
        })
    
    return recommendations


class ExtractRequest(BaseModel):
    """Request model for formula extraction"""
    doc_id: str
    formula_name: str


class ResolveRequest(BaseModel):
    """Request model for formula resolution"""
    doc_id: str
    formula_name: str
    input_values: Dict[str, Any]


@router.post("/extract", response_model=dict)
async def extract_formula(request: ExtractRequest):
    """
    Extract detailed formula specification
    
    Returns FormulaSpec with variables, operations, and DAG
    """
    try:
        logger.info(f"Extracting formula: {request.formula_name} from {request.doc_id}")
        
        # Load enriched chunks
        chunks_file = settings.processed_dir / f"{request.doc_id}_chunks.pkl"
        if not chunks_file.exists():
            raise HTTPException(status_code=404, detail="Document not found")
        
        with open(chunks_file, 'rb') as f:
            enriched_chunks = pickle.load(f)
        
        # Load candidates
        candidates_file = settings.processed_dir / f"{request.doc_id}_candidates.pkl"
        if not candidates_file.exists():
            raise HTTPException(status_code=404, detail="Formula candidates not found")
        
        with open(candidates_file, 'rb') as f:
            candidates = pickle.load(f)
        
        # Find the candidate
        candidate = next((c for c in candidates if c.formula_name == request.formula_name), None)
        if not candidate:
            raise HTTPException(status_code=404, detail=f"Formula '{request.formula_name}' not found")
        
        # Build context pack from top chunks
        context_components = []
        for chunk_id in candidate.top_chunks[:settings.max_chunks_per_extraction]:
            chunk = next((c for c in enriched_chunks if c.metadata.chunk_id == chunk_id), None)
            if chunk:
                context_components.append(ContextComponent(
                    chunk_id=chunk.metadata.chunk_id,
                    text=chunk.metadata.text,
                    page=chunk.metadata.page,
                    relevance_score=candidate.confidence,
                    section=chunk.metadata.section
                ))
        
        context_pack = ContextPack(
            context_pack_id=f"{request.doc_id}_{request.formula_name}",
            doc_id=request.doc_id,
            formula_name=request.formula_name,
            components=context_components,
            total_tokens=sum(len(c.text) // 4 for c in context_components),
            confidence=candidate.confidence
        )
        
        # Create extraction request
        extraction_request = ExtractionRequest(
            doc_id=request.doc_id,
            formula_name=request.formula_name,
            context_pack_id=context_pack.context_pack_id
        )
        
        # Extract formula using hybrid approach (Library → Vertex AI → GGUF)
        extraction_response = hybrid_extractor.extract(extraction_request, context_pack)
        
        if not extraction_response.success or not extraction_response.formula_spec:
            raise HTTPException(
                status_code=500,
                detail=f"Extraction failed: {extraction_response.validation_errors}"
            )
        
        # Save formula spec
        formula_file = settings.formulas_dir / f"{extraction_response.formula_spec.formula_id}.pkl"
        with open(formula_file, 'wb') as f:
            pickle.dump(extraction_response.formula_spec, f)
        
        logger.info(f"Formula extracted successfully: {extraction_response.formula_spec.formula_id}")
        
        return {
            "success": True,
            "formula_id": extraction_response.formula_spec.formula_id,
            "formula_name": extraction_response.formula_spec.formula_name,
            "description": extraction_response.formula_spec.description,
            "category": extraction_response.formula_spec.category,
            "variables": [
                {
                    "name": v.name,
                    "description": v.description,
                    "type": v.var_type.value,
                    "unit": v.unit,
                    "is_input": v.is_input,
                    "default_value": v.default_value
                }
                for v in extraction_response.formula_spec.variables
            ],
            "operations": [
                {
                    "operation_id": op.operation_id,
                    "operation_type": op.operation_type.value,
                    "output_variable": op.output_variable,
                    "dependencies": op.dependencies,
                    "formula_expression": op.formula_expression
                }
                for op in extraction_response.formula_spec.operations
            ],
            "final_output": extraction_response.formula_spec.final_output_variable,
            "extraction_time": extraction_response.extraction_time_seconds,
            "confidence": extraction_response.formula_spec.provenance.confidence_score
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Extraction failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")


@router.post("/resolve", response_model=dict)
async def resolve_formula(request: ResolveRequest):
    """
    Resolve formula with input values
    
    Returns step-by-step calculation and final result
    """
    try:
        logger.info(f"Resolving formula: {request.formula_name}")
        
        # Find formula spec file
        formula_id = f"{request.doc_id}_{request.formula_name.replace(' ', '_')}"
        formula_file = settings.formulas_dir / f"{formula_id}.pkl"
        
        if not formula_file.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Formula spec not found. Please extract the formula first."
            )
        
        # Load formula spec
        with open(formula_file, 'rb') as f:
            formula_spec = pickle.load(f)
        
        # Resolve formula
        resolution_result = formula_resolver.resolve(formula_spec, request.input_values)
        
        return {
            "success": resolution_result.success,
            "formula_name": resolution_result.formula_name,
            "final_output_variable": resolution_result.final_output_variable,
            "final_output_value": resolution_result.final_output_value,
            "variable_values": [
                {
                    "variable_name": v.variable_name,
                    "value": v.value,
                    "type": v.var_type.value,
                    "unit": v.unit,
                    "source": v.source
                }
                for v in resolution_result.variable_values
            ],
            "resolution_steps": [
                {
                    "step_number": s.step_number,
                    "operation_type": s.operation_type,
                    "formula_expression": s.formula_expression,
                    "inputs": s.inputs,
                    "output_variable": s.output_variable,
                    "output_value": s.output_value,
                    "explanation": s.explanation
                }
                for s in resolution_result.resolution_steps
            ],
            "missing_inputs": resolution_result.missing_inputs,
            "errors": resolution_result.errors,
            "resolution_time": resolution_result.resolution_time_seconds
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Resolution failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Resolution failed: {str(e)}")


@router.get("/download-template/{doc_id}/{formula_name}")
async def download_template(
    doc_id: str,
    formula_name: str,
    format: str = Query("xlsx", regex="^(xlsx|csv)$")
):
    """
    Download formula template (Excel or CSV)
    """
    try:
        # Find formula spec file
        formula_id = f"{doc_id}_{formula_name.replace(' ', '_')}"
        formula_file = settings.formulas_dir / f"{formula_id}.pkl"
        
        if not formula_file.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Formula spec not found. Please extract the formula first."
            )
        
        # Load formula spec
        with open(formula_file, 'rb') as f:
            formula_spec = pickle.load(f)
        
        # Export template
        file_bytes = template_exporter.export_formula_template(formula_spec, format)
        
        # Determine content type and filename
        if format == "xlsx":
            content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            filename = f"{formula_name.replace(' ', '_')}_template.xlsx"
        else:
            content_type = "text/csv"
            filename = f"{formula_name.replace(' ', '_')}_template.csv"
        
        return StreamingResponse(
            io.BytesIO(file_bytes),
            media_type=content_type,
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Template download failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Download failed: {str(e)}")


@router.get("/{doc_id}/{formula_name}/details")
async def get_formula_details(doc_id: str, formula_name: str):
    """Get detailed formula information"""
    
    formula_id = f"{doc_id}_{formula_name.replace(' ', '_')}"
    formula_file = settings.formulas_dir / f"{formula_id}.pkl"
    
    if not formula_file.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Formula spec not found. Please extract the formula first."
        )
    
    # Load formula spec
    with open(formula_file, 'rb') as f:
        formula_spec = pickle.load(f)
    
    return {
        "formula_id": formula_spec.formula_id,
        "formula_name": formula_spec.formula_name,
        "description": formula_spec.description,
        "category": formula_spec.category,
        "variables": [
            {
                "name": v.name,
                "description": v.description,
                "type": v.var_type.value,
                "unit": v.unit,
                "is_input": v.is_input,
                "default_value": v.default_value
            }
            for v in formula_spec.variables
        ],
        "operations": [
            {
                "operation_id": op.operation_id,
                "operation_type": op.operation_type.value,
                "output_variable": op.output_variable,
                "dependencies": op.dependencies,
                "formula_expression": op.formula_expression
            }
            for op in formula_spec.operations
        ],
        "final_output": formula_spec.final_output_variable,
        "provenance": {
            "doc_id": formula_spec.provenance.doc_id,
            "pages": formula_spec.provenance.pages,
            "confidence_score": formula_spec.provenance.confidence_score,
            "extraction_timestamp": formula_spec.provenance.extraction_timestamp.isoformat()
        }
    }




