"""
Excel/CSV Template Exporter
Generates downloadable templates with formulas where possible
"""
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime
import io

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils.dataframe import dataframe_to_rows

from app.config import settings
from app.schemas.formula import FormulaSpec
from app.schemas.resolution import ResolutionResult

logger = logging.getLogger(__name__)


class TemplateExporter:
    """Exports formula templates to Excel/CSV"""
    
    def export_formula_template(
        self,
        formula_spec: FormulaSpec,
        format: str = "xlsx"
    ) -> bytes:
        """
        Export formula template
        
        Args:
            formula_spec: Formula specification
            format: "xlsx" or "csv"
            
        Returns:
            File bytes
        """
        logger.info(f"Exporting template for {formula_spec.formula_name} as {format}")
        
        if format == "xlsx":
            return self._export_excel(formula_spec)
        elif format == "csv":
            return self._export_csv(formula_spec)
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def _export_excel(self, formula_spec: FormulaSpec) -> bytes:
        """Export as Excel with formatted cells"""
        
        wb = Workbook()
        
        # Sheet 1: Input Template
        ws_input = wb.active
        ws_input.title = "Input Template"
        self._create_input_sheet(ws_input, formula_spec)
        
        # Sheet 2: Formula Structure
        ws_structure = wb.create_sheet("Formula Structure")
        self._create_structure_sheet(ws_structure, formula_spec)
        
        # Sheet 3: Instructions
        ws_instructions = wb.create_sheet("Instructions")
        self._create_instructions_sheet(ws_instructions, formula_spec)
        
        # Save to bytes
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        
        return output.read()
    
    def _create_input_sheet(self, ws, formula_spec: FormulaSpec):
        """Create input template sheet"""
        
        # Header styling
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        
        # Headers
        headers = ["Variable Name", "Description", "Type", "Unit", "Value", "Required"]
        for col, header in enumerate(headers, 1):
            cell = ws.cell(1, col, header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Input variables
        row = 2
        for var in formula_spec.variables:
            if var.is_input:
                ws.cell(row, 1, var.name)
                ws.cell(row, 2, var.description)
                ws.cell(row, 3, var.var_type.value)
                ws.cell(row, 4, var.unit or "")
                ws.cell(row, 5, var.default_value if var.default_value else "")
                ws.cell(row, 6, "Yes" if var.default_value is None else "No")
                row += 1
        
        # Calculated variables (read-only)
        ws.cell(row + 1, 1, "Calculated Variables").font = Font(bold=True)
        row += 2
        
        for var in formula_spec.variables:
            if not var.is_input:
                ws.cell(row, 1, var.name)
                ws.cell(row, 2, var.description)
                ws.cell(row, 3, var.var_type.value)
                ws.cell(row, 4, var.unit or "")
                ws.cell(row, 5, "=CALCULATED=")
                ws.cell(row, 6, "N/A")
                
                # Gray out calculated rows
                for col in range(1, 7):
                    ws.cell(row, col).fill = PatternFill(
                        start_color="D9D9D9",
                        end_color="D9D9D9",
                        fill_type="solid"
                    )
                row += 1
        
        # Adjust column widths
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 40
        ws.column_dimensions['C'].width = 15
        ws.column_dimensions['D'].width = 10
        ws.column_dimensions['E'].width = 15
        ws.column_dimensions['F'].width = 12
    
    def _create_structure_sheet(self, ws, formula_spec: FormulaSpec):
        """Create formula structure sheet"""
        
        # Title
        ws.cell(1, 1, formula_spec.formula_name).font = Font(bold=True, size=14)
        ws.cell(2, 1, formula_spec.description)
        
        # Operations
        ws.cell(4, 1, "Calculation Steps:").font = Font(bold=True)
        
        row = 5
        for i, op in enumerate(formula_spec.operations, 1):
            ws.cell(row, 1, f"Step {i}:")
            ws.cell(row, 2, op.formula_expression)
            row += 1
            
            ws.cell(row, 1, "")
            ws.cell(row, 2, f"Operation: {op.operation_type.value}")
            row += 1
            
            ws.cell(row, 1, "")
            ws.cell(row, 2, f"Dependencies: {', '.join(op.dependencies)}")
            row += 1
            
            ws.cell(row, 1, "")
            ws.cell(row, 2, f"Output: {op.output_variable}")
            row += 2
        
        # Final output
        ws.cell(row, 1, "Final Result:").font = Font(bold=True)
        ws.cell(row + 1, 2, formula_spec.final_output_variable)
        
        ws.column_dimensions['A'].width = 15
        ws.column_dimensions['B'].width = 60
    
    def _create_instructions_sheet(self, ws, formula_spec: FormulaSpec):
        """Create instructions sheet"""
        
        instructions = [
            ("How to Use This Template", True),
            ("", False),
            ("1. Go to the 'Input Template' sheet", False),
            ("2. Fill in values for all required input variables", False),
            ("3. The calculated variables will show the calculation results", False),
            ("4. Refer to 'Formula Structure' sheet for calculation details", False),
            ("", False),
            ("Formula Information", True),
            ("", False),
            (f"Formula Name: {formula_spec.formula_name}", False),
            (f"Description: {formula_spec.description}", False),
            (f"Category: {formula_spec.category or 'N/A'}", False),
            (f"Total Variables: {len(formula_spec.variables)}", False),
            (f"Input Variables: {len([v for v in formula_spec.variables if v.is_input])}", False),
            (f"Calculation Steps: {len(formula_spec.operations)}", False),
            ("", False),
            ("Document Source", True),
            ("", False),
            (f"Document ID: {formula_spec.provenance.doc_id}", False),
            (f"Pages: {', '.join(map(str, formula_spec.provenance.pages))}", False),
            (f"Extraction Date: {formula_spec.provenance.extraction_timestamp.strftime('%Y-%m-%d %H:%M')}", False),
            (f"Confidence Score: {formula_spec.provenance.confidence_score:.2f}", False),
        ]
        
        row = 1
        for text, is_header in instructions:
            cell = ws.cell(row, 1, text)
            if is_header:
                cell.font = Font(bold=True, size=12)
            row += 1
        
        ws.column_dimensions['A'].width = 80
    
    def _export_csv(self, formula_spec: FormulaSpec) -> bytes:
        """Export as CSV"""
        
        # Create DataFrame
        data = []
        for var in formula_spec.variables:
            if var.is_input:
                data.append({
                    "Variable Name": var.name,
                    "Description": var.description,
                    "Type": var.var_type.value,
                    "Unit": var.unit or "",
                    "Value": var.default_value if var.default_value else "",
                    "Required": "Yes" if var.default_value is None else "No"
                })
        
        df = pd.DataFrame(data)
        
        # Convert to CSV bytes
        output = io.BytesIO()
        df.to_csv(output, index=False)
        output.seek(0)
        
        return output.read()
    
    def export_resolution_report(
        self,
        formula_spec: FormulaSpec,
        resolution_result: ResolutionResult
    ) -> bytes:
        """Export resolution report as Excel"""
        
        logger.info(f"Exporting resolution report for {formula_spec.formula_name}")
        
        wb = Workbook()
        ws = wb.active
        ws.title = "Resolution Report"
        
        # Title
        ws.cell(1, 1, f"{formula_spec.formula_name} - Resolution Report").font = Font(bold=True, size=14)
        ws.cell(2, 1, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Summary
        ws.cell(4, 1, "Summary:").font = Font(bold=True)
        ws.cell(5, 1, "Status:")
        ws.cell(5, 2, "Success" if resolution_result.success else "Failed")
        ws.cell(6, 1, "Final Result:")
        ws.cell(6, 2, f"{resolution_result.final_output_variable} = {resolution_result.final_output_value}")
        ws.cell(7, 1, "Resolution Time:")
        ws.cell(7, 2, f"{resolution_result.resolution_time_seconds:.2f}s")
        
        # Variable Values
        ws.cell(9, 1, "Variable Values:").font = Font(bold=True)
        headers = ["Variable", "Value", "Type", "Unit", "Source"]
        for col, header in enumerate(headers, 1):
            ws.cell(10, col, header).font = Font(bold=True)
        
        row = 11
        for var_val in resolution_result.variable_values:
            ws.cell(row, 1, var_val.variable_name)
            ws.cell(row, 2, var_val.value)
            ws.cell(row, 3, var_val.var_type.value)
            ws.cell(row, 4, var_val.unit or "")
            ws.cell(row, 5, var_val.source)
            row += 1
        
        # Resolution Steps
        ws.cell(row + 1, 1, "Calculation Steps:").font = Font(bold=True)
        row += 2
        
        headers = ["Step", "Operation", "Expression", "Result"]
        for col, header in enumerate(headers, 1):
            ws.cell(row, col, header).font = Font(bold=True)
        row += 1
        
        for step in resolution_result.resolution_steps:
            ws.cell(row, 1, step.step_number)
            ws.cell(row, 2, step.operation_type)
            ws.cell(row, 3, step.formula_expression)
            ws.cell(row, 4, step.output_value)
            row += 1
        
        # Adjust column widths
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 40
        ws.column_dimensions['D'].width = 15
        
        # Save to bytes
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        
        return output.read()


# Global instance
template_exporter = TemplateExporter()




