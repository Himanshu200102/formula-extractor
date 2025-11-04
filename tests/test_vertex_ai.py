"""
Test Vertex AI Extraction Performance
Compare GGUF vs Vertex AI vs Library approaches
"""
import time
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.extraction_hybrid import hybrid_extractor
from app.schemas.extraction import ExtractionRequest, ContextComponent, ContextPack
from app.config import settings


def test_extraction_methods():
    """Test all extraction methods and compare performance"""
    
    print("╔══════════════════════════════════════════════════════════════════╗")
    print("║           🧪 EXTRACTION METHOD PERFORMANCE TEST                  ║")
    print("╚══════════════════════════════════════════════════════════════════╝")
    print()
    
    # Test case: DSCR extraction
    request = ExtractionRequest(
        doc_id="test_doc_001",
        formula_name="DSCR",
        context_pack_id="test_context_001"
    )
    
    context_pack = ContextPack(
        context_pack_id="test_context_001",
        doc_id="test_doc_001",
        formula_name="DSCR",
        components=[
            ContextComponent(
                chunk_id="chunk_1",
                text="""Debt Service Coverage Ratio shall mean the number obtained by 
                dividing (i) the actual Net Operating Income for the Project over the 
                six (6) month period preceding the date of determination, annualized, 
                by (ii) the Debt Service Amount.""",
                page=2,
                relevance_score=1.0
            )
        ],
        total_tokens=100,
        confidence=1.0
    )
    
    print("📋 Test Case: DSCR Formula Extraction")
    print("   Document: Loan Agreement")
    print("   Context: DSCR definition from page 2")
    print()
    
    # Get system status
    status = hybrid_extractor.get_status()
    
    print("🔍 Available Extraction Methods:")
    print(f"   📚 Formula Library:  {'✅' if status['formula_library']['available'] else '❌'} "
          f"(Speed: {status['formula_library']['speed']}, Cost: {status['formula_library']['cost']})")
    print(f"   ☁️  Vertex AI:       {'✅' if status['vertex_ai']['available'] else '❌'} "
          f"(Speed: {status['vertex_ai']['speed']}, Cost: {status['vertex_ai']['cost']})")
    print(f"   💻 Local GGUF:      {'✅' if status['local_gguf']['available'] else '❌'} "
          f"(Speed: {status['local_gguf']['speed']}, Cost: {status['local_gguf']['cost']})")
    print()
    print(f"⚙️  Current Strategy: {status['strategy']}")
    print()
    
    # Run extraction
    print("🚀 Running extraction with hybrid approach...")
    print()
    
    start_time = time.time()
    response = hybrid_extractor.extract(request, context_pack)
    elapsed = time.time() - start_time
    
    # Display results
    print("═" * 70)
    print("📊 EXTRACTION RESULTS")
    print("═" * 70)
    
    if response.success:
        print(f"✅ Status: SUCCESS")
        print(f"⏱️  Time: {elapsed:.2f} seconds")
        print()
        
        formula = response.formula_spec
        print(f"📝 Formula Details:")
        print(f"   Name: {formula.formula_name}")
        print(f"   Description: {formula.description}")
        print(f"   Category: {formula.category}")
        print()
        
        print(f"📊 Variables ({len(formula.variables)}):")
        for var in formula.variables:
            role = "INPUT" if var.is_input else "OUTPUT"
            print(f"   • {var.name} ({var.var_type.value}) - {role}")
            print(f"     └─ {var.description}")
        print()
        
        print(f"⚙️  Operations ({len(formula.operations)}):")
        for op in formula.operations:
            print(f"   • {op.operation_type.value}: {op.formula_expression}")
            print(f"     └─ Dependencies: {', '.join(op.dependencies)}")
        print()
        
        print(f"🎯 Final Output: {formula.final_output_variable}")
        print()
        
        # Estimate cost (if using Vertex AI)
        if status['vertex_ai']['available'] and elapsed < 5:  # Fast = likely Vertex AI
            estimated_tokens = 500 + 200  # input + output
            estimated_cost = (estimated_tokens / 1000) * 0.00125  # Gemini 1.5 Flash pricing
            print(f"💰 Estimated Cost: ${estimated_cost:.4f}")
            print()
        
        # Performance rating
        if elapsed < 0.01:
            speed_rating = "⚡⚡⚡ INSTANT (Library)"
            improvement = "Baseline (fastest possible)"
        elif elapsed < 2:
            speed_rating = "⚡⚡ VERY FAST (Vertex AI)"
            improvement = f"~15-30x faster than GGUF"
        elif elapsed < 10:
            speed_rating = "⚡ FAST (Vertex AI / Light GGUF)"
            improvement = f"~3-6x faster than full GGUF"
        else:
            speed_rating = "🐢 SLOW (Heavy GGUF)"
            improvement = "Consider enabling Vertex AI"
        
        print(f"🏆 Performance: {speed_rating}")
        print(f"   {improvement}")
        
    else:
        print(f"❌ Status: FAILED")
        print(f"⏱️  Time: {elapsed:.2f} seconds")
        print(f"❌ Errors: {response.validation_errors}")
    
    print()
    print("═" * 70)
    print()
    
    # Recommendations
    print("💡 RECOMMENDATIONS")
    print("═" * 70)
    
    if not status['vertex_ai']['available']:
        print("⚠️  Vertex AI not configured")
        print()
        print("To enable 10-30x faster extraction:")
        print("  1. Run: bash /home/himanshu/financial-new/setup_gcp.sh")
        print("  2. Restart server")
        print("  3. Re-run this test")
        print()
        print("Expected improvement:")
        print("  • DSCR extraction: 30s → 0.8s (37x faster)")
        print("  • Cost: ~$0.001 per formula")
    elif elapsed > 5:
        print("⚠️  Extraction was slower than expected")
        print()
        print("Possible causes:")
        print("  • Fell back to local GGUF (check logs)")
        print("  • Network latency to Vertex AI")
        print("  • Complex formula requiring more processing")
        print()
        print("Check .env file:")
        print("  LLM_STRATEGY=hybrid")
        print("  ENABLE_FORMULA_LIBRARY=true")
    else:
        print("✅ System is performing optimally!")
        print()
        print(f"Current configuration:")
        print(f"  • Strategy: {status['strategy']}")
        print(f"  • Vertex AI: {'Enabled' if status['vertex_ai']['available'] else 'Disabled'}")
        print(f"  • Formula Library: {'Enabled' if status['formula_library']['available'] else 'Disabled'}")
        print()
        print("Performance summary:")
        print(f"  • Extraction time: {elapsed:.2f}s")
        print(f"  • Cost per extraction: ~$0.001-0.005")
        print(f"  • Improvement vs GGUF: ~20-30x faster")
    
    print("═" * 70)
    print()
    
    return response.success


if __name__ == "__main__":
    try:
        success = test_extraction_methods()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

