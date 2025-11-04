"""
PDF Ingestion and Smart Chunking
Extracts text, structure, and creates semantically meaningful chunks
"""
import hashlib
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import logging

import fitz  # PyMuPDF
from app.config import settings
from app.schemas.document import DocumentMetadata, ChunkMetadata

logger = logging.getLogger(__name__)


class PDFIngestion:
    """Handles PDF ingestion and smart chunking"""
    
    def __init__(self):
        self.chunk_max_tokens = settings.chunk_max_tokens
        self.chunk_overlap = settings.chunk_overlap
        
    def ingest_document(self, file_path: Path, filename: str) -> Tuple[DocumentMetadata, List[ChunkMetadata]]:
        """
        Ingest a PDF document and create chunks
        
        Returns:
            (DocumentMetadata, List[ChunkMetadata])
        """
        start_time = datetime.now()
        
        # Generate doc_id
        with open(file_path, 'rb') as f:
            file_hash = hashlib.md5(f.read()).hexdigest()[:8]
        
        timestamp = start_time.strftime("%Y%m%d_%H%M%S")
        doc_id = f"{Path(filename).stem}_{timestamp}_{file_hash}"
        
        logger.info(f"Ingesting document: {doc_id}")
        
        # Extract text and structure
        doc = fitz.open(file_path)
        total_pages = len(doc)
        
        # Extract structured content
        structured_content = self._extract_structured_content(doc)
        
        # Create chunks
        chunks = self._create_smart_chunks(doc_id, structured_content)
        
        doc.close()
        
        # Create metadata
        metadata = DocumentMetadata(
            doc_id=doc_id,
            filename=filename,
            total_pages=total_pages,
            total_chunks=len(chunks),
            file_size=file_path.stat().st_size,
            file_hash=file_hash,
            processing_status="completed"
        )
        
        elapsed = (datetime.now() - start_time).total_seconds()
        logger.info(f"Ingestion completed in {elapsed:.2f}s: {len(chunks)} chunks")
        
        return metadata, chunks
    
    def _extract_structured_content(self, doc: fitz.Document) -> List[Dict[str, Any]]:
        """Extract structured content from PDF"""
        content = []
        
        for page_num, page in enumerate(doc):
            # Extract text with formatting
            blocks = page.get_text("dict")["blocks"]
            
            for block in blocks:
                if block.get("type") == 0:  # Text block
                    for line in block.get("lines", []):
                        text_spans = []
                        for span in line.get("spans", []):
                            text_spans.append({
                                "text": span.get("text", ""),
                                "font": span.get("font", ""),
                                "size": span.get("size", 0),
                                "flags": span.get("flags", 0),  # bold, italic, etc.
                            })
                        
                        if text_spans:
                            line_text = " ".join([s["text"] for s in text_spans])
                            
                            content.append({
                                "page": page_num + 1,
                                "type": self._classify_block_type(line_text, text_spans),
                                "text": line_text,
                                "formatting": text_spans,
                                "bbox": line.get("bbox")
                            })
        
        return content
    
    def _classify_block_type(self, text: str, spans: List[Dict]) -> str:
        """Classify the type of text block"""
        # Check if it's a heading (larger font or bold)
        if spans:
            avg_size = sum(s["size"] for s in spans) / len(spans)
            is_bold = any(s["flags"] & 2**4 for s in spans)  # Bold flag
            
            if avg_size > 12 or is_bold:
                return "heading"
        
        # Check if it's a definition
        if re.match(r"^['\"]?\s*[A-Z][A-Za-z\s]+['\"]?\s+(shall mean|means|is defined as)", text):
            return "definition"
        
        # Check if it's a section marker
        if re.match(r"^\d+\.\d+", text) or re.match(r"^Section \d+", text):
            return "section_marker"
        
        return "text"
    
    def _create_smart_chunks(self, doc_id: str, content: List[Dict[str, Any]]) -> List[ChunkMetadata]:
        """Create semantically meaningful chunks"""
        chunks = []
        current_chunk = []
        current_tokens = 0
        current_page = 1
        current_section = None
        current_heading = None
        chunk_index = 0
        char_start = 0
        
        for item in content:
            text = item["text"].strip()
            if not text:
                continue
            
            # Estimate tokens (rough: 1 token ≈ 4 chars)
            item_tokens = len(text) // 4
            
            # Update section tracking
            if item["type"] == "heading":
                current_heading = text
            elif item["type"] == "section_marker":
                current_section = text
            
            # Check if we need to start a new chunk
            if current_tokens + item_tokens > self.chunk_max_tokens and current_chunk:
                # Finalize current chunk
                chunk = self._finalize_chunk(
                    doc_id, chunk_index, current_chunk, current_page,
                    current_section, current_heading, char_start
                )
                chunks.append(chunk)
                
                # Start new chunk with overlap
                overlap_items = current_chunk[-2:] if len(current_chunk) >= 2 else current_chunk
                current_chunk = overlap_items.copy()
                current_tokens = sum(len(i["text"]) // 4 for i in current_chunk)
                chunk_index += 1
                char_start += len(" ".join(i["text"] for i in current_chunk))
            
            # Add item to current chunk
            current_chunk.append(item)
            current_tokens += item_tokens
            current_page = item["page"]
        
        # Finalize last chunk
        if current_chunk:
            chunk = self._finalize_chunk(
                doc_id, chunk_index, current_chunk, current_page,
                current_section, current_heading, char_start
            )
            chunks.append(chunk)
        
        return chunks
    
    def _finalize_chunk(
        self,
        doc_id: str,
        chunk_index: int,
        items: List[Dict[str, Any]],
        page: int,
        section: Optional[str],
        heading: Optional[str],
        char_start: int
    ) -> ChunkMetadata:
        """Finalize a chunk into ChunkMetadata"""
        
        # Combine text
        text = " ".join(item["text"] for item in items)
        
        # Determine chunk type
        chunk_types = [item["type"] for item in items]
        if "definition" in chunk_types:
            chunk_type = "definition"
        elif "heading" in chunk_types:
            chunk_type = "heading"
        elif "section_marker" in chunk_types:
            chunk_type = "section"
        else:
            chunk_type = "text"
        
        # Create chunk ID
        chunk_id = f"{doc_id}_{chunk_type}_{page}_{chunk_index}"
        
        return ChunkMetadata(
            chunk_id=chunk_id,
            doc_id=doc_id,
            text=text,
            page=page,
            chunk_index=chunk_index,
            section=section,
            heading=heading,
            chunk_type=chunk_type,
            tokens=len(text) // 4,
            char_start=char_start,
            char_end=char_start + len(text)
        )


# Global instance
pdf_ingestion = PDFIngestion()




