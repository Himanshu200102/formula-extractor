"""
Document API endpoints
Handles document upload and processing
"""
import logging
import shutil
from pathlib import Path
from typing import List
from fastapi import APIRouter, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse

from app.config import settings
from app.schemas.document import DocumentMetadata, EnrichedChunk
from app.schemas.formula import FormulaCandidate
from app.core.ingestion import pdf_ingestion
from app.core.enrichment import feature_enrichment
from app.core.discovery import formula_discovery
from app.core.discovery_vertex import vertex_ai_discovery

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/upload", response_model=dict)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload and process a PDF document
    
    Returns list of discovered formulas
    """
    try:
        logger.info(f"Received upload: {file.filename}")
        
        # Validate file type
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")
        
        # Save uploaded file
        file_path = settings.uploads_dir / file.filename
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        logger.info(f"File saved to {file_path}")
        
        # Step 1: Ingest and chunk
        logger.info("Step 1: Ingesting document...")
        doc_metadata, chunks = pdf_ingestion.ingest_document(file_path, file.filename)
        
        # Step 2: Enrich chunks with features
        logger.info("Step 2: Enriching chunks...")
        enriched_chunks = feature_enrichment.enrich_chunks(chunks)
        
        # Save enriched chunks for later use
        import pickle
        chunks_file = settings.processed_dir / f"{doc_metadata.doc_id}_chunks.pkl"
        with open(chunks_file, 'wb') as f:
            pickle.dump(enriched_chunks, f)
        
        # Step 3: Discover formulas (using Vertex AI for comprehensive discovery)
        logger.info("Step 3: Discovering formulas...")
        
        # Try Vertex AI first for comprehensive discovery
        if vertex_ai_discovery.available:
            try:
                candidates = vertex_ai_discovery.discover_formulas(doc_metadata.doc_id, enriched_chunks)
                if candidates:
                    logger.info(f"✅ Vertex AI discovered {len(candidates)} formulas")
                else:
                    # Empty result, fallback to rule-based
                    logger.warning("⚠️ Vertex AI returned no formulas, using rule-based discovery")
                    candidates = formula_discovery.discover_formulas(doc_metadata.doc_id, enriched_chunks)
            except Exception as e:
                # Vertex AI failed, fallback to rule-based
                logger.warning(f"⚠️ Vertex AI discovery failed ({e}), using rule-based discovery")
                candidates = formula_discovery.discover_formulas(doc_metadata.doc_id, enriched_chunks)
        else:
            # Vertex AI not available, use rule-based discovery
            logger.info("📋 Using rule-based discovery (Vertex AI not configured)")
            candidates = formula_discovery.discover_formulas(doc_metadata.doc_id, enriched_chunks)
        
        # Save candidates
        candidates_file = settings.processed_dir / f"{doc_metadata.doc_id}_candidates.pkl"
        with open(candidates_file, 'wb') as f:
            pickle.dump(candidates, f)
        
        logger.info(f"Processing complete: {len(candidates)} formulas discovered")
        
        return {
            "success": True,
            "doc_id": doc_metadata.doc_id,
            "filename": doc_metadata.filename,
            "total_pages": doc_metadata.total_pages,
            "total_chunks": doc_metadata.total_chunks,
            "formulas_discovered": len(candidates),
            "formulas": [
                {
                    "formula_name": c.formula_name,
                    "confidence": round(c.confidence, 2),
                    "category": c.category,
                    "pages": c.pages,
                    "snippet": c.snippet[:150] + "..." if len(c.snippet) > 150 else c.snippet
                }
                for c in candidates
            ]
        }
        
    except Exception as e:
        logger.error(f"Upload failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


@router.get("/{doc_id}/status")
async def get_document_status(doc_id: str):
    """Get processing status of a document"""
    
    # Check if chunks file exists
    chunks_file = settings.processed_dir / f"{doc_id}_chunks.pkl"
    candidates_file = settings.processed_dir / f"{doc_id}_candidates.pkl"
    
    if not chunks_file.exists():
        raise HTTPException(status_code=404, detail="Document not found")
    
    import pickle
    
    # Load candidates if available
    formulas_count = 0
    if candidates_file.exists():
        with open(candidates_file, 'rb') as f:
            candidates = pickle.load(f)
            formulas_count = len(candidates)
    
    return {
        "doc_id": doc_id,
        "status": "completed",
        "formulas_discovered": formulas_count
    }


@router.get("/{doc_id}/formulas", response_model=List[dict])
async def get_discovered_formulas(doc_id: str):
    """Get list of discovered formulas for a document"""
    
    candidates_file = settings.processed_dir / f"{doc_id}_candidates.pkl"
    
    if not candidates_file.exists():
        raise HTTPException(status_code=404, detail="No formulas found for this document")
    
    import pickle
    with open(candidates_file, 'rb') as f:
        candidates = pickle.load(f)
    
    return [
        {
            "formula_name": c.formula_name,
            "confidence": round(c.confidence, 2),
            "category": c.category,
            "pages": c.pages,
            "snippet": c.snippet[:150] + "..." if len(c.snippet) > 150 else c.snippet
        }
        for c in candidates
    ]




