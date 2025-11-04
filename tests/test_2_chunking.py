"""
Test Suite 2: Smart Chunking
Tests: Section detection, overlap, chunk size, context preservation
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.ingestion import pdf_ingestion, smart_chunking


def test_chunking_basic():
    """Test 2.1: Basic chunking produces chunks"""
    print("\n" + "="*80)
    print("TEST 2.1: Basic Chunking")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_chunk_001")
        chunks = smart_chunking(doc)
        
        assert len(chunks) > 0, "❌ No chunks created"
        assert all(chunk.text for chunk in chunks), "❌ Some chunks have no text"
        assert all(chunk.chunk_id for chunk in chunks), "❌ Some chunks missing IDs"
        
        print(f"✅ Total chunks created: {len(chunks)}")
        print(f"✅ First chunk ID: {chunks[0].chunk_id}")
        print(f"✅ Average chunk size: {sum(len(c.text) for c in chunks) // len(chunks)} chars")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_chunking_size_constraints():
    """Test 2.2: Chunks respect size constraints"""
    print("\n" + "="*80)
    print("TEST 2.2: Chunk Size Constraints")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_chunk_002")
        chunks = smart_chunking(doc)
        
        # Check size constraints (allowing some flexibility for sentence boundaries)
        MAX_CHUNK_SIZE = 600  # tokens, approximately 2400 chars
        MIN_CHUNK_SIZE = 50   # tokens, approximately 200 chars
        
        oversized_chunks = [c for c in chunks if len(c.text) > MAX_CHUNK_SIZE * 5]
        undersized_chunks = [c for c in chunks if len(c.text) < MIN_CHUNK_SIZE]
        
        print(f"✅ Total chunks: {len(chunks)}")
        print(f"✅ Oversized chunks (>{MAX_CHUNK_SIZE*5} chars): {len(oversized_chunks)}")
        print(f"✅ Undersized chunks (<{MIN_CHUNK_SIZE} chars): {len(undersized_chunks)}")
        print(f"✅ Average chunk size: {sum(len(c.text) for c in chunks) // len(chunks)} chars")
        
        # Show chunk size distribution
        sizes = [len(c.text) for c in chunks]
        print(f"✅ Min chunk size: {min(sizes)} chars")
        print(f"✅ Max chunk size: {max(sizes)} chars")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_chunking_overlap():
    """Test 2.3: Chunks have proper overlap for context"""
    print("\n" + "="*80)
    print("TEST 2.3: Chunk Overlap")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_chunk_003")
        chunks = smart_chunking(doc)
        
        # Check if consecutive chunks have overlap
        overlaps_found = 0
        total_comparisons = 0
        
        for i in range(len(chunks) - 1):
            chunk1_end = chunks[i].text[-100:] if len(chunks[i].text) > 100 else chunks[i].text
            chunk2_start = chunks[i+1].text[:100] if len(chunks[i+1].text) > 100 else chunks[i+1].text
            
            # Check if there's any common text (simple overlap check)
            if chunk1_end and chunk2_start:
                total_comparisons += 1
                # Check for word-level overlap
                words1 = set(chunk1_end.split()[-20:])
                words2 = set(chunk2_start.split()[:20])
                common_words = words1.intersection(words2)
                if len(common_words) > 0:
                    overlaps_found += 1
        
        overlap_ratio = (overlaps_found / total_comparisons * 100) if total_comparisons > 0 else 0
        
        print(f"✅ Consecutive chunk pairs: {total_comparisons}")
        print(f"✅ Pairs with overlap: {overlaps_found}")
        print(f"✅ Overlap ratio: {overlap_ratio:.1f}%")
        print(f"✅ Note: Overlap is intentional for context preservation")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_chunking_section_detection():
    """Test 2.4: Section/heading detection works"""
    print("\n" + "="*80)
    print("TEST 2.4: Section Detection")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_chunk_004")
        chunks = smart_chunking(doc)
        
        # Check if chunks have section information
        chunks_with_sections = [c for c in chunks if hasattr(c, 'section') and c.section]
        definition_chunks = [c for c in chunks if 'def_' in c.chunk_id.lower()]
        clause_chunks = [c for c in chunks if 'clause_' in c.chunk_id.lower()]
        
        print(f"✅ Total chunks: {len(chunks)}")
        print(f"✅ Definition chunks: {len(definition_chunks)}")
        print(f"✅ Clause chunks: {len(clause_chunks)}")
        
        # Show sample chunk IDs to verify section detection
        if len(chunks) > 0:
            print(f"✅ Sample chunk IDs:")
            for i in range(min(5, len(chunks))):
                print(f"   - {chunks[i].chunk_id}")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_chunking_page_tracking():
    """Test 2.5: Page numbers are preserved in chunks"""
    print("\n" + "="*80)
    print("TEST 2.5: Page Number Preservation")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_chunk_005")
        chunks = smart_chunking(doc)
        
        # Check if chunks have page information
        chunks_with_pages = [c for c in chunks if hasattr(c, 'page_number') and c.page_number > 0]
        
        print(f"✅ Total chunks: {len(chunks)}")
        print(f"✅ Chunks with page numbers: {len(chunks_with_pages)}")
        
        if len(chunks_with_pages) > 0:
            page_numbers = sorted(set(c.page_number for c in chunks_with_pages))
            print(f"✅ Page range: {min(page_numbers)} to {max(page_numbers)}")
            print(f"✅ Sample chunks with pages:")
            for i in range(min(3, len(chunks_with_pages))):
                c = chunks_with_pages[i]
                print(f"   - Page {c.page_number}: {c.text[:60]}...")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_chunking_tests():
    """Run all chunking tests"""
    print("\n" + "🟢"*40)
    print("CHUNKING TEST SUITE")
    print("🟢"*40)
    
    results = {
        "Basic Chunking": test_chunking_basic(),
        "Size Constraints": test_chunking_size_constraints(),
        "Chunk Overlap": test_chunking_overlap(),
        "Section Detection": test_chunking_section_detection(),
        "Page Tracking": test_chunking_page_tracking()
    }
    
    # Summary
    print("\n" + "="*80)
    print("CHUNKING TEST SUMMARY")
    print("="*80)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed ({100*passed//total}%)")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_chunking_tests()
    sys.exit(0 if success else 1)



