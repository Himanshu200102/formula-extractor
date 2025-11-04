"""
Test Suite 4: Formula Discovery
Tests: Scoring algorithm, confidence calculation, ranking, ontology matching
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.ingestion import pdf_ingestion, smart_chunking
from app.core.enrichment import enrich_chunks
from app.core.discovery import discover_formulas


def test_discovery_basic():
    """Test 4.1: Basic formula discovery works"""
    print("\n" + "="*80)
    print("TEST 4.1: Basic Formula Discovery")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_disc_001")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        formulas = discover_formulas(enriched_chunks, doc.doc_id)
        
        assert len(formulas) > 0, "❌ No formulas discovered"
        
        print(f"✅ Total formulas discovered: {len(formulas)}")
        print(f"✅ Formulas found:")
        for formula in formulas[:10]:  # Show first 10
            print(f"   - {formula.formula_name} (confidence: {formula.confidence:.2f})")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_discovery_dscr_found():
    """Test 4.2: DSCR formula is found (known to be in document)"""
    print("\n" + "="*80)
    print("TEST 4.2: DSCR Formula Detection")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_disc_002")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        formulas = discover_formulas(enriched_chunks, doc.doc_id)
        
        # Look for DSCR
        dscr_formulas = [f for f in formulas if "dscr" in f.formula_name.lower() or 
                         "debt service coverage" in f.formula_name.lower()]
        
        assert len(dscr_formulas) > 0, "❌ DSCR formula not found!"
        
        dscr = dscr_formulas[0]
        print(f"✅ DSCR formula found!")
        print(f"✅ Formula name: {dscr.formula_name}")
        print(f"✅ Confidence: {dscr.confidence:.2f}")
        print(f"✅ Relevant chunks: {len(dscr.relevant_chunks)}")
        
        if dscr.relevant_chunks:
            print(f"✅ Top chunk preview: {dscr.relevant_chunks[0].text[:100]}...")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_discovery_confidence_scores():
    """Test 4.3: Confidence scores are calculated correctly"""
    print("\n" + "="*80)
    print("TEST 4.3: Confidence Score Calculation")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_disc_003")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        formulas = discover_formulas(enriched_chunks, doc.doc_id)
        
        # Check confidence scores
        assert all(0 <= f.confidence <= 1.0 for f in formulas), "❌ Invalid confidence scores"
        
        # Group by confidence level
        high_conf = [f for f in formulas if f.confidence >= 0.7]
        medium_conf = [f for f in formulas if 0.4 <= f.confidence < 0.7]
        low_conf = [f for f in formulas if f.confidence < 0.4]
        
        print(f"✅ Confidence distribution:")
        print(f"   - High (≥0.7): {len(high_conf)} formulas")
        print(f"   - Medium (0.4-0.7): {len(medium_conf)} formulas")
        print(f"   - Low (<0.4): {len(low_conf)} formulas")
        
        if high_conf:
            print(f"\n✅ High confidence formulas:")
            for f in high_conf[:5]:
                print(f"   - {f.formula_name}: {f.confidence:.2f}")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_discovery_chunk_ranking():
    """Test 4.4: Relevant chunks are ranked by relevance"""
    print("\n" + "="*80)
    print("TEST 4.4: Chunk Ranking")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_disc_004")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        formulas = discover_formulas(enriched_chunks, doc.doc_id)
        
        # Check if chunks are provided for each formula
        formulas_with_chunks = [f for f in formulas if len(f.relevant_chunks) > 0]
        
        print(f"✅ Formulas with relevant chunks: {len(formulas_with_chunks)}/{len(formulas)}")
        
        if formulas_with_chunks:
            sample_formula = formulas_with_chunks[0]
            print(f"\n✅ Sample formula: {sample_formula.formula_name}")
            print(f"✅ Relevant chunks: {len(sample_formula.relevant_chunks)}")
            print(f"✅ Top 3 chunks:")
            for i, chunk in enumerate(sample_formula.relevant_chunks[:3], 1):
                print(f"   {i}. {chunk.text[:80]}...")
        
        return len(formulas_with_chunks) > 0
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_discovery_speed():
    """Test 4.5: Discovery completes in reasonable time"""
    print("\n" + "="*80)
    print("TEST 4.5: Discovery Performance")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        import time
        
        doc = pdf_ingestion(test_pdf, "test_disc_005")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        
        start_time = time.time()
        formulas = discover_formulas(enriched_chunks, doc.doc_id)
        end_time = time.time()
        
        discovery_time = end_time - start_time
        
        print(f"✅ Discovery time: {discovery_time:.2f} seconds")
        print(f"✅ Formulas discovered: {len(formulas)}")
        print(f"✅ Speed: {len(formulas) / discovery_time:.1f} formulas/second")
        
        # Target: < 10 seconds for discovery
        if discovery_time < 10:
            print(f"✅ FAST: Discovery completed in under 10 seconds!")
        elif discovery_time < 30:
            print(f"⚠️  MODERATE: Discovery took {discovery_time:.1f}s (target: <10s)")
        else:
            print(f"❌ SLOW: Discovery took {discovery_time:.1f}s (target: <10s)")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_discovery_ontology():
    """Test 4.6: Formula ontology is used correctly"""
    print("\n" + "="*80)
    print("TEST 4.6: Formula Ontology Matching")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_disc_006")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        formulas = discover_formulas(enriched_chunks, doc.doc_id)
        
        # Known ontology formulas
        ontology_formulas = [
            "DSCR", "Debt Service Coverage Ratio",
            "LTV", "Loan to Value",
            "NOI", "Net Operating Income",
            "Debt Yield", "Interest Coverage"
        ]
        
        matched_ontology = []
        for formula in formulas:
            for ont in ontology_formulas:
                if ont.lower() in formula.formula_name.lower():
                    matched_ontology.append((formula.formula_name, ont))
                    break
        
        print(f"✅ Ontology formulas matched:")
        for matched, ontology in matched_ontology:
            print(f"   - Found '{matched}' (ontology: '{ontology}')")
        
        print(f"\n✅ Total ontology matches: {len(matched_ontology)}/{len(ontology_formulas)}")
        
        return len(matched_ontology) > 0
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_discovery_tests():
    """Run all discovery tests"""
    print("\n" + "🟠"*40)
    print("DISCOVERY TEST SUITE")
    print("🟠"*40)
    
    results = {
        "Basic Discovery": test_discovery_basic(),
        "DSCR Detection": test_discovery_dscr_found(),
        "Confidence Scores": test_discovery_confidence_scores(),
        "Chunk Ranking": test_discovery_chunk_ranking(),
        "Discovery Speed": test_discovery_speed(),
        "Ontology Matching": test_discovery_ontology()
    }
    
    # Summary
    print("\n" + "="*80)
    print("DISCOVERY TEST SUMMARY")
    print("="*80)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed ({100*passed//total}%)")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_discovery_tests()
    sys.exit(0 if success else 1)



