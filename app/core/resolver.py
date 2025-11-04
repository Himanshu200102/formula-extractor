"""
DAG-based Formula Resolver
Executes formula operations in correct order and generates step-by-step trace
"""
import time
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from collections import deque

from app.schemas.formula import FormulaSpec, Operation, Variable, OperationType, VariableType
from app.schemas.resolution import ResolutionResult, ResolutionStep, VariableValue

logger = logging.getLogger(__name__)


class FormulaResolver:
    """Resolves formulas using DAG execution"""
    
    def resolve(
        self,
        formula_spec: FormulaSpec,
        input_values: Dict[str, Any]
    ) -> ResolutionResult:
        """
        Resolve a formula with given input values
        
        Args:
            formula_spec: Formula specification
            input_values: Dict of variable_name → value
            
        Returns:
            ResolutionResult with step-by-step trace
        """
        start_time = time.time()
        logger.info(f"Resolving formula: {formula_spec.formula_name}")
        
        # Initialize variable values
        values = {}
        variable_values_list = []
        missing_inputs = []
        
        # Set input values
        for var in formula_spec.variables:
            if var.is_input:
                if var.name in input_values:
                    values[var.name] = input_values[var.name]
                    variable_values_list.append(VariableValue(
                        variable_name=var.name,
                        value=input_values[var.name],
                        var_type=var.var_type,
                        unit=var.unit,
                        source="user_input"
                    ))
                elif var.default_value is not None:
                    values[var.name] = var.default_value
                    variable_values_list.append(VariableValue(
                        variable_name=var.name,
                        value=var.default_value,
                        var_type=var.var_type,
                        unit=var.unit,
                        source="default"
                    ))
                else:
                    missing_inputs.append(var.name)
        
        # If missing required inputs, return partial result
        if missing_inputs:
            elapsed = time.time() - start_time
            return ResolutionResult(
                formula_id=formula_spec.formula_id,
                formula_name=formula_spec.formula_name,
                success=False,
                variable_values=variable_values_list,
                resolution_steps=[],
                final_output_variable=formula_spec.final_output_variable,
                final_output_value=None,
                missing_inputs=missing_inputs,
                errors=[f"Missing required inputs: {', '.join(missing_inputs)}"],
                resolution_time_seconds=elapsed
            )
        
        # Execute operations in topological order
        try:
            execution_order = self._topological_sort(formula_spec.operations, formula_spec.dag)
            resolution_steps = []
            
            for step_num, operation in enumerate(execution_order, 1):
                # Execute operation
                result = self._execute_operation(operation, values)
                values[operation.output_variable] = result
                
                # Record step
                step = ResolutionStep(
                    step_number=step_num,
                    operation_id=operation.operation_id,
                    operation_type=operation.operation_type.value,
                    formula_expression=operation.formula_expression,
                    inputs={dep: values[dep] for dep in operation.dependencies if dep in values},
                    output_variable=operation.output_variable,
                    output_value=result,
                    explanation=self._generate_step_explanation(operation, values, result)
                )
                resolution_steps.append(step)
                
                # Add to variable values
                var = next((v for v in formula_spec.variables if v.name == operation.output_variable), None)
                if var:
                    variable_values_list.append(VariableValue(
                        variable_name=operation.output_variable,
                        value=result,
                        var_type=var.var_type,
                        unit=var.unit,
                        source="calculated"
                    ))
            
            # Get final output
            final_value = values.get(formula_spec.final_output_variable)
            
            elapsed = time.time() - start_time
            
            return ResolutionResult(
                formula_id=formula_spec.formula_id,
                formula_name=formula_spec.formula_name,
                success=True,
                variable_values=variable_values_list,
                resolution_steps=resolution_steps,
                final_output_variable=formula_spec.final_output_variable,
                final_output_value=final_value,
                resolution_time_seconds=elapsed
            )
            
        except Exception as e:
            logger.error(f"Resolution failed: {e}")
            elapsed = time.time() - start_time
            
            return ResolutionResult(
                formula_id=formula_spec.formula_id,
                formula_name=formula_spec.formula_name,
                success=False,
                variable_values=variable_values_list,
                resolution_steps=[],
                final_output_variable=formula_spec.final_output_variable,
                errors=[str(e)],
                resolution_time_seconds=elapsed
            )
    
    def _topological_sort(
        self,
        operations: List[Operation],
        dag: Dict[str, List[str]]
    ) -> List[Operation]:
        """Sort operations in topological order"""
        
        # Build operation lookup
        op_lookup = {op.operation_id: op for op in operations}
        
        # Calculate in-degrees
        in_degree = {op.operation_id: 0 for op in operations}
        for op_id, deps in dag.items():
            if op_id in in_degree:
                in_degree[op_id] = len(deps)
        
        # Find operations with no dependencies
        queue = deque([op_id for op_id, degree in in_degree.items() if degree == 0])
        sorted_ops = []
        
        while queue:
            op_id = queue.popleft()
            sorted_ops.append(op_lookup[op_id])
            
            # Reduce in-degree for dependent operations
            for other_id, deps in dag.items():
                if op_id in deps:
                    in_degree[other_id] -= 1
                    if in_degree[other_id] == 0:
                        queue.append(other_id)
        
        if len(sorted_ops) != len(operations):
            raise ValueError("Cycle detected in operation DAG")
        
        return sorted_ops
    
    def _execute_operation(self, operation: Operation, values: Dict[str, Any]) -> Any:
        """Execute a single operation"""
        
        op_type = operation.operation_type
        deps = operation.dependencies
        
        # Get dependency values
        dep_values = [values[dep] for dep in deps if dep in values]
        
        if not dep_values:
            raise ValueError(f"No values available for dependencies: {deps}")
        
        # Execute based on type
        if op_type == OperationType.ADD:
            return sum(dep_values)
        
        elif op_type == OperationType.SUBTRACT:
            result = dep_values[0]
            for val in dep_values[1:]:
                result -= val
            return result
        
        elif op_type == OperationType.MULTIPLY:
            result = 1
            for val in dep_values:
                result *= val
            return result
        
        elif op_type == OperationType.DIVIDE:
            if len(dep_values) < 2:
                raise ValueError("DIVIDE requires at least 2 values")
            result = dep_values[0]
            for val in dep_values[1:]:
                if val == 0:
                    raise ValueError("Division by zero")
                result /= val
            return result
        
        elif op_type == OperationType.SUM:
            return sum(dep_values)
        
        elif op_type == OperationType.AVERAGE:
            return sum(dep_values) / len(dep_values)
        
        elif op_type == OperationType.MIN:
            return min(dep_values)
        
        elif op_type == OperationType.MAX:
            return max(dep_values)
        
        elif op_type == OperationType.ANNUALIZE:
            # Multiply by 12 for monthly values
            return dep_values[0] * 12
        
        else:
            raise ValueError(f"Unsupported operation type: {op_type}")
    
    def _generate_step_explanation(
        self,
        operation: Operation,
        values: Dict[str, Any],
        result: Any
    ) -> str:
        """Generate human-readable explanation for a step"""
        
        dep_str = ", ".join([
            f"{dep} = {values.get(dep, '?')}"
            for dep in operation.dependencies
        ])
        
        return f"{operation.formula_expression} | Inputs: {dep_str} | Result: {result}"


# Global instance
formula_resolver = FormulaResolver()




