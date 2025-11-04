"""
Hybrid Feature Enrichment
Attaches search features to each chunk:
- Dense embeddings
- Text-stripped embeddings  
- Keyword/cue features
- Numeric flags
- Section priors
- Time/unit hints
"""
import re
import logging
from typing import List, Dict, Any
import numpy as np

from sentence_transformers import SentenceTransformer
from app.config import settings
from app.schemas.document import ChunkMetadata, EnrichedChunk, FeatureVector

logger = logging.getLogger(__name__)


class FeatureEnrichment:
    """Enriches chunks with hybrid search features"""
    
    def __init__(self):
        self.embedding_model = None
        self._load_embedding_model()
        
        # Precompile regex patterns for efficiency
        self.number_pattern = re.compile(r'\d+\.?\d*')
        self.operator_pattern = re.compile(r'[+\-*/=<>×÷]')
        self.ratio_pattern = re.compile(r'\d+\.?\d*\s*[:/]\s*\d+\.?\d*|ratio|coverage')
        self.percentage_pattern = re.compile(r'\d+\.?\d*\s*%|percent|percentage|bps|basis points')
        
    def _load_embedding_model(self):
        """Load embedding model"""
        try:
            logger.info(f"Loading embedding model: {settings.embedding_model}")
            self.embedding_model = SentenceTransformer(settings.embedding_model)
            logger.info("Embedding model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            self.embedding_model = None
    
    def enrich_chunks(self, chunks: List[ChunkMetadata]) -> List[EnrichedChunk]:
        """Enrich a list of chunks with features"""
        logger.info(f"Enriching {len(chunks)} chunks...")
        
        enriched = []
        for chunk in chunks:
            try:
                features = self._extract_features(chunk)
                enriched.append(EnrichedChunk(
                    metadata=chunk,
                    features=features
                ))
            except Exception as e:
                logger.error(f"Error enriching chunk {chunk.chunk_id}: {e}")
                # Add with minimal features
                enriched.append(EnrichedChunk(
                    metadata=chunk,
                    features=FeatureVector()
                ))
        
        logger.info(f"Enriched {len(enriched)} chunks")
        return enriched
    
    def _extract_features(self, chunk: ChunkMetadata) -> FeatureVector:
        """Extract all features for a chunk"""
        text = chunk.text
        text_lower = text.lower()
        
        # 1. Dense embedding
        dense_embedding = None
        text_stripped_embedding = None
        
        if self.embedding_model:
            try:
                dense_embedding = self.embedding_model.encode(text).tolist()
                
                # Text-stripped embedding (remove numbers)
                text_stripped = re.sub(r'\d+\.?\d*', '', text)
                text_stripped_embedding = self.embedding_model.encode(text_stripped).tolist()
            except Exception as e:
                logger.warning(f"Embedding generation failed: {e}")
        
        # 2. Keyword/cue features
        keyword_features = {}
        
        for cue in settings.calculation_cues:
            count = text_lower.count(cue.lower())
            if count > 0:
                keyword_features[cue] = count
        
        for term in settings.financial_terms:
            count = text_lower.count(term.lower())
            if count > 0:
                keyword_features[term] = count
        
        # 3. Numeric flags
        has_numbers = bool(self.number_pattern.search(text))
        has_operators = bool(self.operator_pattern.search(text))
        has_ratios = bool(self.ratio_pattern.search(text_lower))
        has_percentages = bool(self.percentage_pattern.search(text_lower))
        
        # 4. Financial patterns
        has_calculations = any(cue in text_lower for cue in [
            "calculated as", "computed as", "equal to", "shall equal"
        ])
        has_covenants = "covenant" in text_lower
        has_exclusions = any(word in text_lower for word in [
            "excluding", "except", "other than", "but not"
        ])
        
        # 5. Section prior
        section_prior = 1.0
        if chunk.section:
            section_lower = chunk.section.lower()
            for section_key, prior_value in settings.section_priors.items():
                if section_key in section_lower:
                    section_prior = max(section_prior, prior_value)
        
        # 6. Time/unit hints
        time_unit_hints = []
        for hint in settings.time_unit_hints:
            if hint.lower() in text_lower:
                time_unit_hints.append(hint)
        
        # 7. Numeric indicators
        numeric_indicators = []
        for indicator in settings.numeric_indicators:
            if indicator.lower() in text_lower:
                numeric_indicators.append(indicator)
        
        # 8. Highlight flag (definition or heading)
        highlight_flag = chunk.chunk_type in ["definition", "heading"]
        
        return FeatureVector(
            dense_embedding=dense_embedding,
            text_stripped_embedding=text_stripped_embedding,
            keyword_features=keyword_features,
            has_numbers=has_numbers,
            has_operators=has_operators,
            has_ratios=has_ratios,
            has_percentages=has_percentages,
            has_calculations=has_calculations,
            has_covenants=has_covenants,
            has_exclusions=has_exclusions,
            section_prior=section_prior,
            time_unit_hints=time_unit_hints,
            numeric_indicators=numeric_indicators,
            highlight_flag=highlight_flag,
            ocr_confidence=1.0  # PyMuPDF provides good text
        )


# Global instance
feature_enrichment = FeatureEnrichment()




