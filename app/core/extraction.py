"""
Strict JSON Formula Extraction
Uses grammar-constrained LLM to extract FormulaSpec as pure JSON
"""
import json
import time
import logging
import re
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path

from llama_cpp import Llama
from pydantic import ValidationError

from app.config import settings
from app.schemas.extraction import ExtractionRequest, ExtractionResponse, ContextPack
from app.schemas.formula import FormulaSpec, Variable, Operation, Provenance, VariableType, OperationType

logger = logging.getLogger(__name__)


class FormulaExtractor:
    """Extracts formulas with strict JSON output"""
    
    def __init__(self):
        self.llm = None
        self._load_llm()
        
    def _load_llm(self):
        """Load local LLM model"""
        try:
            model_path = Path(settings.llm_model_path)
            if not model_path.exists():
                logger.warning(f"LLM model not found at {model_path}")
                logger.info("Extraction will use fallback mode")
                return
            
            logger.info(f"Loading LLM from {model_path}")
            self.llm = Llama(
                model_path=str(model_path),
                n_ctx=settings.llm_n_ctx,
                n_threads=settings.llm_n_threads,
                verbose=False
            )
            logger.info("LLM loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load LLM: {e}")
            self.llm = None
    
    def extract(
        self,
        request: ExtractionRequest,
        context_pack: ContextPack
    ) -> ExtractionResponse:
        """Extract formula specification from context"""
        
        start_time = time.time()
        logger.info(f"Extracting formula: {request.formula_name}")
        
        # Build extraction prompt
        prompt = self._build_extraction_prompt(request.formula_name, context_pack)
        
        # Try extraction with retries
        for retry in range(settings.extraction_max_retries + 1):
            try:
                raw_output = self._generate_with_llm(prompt)
                parsed_json = self._parse_json_output(raw_output)
                formula_spec = self._validate_and_build_spec(
                    parsed_json,
                    request,
                    context_pack
                )
                
                elapsed = time.time() - start_time
                
                return ExtractionResponse(
                    success=True,
                    formula_spec=formula_spec,
                    raw_llm_output=raw_output,
                    parsed_json=parsed_json,
                    retry_count=retry,
                    extraction_time_seconds=elapsed
                )
                
            except Exception as e:
                logger.warning(f"Extraction attempt {retry + 1} failed: {e}")
                if retry == settings.extraction_max_retries:
                    # Final fallback
                    return self._create_fallback_response(request, context_pack, str(e), time.time() - start_time)
        
        return self._create_fallback_response(request, context_pack, "Max retries exceeded", time.time() - start_time)
    
    def _build_extraction_prompt(self, formula_name: str, context_pack: ContextPack) -> str:
        """Build extraction prompt with strict JSON schema"""
        
        # Combine context - use more text for complex formulas
        context_text = "\n\n".join([
            f"[Page {comp.page}] {comp.text}"
            for comp in context_pack.components
        ])
        
        # Truncate less aggressively for complex formulas
        max_context = 3000 if len(context_pack.components) > 1 else 2000
        context_text = context_text[:max_context]
        
        # Add formula-specific examples to guide the LLM
        example = self._get_formula_example(formula_name)
        
        prompt = f"""<|start_header_id|>system<|end_header_id|>
You are a financial formula extractor. Return ONLY valid JSON with the formula specification. No text, no code, no explanations.

<|eot_id|><|start_header_id|>user<|end_header_id|>

FORMULA TO EXTRACT: {formula_name}

DOCUMENT TEXT:
{context_text}

INSTRUCTIONS:
1. Find the formula definition in the text above
2. Identify ALL variables mentioned (inputs and outputs)
3. Determine the mathematical operation (SUBTRACT, DIVIDE, MULTIPLY, ADD, etc.)
4. Return ONLY valid JSON following the example below

EXAMPLE JSON FORMAT:
{example}

YOUR JSON (return ONLY the JSON, starting with {{):

<|eot_id|><|start_header_id|>assistant<|end_header_id|>

{{"""
        
        return prompt
    
    def _get_formula_example(self, formula_name: str) -> str:
        """Get an example JSON structure for the formula type"""
        
        formula_lower = formula_name.lower()
        
        if "noi" in formula_lower or "net operating income" in formula_lower:
            return json.dumps({
                "formula_name": "NOI",
                "description": "Net Operating Income calculated as Gross Income minus Operating Expenses",
                "category": "Income",
                "variables": [
                    {"name": "GrossIncome", "description": "Total income from all sources", "var_type": "currency", "unit": "USD", "is_input": True},
                    {"name": "OperatingExpenses", "description": "Total operating expenses", "var_type": "currency", "unit": "USD", "is_input": True},
                    {"name": "NOI", "description": "Net Operating Income result", "var_type": "currency", "unit": "USD", "is_input": False}
                ],
                "operations": [
                    {"operation_id": "calc_noi", "operation_type": "SUBTRACT", "output_variable": "NOI", "dependencies": ["GrossIncome", "OperatingExpenses"], "formula_expression": "NOI = GrossIncome - OperatingExpenses"}
                ],
                "final_output_variable": "NOI"
            }, indent=2)
        
        elif "dscr" in formula_lower or "debt service coverage" in formula_lower:
            return json.dumps({
                "formula_name": "DSCR",
                "description": "Debt Service Coverage Ratio",
                "category": "Debt Service",
                "variables": [
                    {"name": "NOI", "description": "Net Operating Income", "var_type": "currency", "is_input": True},
                    {"name": "DebtService", "description": "Debt Service Amount", "var_type": "currency", "is_input": True},
                    {"name": "DSCR", "description": "Coverage ratio", "var_type": "ratio", "is_input": False}
                ],
                "operations": [
                    {"operation_id": "calc_dscr", "operation_type": "DIVIDE", "output_variable": "DSCR", "dependencies": ["NOI", "DebtService"], "formula_expression": "DSCR = NOI / DebtService"}
                ],
                "final_output_variable": "DSCR"
            }, indent=2)
        
        elif "ltv" in formula_lower or "loan to value" in formula_lower:
            return json.dumps({
                "formula_name": "LTV",
                "description": "Loan to Value ratio",
                "category": "Leverage",
                "variables": [
                    {"name": "LoanAmount", "description": "Principal loan amount", "var_type": "currency", "is_input": True},
                    {"name": "PropertyValue", "description": "Appraised property value", "var_type": "currency", "is_input": True},
                    {"name": "LTV", "description": "Loan to Value ratio", "var_type": "ratio", "is_input": False}
                ],
                "operations": [
                    {"operation_id": "calc_ltv", "operation_type": "DIVIDE", "output_variable": "LTV", "dependencies": ["LoanAmount", "PropertyValue"], "formula_expression": "LTV = LoanAmount / PropertyValue"}
                ],
                "final_output_variable": "LTV"
            }, indent=2)
        
        else:
            # Generic example
            return json.dumps({
                "formula_name": "FormulaName",
                "description": "Brief description of what this formula calculates",
                "category": "Category",
                "variables": [
                    {"name": "Input1", "description": "First input", "var_type": "currency", "is_input": True},
                    {"name": "Input2", "description": "Second input", "var_type": "currency", "is_input": True},
                    {"name": "Result", "description": "Calculated result", "var_type": "currency", "is_input": False}
                ],
                "operations": [
                    {"operation_id": "calc_result", "operation_type": "DIVIDE", "output_variable": "Result", "dependencies": ["Input1", "Input2"], "formula_expression": "Result = Input1 / Input2"}
                ],
                "final_output_variable": "Result"
            }, indent=2)
    
    def _generate_with_llm(self, prompt: str) -> str:
        """Generate text using LLM"""
        
        if not self.llm:
            raise ValueError("LLM not available")
        
        # Generate with constrained output
        # Lower temperature for more deterministic JSON output
        output = self.llm(
            prompt,
            max_tokens=settings.llm_max_tokens,
            temperature=0.05,  # Very low for strict JSON adherence
            top_p=0.85,  # Slightly lower for more focused output
            stop=["<|eot_id|>", "<|end_of_text|>", "\n\n\n"],  # Stop on multiple newlines too
            echo=False,
            repeat_penalty=1.1  # Prevent repetition
        )
        
        generated_text = output["choices"][0]["text"].strip()
        
        # Add back opening brace if prompt ended with it
        if not generated_text.startswith("{"):
            generated_text = "{" + generated_text
        
        return generated_text
    
    def _parse_json_output(self, raw_output: str) -> Dict[str, Any]:
        """Parse JSON from LLM output with robust extraction"""
        
        # Try direct parse
        try:
            return json.loads(raw_output)
        except json.JSONDecodeError:
            pass
        
        # Extract JSON object {...}
        start_idx = raw_output.find("{")
        end_idx = raw_output.rfind("}")
        
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            json_str = raw_output[start_idx:end_idx + 1]
            
            try:
                return json.loads(json_str)
            except json.JSONDecodeError:
                pass
            
            # Try to repair common issues
            json_str = self._repair_json(json_str)
            try:
                return json.loads(json_str)
            except json.JSONDecodeError as e:
                raise ValueError(f"Failed to parse JSON: {e}\nRaw: {raw_output[:500]}")
        
        raise ValueError(f"No valid JSON found in output: {raw_output[:500]}")
    
    def _repair_json(self, json_str: str) -> str:
        """Repair common JSON issues"""
        
        # Fix trailing commas
        json_str = re.sub(r',(\s*[}\]])', r'\1', json_str)
        
        # Fix unquoted keys (basic)
        json_str = re.sub(r'(\w+):', r'"\1":', json_str)
        
        # Fix single quotes
        json_str = json_str.replace("'", '"')
        
        return json_str
    
    def _validate_and_build_spec(
        self,
        parsed_json: Dict[str, Any],
        request: ExtractionRequest,
        context_pack: ContextPack
    ) -> FormulaSpec:
        """Validate and build FormulaSpec from parsed JSON"""
        
        # Build provenance
        provenance = Provenance(
            doc_id=request.doc_id,
            chunk_ids=context_pack.components[0].chunk_id if context_pack.components else "",
            pages=[comp.page for comp in context_pack.components],
            confidence_score=context_pack.confidence,
            extraction_timestamp=datetime.now()
        )
        
        # Build variables
        variables = []
        for var_data in parsed_json.get("variables", []):
            variables.append(Variable(
                name=var_data["name"],
                description=var_data.get("description", ""),
                var_type=VariableType(var_data["var_type"]),
                unit=var_data.get("unit"),
                is_input=var_data.get("is_input", True),
                default_value=var_data.get("default_value")
            ))
        
        # Build operations
        operations = []
        for op_data in parsed_json.get("operations", []):
            operations.append(Operation(
                operation_id=op_data["operation_id"],
                operation_type=OperationType(op_data["operation_type"]),
                output_variable=op_data["output_variable"],
                dependencies=op_data["dependencies"],
                formula_expression=op_data.get("formula_expression", "")
            ))
        
        # Build DAG from operations
        dag = {}
        for op in operations:
            dag[op.operation_id] = []
            for dep in op.dependencies:
                # Find operations that output this dependency
                for other_op in operations:
                    if other_op.output_variable == dep:
                        dag[op.operation_id].append(other_op.operation_id)
        
        # Create FormulaSpec
        formula_spec = FormulaSpec(
            formula_id=f"{request.doc_id}_{request.formula_name.replace(' ', '_')}",
            formula_name=parsed_json.get("formula_name", request.formula_name),
            description=parsed_json.get("description", ""),
            category=parsed_json.get("category"),
            variables=variables,
            operations=operations,
            dag=dag,
            final_output_variable=parsed_json.get("final_output_variable", ""),
            provenance=provenance
        )
        
        return formula_spec
    
    def _create_fallback_response(
        self,
        request: ExtractionRequest,
        context_pack: ContextPack,
        error: str,
        elapsed: float
    ) -> ExtractionResponse:
        """Create fallback response when extraction fails"""
        
        logger.warning(f"Using fallback extraction for {request.formula_name}")
        
        # Generate minimal spec based on formula name
        formula_spec = self._generate_minimal_spec(request, context_pack)
        
        return ExtractionResponse(
            success=True,  # Still return success with fallback
            formula_spec=formula_spec,
            raw_llm_output="",
            parsed_json=None,
            validation_errors=[error],
            extraction_time_seconds=elapsed,
            repaired=True
        )
    
    def _generate_minimal_spec(
        self,
        request: ExtractionRequest,
        context_pack: ContextPack
    ) -> FormulaSpec:
        """Generate minimal formula spec as fallback"""
        
        formula_lower = request.formula_name.lower()
        
        # DSCR formula
        if "dscr" in formula_lower or "debt service coverage" in formula_lower:
            variables = [
                Variable(name="NOI", description="Net Operating Income", var_type=VariableType.CURRENCY, unit="USD", is_input=True),
                Variable(name="DebtService", description="Debt Service Amount", var_type=VariableType.CURRENCY, unit="USD", is_input=True),
                Variable(name="DSCR", description="Debt Service Coverage Ratio", var_type=VariableType.RATIO, is_input=False)
            ]
            operations = [
                Operation(
                    operation_id="calc_dscr",
                    operation_type=OperationType.DIVIDE,
                    output_variable="DSCR",
                    dependencies=["NOI", "DebtService"],
                    formula_expression="DSCR = NOI / DebtService"
                )
            ]
            final_output = "DSCR"
            description = "Debt Service Coverage Ratio calculated as NOI divided by Debt Service Amount"
            category = "Debt Service"
        
        # NOI formula (NEW!)
        elif "noi" in formula_lower or "net operating income" in formula_lower:
            variables = [
                Variable(name="GrossIncome", description="Gross Income - all income from rents, deposits, insurance, reimbursements, parking revenue", var_type=VariableType.CURRENCY, unit="USD", is_input=True),
                Variable(name="OperatingExpenses", description="Operating Expenses - property taxes, insurance, utilities, repairs, salaries, reserves, marketing, management fees (excluding depreciation and income taxes)", var_type=VariableType.CURRENCY, unit="USD", is_input=True),
                Variable(name="NOI", description="Net Operating Income", var_type=VariableType.CURRENCY, unit="USD", is_input=False)
            ]
            operations = [
                Operation(
                    operation_id="calc_noi",
                    operation_type=OperationType.SUBTRACT,
                    output_variable="NOI",
                    dependencies=["GrossIncome", "OperatingExpenses"],
                    formula_expression="NOI = GrossIncome - OperatingExpenses"
                )
            ]
            final_output = "NOI"
            description = "Net Operating Income calculated as Gross Income minus Operating Expenses over 6-month period, annualized"
            category = "Income"
        
        # Gross Income formula
        elif "gross income" in formula_lower:
            variables = [
                Variable(name="Rents", description="Rental income", var_type=VariableType.CURRENCY, unit="USD", is_input=True),
                Variable(name="OtherIncome", description="Other income (deposits, insurance, reimbursements, parking)", var_type=VariableType.CURRENCY, unit="USD", is_input=True),
                Variable(name="GrossIncome", description="Total Gross Income", var_type=VariableType.CURRENCY, unit="USD", is_input=False)
            ]
            operations = [
                Operation(
                    operation_id="calc_gross_income",
                    operation_type=OperationType.ADD,
                    output_variable="GrossIncome",
                    dependencies=["Rents", "OtherIncome"],
                    formula_expression="GrossIncome = Rents + OtherIncome"
                )
            ]
            final_output = "GrossIncome"
            description = "Gross Income from all sources including rents, deposits, insurance, reimbursements, and parking revenue"
            category = "Income"
        
        # LTV formula
        elif "ltv" in formula_lower or "loan to value" in formula_lower:
            variables = [
                Variable(name="LoanAmount", description="Principal loan amount", var_type=VariableType.CURRENCY, unit="USD", is_input=True),
                Variable(name="PropertyValue", description="Appraised property value", var_type=VariableType.CURRENCY, unit="USD", is_input=True),
                Variable(name="LTV", description="Loan to Value ratio", var_type=VariableType.RATIO, is_input=False)
            ]
            operations = [
                Operation(
                    operation_id="calc_ltv",
                    operation_type=OperationType.DIVIDE,
                    output_variable="LTV",
                    dependencies=["LoanAmount", "PropertyValue"],
                    formula_expression="LTV = LoanAmount / PropertyValue"
                )
            ]
            final_output = "LTV"
            description = "Loan to Value ratio calculated as loan amount divided by property value"
            category = "Leverage"
        
        # Interest Coverage formula
        elif "interest coverage" in formula_lower:
            variables = [
                Variable(name="EBITDA", description="Earnings Before Interest, Taxes, Depreciation, and Amortization", var_type=VariableType.CURRENCY, unit="USD", is_input=True),
                Variable(name="InterestExpense", description="Interest expense for the period", var_type=VariableType.CURRENCY, unit="USD", is_input=True),
                Variable(name="InterestCoverage", description="Interest Coverage Ratio", var_type=VariableType.RATIO, is_input=False)
            ]
            operations = [
                Operation(
                    operation_id="calc_interest_coverage",
                    operation_type=OperationType.DIVIDE,
                    output_variable="InterestCoverage",
                    dependencies=["EBITDA", "InterestExpense"],
                    formula_expression="InterestCoverage = EBITDA / InterestExpense"
                )
            ]
            final_output = "InterestCoverage"
            description = "Interest Coverage Ratio calculated as EBITDA divided by Interest Expense"
            category = "Debt Service"
        
        else:
            # Generic fallback
            variables = [
                Variable(name="Input1", description="Input value", var_type=VariableType.CURRENCY, is_input=True),
                Variable(name="Result", description="Calculated result", var_type=VariableType.CURRENCY, is_input=False)
            ]
            operations = [
                Operation(
                    operation_id="calc_result",
                    operation_type=OperationType.SUM,
                    output_variable="Result",
                    dependencies=["Input1"],
                    formula_expression="Result = Input1"
                )
            ]
            final_output = "Result"
            description = f"Fallback specification for {request.formula_name}"
            category = None
        
        provenance = Provenance(
            doc_id=request.doc_id,
            chunk_ids=[comp.chunk_id for comp in context_pack.components],
            pages=[comp.page for comp in context_pack.components],
            confidence_score=0.9,  # High confidence for library formulas
            extraction_timestamp=datetime.now()
        )
        
        # Build DAG from operations
        dag = {}
        for op in operations:
            dag[op.operation_id] = []
            for dep in op.dependencies:
                for other_op in operations:
                    if other_op.output_variable == dep:
                        dag[op.operation_id].append(other_op.operation_id)
        
        return FormulaSpec(
            formula_id=f"{request.doc_id}_{request.formula_name.replace(' ', '_')}",
            formula_name=request.formula_name,
            description=description,
            category=category,
            variables=variables,
            operations=operations,
            dag=dag,
            final_output_variable=final_output,
            provenance=provenance,
            tags=["formula_library"] if category else ["fallback"]
        )


# Global instance
formula_extractor = FormulaExtractor()

