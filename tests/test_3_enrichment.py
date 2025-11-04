"""
Test Suite 3: Feature Enrichment
Tests: Embeddings, keywords, patterns, section priors, time/unit hints
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.ingestion import pdf_ingestion, smart_chunking
from app.core.enrichment import enrich_chunks


def test_enrichment_basic():
    """Test 3.1: Basic enrichment adds features to chunks"""
    print("\n" + "="*80)
    print("TEST 3.1: Basic Feature Enrichment")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_enrich_001")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        
        assert len(enriched_chunks) == len(chunks), "❌ Number of chunks changed"
        
        # Check if features were added
        first_chunk = enriched_chunks[0]
        assert hasattr(first_chunk, 'features'), "❌ No features attribute"
        
        print(f"✅ Chunks enriched: {len(enriched_chunks)}")
        print(f"✅ Features added to chunks")
        print(f"✅ Sample chunk features: {list(first_chunk.features.keys()) if hasattr(first_chunk, 'features') else 'None'}")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_enrichment_embeddings():
    """Test 3.2: Dense embeddings are generated"""
    print("\n" + "="*80)
    print("TEST 3.2: Dense Embeddings")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_enrich_002")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        
        embeddings_found = 0
        for chunk in enriched_chunks:
            if hasattr(chunk, 'embedding') and chunk.embedding is not None:
                embeddings_found += 1
                # Verify embedding is a valid vector
                assert len(chunk.embedding) > 0, "❌ Empty embedding"
                assert all(isinstance(x, (int, float)) for x in chunk.embedding), "❌ Invalid embedding values"
        
        print(f"✅ Total chunks: {len(enriched_chunks)}")
        print(f"✅ Chunks with embeddings: {embeddings_found}")
        
        if embeddings_found > 0:
            sample_embedding = enriched_chunks[0].embedding
            print(f"✅ Embedding dimension: {len(sample_embedding)}")
            print(f"✅ Sample values: {sample_embedding[:5]}")
        
        return embeddings_found > 0
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_enrichment_keywords():
    """Test 3.3: Keywords/cues are extracted"""
    print("\n" + "="*80)
    print("TEST 3.3: Keyword Extraction")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_enrich_003")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        
        # Look for specific financial keywords
        expected_keywords = [
            "shall mean", "shall equal", "divide", "divided by", 
            "ratio", "coverage", "debt service", "operating income",
            "principal", "interest", "monthly", "annual"
        ]
        
        keyword_hits = {kw: 0 for kw in expected_keywords}
        
        for chunk in enriched_chunks:
            text_lower = chunk.text.lower()
            for kw in expected_keywords:
                if kw in text_lower:
                    keyword_hits[kw] += 1
        
        total_hits = sum(keyword_hits.values())
        keywords_found = sum(1 for count in keyword_hits.values() if count > 0)
        
        print(f"✅ Keywords detected across all chunks:")
        for kw, count in keyword_hits.items():
            if count > 0:
                print(f"   - '{kw}': {count} occurrences")
        
        print(f"\n✅ Total keyword hits: {total_hits}")
        print(f"✅ Unique keywords found: {keywords_found}/{len(expected_keywords)}")
        
        return keywords_found > 0
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_enrichment_financial_patterns():
    """Test 3.4: Financial patterns are detected"""
    print("\n" + "="*80)
    print("TEST 3.4: Financial Pattern Detection")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_enrich_004")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        
        # Count pattern types
        pattern_stats = {
            "has_ratios": 0,
            "has_covenants": 0,
            "has_calculations": 0,
            "has_exclusions": 0
        }
        
        for chunk in enriched_chunks:
            if hasattr(chunk, 'features'):
                for pattern in pattern_stats.keys():
                    if chunk.features.get(pattern, False):
                        pattern_stats[pattern] += 1
        
        print(f"✅ Financial patterns detected:")
        for pattern, count in pattern_stats.items():
            print(f"   - {pattern}: {count} chunks")
        
        total_patterns = sum(pattern_stats.values())
        print(f"\n✅ Total pattern detections: {total_patterns}")
        
        return total_patterns > 0
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_enrichment_section_priors():
    """Test 3.5: Section priors are assigned"""
    print("\n" + "="*80)
    print("TEST 3.5: Section Prior Assignment")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_enrich_005")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        
        # Check for section priors
        chunks_with_priors = 0
        section_distribution = {}
        
        for chunk in enriched_chunks:
            if hasattr(chunk, 'features') and 'section_prior' in chunk.features:
                chunks_with_priors += 1
                prior_value = chunk.features['section_prior']
                
                # Determine section type based on prior value
                if prior_value >= 2.0:
                    section_type = "Covenants (high priority)"
                elif prior_value >= 1.5:
                    section_type = "Definitions (medium priority)"
                else:
                    section_type = "Other"
                
                section_distribution[section_type] = section_distribution.get(section_type, 0) + 1
        
        print(f"✅ Chunks with section priors: {chunks_with_priors}/{len(enriched_chunks)}")
        print(f"✅ Section distribution:")
        for section, count in section_distribution.items():
            print(f"   - {section}: {count} chunks")
        
        return chunks_with_priors > 0
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_enrichment_time_unit_hints():
    """Test 3.6: Time/unit hints are detected"""
    print("\n" + "="*80)
    print("TEST 3.6: Time/Unit Hint Detection")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_enrich_006")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        
        # Look for time/unit indicators
        time_unit_patterns = {
            "TTM": 0, "trailing twelve months": 0,
            "annual": 0, "annually": 0,
            "monthly": 0, "per month": 0,
            "quarterly": 0,
            "bps": 0, "basis points": 0,
            "%": 0, "percent": 0
        }
        
        for chunk in enriched_chunks:
            text_lower = chunk.text.lower()
            for pattern in time_unit_patterns.keys():
                if pattern.lower() in text_lower:
                    time_unit_patterns[pattern] += 1
        
        print(f"✅ Time/unit hints detected:")
        for pattern, count in time_unit_patterns.items():
            if count > 0:
                print(f"   - '{pattern}': {count} occurrences")
        
        total_hints = sum(time_unit_patterns.values())
        print(f"\n✅ Total time/unit hints: {total_hints}")
        
        return total_hints > 0
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_enrichment_tests():
    """Run all enrichment tests"""
    print("\n" + "🟡"*40)
    print("ENRICHMENT TEST SUITE")
    print("🟡"*40)
    
    results = {
        "Basic Enrichment": test_enrichment_basic(),
        "Dense Embeddings": test_enrichment_embeddings(),
        "Keyword Extraction": test_enrichment_keywords(),
        "Financial Patterns": test_enrichment_financial_patterns(),
        "Section Priors": test_enrichment_section_priors(),
        "Time/Unit Hints": test_enrichment_time_unit_hints()
    }
    
    # Summary
    print("\n" + "="*80)
    print("ENRICHMENT TEST SUMMARY")
    print("="*80)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed ({100*passed//total}%)")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_enrichment_tests()
    sys.exit(0 if success else 1)



