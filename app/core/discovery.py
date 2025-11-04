"""
Fast Formula Discovery with Hybrid Ranking
Identifies potential formulas in documents using:
- Semantic search on enriched chunks
- Pattern/ontology matching
- Hybrid scoring
"""
import logging
from typing import List, Dict, Any, Tuple
from collections import defaultdict
import numpy as np

from app.config import settings
from app.schemas.document import EnrichedChunk
from app.schemas.formula import FormulaCandidate

logger = logging.getLogger(__name__)


class FormulaDiscovery:
    """Discovers formulas using hybrid ranking"""
    
    def __init__(self):
        self.top_k = settings.discovery_top_k
        self.min_confidence = settings.discovery_min_confidence
        
        # Formula ontology (known formulas to look for)
        self.formula_ontology = {
            "DSCR": {
                "aliases": ["debt service coverage ratio", "debt service coverage", "dscr"],
                "keywords": ["debt service", "coverage", "noi", "net operating income"],
                "category": "Debt Service"
            },
            "LTV": {
                "aliases": ["loan to value", "loan-to-value", "ltv"],
                "keywords": ["loan", "value", "appraised"],
                "category": "Leverage"
            },
            "Debt Yield": {
                "aliases": ["debt yield"],
                "keywords": ["debt yield", "noi", "loan amount"],
                "category": "Leverage"
            },
            "NOI": {
                "aliases": ["net operating income", "noi"],
                "keywords": ["gross income", "operating expenses", "net operating"],
                "category": "Income"
            },
            "Gross Income": {
                "aliases": ["gross income", "gross revenue"],
                "keywords": ["gross income", "rents", "revenue"],
                "category": "Income"
            },
            "Interest Coverage": {
                "aliases": ["interest coverage ratio", "interest coverage"],
                "keywords": ["interest", "coverage", "ebitda"],
                "category": "Debt Service"
            }
        }
    
    def discover_formulas(
        self,
        doc_id: str,
        enriched_chunks: List[EnrichedChunk]
    ) -> List[FormulaCandidate]:
        """
        Discover formula candidates in the document
        
        Returns:
            List of FormulaCandidate sorted by confidence
        """
        logger.info(f"Discovering formulas in document {doc_id}")
        
        # Score each chunk for each formula
        formula_scores = self._score_chunks_for_formulas(enriched_chunks)
        
        # Aggregate and rank candidates
        candidates = self._create_candidates(doc_id, formula_scores, enriched_chunks)
        
        # Filter by confidence
        candidates = [c for c in candidates if c.confidence >= self.min_confidence]
        
        # Sort by confidence
        candidates.sort(key=lambda x: x.confidence, reverse=True)
        
        logger.info(f"Discovered {len(candidates)} formula candidates")
        return candidates
    
    def _score_chunks_for_formulas(
        self,
        chunks: List[EnrichedChunk]
    ) -> Dict[str, List[Tuple[int, float]]]:
        """
        Score each chunk for each formula
        
        Returns:
            Dict[formula_name, List[(chunk_index, score)]]
        """
        formula_scores = defaultdict(list)
        
        for idx, chunk in enumerate(chunks):
            for formula_name, formula_info in self.formula_ontology.items():
                score = self._compute_chunk_score(chunk, formula_info)
                if score > 0:
                    formula_scores[formula_name].append((idx, score))
        
        # Sort each formula's chunks by score
        for formula_name in formula_scores:
            formula_scores[formula_name].sort(key=lambda x: x[1], reverse=True)
        
        return formula_scores
    
    def _compute_chunk_score(
        self,
        chunk: EnrichedChunk,
        formula_info: Dict[str, Any]
    ) -> float:
        """Compute hybrid score for a chunk and formula"""
        
        text_lower = chunk.metadata.text.lower()
        features = chunk.features
        
        score = 0.0
        
        # 1. Direct alias match (highest weight)
        for alias in formula_info["aliases"]:
            if alias.lower() in text_lower:
                score += 3.0
        
        # 2. Keyword density
        keyword_hits = 0
        for keyword in formula_info["keywords"]:
            if keyword.lower() in text_lower:
                keyword_hits += 1
        
        if keyword_hits > 0:
            score += keyword_hits * 0.5
        
        # 3. Cue features (calculation language)
        cue_score = len(features.keyword_features) * 0.3
        score += cue_score
        
        # 4. Numeric flags
        if features.has_calculations:
            score += 1.0
        if features.has_ratios:
            score += 0.8
        if features.has_numbers and features.has_operators:
            score += 0.5
        
        # 5. Section prior
        score *= features.section_prior
        
        # 6. Chunk type bonus
        if features.highlight_flag:
            score *= 1.5
        
        # 7. Embedding similarity (if available)
        # TODO: Compare against formula description embeddings
        
        return score
    
    def _create_candidates(
        self,
        doc_id: str,
        formula_scores: Dict[str, List[Tuple[int, float]]],
        chunks: List[EnrichedChunk]
    ) -> List[FormulaCandidate]:
        """Create FormulaCandidate objects from scores"""
        
        candidates = []
        
        for formula_name, scored_chunks in formula_scores.items():
            if not scored_chunks:
                continue
            
            # Take top chunks
            top_chunks = scored_chunks[:self.top_k]
            top_chunk_indices = [idx for idx, _ in top_chunks]
            top_scores = [score for _, score in top_chunks]
            
            # Calculate confidence (normalize scores)
            max_possible_score = 10.0  # Rough estimate of max score
            confidence = min(sum(top_scores) / (len(top_scores) * max_possible_score), 1.0)
            
            # Get chunk IDs and pages
            chunk_ids = [chunks[idx].metadata.chunk_id for idx in top_chunk_indices]
            pages = list(set(chunks[idx].metadata.page for idx in top_chunk_indices))
            pages.sort()
            
            # Get snippet from best chunk
            best_chunk_idx = top_chunk_indices[0]
            snippet = chunks[best_chunk_idx].metadata.text[:200] + "..."
            
            candidate = FormulaCandidate(
                candidate_id=f"{doc_id}_{formula_name.replace(' ', '_')}",
                formula_name=formula_name,
                confidence=confidence,
                top_chunks=chunk_ids,
                pages=pages,
                snippet=snippet,
                category=self.formula_ontology[formula_name]["category"]
            )
            
            candidates.append(candidate)
        
        return candidates


# Global instance
formula_discovery = FormulaDiscovery()




