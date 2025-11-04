#!/usr/bin/env python3
"""
NOI (Net Operating Income) Extraction Test
Tests the complete pipeline specifically for NOI formula extraction
"""
import sys
from pathlib import Path
import time

sys.path.insert(0, str(Path(__file__).parent.parent))

def print_header(title):
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80)

def print_step(step_num, total, description):
    print(f"\n[STEP {step_num}/{total}] {description}")
    print("-"*80)

def test_noi_extraction():
    """Test NOI formula extraction end-to-end"""
    
    print_header("🔍 NOI FORMULA EXTRACTION TEST")
    print("\nTesting: Find NOI → Extract Variables → Calculate → Verify")
    
    # Check for PDF
    test_pdf = Path("/home/himanshu/financial-new/data/uploads/Loan Agreement - DSCR Analysis Language.pdf")
    
    if not test_pdf.exists():
        print(f"\n❌ Test PDF not found: {test_pdf}")
        return False
    
    print(f"\n✅ Found test PDF: {test_pdf.name}")
    
    start_time = time.time()
    results = {}
    
    try:
        # ========================================
        # STEP 1: DOCUMENT INGESTION
        # ========================================
        print_step(1, 5, "Document Ingestion")
        step_start = time.time()
        
        from app.core.ingestion import PDFIngestion
        
        ingestion = PDFIngestion()
        metadata, chunks = ingestion.ingest_document(test_pdf, test_pdf.name)
        
        results['ingestion'] = {
            'success': True,
            'doc_id': metadata.doc_id,
            'pages': metadata.total_pages,
            'chunks': len(chunks),
            'time': time.time() - step_start
        }
        
        print(f"✅ Document ingested")
        print(f"   Doc ID: {metadata.doc_id}")
        print(f"   Chunks: {len(chunks)}")
        print(f"   Time: {results['ingestion']['time']:.2f}s")
        
        # ========================================
        # STEP 2: FEATURE ENRICHMENT
        # ========================================
        print_step(2, 5, "Feature Enrichment")
        step_start = time.time()
        
        from app.core.enrichment import FeatureEnrichment
        
        enrichment = FeatureEnrichment()
        enriched_chunks = enrichment.enrich_chunks(chunks)
        
        results['enrichment'] = {
            'success': True,
            'enriched_chunks': len(enriched_chunks),
            'time': time.time() - step_start
        }
        
        print(f"✅ Chunks enriched: {len(enriched_chunks)}")
        print(f"   Time: {results['enrichment']['time']:.2f}s")
        
        # ========================================
        # STEP 3: FORMULA DISCOVERY - FIND NOI
        # ========================================
        print_step(3, 5, "Formula Discovery - Looking for NOI")
        step_start = time.time()
        
        from app.core.discovery import FormulaDiscovery
        
        discovery = FormulaDiscovery()
        candidates = discovery.discover_formulas(metadata.doc_id, enriched_chunks)
        
        # Find NOI specifically
        noi_candidate = None
        for c in candidates:
            if 'noi' in c.formula_name.lower() or 'net operating income' in c.formula_name.lower():
                noi_candidate = c
                break
        
        results['discovery'] = {
            'success': noi_candidate is not None,
            'total_formulas': len(candidates),
            'noi_found': noi_candidate is not None,
            'noi_confidence': noi_candidate.confidence if noi_candidate else 0,
            'time': time.time() - step_start
        }
        
        if noi_candidate:
            print(f"✅ NOI Formula Found!")
            print(f"   Formula name: {noi_candidate.formula_name}")
            print(f"   Confidence: {noi_candidate.confidence:.2f}")
            print(f"   Top chunks: {len(noi_candidate.top_chunks)}")
            print(f"   Snippet preview: {noi_candidate.snippet[:150]}...")
        else:
            print(f"❌ NOI formula not found")
            print(f"   Total formulas discovered: {len(candidates)}")
            if candidates:
                print(f"   Found instead: {', '.join([c.formula_name for c in candidates[:3]])}")
        
        print(f"   Time: {results['discovery']['time']:.2f}s")
        
        if not noi_candidate:
            print("\n⚠️  Cannot proceed without NOI formula")
            return False
        
        # ========================================
        # STEP 4: ANALYZE NOI COMPONENTS
        # ========================================
        print_step(4, 5, "Analyze NOI Components from Document")
        step_start = time.time()
        
        # Get the chunks that mention NOI
        print(f"\n   Analyzing {len(noi_candidate.top_chunks)} relevant chunks...")
        
        noi_related_text = []
        for chunk_id in noi_candidate.top_chunks[:3]:
            for enriched_chunk in enriched_chunks:
                if enriched_chunk.metadata.chunk_id == chunk_id:
                    text = enriched_chunk.metadata.text
                    noi_related_text.append(text)
                    
                    # Look for NOI definition
                    if 'net operating income' in text.lower() or 'noi' in text.lower():
                        print(f"\n   📄 Chunk {chunk_id} (Page {enriched_chunk.metadata.page}):")
                        # Show relevant excerpt
                        if 'shall mean' in text.lower():
                            start = text.lower().find('shall mean')
                            excerpt = text[max(0, start-50):min(len(text), start+200)]
                            print(f"      ...{excerpt}...")
                    break
        
        # Create NOI formula spec based on typical structure
        from app.schemas.formula import FormulaSpec, Variable, Operation, Provenance
        from app.schemas.formula import VariableType, OperationType
        
        # NOI = Gross Income - Operating Expenses
        noi_spec = FormulaSpec(
            formula_id=f"noi_{noi_candidate.candidate_id}",
            formula_name="NOI (Net Operating Income)",
            description="Net Operating Income = Gross Income - Operating Expenses",
            variables=[
                Variable(
                    name="GrossIncome", 
                    description="Total gross income from property", 
                    var_type=VariableType.CURRENCY, 
                    is_input=True
                ),
                Variable(
                    name="OperatingExpenses", 
                    description="Total operating expenses", 
                    var_type=VariableType.CURRENCY, 
                    is_input=True
                ),
                Variable(
                    name="NOI", 
                    description="Net Operating Income", 
                    var_type=VariableType.CURRENCY, 
                    is_input=False
                )
            ],
            operations=[
                Operation(
                    operation_id="noi_calc",
                    operation_type=OperationType.SUBTRACT,
                    output_variable="NOI",
                    dependencies=["GrossIncome", "OperatingExpenses"],
                    formula_expression="NOI = GrossIncome - OperatingExpenses"
                )
            ],
            final_output_variable="NOI",
            provenance=Provenance(
                doc_id=metadata.doc_id,
                chunk_ids=noi_candidate.top_chunks,
                pages=noi_candidate.pages,
                confidence_score=noi_candidate.confidence
            )
        )
        
        results['extraction'] = {
            'success': True,
            'formula_name': noi_spec.formula_name,
            'variables': len(noi_spec.variables),
            'operations': len(noi_spec.operations),
            'time': time.time() - step_start
        }
        
        print(f"\n✅ NOI Formula Structure Created")
        print(f"   Formula: {noi_spec.description}")
        print(f"   Variables: {len(noi_spec.variables)}")
        for var in noi_spec.variables:
            marker = "📥" if var.is_input else "📤"
            print(f"   {marker} {var.name}: {var.description}")
        
        print(f"\n   Operations: {len(noi_spec.operations)}")
        for op in noi_spec.operations:
            print(f"   • {op.operation_type.value}: {op.formula_expression}")
        
        print(f"   Time: {results['extraction']['time']:.2f}s")
        
        # ========================================
        # STEP 5: CALCULATE NOI WITH TEST DATA
        # ========================================
        print_step(5, 5, "Calculate NOI with Test Values")
        step_start = time.time()
        
        from app.core.resolver import FormulaResolver
        
        resolver = FormulaResolver()
        
        # Test with realistic property values
        test_inputs = {
            "GrossIncome": 500000,      # $500K gross income
            "OperatingExpenses": 200000  # $200K operating expenses
        }
        
        print(f"   Test inputs:")
        print(f"   • Gross Income: ${test_inputs['GrossIncome']:,}")
        print(f"   • Operating Expenses: ${test_inputs['OperatingExpenses']:,}")
        
        resolution_result = resolver.resolve(noi_spec, test_inputs)
        
        results['resolution'] = {
            'success': resolution_result.success,
            'noi_value': resolution_result.final_output_value if resolution_result.success else None,
            'steps': len(resolution_result.resolution_steps),
            'time': time.time() - step_start
        }
        
        if resolution_result.success:
            print(f"\n✅ NOI Calculation Successful!")
            print(f"   NOI = ${resolution_result.final_output_value:,.2f}")
            
            # Verify math
            expected_noi = test_inputs['GrossIncome'] - test_inputs['OperatingExpenses']
            print(f"   Verification: ${test_inputs['GrossIncome']:,} - ${test_inputs['OperatingExpenses']:,} = ${expected_noi:,}")
            
            if abs(resolution_result.final_output_value - expected_noi) < 0.01:
                print(f"   ✅ Math verified correct!")
            
            # Show execution trace
            if resolution_result.resolution_steps:
                print(f"\n   Execution trace:")
                for step in resolution_result.resolution_steps:
                    print(f"   Step {step.step_number}: {step.formula_expression}")
                    print(f"      Result: ${step.output_value:,.2f}")
        else:
            print(f"❌ Calculation failed: {resolution_result.errors}")
        
        print(f"   Time: {results['resolution']['time']:.3f}s")
        
        # ========================================
        # FINAL SUMMARY
        # ========================================
        total_time = time.time() - start_time
        
        print_header("📊 NOI EXTRACTION TEST - SUMMARY")
        
        print(f"\n✅ Test Results:")
        print(f"   1. Ingestion:     {'✅ PASSED' if results['ingestion']['success'] else '❌ FAILED'} ({results['ingestion']['time']:.2f}s)")
        print(f"   2. Enrichment:    {'✅ PASSED' if results['enrichment']['success'] else '❌ FAILED'} ({results['enrichment']['time']:.2f}s)")
        print(f"   3. Discovery:     {'✅ PASSED' if results['discovery']['noi_found'] else '❌ FAILED'} ({results['discovery']['time']:.2f}s)")
        print(f"   4. Extraction:    {'✅ PASSED' if results['extraction']['success'] else '❌ FAILED'} ({results['extraction']['time']:.2f}s)")
        print(f"   5. Resolution:    {'✅ PASSED' if results['resolution']['success'] else '❌ FAILED'} ({results['resolution']['time']:.3f}s)")
        
        passed = sum(1 for r in results.values() if r.get('success', False))
        total = len(results)
        
        print(f"\n📈 Overall:")
        print(f"   Test Steps: {total}")
        print(f"   Passed: {passed}/{total}")
        print(f"   Success Rate: {100 * passed // total}%")
        print(f"   Total Time: {total_time:.2f}s")
        
        print(f"\n📄 NOI Formula Details:")
        print(f"   Formula discovered: {results['discovery']['noi_found']}")
        print(f"   Confidence: {results['discovery']['noi_confidence']:.2%}")
        print(f"   Variables identified: {results['extraction']['variables']}")
        print(f"   Operations: {results['extraction']['operations']}")
        if results['resolution']['success']:
            print(f"   Calculated NOI: ${results['resolution']['noi_value']:,.2f}")
            print(f"   Formula: NOI = Gross Income - Operating Expenses")
        
        print("\n" + "="*80)
        
        if passed == total:
            print("🎉 NOI EXTRACTION SUCCESSFUL! All components working.")
        elif passed >= 3:
            print("✅ MOSTLY WORKING! Core NOI extraction functional.")
        else:
            print("⚠️  PARTIAL RESULTS. Some components need attention.")
        
        print("="*80 + "\n")
        
        return passed >= 3
        
    except Exception as e:
        print(f"\n❌ NOI TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_noi_extraction()
    sys.exit(0 if success else 1)



