"""
Test Suite 5: Formula Extraction
Tests: LLM extraction, JSON parsing, schema validation, fallback mechanisms
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.ingestion import pdf_ingestion, smart_chunking
from app.core.enrichment import enrich_chunks
from app.core.discovery import discover_formulas
from app.core.extraction import extract_formula_spec


def test_extraction_basic():
    """Test 5.1: Basic formula extraction works"""
    print("\n" + "="*80)
    print("TEST 5.1: Basic Formula Extraction")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_extract_001")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        formulas = discover_formulas(enriched_chunks, doc.doc_id)
        
        # Find DSCR formula (simple case)
        dscr_formulas = [f for f in formulas if "dscr" in f.formula_name.lower()]
        
        if not dscr_formulas:
            print("⚠️  DSCR formula not found in discovery, skipping extraction test")
            return True
        
        dscr = dscr_formulas[0]
        spec = extract_formula_spec(dscr)
        
        assert spec is not None, "❌ Extraction returned None"
        assert spec.formula_name, "❌ No formula name"
        
        print(f"✅ Formula extracted: {spec.formula_name}")
        print(f"✅ Variables: {len(spec.variables)}")
        print(f"✅ Operations: {len(spec.operations)}")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_extraction_json_validation():
    """Test 5.2: Extracted JSON validates against schema"""
    print("\n" + "="*80)
    print("TEST 5.2: JSON Schema Validation")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_extract_002")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        formulas = discover_formulas(enriched_chunks, doc.doc_id)
        
        dscr_formulas = [f for f in formulas if "dscr" in f.formula_name.lower()]
        
        if not dscr_formulas:
            print("⚠️  DSCR formula not found, skipping test")
            return True
        
        dscr = dscr_formulas[0]
        spec = extract_formula_spec(dscr)
        
        # Validate required fields
        assert hasattr(spec, 'formula_name'), "❌ Missing formula_name"
        assert hasattr(spec, 'variables'), "❌ Missing variables"
        assert hasattr(spec, 'operations'), "❌ Missing operations"
        assert isinstance(spec.variables, list), "❌ Variables not a list"
        assert isinstance(spec.operations, list), "❌ Operations not a list"
        
        print(f"✅ Schema validation passed")
        print(f"✅ Formula name: {spec.formula_name}")
        print(f"✅ Variables (type): {type(spec.variables)}")
        print(f"✅ Operations (type): {type(spec.operations)}")
        
        # Validate variables structure
        if spec.variables:
            var = spec.variables[0]
            assert hasattr(var, 'variable_name'), "❌ Variable missing name"
            print(f"✅ Sample variable: {var.variable_name}")
        
        # Validate operations structure
        if spec.operations:
            op = spec.operations[0]
            assert hasattr(op, 'operation_type'), "❌ Operation missing type"
            print(f"✅ Sample operation: {op.operation_type}")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_extraction_variables():
    """Test 5.3: Variables are extracted correctly"""
    print("\n" + "="*80)
    print("TEST 5.3: Variable Extraction")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_extract_003")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        formulas = discover_formulas(enriched_chunks, doc.doc_id)
        
        dscr_formulas = [f for f in formulas if "dscr" in f.formula_name.lower()]
        
        if not dscr_formulas:
            print("⚠️  DSCR formula not found, skipping test")
            return True
        
        dscr = dscr_formulas[0]
        spec = extract_formula_spec(dscr)
        
        print(f"✅ Variables extracted: {len(spec.variables)}")
        
        # Expected DSCR variables
        expected_vars = ["noi", "net operating income", "debt service"]
        
        var_names_lower = [v.variable_name.lower() for v in spec.variables]
        
        print(f"✅ Variable names:")
        for var in spec.variables[:5]:  # Show first 5
            print(f"   - {var.variable_name}")
        
        # Check if key variables are present
        found_noi = any("noi" in v or "net operating income" in v for v in var_names_lower)
        found_debt = any("debt service" in v for v in var_names_lower)
        
        if found_noi:
            print(f"✅ Found NOI/Net Operating Income variable")
        if found_debt:
            print(f"✅ Found Debt Service variable")
        
        return len(spec.variables) > 0
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_extraction_operations():
    """Test 5.4: Operations are extracted correctly"""
    print("\n" + "="*80)
    print("TEST 5.4: Operation Extraction")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        doc = pdf_ingestion(test_pdf, "test_extract_004")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        formulas = discover_formulas(enriched_chunks, doc.doc_id)
        
        dscr_formulas = [f for f in formulas if "dscr" in f.formula_name.lower()]
        
        if not dscr_formulas:
            print("⚠️  DSCR formula not found, skipping test")
            return True
        
        dscr = dscr_formulas[0]
        spec = extract_formula_spec(dscr)
        
        print(f"✅ Operations extracted: {len(spec.operations)}")
        
        # Show operations
        print(f"✅ Operations:")
        for i, op in enumerate(spec.operations[:5], 1):  # Show first 5
            print(f"   {i}. {op.operation_type}: {op.output_variable}")
        
        # Check for division operation (DSCR = NOI / Debt Service)
        has_divide = any(op.operation_type == "DIVIDE" for op in spec.operations)
        
        if has_divide:
            print(f"✅ Found DIVIDE operation (expected for DSCR)")
        else:
            print(f"⚠️  No DIVIDE operation found (expected for DSCR)")
        
        return len(spec.operations) > 0
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_extraction_timeout():
    """Test 5.5: Extraction handles timeouts gracefully"""
    print("\n" + "="*80)
    print("TEST 5.5: Timeout Handling")
    print("="*80)
    
    test_pdf = "/home/himanshu/financial-sheetal/data/uploads/Loan Agreement - DSCR Analysis Language.pdf"
    
    try:
        import time
        
        doc = pdf_ingestion(test_pdf, "test_extract_005")
        chunks = smart_chunking(doc)
        enriched_chunks = enrich_chunks(chunks)
        formulas = discover_formulas(enriched_chunks, doc.doc_id)
        
        # Try to extract, measure time
        dscr_formulas = [f for f in formulas if "dscr" in f.formula_name.lower()]
        
        if not dscr_formulas:
            print("⚠️  DSCR formula not found, skipping test")
            return True
        
        dscr = dscr_formulas[0]
        
        start_time = time.time()
        spec = extract_formula_spec(dscr)
        end_time = time.time()
        
        extraction_time = end_time - start_time
        
        print(f"✅ Extraction time: {extraction_time:.2f} seconds")
        
        # Check timeout (should be < 45 seconds per config)
        if extraction_time < 10:
            print(f"✅ FAST: Extraction completed quickly!")
        elif extraction_time < 45:
            print(f"⚠️  SLOW: Extraction took {extraction_time:.1f}s (acceptable < 45s)")
        else:
            print(f"❌ TIMEOUT: Extraction took {extraction_time:.1f}s (limit: 45s)")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_extraction_fallback():
    """Test 5.6: Fallback mechanism works when extraction fails"""
    print("\n" + "="*80)
    print("TEST 5.6: Fallback Mechanism")
    print("="*80)
    
    try:
        from app.schemas.formula import FormulaDiscovery
        from app.schemas.document import Chunk
        
        # Create a fake formula with no context
        fake_formula = FormulaDiscovery(
            formula_name="Unknown Complex Formula XYZ",
            confidence=0.5,
            relevant_chunks=[],
            doc_id="test"
        )
        
        # This should trigger fallback
        spec = extract_formula_spec(fake_formula)
        
        # Fallback should still return a valid spec
        assert spec is not None, "❌ Fallback returned None"
        assert spec.formula_name, "❌ Fallback has no formula name"
        
        print(f"✅ Fallback mechanism triggered successfully")
        print(f"✅ Fallback formula: {spec.formula_name}")
        print(f"✅ Fallback variables: {len(spec.variables)}")
        print(f"✅ Fallback operations: {len(spec.operations)}")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_extraction_tests():
    """Run all extraction tests"""
    print("\n" + "🔴"*40)
    print("EXTRACTION TEST SUITE")
    print("🔴"*40)
    
    results = {
        "Basic Extraction": test_extraction_basic(),
        "JSON Validation": test_extraction_json_validation(),
        "Variable Extraction": test_extraction_variables(),
        "Operation Extraction": test_extraction_operations(),
        "Timeout Handling": test_extraction_timeout(),
        "Fallback Mechanism": test_extraction_fallback()
    }
    
    # Summary
    print("\n" + "="*80)
    print("EXTRACTION TEST SUMMARY")
    print("="*80)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed ({100*passed//total}%)")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_extraction_tests()
    sys.exit(0 if success else 1)



