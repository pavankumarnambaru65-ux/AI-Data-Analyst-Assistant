
import json
import unittest

from unittest.mock import patch

from tools.code_file_tools import read_code_file

from tools.code_language_tools import (
    identify_programming_language
)

from tools.code_structure_tools import (
    extract_code_structure
)

from tools.code_explanation_tools import (
    explain_code
)

from tools.code_analysis_tools import analyze_code

from tools.code_quality_report import (
    generate_code_quality_report
)

from tools.code_generation_tools import (
    generate_code,
    parse_generation_response
)

from tools.code_optimization_tools import (
    optimize_code,
    refactor_code
)

from tools.code_correction_tools import (
    correct_code,
    debug_code
)

from tools.code_processing_engine import (
    execute_code_operation,
    get_code_processing_capabilities
)


# Common test data

VALID_PYTHON = """
def add(a, b):
    return a + b
"""

INVALID_PYTHON = """
def add(a, b)
    return a + b
"""

MUTABLE_DEFAULT_CODE = """
def add_employee(name, employees=[]):
    employees.append(name)
    return employees
"""

FIXED_DEFAULT_CODE = """
def add_employee(name, employees=None):
    if employees is None:
        employees = []

    employees.append(name)
    return employees
"""


# Helper function for mocked Gemini responses

def create_mock_response(code):

    return json.dumps({
        "code": code,
        "explanation": "Sample AI explanation.",
        "usage_example": "Sample usage.",
        "dependencies": [],
        "assumptions": [],
        "limitations": [
            "Runtime behavior has not been verified."
        ]
    })


# ==========================================
# 1. File reading and validation
# ==========================================

class TestCodeFileTools(unittest.TestCase):

    def test_01_valid_python_file(self):

        result = read_code_file(
            "calculator.py",
            VALID_PYTHON.encode("utf-8")
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertIn(
            "def add", result["code"]
        )

        self.assertFalse(
            result["code_executed"]
        )

    def test_02_empty_file(self):

        with self.assertRaises(ValueError):

            read_code_file(
                "calculator.py",
                b""
            )

    def test_03_unsupported_extension(self):

        with self.assertRaises(ValueError):

            read_code_file(
                "calculator.exe",
                b"sample content"
            )

    def test_04_binary_content(self):

        with self.assertRaises(ValueError):

            read_code_file(
                "calculator.py",
                b"\x00\x01\x02"
            )


# ==========================================
# 2. Language identification
# ==========================================

class TestCodeLanguageTools(unittest.TestCase):

    def test_05_python_identification(self):

        result = identify_programming_language(
            "calculator.py",
            VALID_PYTHON
        )

        self.assertEqual(
            result["detected_language"],
            "Python"
        )

    def test_06_plsql_identification(self):

        code = """
CREATE OR REPLACE PROCEDURE test_proc
AS
BEGIN
    NULL;
END;
/
"""

        result = identify_programming_language(
            "procedure.sql",
            code
        )

        self.assertEqual(
            result["detected_language"],
            "Oracle PL/SQL"
        )


# ==========================================
# 3. Structure extraction
# ==========================================

class TestCodeStructureTools(unittest.TestCase):

    def test_07_python_structure(self):

        code = """
class Employee:

    def get_salary(self):
        return 50000
"""

        result = extract_code_structure(
            "employee.py",
            code
        )

        structure = result["structure"]

        self.assertEqual(
            structure["class_count"], 1
        )

        self.assertEqual(
            structure["function_count"], 1
        )

    def test_08_invalid_python_structure(self):

        result = extract_code_structure(
            "calculator.py",
            INVALID_PYTHON
        )

        self.assertEqual(
            result["structure"]["status"],
            "syntax_error"
        )


# ==========================================
# 4. Code explanation
# ==========================================

class TestCodeExplanationTools(unittest.TestCase):

    @patch(
        "tools.code_explanation_tools.ask_gemini"
    )
    def test_09_code_explanation(
        self,
        mock_gemini
    ):

        mock_gemini.return_value = (
            "This function adds two numbers."
        )

        result = explain_code(
            filename="calculator.py",
            code=VALID_PYTHON,
            allow_external_llm=True
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertIn(
            "adds two numbers",
            result["explanation"]
        )

        mock_gemini.assert_called_once()

    @patch(
        "tools.code_explanation_tools.ask_gemini"
    )
    def test_10_explanation_without_consent(
        self,
        mock_gemini
    ):

        result = explain_code(
            filename="calculator.py",
            code=VALID_PYTHON
        )

        self.assertEqual(
            result["status"],
            "consent_required"
        )

        mock_gemini.assert_not_called()


# ==========================================
# 5. Static code analysis
# ==========================================

class TestCodeAnalysisTools(unittest.TestCase):

    def test_11_valid_python_syntax(self):

        result = analyze_code(
            "calculator.py",
            VALID_PYTHON
        )

        self.assertTrue(
            result["syntax_valid"]
        )

        self.assertEqual(
            result["summary"]["total_issues"],
            0
        )

    def test_12_invalid_python_syntax(self):

        result = analyze_code(
            "calculator.py",
            INVALID_PYTHON
        )

        self.assertFalse(
            result["syntax_valid"]
        )

        self.assertEqual(
            result["summary"]["errors"], 1
        )

    def test_13_mutable_default_argument(self):

        result = analyze_code(
            "employee.py",
            MUTABLE_DEFAULT_CODE
        )

        self.assertEqual(
            result["summary"]["warnings"], 1
        )

        rule_ids = [
            issue["rule_id"]
            for issue in result["issues"]
        ]

        self.assertIn("PY003", rule_ids)

    def test_14_sql_update_without_where(self):

        result = analyze_code(
            "employee.sql",
            "UPDATE employees SET salary = 50000;"
        )

        self.assertGreaterEqual(
            result["summary"]["warnings"], 1
        )

        self.assertIsNone(
            result["syntax_valid"]
        )


# ==========================================
# 6. Code quality reporting
# ==========================================

class TestCodeQualityReport(unittest.TestCase):

    def test_15_valid_code_quality(self):

        result = generate_code_quality_report(
            "calculator.py",
            VALID_PYTHON.encode("utf-8")
        )

        self.assertEqual(
            result["quality_status"],
            "no_issues_detected"
        )

        self.assertEqual(
            result["total_issues"], 0
        )

    def test_16_code_quality_warning(self):

        result = generate_code_quality_report(
            "employee.py",
            MUTABLE_DEFAULT_CODE.encode("utf-8")
        )

        self.assertEqual(
            result["quality_status"],
            "needs_improvement"
        )

        self.assertEqual(
            result["warnings"], 1
        )


# ==========================================
# 7. AI code generation
# ==========================================

class TestCodeGenerationTools(unittest.TestCase):

    @patch(
        "tools.code_generation_tools.ask_gemini"
    )
    def test_17_successful_generation(
        self,
        mock_gemini
    ):

        mock_gemini.return_value = (
            create_mock_response(VALID_PYTHON)
        )

        result = generate_code(
            requirement=(
                "Write a Python addition function."
            ),
            language="python",
            allow_external_llm=True
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertEqual(
            result["generation_status"],
            "generated"
        )

        self.assertTrue(
            result["static_analysis"]["syntax_valid"]
        )

        self.assertFalse(
            result["code_executed"]
        )

        mock_gemini.assert_called_once()

    def test_18_invalid_json_response(self):

        with self.assertRaises(ValueError):

            parse_generation_response(
                "Invalid JSON response"
            )

    @patch(
        "tools.code_generation_tools.ask_gemini"
    )
    def test_19_generation_without_consent(
        self,
        mock_gemini
    ):

        result = generate_code(
            requirement="Write a Python function."
        )

        self.assertEqual(
            result["status"],
            "consent_required"
        )

        mock_gemini.assert_not_called()

    @patch(
        "tools.code_generation_tools.ask_gemini"
    )
    def test_20_sensitive_requirement(
        self,
        mock_gemini
    ):

        result = generate_code(
            requirement=(
                'Connect using '
                'password="dummy_test_password"'
            ),
            allow_external_llm=True
        )

        self.assertEqual(
            result["status"], "blocked"
        )

        mock_gemini.assert_not_called()


# ==========================================
# 8. Optimization and refactoring
# ==========================================

class TestCodeOptimizationTools(unittest.TestCase):

    @patch(
        "tools.code_optimization_tools.ask_gemini"
    )
    def test_21_optimization_comparison(
        self,
        mock_gemini
    ):

        mock_gemini.return_value = (
            create_mock_response(
                FIXED_DEFAULT_CODE
            )
        )

        result = optimize_code(
            filename="employee.py",
            code=MUTABLE_DEFAULT_CODE,
            optimization_type="best_practices",
            allow_external_llm=True
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertEqual(
            result["comparison"]["warnings_reduced"],
            1
        )

        self.assertFalse(
            result["performance_verified"]
        )

        self.assertFalse(
            result["original_file_modified"]
        )

        mock_gemini.assert_called_once()

    @patch(
        "tools.code_optimization_tools.ask_gemini"
    )
    def test_22_invalid_code_optimization(
        self,
        mock_gemini
    ):

        result = optimize_code(
            filename="calculator.py",
            code=INVALID_PYTHON,
            allow_external_llm=True
        )

        self.assertEqual(
            result["status"],
            "correction_required"
        )

        mock_gemini.assert_not_called()

    @patch(
        "tools.code_optimization_tools.ask_gemini"
    )
    def test_23_refactoring(
        self,
        mock_gemini
    ):

        mock_gemini.return_value = (
            create_mock_response(VALID_PYTHON)
        )

        result = refactor_code(
            filename="calculator.py",
            code=VALID_PYTHON,
            allow_external_llm=True
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertEqual(
            result["optimization_type"],
            "refactoring"
        )

        self.assertFalse(
            result["code_changed"]
        )

        mock_gemini.assert_called_once()


# ==========================================
# 9. Correction and debugging
# ==========================================

class TestCodeCorrectionTools(unittest.TestCase):

    @patch(
        "tools.code_correction_tools.ask_gemini"
    )
    def test_24_syntax_correction(
        self,
        mock_gemini
    ):

        mock_gemini.return_value = (
            create_mock_response(VALID_PYTHON)
        )

        result = correct_code(
            filename="calculator.py",
            code=INVALID_PYTHON,
            correction_type="syntax",
            allow_external_llm=True
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertTrue(
            result["syntax_error_resolved"]
        )

        self.assertEqual(
            result["correction_status"],
            "syntax_error_resolved"
        )

        mock_gemini.assert_called_once()

    @patch(
        "tools.code_correction_tools.ask_gemini"
    )
    def test_25_runtime_debugging(
        self,
        mock_gemini
    ):

        corrected_code = """
def average(total, count):
    if count == 0:
        raise ValueError("Count cannot be zero")
    return total / count
"""

        mock_gemini.return_value = (
            create_mock_response(corrected_code)
        )

        result = debug_code(
            filename="calculator.py",
            code=(
                "def average(total, count):\n"
                "    return total / count"
            ),
            error_message=(
                "ZeroDivisionError: division by zero"
            ),
            allow_external_llm=True
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertTrue(
            result["error_message_provided"]
        )

        self.assertFalse(
            result["runtime_error_resolved_verified"]
        )

        mock_gemini.assert_called_once()

    @patch(
        "tools.code_correction_tools.ask_gemini"
    )
    def test_26_sensitive_error_message(
        self,
        mock_gemini
    ):

        result = debug_code(
            filename="database.py",
            code="connect_to_database()",
            error_message=(
                'password="dummy_test_password"'
            ),
            allow_external_llm=True
        )

        self.assertEqual(
            result["status"], "blocked"
        )

        mock_gemini.assert_not_called()


# ==========================================
# 10. Unified code processing engine
# ==========================================

class TestCodeProcessingEngine(unittest.TestCase):

    def test_27_engine_capabilities(self):

        result = (
            get_code_processing_capabilities()
        )

        self.assertEqual(
            result["total_supported_operations"],
            12
        )

        self.assertEqual(
            result["total_local_operations"],
            5
        )

        self.assertEqual(
            result["total_llm_operations"],
            7
        )

    def test_28_local_operation_routing(self):

        result = execute_code_operation(
            operation="analyze",
            parameters={
                "filename": "calculator.py",
                "code": VALID_PYTHON
            }
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertEqual(
            result["operation"], "analyze"
        )

        self.assertFalse(
            result["external_llm_used"]
        )

        self.assertEqual(
            result["llm_call_count"], 0
        )

        self.assertTrue(
            result["result"]["syntax_valid"]
        )

    @patch(
        "tools.code_generation_tools.ask_gemini"
    )
    def test_29_llm_operation_routing(
        self,
        mock_gemini
    ):

        mock_gemini.return_value = (
            create_mock_response(VALID_PYTHON)
        )

        result = execute_code_operation(
            operation="generate",
            parameters={
                "requirement": (
                    "Write an addition function."
                ),
                "language": "python"
            },
            allow_external_llm=True
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertTrue(
            result["external_llm_used"]
        )

        self.assertEqual(
            result["llm_call_count"], 1
        )

        self.assertFalse(
            result["code_executed"]
        )

        mock_gemini.assert_called_once()

    def test_30_engine_security_validation(self):

        with self.assertRaises(ValueError):

            execute_code_operation(
                operation="execute_python",
                parameters={}
            )

        with self.assertRaises(ValueError):

            execute_code_operation(
                operation="analyze",
                parameters={
                    "filename": "test.py",
                    "code": VALID_PYTHON,
                    "execute": True
                }
            )

        with self.assertRaises(ValueError):

            execute_code_operation(
                operation="generate",
                parameters={
                    "requirement": "Write code.",
                    "allow_external_llm": True
                }
            )

        result = execute_code_operation(
            operation="generate",
            parameters={
                "requirement": "Write code."
            }
        )

        self.assertEqual(
            result["status"],
            "consent_required"
        )

        self.assertFalse(
            result["external_llm_used"]
        )


# Run all tests

if __name__ == "__main__":

    unittest.main(verbosity=2)
