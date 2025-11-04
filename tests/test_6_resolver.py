"""
Test Suite 6: DAG Resolver
Tests: Topological sort, operation execution, step tracing, error handling
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.resolver import FormulaResolver
from app.schemas.formula import (
    FormulaSpec, Variable, Operation, Provenance,
    VariableType, OperationType
)
from datetime import datetime


def create_test_provenance():
    """Create test provenance"""
    return Provenance(
        doc_id="test_doc",
        chunk_ids=["test_chunk"],
        pages=[1],
        confidence_score=1.0
    )


def test_resolver_simple_calculation():
    """Test 6.1: Simple calculation (A + B)"""
    print("\n" + "="*80)
    print("TEST 6.1: Simple Addition")
    print("="*80)
    
    try:
        # Create a simple formula: Result = A + B
        spec = FormulaSpec(
            formula_id="test_add",
            formula_name="Simple Addition",
            description="Add two numbers",
            variables=[
                Variable(name="A", description="First number", var_type=VariableType.RATIO, is_input=True),
                Variable(name="B", description="Second number", var_type=VariableType.RATIO, is_input=True),
                Variable(name="Result", description="Sum", var_type=VariableType.RATIO, is_input=False)
            ],
            operations=[
                Operation(
                    operation_id="op1",
                    operation_type=OperationType.ADD,
                    output_variable="Result",
                    dependencies=["A", "B"],
                    formula_expression="Result = A + B"
                )
            ],
            final_output_variable="Result",
            provenance=create_test_provenance()
        )
        
        inputs = {"A": 10, "B": 20}
        
        resolver = FormulaResolver()
        result = resolver.resolve(spec, inputs)
        
        assert result.success, f"❌ Resolution failed: {result.error_message if hasattr(result, 'error_message') else 'unknown error'}"
        assert abs(result.final_output_value - 30) < 0.01, f"❌ Expected 30, got {result.final_output_value}"
        
        print(f"✅ Calculation: {inputs['A']} + {inputs['B']} = {result.final_output_value}")
        print(f"✅ Steps: {len(result.resolution_steps)}")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_resolver_dscr_calculation():
    """Test 6.2: DSCR calculation (NOI / Debt Service)"""
    print("\n" + "="*80)
    print("TEST 6.2: DSCR Division")
    print("="*80)
    
    try:
        # Create DSCR formula: DSCR = NOI / DebtService
        spec = FormulaSpec(
            formula_id="test_dscr",
            formula_name="DSCR",
            description="Debt Service Coverage Ratio",
            variables=[
                Variable(name="NOI", description="Net Operating Income", var_type=VariableType.CURRENCY, is_input=True),
                Variable(name="DebtService", description="Debt Service Amount", var_type=VariableType.CURRENCY, is_input=True),
                Variable(name="DSCR", description="Coverage ratio", var_type=VariableType.RATIO, is_input=False)
            ],
            operations=[
                Operation(
                    operation_id="op1",
                    operation_type=OperationType.DIVIDE,
                    output_variable="DSCR",
                    dependencies=["NOI", "DebtService"],
                    formula_expression="DSCR = NOI / DebtService"
                )
            ],
            final_output_variable="DSCR",
            provenance=create_test_provenance()
        )
        
        inputs = {"NOI": 100000, "DebtService": 80000}
        
        resolver = FormulaResolver()
        result = resolver.resolve(spec, inputs)
        
        assert result.success, f"❌ Resolution failed: {result.error_message if hasattr(result, 'error_message') else 'unknown error'}"
        expected_dscr = 100000 / 80000  # 1.25
        assert abs(result.final_output_value - expected_dscr) < 0.01, \
            f"❌ Expected {expected_dscr}, got {result.final_output_value}"
        
        print(f"✅ DSCR = {inputs['NOI']} / {inputs['DebtService']} = {result.final_output_value:.2f}")
        print(f"✅ Steps executed: {len(result.resolution_steps)}")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_resolver_multi_step():
    """Test 6.3: Multi-step calculation with dependencies"""
    print("\n" + "="*80)
    print("TEST 6.3: Multi-Step Calculation")
    print("="*80)
    
    try:
        # Create formula: Result = (A + B) * C
        # Step 1: Sum = A + B
        # Step 2: Result = Sum * C
        spec = FormulaSpec(
            formula_id="test_multi",
            formula_name="Multi-Step",
            description="Multi-step calculation",
            variables=[
                Variable(name="A", description="First", var_type=VariableType.RATIO, is_input=True),
                Variable(name="B", description="Second", var_type=VariableType.RATIO, is_input=True),
                Variable(name="C", description="Third", var_type=VariableType.RATIO, is_input=True),
                Variable(name="Sum", description="Intermediate sum", var_type=VariableType.RATIO, is_input=False),
                Variable(name="Result", description="Final result", var_type=VariableType.RATIO, is_input=False)
            ],
            operations=[
                Operation(
                    operation_id="op1",
                    operation_type=OperationType.ADD,
                    output_variable="Sum",
                    dependencies=["A", "B"],
                    formula_expression="Sum = A + B"
                ),
                Operation(
                    operation_id="op2",
                    operation_type=OperationType.MULTIPLY,
                    output_variable="Result",
                    dependencies=["Sum", "C"],
                    formula_expression="Result = Sum * C"
                )
            ],
            final_output_variable="Result",
            provenance=create_test_provenance()
        )
        
        inputs = {"A": 5, "B": 10, "C": 3}
        
        resolver = FormulaResolver()
        result = resolver.resolve(spec, inputs)
        
        assert result.success, f"❌ Resolution failed: {result.error_message if hasattr(result, 'error_message') else 'unknown error'}"
        expected = (5 + 10) * 3  # 45
        assert abs(result.final_output_value - expected) < 0.01, \
            f"❌ Expected {expected}, got {result.final_output_value}"
        
        print(f"✅ (A + B) * C = ({inputs['A']} + {inputs['B']}) * {inputs['C']} = {result.final_output_value}")
        print(f"✅ Steps executed: {len(result.resolution_steps)}")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_resolver_missing_inputs():
    """Test 6.4: Detects missing required inputs"""
    print("\n" + "="*80)
    print("TEST 6.4: Missing Input Detection")
    print("="*80)
    
    try:
        spec = FormulaSpec(
            formula_id="test_missing",
            formula_name="Missing Input Test",
            description="Test missing inputs",
            variables=[
                Variable(name="A", description="First", var_type=VariableType.RATIO, is_input=True),
                Variable(name="B", description="Second", var_type=VariableType.RATIO, is_input=True),
                Variable(name="Result", description="Sum", var_type=VariableType.RATIO, is_input=False)
            ],
            operations=[
                Operation(
                    operation_id="op1",
                    operation_type=OperationType.ADD,
                    output_variable="Result",
                    dependencies=["A", "B"],
                    formula_expression="Result = A + B"
                )
            ],
            final_output_variable="Result",
            provenance=create_test_provenance()
        )
        
        # Only provide A, not B
        inputs = {"A": 10}
        
        resolver = FormulaResolver()
        result = resolver.resolve(spec, inputs)
        
        # Should fail due to missing B
        if not result.success or len(result.missing_inputs) > 0:
            print(f"✅ Missing input detected correctly")
            print(f"✅ Missing inputs: {result.missing_inputs}")
            print(f"✅ Error messages: {result.errors if result.errors else 'No errors'}")
            return True
        else:
            print(f"❌ Should have detected missing input")
            return False
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_resolver_execution_trace():
    """Test 6.5: Step-by-step execution trace is generated"""
    print("\n" + "="*80)
    print("TEST 6.5: Execution Trace")
    print("="*80)
    
    try:
        spec = FormulaSpec(
            formula_id="test_trace",
            formula_name="Trace Test",
            description="Test execution trace",
            variables=[
                Variable(name="Revenue", description="Revenue", var_type=VariableType.CURRENCY, is_input=True),
                Variable(name="Expenses", description="Expenses", var_type=VariableType.CURRENCY, is_input=True),
                Variable(name="Profit", description="Profit", var_type=VariableType.CURRENCY, is_input=False)
            ],
            operations=[
                Operation(
                    operation_id="op1",
                    operation_type=OperationType.SUBTRACT,
                    output_variable="Profit",
                    dependencies=["Revenue", "Expenses"],
                    formula_expression="Profit = Revenue - Expenses"
                )
            ],
            final_output_variable="Profit",
            provenance=create_test_provenance()
        )
        
        inputs = {"Revenue": 1000000, "Expenses": 750000}
        
        resolver = FormulaResolver()
        result = resolver.resolve(spec, inputs)
        
        assert result.success, f"❌ Resolution failed: {result.errors if result.errors else 'unknown error'}"
        assert len(result.resolution_steps) > 0, "❌ No execution steps recorded"
        
        print(f"✅ Execution trace generated")
        print(f"✅ Steps recorded: {len(result.resolution_steps)}")
        
        for step in result.resolution_steps:
            print(f"\n✅ Step {step.step_number}:")
            print(f"   Operation: {step.operation_type}")
            print(f"   Output: {step.output_value}")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_resolver_tests():
    """Run all resolver tests"""
    print("\n" + "🟣"*40)
    print("RESOLVER TEST SUITE")
    print("🟣"*40)
    
    results = {
        "Simple Addition": test_resolver_simple_calculation(),
        "DSCR Division": test_resolver_dscr_calculation(),
        "Multi-Step Calculation": test_resolver_multi_step(),
        "Missing Input Detection": test_resolver_missing_inputs(),
        "Execution Trace": test_resolver_execution_trace()
    }
    
    # Summary
    print("\n" + "="*80)
    print("RESOLVER TEST SUMMARY")
    print("="*80)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed ({100*passed//total}%)")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_resolver_tests()
    sys.exit(0 if success else 1)
