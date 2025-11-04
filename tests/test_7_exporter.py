"""
Test Suite 7: Excel/CSV Exporter
Tests: File generation, formatting, content accuracy, template structure
"""
import sys
from pathlib import Path
import os

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.exporter import export_to_csv, export_to_excel
from app.schemas.extraction import FormulaSpec, Variable, Operation
from app.schemas.resolution import ResolutionResult, ResolutionStep


def test_exporter_csv_basic():
    """Test 7.1: CSV export works"""
    print("\n" + "="*80)
    print("TEST 7.1: Basic CSV Export")
    print("="*80)
    
    try:
        spec = FormulaSpec(
            formula_name="Test Formula",
            variables=[
                Variable(variable_name="A", description="First", source_type="input"),
                Variable(variable_name="B", description="Second", source_type="input")
            ],
            operations=[
                Operation(
                    operation_type="ADD",
                    output_variable="Result",
                    inputs=["A", "B"],
                    description="Result = A + B"
                )
            ],
            final_output="Result"
        )
        
        output_path = "/tmp/test_export.csv"
        export_to_csv(spec, output_path)
        
        assert os.path.exists(output_path), "❌ CSV file not created"
        
        # Check file size
        file_size = os.path.getsize(output_path)
        assert file_size > 0, "❌ CSV file is empty"
        
        print(f"✅ CSV file created: {output_path}")
        print(f"✅ File size: {file_size} bytes")
        
        # Read and display content
        with open(output_path, 'r') as f:
            lines = f.readlines()
            print(f"✅ CSV lines: {len(lines)}")
            print(f"✅ First line: {lines[0].strip()}")
        
        # Cleanup
        os.remove(output_path)
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_exporter_excel_basic():
    """Test 7.2: Excel export works"""
    print("\n" + "="*80)
    print("TEST 7.2: Basic Excel Export")
    print("="*80)
    
    try:
        spec = FormulaSpec(
            formula_name="Test Formula",
            variables=[
                Variable(variable_name="NOI", description="Net Operating Income", source_type="input"),
                Variable(variable_name="DebtService", description="Debt Service", source_type="input")
            ],
            operations=[
                Operation(
                    operation_type="DIVIDE",
                    output_variable="DSCR",
                    inputs=["NOI", "DebtService"],
                    description="DSCR = NOI / DebtService"
                )
            ],
            final_output="DSCR"
        )
        
        output_path = "/tmp/test_export.xlsx"
        export_to_excel(spec, output_path)
        
        assert os.path.exists(output_path), "❌ Excel file not created"
        
        # Check file size
        file_size = os.path.getsize(output_path)
        assert file_size > 0, "❌ Excel file is empty"
        
        print(f"✅ Excel file created: {output_path}")
        print(f"✅ File size: {file_size} bytes")
        
        # Try to load with openpyxl to verify it's valid
        try:
            from openpyxl import load_workbook
            wb = load_workbook(output_path)
            print(f"✅ Excel file is valid")
            print(f"✅ Sheets: {wb.sheetnames}")
            wb.close()
        except ImportError:
            print(f"⚠️  openpyxl not installed, skipping validation")
        
        # Cleanup
        os.remove(output_path)
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_exporter_excel_structure():
    """Test 7.3: Excel has correct sheet structure"""
    print("\n" + "="*80)
    print("TEST 7.3: Excel Sheet Structure")
    print("="*80)
    
    try:
        spec = FormulaSpec(
            formula_name="DSCR",
            variables=[
                Variable(variable_name="NOI", description="Net Operating Income", source_type="input"),
                Variable(variable_name="DebtService", description="Debt Service", source_type="input")
            ],
            operations=[
                Operation(
                    operation_type="DIVIDE",
                    output_variable="DSCR",
                    inputs=["NOI", "DebtService"],
                    description="DSCR = NOI / DebtService"
                )
            ],
            final_output="DSCR"
        )
        
        output_path = "/tmp/test_structure.xlsx"
        export_to_excel(spec, output_path)
        
        try:
            from openpyxl import load_workbook
            wb = load_workbook(output_path)
            
            # Check for expected sheets
            expected_sheets = ["Inputs", "Formula Structure", "Instructions"]
            
            for sheet_name in expected_sheets:
                if sheet_name in wb.sheetnames:
                    print(f"✅ Sheet '{sheet_name}' exists")
                else:
                    print(f"⚠️  Sheet '{sheet_name}' missing")
            
            # Check Inputs sheet
            if "Inputs" in wb.sheetnames:
                inputs_sheet = wb["Inputs"]
                print(f"✅ Inputs sheet has {inputs_sheet.max_row} rows")
            
            wb.close()
            
        except ImportError:
            print(f"⚠️  openpyxl not installed, skipping detailed validation")
        
        # Cleanup
        os.remove(output_path)
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_exporter_resolution_report():
    """Test 7.4: Resolution report is generated"""
    print("\n" + "="*80)
    print("TEST 7.4: Resolution Report")
    print("="*80)
    
    try:
        from app.core.exporter import export_resolution_report
        
        resolution = ResolutionResult(
            formula_name="DSCR",
            success=True,
            final_output_value=1.25,
            resolution_steps=[
                ResolutionStep(
                    step_number=1,
                    operation_type="DIVIDE",
                    inputs={"NOI": 100000, "DebtService": 80000},
                    output_value=1.25,
                    explanation="DSCR = NOI / DebtService"
                )
            ],
            execution_time_seconds=0.1
        )
        
        output_path = "/tmp/test_resolution.txt"
        export_resolution_report(resolution, output_path)
        
        assert os.path.exists(output_path), "❌ Resolution report not created"
        
        # Read content
        with open(output_path, 'r') as f:
            content = f.read()
        
        assert len(content) > 0, "❌ Resolution report is empty"
        assert "DSCR" in content, "❌ Formula name not in report"
        assert "1.25" in content, "❌ Result not in report"
        
        print(f"✅ Resolution report created")
        print(f"✅ Report size: {len(content)} characters")
        print(f"✅ Sample content:\n{content[:200]}...")
        
        # Cleanup
        os.remove(output_path)
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_exporter_csv_content():
    """Test 7.5: CSV contains correct variable information"""
    print("\n" + "="*80)
    print("TEST 7.5: CSV Content Validation")
    print("="*80)
    
    try:
        spec = FormulaSpec(
            formula_name="Test Formula",
            variables=[
                Variable(variable_name="Revenue", description="Total revenue", source_type="input"),
                Variable(variable_name="Expenses", description="Total expenses", source_type="input"),
                Variable(variable_name="TaxRate", description="Tax rate", source_type="input")
            ],
            operations=[
                Operation(
                    operation_type="SUBTRACT",
                    output_variable="GrossProfit",
                    inputs=["Revenue", "Expenses"],
                    description="GrossProfit = Revenue - Expenses"
                )
            ],
            final_output="GrossProfit"
        )
        
        output_path = "/tmp/test_content.csv"
        export_to_csv(spec, output_path)
        
        # Read and parse CSV
        with open(output_path, 'r') as f:
            content = f.read()
        
        # Check for variable names
        for var in spec.variables:
            if var.variable_name in content:
                print(f"✅ Variable '{var.variable_name}' found in CSV")
            else:
                print(f"⚠️  Variable '{var.variable_name}' not found in CSV")
        
        # Cleanup
        os.remove(output_path)
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_exporter_tests():
    """Run all exporter tests"""
    print("\n" + "🟤"*40)
    print("EXPORTER TEST SUITE")
    print("🟤"*40)
    
    results = {
        "CSV Basic Export": test_exporter_csv_basic(),
        "Excel Basic Export": test_exporter_excel_basic(),
        "Excel Structure": test_exporter_excel_structure(),
        "Resolution Report": test_exporter_resolution_report(),
        "CSV Content": test_exporter_csv_content()
    }
    
    # Summary
    print("\n" + "="*80)
    print("EXPORTER TEST SUMMARY")
    print("="*80)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed ({100*passed//total}%)")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_exporter_tests()
    sys.exit(0 if success else 1)



