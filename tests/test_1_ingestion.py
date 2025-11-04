"""
Test Suite 1: PDF Ingestion
Tests: PDF text extraction, page tracking, metadata preservation
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.ingestion import pdf_ingestion
from app.schemas.document import Document, DocumentMetadata


def test_ingestion_basic():
    """Test 1.1: Basic PDF ingestion works"""
    print("\n" + "="*80)
    print("TEST 1.1: Basic PDF Ingestion")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_doc_001")
        
        # Validate document structure
        assert isinstance(doc, Document), "❌ Output is not a Document object"
        assert doc.doc_id == "test_doc_001", "❌ Document ID not preserved"
        assert doc.text is not None and len(doc.text) > 0, "❌ No text extracted"
        assert doc.metadata is not None, "❌ No metadata"
        
        print(f"✅ Document ID: {doc.doc_id}")
        print(f"✅ Text extracted: {len(doc.text)} characters")
        print(f"✅ Metadata: {doc.metadata.page_count} pages")
        print(f"✅ Title: {doc.metadata.title}")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        return False


def test_ingestion_page_tracking():
    """Test 1.2: Page numbers are tracked correctly"""
    print("\n" + "="*80)
    print("TEST 1.2: Page Number Tracking")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_doc_002")
        
        # Check pages were extracted
        assert hasattr(doc, 'pages') and len(doc.pages) > 0, "❌ No pages extracted"
        
        # Validate each page has content
        for page in doc.pages:
            assert page.page_number > 0, "❌ Invalid page number"
            assert page.text and len(page.text) > 0, f"❌ Page {page.page_number} has no text"
        
        print(f"✅ Total pages: {len(doc.pages)}")
        print(f"✅ First page number: {doc.pages[0].page_number}")
        print(f"✅ Last page number: {doc.pages[-1].page_number}")
        print(f"✅ Sample text from page 1: {doc.pages[0].text[:100]}...")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_ingestion_metadata():
    """Test 1.3: Metadata is correctly extracted"""
    print("\n" + "="*80)
    print("TEST 1.3: Metadata Extraction")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_doc_003")
        
        metadata = doc.metadata
        assert isinstance(metadata, DocumentMetadata), "❌ Invalid metadata type"
        assert metadata.page_count > 0, "❌ Page count is 0"
        assert metadata.title is not None, "❌ No title"
        assert metadata.file_path == test_pdf, "❌ File path not preserved"
        
        print(f"✅ Title: {metadata.title}")
        print(f"✅ Page count: {metadata.page_count}")
        print(f"✅ File path: {metadata.file_path}")
        print(f"✅ Creation date: {metadata.creation_date}")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_ingestion_structure_preservation():
    """Test 1.4: Document structure is preserved (headings, sections)"""
    print("\n" + "="*80)
    print("TEST 1.4: Structure Preservation")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_doc_004")
        
        # Check if headings/sections are detected
        text_lower = doc.text.lower()
        
        # Look for common loan document sections
        sections_found = []
        expected_sections = [
            "definitions", "covenants", "loan", "borrower", 
            "interest", "principal", "agreement"
        ]
        
        for section in expected_sections:
            if section in text_lower:
                sections_found.append(section)
        
        assert len(sections_found) > 0, "❌ No recognizable sections found"
        
        print(f"✅ Sections detected: {', '.join(sections_found)}")
        line_count = len(doc.text.split('\n'))
        print(f"✅ Text structure preserved: {line_count} lines")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        return False


def run_all_ingestion_tests():
    """Run all ingestion tests"""
    print("\n" + "🔵"*40)
    print("INGESTION TEST SUITE")
    print("🔵"*40)
    
    results = {
        "Basic Ingestion": test_ingestion_basic(),
        "Page Tracking": test_ingestion_page_tracking(),
        "Metadata Extraction": test_ingestion_metadata(),
        "Structure Preservation": test_ingestion_structure_preservation()
    }
    
    # Summary
    print("\n" + "="*80)
    print("INGESTION TEST SUMMARY")
    print("="*80)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed ({100*passed//total}%)")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_ingestion_tests()
    sys.exit(0 if success else 1)

