#!/usr/bin/env python3
"""
Master Test Runner
Runs all test suites and generates a comprehensive report
"""
import sys
from pathlib import Path
import time
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import all test modules
from test_1_ingestion import run_all_ingestion_tests
from test_2_chunking import run_all_chunking_tests
from test_3_enrichment import run_all_enrichment_tests
from test_4_discovery import run_all_discovery_tests
from test_5_extraction import run_all_extraction_tests
from test_6_resolver import run_all_resolver_tests
from test_7_exporter import run_all_exporter_tests


def print_header():
    """Print test suite header"""
    print("\n" + "="*80)
    print("🧪 FINANCIAL FORMULA EXTRACTION - COMPLETE TEST SUITE")
    print("="*80)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80 + "\n")


def print_separator():
    """Print section separator"""
    print("\n" + "─"*80 + "\n")


def run_test_suite(name, test_func):
    """Run a single test suite and track results"""
    print(f"\n{'🔵' if 'Ingestion' in name else '🟢' if 'Chunking' in name else '🟡' if 'Enrichment' in name else '🟠' if 'Discovery' in name else '🔴' if 'Extraction' in name else '🟣' if 'Resolver' in name else '🟤'} {name}")
    print("─"*80)
    
    start_time = time.time()
    try:
        success = test_func()
        end_time = time.time()
        duration = end_time - start_time
        
        return {
            "name": name,
            "success": success,
            "duration": duration,
            "error": None
        }
    except Exception as e:
        end_time = time.time()
        duration = end_time - start_time
        
        print(f"\n❌ TEST SUITE CRASHED: {e}")
        import traceback
        traceback.print_exc()
        
        return {
            "name": name,
            "success": False,
            "duration": duration,
            "error": str(e)
        }


def generate_report(results, total_time):
    """Generate final test report"""
    print("\n" + "="*80)
    print("📊 FINAL TEST REPORT")
    print("="*80)
    
    # Overall statistics
    total_suites = len(results)
    passed_suites = sum(1 for r in results if r["success"])
    failed_suites = total_suites - passed_suites
    
    print(f"\n📋 Summary:")
    print(f"   Total Test Suites: {total_suites}")
    print(f"   ✅ Passed: {passed_suites}")
    print(f"   ❌ Failed: {failed_suites}")
    print(f"   Success Rate: {100 * passed_suites // total_suites}%")
    print(f"   Total Time: {total_time:.2f} seconds")
    
    # Detailed results
    print(f"\n📝 Detailed Results:")
    print("─"*80)
    
    for result in results:
        status = "✅ PASS" if result["success"] else "❌ FAIL"
        duration = f"{result['duration']:.2f}s"
        print(f"{status:10} | {duration:8} | {result['name']}")
        
        if result["error"]:
            print(f"           | Error: {result['error']}")
    
    print("─"*80)
    
    # Performance analysis
    print(f"\n⚡ Performance Analysis:")
    slowest = max(results, key=lambda r: r["duration"])
    fastest = min(results, key=lambda r: r["duration"])
    
    print(f"   Slowest: {slowest['name']} ({slowest['duration']:.2f}s)")
    print(f"   Fastest: {fastest['name']} ({fastest['duration']:.2f}s)")
    
    # Failed suites
    if failed_suites > 0:
        print(f"\n⚠️  Failed Suites:")
        for result in results:
            if not result["success"]:
                print(f"   - {result['name']}")
                if result["error"]:
                    print(f"     Error: {result['error']}")
    
    # Overall verdict
    print("\n" + "="*80)
    if passed_suites == total_suites:
        print("🎉 ALL TESTS PASSED! System is working correctly.")
    elif passed_suites >= total_suites * 0.8:
        print("✅ MOSTLY PASSING. Most components are working well.")
    elif passed_suites >= total_suites * 0.5:
        print("⚠️  PARTIALLY PASSING. Some components need attention.")
    else:
        print("❌ MANY FAILURES. System needs significant fixes.")
    print("="*80 + "\n")


def save_report_to_file(results, total_time):
    """Save test report to file"""
    report_path = Path(__file__).parent.parent / "test_report.txt"
    
    with open(report_path, 'w') as f:
        f.write("="*80 + "\n")
        f.write("FINANCIAL FORMULA EXTRACTION - TEST REPORT\n")
        f.write("="*80 + "\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        # Summary
        total_suites = len(results)
        passed_suites = sum(1 for r in results if r["success"])
        
        f.write(f"Summary:\n")
        f.write(f"  Total Suites: {total_suites}\n")
        f.write(f"  Passed: {passed_suites}\n")
        f.write(f"  Failed: {total_suites - passed_suites}\n")
        f.write(f"  Success Rate: {100 * passed_suites // total_suites}%\n")
        f.write(f"  Total Time: {total_time:.2f}s\n\n")
        
        # Detailed results
        f.write("Detailed Results:\n")
        f.write("-"*80 + "\n")
        
        for result in results:
            status = "PASS" if result["success"] else "FAIL"
            f.write(f"[{status}] {result['name']} ({result['duration']:.2f}s)\n")
            if result["error"]:
                f.write(f"      Error: {result['error']}\n")
        
        f.write("-"*80 + "\n")
    
    print(f"📄 Report saved to: {report_path}")


def main():
    """Main test runner"""
    print_header()
    
    # Define all test suites
    test_suites = [
        ("1. PDF Ingestion", run_all_ingestion_tests),
        ("2. Smart Chunking", run_all_chunking_tests),
        ("3. Feature Enrichment", run_all_enrichment_tests),
        ("4. Formula Discovery", run_all_discovery_tests),
        ("5. Formula Extraction", run_all_extraction_tests),
        ("6. DAG Resolver", run_all_resolver_tests),
        ("7. Excel/CSV Exporter", run_all_exporter_tests)
    ]
    
    # Run all test suites
    results = []
    start_time = time.time()
    
    for name, test_func in test_suites:
        result = run_test_suite(name, test_func)
        results.append(result)
        print_separator()
    
    end_time = time.time()
    total_time = end_time - start_time
    
    # Generate and display report
    generate_report(results, total_time)
    
    # Save report to file
    save_report_to_file(results, total_time)
    
    # Exit with appropriate code
    all_passed = all(r["success"] for r in results)
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()



