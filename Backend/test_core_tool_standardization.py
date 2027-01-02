
import unittest

from unittest.mock import patch

from tools.tool_input_schema import (
    create_tool_request,
    validate_tool_request,
    serialize_tool_request,
    get_tool_input_schema
)

from tools.tool_output_schema import (
    ToolResponse,
    ToolMetadata,
    create_success_response,
    create_error_response,
    normalize_tool_status,
    normalize_tool_response,
    get_tool_output_schema
)

from tools.tool_registry import (
    get_tool_registry,
    list_registered_tools,
    is_tool_registered,
    get_operation_definition,
    list_tool_operations,
    validate_operation_parameters,
    discover_tools,
    list_local_operations,
    list_llm_operations
)

from tools.tool_executor import execute_tool

from tools.code_processing_engine import (
    SUPPORTED_OPERATIONS,
    LLM_OPERATIONS,
    OPERATION_PARAMETERS
)


# Common valid request

def sample_request():

    return {
        "tool_name": "code_processing",
        "operation": "analyze",
        "parameters": {
            "filename": "sample.py",
            "code": "print(10 + 20)"
        }
    }


# ==========================================
# SECTION 1: INPUT SCHEMA - 10 TESTS
# ==========================================

class TestInputSchema(unittest.TestCase):

    def test_01_valid_request(self):

        request = validate_tool_request(
            sample_request()
        )

        self.assertEqual(
            request.tool_name,
            "code_processing"
        )

        self.assertEqual(
            request.operation,
            "analyze"
        )

    def test_02_identifier_normalization(self):

        request = create_tool_request(
            " CODE_PROCESSING ",
            " ANALYZE "
        )

        self.assertEqual(
            request.tool_name,
            "code_processing"
        )

        self.assertEqual(
            request.operation,
            "analyze"
        )

    def test_03_unique_request_ids(self):

        first = create_tool_request(
            "code_processing",
            "analyze"
        )

        second = create_tool_request(
            "code_processing",
            "analyze"
        )

        self.assertNotEqual(
            first.request_id,
            second.request_id
        )

    def test_04_invalid_identifier(self):

        with self.assertRaises(ValueError):

            create_tool_request(
                "invalid-tool!",
                "analyze"
            )

    def test_05_missing_required_field(self):

        with self.assertRaises(ValueError):

            validate_tool_request({
                "tool_name": "code_processing"
            })

    def test_06_invalid_parameter_type(self):

        with self.assertRaises(ValueError):

            create_tool_request(
                "code_processing",
                "analyze",
                "invalid"
            )

    def test_07_unexpected_field(self):

        request = sample_request()

        request["unexpected"] = True

        with self.assertRaises(ValueError):

            validate_tool_request(request)

    def test_08_reserved_parameters(self):

        reserved = [
            "allow_external_llm",
            "user_id",
            "approval_id",
            "is_admin",
            "permissions",
            "execution_context"
        ]

        for parameter in reserved:

            with self.subTest(parameter=parameter):

                with self.assertRaises(ValueError):

                    create_tool_request(
                        "code_processing",
                        "analyze",
                        {parameter: True}
                    )

    def test_09_parameter_limit(self):

        with self.assertRaises(ValueError):

            create_tool_request(
                "code_processing",
                "analyze",
                {
                    f"param_{i}": i
                    for i in range(51)
                }
            )

    def test_10_serialization_and_schema(self):

        request = validate_tool_request(
            sample_request()
        )

        serialized = serialize_tool_request(
            request
        )

        self.assertIsInstance(serialized, dict)

        schema = get_tool_input_schema()

        self.assertIn("properties", schema)

        self.assertFalse(
            schema["additionalProperties"]
        )


# ==========================================
# SECTION 2: OUTPUT SCHEMA - 8 TESTS
# ==========================================

class TestOutputSchema(unittest.TestCase):

    def test_11_success_response(self):

        response = create_success_response(
            "REQ-001",
            "code_processing",
            "analyze",
            {"total_issues": 0}
        )

        self.assertEqual(
            response.status,
            "success"
        )

        self.assertIsNone(response.error)

        self.assertEqual(
            response.result["total_issues"],
            0
        )

    def test_12_error_response(self):

        response = create_error_response(
            "REQ-002",
            "code_processing",
            "analyze",
            "TestError",
            "Test failure."
        )

        self.assertEqual(response.status, "error")

        self.assertIsNone(response.result)

        self.assertFalse(response.error.retryable)

    def test_13_status_normalization(self):

        expected = {
            "success": "success",
            "failed": "error",
            "failure": "error",
            "pending_approval": "approval_required",
            "consent_required": "consent_required",
            "blocked": "blocked",
            "correction_required": "action_required",
            "unsupported_language": "unsupported",
            "unexpected": "unknown"
        }

        for original, normalized in expected.items():

            with self.subTest(status=original):

                self.assertEqual(
                    normalize_tool_status(original),
                    normalized
                )

    def test_14_metadata_preservation(self):

        response = normalize_tool_response(
            "REQ-003",
            "code_processing",
            "analyze",
            {
                "status": "success",
                "external_llm_used": False,
                "llm_call_count": 0,
                "code_executed": False
            },
            execution_time_seconds=0.002
        )

        self.assertFalse(
            response.metadata.external_llm_used
        )

        self.assertEqual(
            response.metadata.llm_call_count,
            0
        )

        self.assertEqual(
            response.metadata.execution_time_seconds,
            0.002
        )

    def test_15_invalid_raw_response(self):

        response = normalize_tool_response(
            "REQ-004",
            "code_processing",
            "analyze",
            "invalid"
        )

        self.assertEqual(response.status, "error")

        self.assertEqual(
            response.error.error_type,
            "InvalidToolResponse"
        )

    def test_16_missing_status(self):

        response = normalize_tool_response(
            "REQ-005",
            "code_processing",
            "analyze",
            {"result": "sample"}
        )

        self.assertEqual(
            response.status,
            "unknown"
        )

        self.assertIsNone(
            response.metadata.external_llm_used
        )

    def test_17_response_consistency(self):

        with self.assertRaises(ValueError):

            ToolResponse(
                request_id="REQ-006",
                tool_name="code_processing",
                operation="analyze",
                status="error"
            )

    def test_18_metadata_and_json_schema(self):

        with self.assertRaises(ValueError):

            ToolMetadata(
                execution_time_seconds=-1.0
            )

        schema = get_tool_output_schema()

        self.assertIn(
            "metadata",
            schema["properties"]
        )


# ==========================================
# SECTION 3: TOOL REGISTRY - 10 TESTS
# ==========================================

class TestToolRegistry(unittest.TestCase):

    def test_19_registered_tool(self):

        self.assertTrue(
            is_tool_registered("code_processing")
        )

        self.assertIn(
            "code_processing",
            list_registered_tools()
        )

    def test_20_supported_operations(self):

        operations = list_tool_operations(
            "code_processing"
        )

        self.assertEqual(len(operations), 12)

        self.assertEqual(
            set(operations),
            set(SUPPORTED_OPERATIONS)
        )

    def test_21_local_and_llm_operations(self):

        self.assertEqual(
            len(list_local_operations(
                "code_processing"
            )),
            5
        )

        self.assertEqual(
            set(list_llm_operations(
                "code_processing"
            )),
            set(LLM_OPERATIONS)
        )

    def test_22_valid_parameters(self):

        request = sample_request()

        self.assertTrue(
            validate_operation_parameters(
                request["tool_name"],
                request["operation"],
                request["parameters"]
            )
        )

    def test_23_missing_parameters(self):

        with self.assertRaises(ValueError):

            validate_operation_parameters(
                "code_processing",
                "generate",
                {}
            )

    def test_24_unexpected_parameters(self):

        request = sample_request()

        request["parameters"]["execute_code"] = True

        with self.assertRaises(ValueError):

            validate_operation_parameters(
                "code_processing",
                "analyze",
                request["parameters"]
            )

    def test_25_source_parameter_conflicts(self):

        invalid_parameters = [

            {"filename": "sample.py"},

            {
                "filename": "sample.py",
                "code": "print(10)",
                "file_content": b"print(20)"
            }
        ]

        for parameters in invalid_parameters:

            with self.subTest(parameters=parameters):

                with self.assertRaises(ValueError):

                    validate_operation_parameters(
                        "code_processing",
                        "analyze",
                        parameters
                    )

    def test_26_unknown_tool_and_operation(self):

        self.assertFalse(
            is_tool_registered("unknown_tool")
        )

        with self.assertRaises(ValueError):

            get_operation_definition(
                "code_processing",
                "execute_python"
            )

    def test_27_discovery_and_copy_protection(self):

        registry = get_tool_registry()

        registry.clear()

        self.assertTrue(
            is_tool_registered("code_processing")
        )

        self.assertEqual(
            len(discover_tools("code")),
            1
        )

        self.assertEqual(
            discover_tools("unknown"),
            []
        )

    def test_28_engine_parameter_compatibility(self):

        for operation in SUPPORTED_OPERATIONS:

            with self.subTest(operation=operation):

                definition = get_operation_definition(
                    "code_processing",
                    operation
                )

                registered_parameters = set(
                    definition["required_parameters"]
                    + definition["optional_parameters"]
                )

                self.assertEqual(
                    registered_parameters,
                    set(OPERATION_PARAMETERS[operation])
                )


# ==========================================
# SECTION 4: UNIFIED EXECUTOR - 8 TESTS
# ==========================================

class TestUnifiedExecutor(unittest.TestCase):

    def test_29_local_execution(self):

        response = execute_tool(
            sample_request()
        )

        self.assertEqual(
            response.status,
            "success"
        )

        self.assertFalse(
            response.metadata.external_llm_used
        )

    def test_30_request_tracking(self):

        request = validate_tool_request(
            sample_request()
        )

        response = execute_tool(request)

        self.assertEqual(
            request.request_id,
            response.request_id
        )

        self.assertGreaterEqual(
            response.metadata.execution_time_seconds,
            0
        )

    def test_31_invalid_request(self):

        response = execute_tool({
            "tool_name": "code_processing"
        })

        self.assertEqual(response.status, "error")

        self.assertEqual(
            response.error.error_type,
            "InputValidationError"
        )

    def test_32_unregistered_tool(self):

        response = execute_tool({
            "tool_name": "unknown_tool",
            "operation": "analyze"
        })

        self.assertEqual(
            response.error.error_type,
            "RegistryValidationError"
        )

    def test_33_invalid_parameter_value(self):

        request = sample_request()

        request["parameters"]["code"] = 12345

        response = execute_tool(request)

        self.assertEqual(
            response.error.error_type,
            "ParameterValidationError"
        )

    @patch(
        "tools.tool_executor.execute_code_operation"
    )
    def test_34_engine_exception(self, mock_engine):

        mock_engine.side_effect = RuntimeError(
            "Sensitive internal error"
        )

        response = execute_tool(
            sample_request()
        )

        self.assertEqual(
            response.error.error_type,
            "ToolExecutionError"
        )

        self.assertNotIn(
            "Sensitive internal error",
            response.error.message
        )

        self.assertFalse(
            response.error.retryable
        )

        mock_engine.assert_called_once()

    @patch(
        "tools.tool_executor.execute_code_operation"
    )
    def test_35_invalid_engine_metadata(
        self,
        mock_engine
    ):

        mock_engine.return_value = {
            "status": "success",
            "llm_call_count": -1
        }

        response = execute_tool(
            sample_request()
        )

        self.assertEqual(
            response.error.error_type,
            "OutputNormalizationError"
        )

    @patch(
        "tools.tool_executor.execute_code_operation"
    )
    def test_36_engine_failure_status(
        self,
        mock_engine
    ):

        mock_engine.return_value = {
            "status": "failed",
            "error_type": "ProcessingError",
            "external_llm_used": False
        }

        response = execute_tool(
            sample_request()
        )

        self.assertEqual(response.status, "error")

        self.assertEqual(
            response.error.error_type,
            "ProcessingError"
        )


# ==========================================
# SECTION 5: SECURITY - 4 TESTS
# ==========================================

class TestSecurityRestrictions(unittest.TestCase):

    @patch(
        "tools.tool_executor.execute_code_operation"
    )
    def test_37_llm_consent_required(
        self,
        mock_engine
    ):

        request = {
            "tool_name": "code_processing",
            "operation": "generate",
            "parameters": {
                "requirement": "Write Python code"
            }
        }

        response = execute_tool(request)

        self.assertEqual(
            response.status,
            "consent_required"
        )

        self.assertFalse(
            response.metadata.external_llm_used
        )

        mock_engine.assert_not_called()

    @patch(
        "tools.tool_executor.execute_code_operation"
    )
    def test_38_consent_injection_blocked(
        self,
        mock_engine
    ):

        response = execute_tool({
            "tool_name": "code_processing",
            "operation": "generate",
            "parameters": {
                "requirement": "Write Python code",
                "allow_external_llm": True
            }
        })

        self.assertEqual(response.status, "error")

        self.assertEqual(
            response.error.error_type,
            "InputValidationError"
        )

        mock_engine.assert_not_called()

    @patch(
        "tools.tool_executor.execute_code_operation"
    )
    def test_39_authorized_mock_execution(
        self,
        mock_engine
    ):

        mock_engine.return_value = {
            "status": "success",
            "external_llm_used": True,
            "llm_call_count": 1,
            "result": {
                "code": "print('Hello')"
            }
        }

        request = {
            "tool_name": "code_processing",
            "operation": "generate",
            "parameters": {
                "requirement": "Print Hello"
            }
        }

        response = execute_tool(
            request,
            allow_external_llm=True
        )

        self.assertEqual(
            response.status,
            "success"
        )

        self.assertTrue(
            response.metadata.external_llm_used
        )

        mock_engine.assert_called_once()

        self.assertIs(
            mock_engine.call_args.kwargs[
                "allow_external_llm"
            ],
            True
        )

    @patch(
        "tools.tool_executor.execute_code_operation"
    )
    def test_40_arbitrary_execution_blocked(
        self,
        mock_engine
    ):

        response = execute_tool({
            "tool_name": "code_processing",
            "operation": "execute_python",
            "parameters": {
                "code": "print('Hello')"
            }
        })

        self.assertEqual(response.status, "error")

        self.assertEqual(
            response.error.error_type,
            "RegistryValidationError"
        )

        mock_engine.assert_not_called()


if __name__ == "__main__":

    unittest.main(verbosity=2)
