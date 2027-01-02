
from copy import deepcopy
from time import perf_counter
from uuid import uuid4

from tools.tool_input_schema import (
    ToolRequest,
    validate_tool_request
)

from tools.tool_output_schema import (
    ToolResponse,
    ToolMetadata,
    create_error_response,
    normalize_tool_response
)

from tools.tool_registry import (
    get_operation_definition,
    validate_operation_parameters,
    list_registered_tools
)

from tools.code_processing_engine import (
    execute_code_operation,
    validate_code_operation
)


# Step 1: Explicit engine routing

def route_tool_execution(
    request,
    *,
    allow_external_llm=False
):

    if request.tool_name == "code_processing":

        return execute_code_operation(
            operation=request.operation,
            parameters=request.parameters,
            allow_external_llm=(
                allow_external_llm is True
            )
        )

    raise ValueError(
        "No execution handler registered."
    )


# Step 2: Create restricted response

def create_restricted_response(
    request,
    status,
    message,
    execution_time_seconds
):

    return ToolResponse(

        request_id=request.request_id,

        tool_name=request.tool_name,

        operation=request.operation,

        status=status,

        result={
            "message": message,
            "engine_executed": False
        },

        error=None,

        metadata=ToolMetadata(

            execution_time_seconds=(
                execution_time_seconds
            ),

            external_llm_used=False,

            external_llm_attempted=False,

            llm_call_count=0,

            code_executed=False,

            original_file_modified=False
        )
    )


# Step 3: Unified tool execution

def execute_tool(
    request,
    *,
    allow_external_llm=False
):

    start_time = perf_counter()

    # Safe fallback identifiers

    request_id = str(uuid4())

    tool_name = "unknown_tool"

    operation = "unknown_operation"

    engine_started = False

    stage = "input_validation"

    try:

        # Validate input again at execution time

        if isinstance(request, ToolRequest):

            request_data = request.model_dump()

        elif isinstance(request, dict):

            request_data = request

        else:

            raise ValueError(
                "Invalid request type."
            )

        validated_request = validate_tool_request(
            deepcopy(request_data)
        )

        request_id = validated_request.request_id

        tool_name = validated_request.tool_name

        operation = validated_request.operation

        # Registry validation

        stage = "registry_validation"

        definition = get_operation_definition(
            tool_name,
            operation
        )

        # Parameter validation

        stage = "parameter_validation"

        validate_operation_parameters(
            tool_name,
            operation,
            validated_request.parameters
        )

        # Engine-specific input validation

        if tool_name == "code_processing":

            validate_code_operation(
                operation,
                validated_request.parameters
            )

        # Permission validation

        stage = "permission_validation"

        if not definition.get(
            "agent_accessible",
            False
        ):

            return create_restricted_response(
                validated_request,
                "blocked",
                "Operation is not agent accessible.",
                perf_counter() - start_time
            )

        # Authentication is not implemented here.
        # Fail closed for restricted operations.

        if definition.get(
            "requires_authenticated_user",
            True
        ):

            return create_restricted_response(
                validated_request,
                "blocked",
                "Authenticated execution is required.",
                perf_counter() - start_time
            )

        # Human approval must use a separate
        # trusted human-controlled workflow.

        if definition.get(
            "requires_human_approval",
            True
        ):

            return create_restricted_response(
                validated_request,
                "approval_required",
                "Human approval is required.",
                perf_counter() - start_time
            )

        # External LLM consent enforcement

        if (
            definition.get(
                "requires_external_llm",
                True
            )
            and allow_external_llm is not True
        ):

            return create_restricted_response(
                validated_request,
                "consent_required",
                "External LLM consent is required.",
                perf_counter() - start_time
            )

        # Execute approved engine

        stage = "engine_execution"

        engine_started = True

        raw_response = route_tool_execution(
            validated_request,
            allow_external_llm=(
                allow_external_llm is True
            )
        )

        # Normalize response

        stage = "output_normalization"

        return normalize_tool_response(

            request_id=request_id,

            tool_name=tool_name,

            operation=operation,

            raw_response=raw_response,

            execution_time_seconds=(
                perf_counter() - start_time
            )
        )

    except Exception:

        # Avoid exposing sensitive exception
        # details, credentials or source content.

        error_mapping = {

            "input_validation": (
                "InputValidationError",
                "Tool request validation failed."
            ),

            "registry_validation": (
                "RegistryValidationError",
                "Tool or operation is not registered."
            ),

            "parameter_validation": (
                "ParameterValidationError",
                "Operation parameters are invalid."
            ),

            "permission_validation": (
                "PermissionValidationError",
                "Permission validation failed."
            ),

            "engine_execution": (
                "ToolExecutionError",
                "Tool execution failed."
            ),

            "output_normalization": (
                "OutputNormalizationError",
                "Tool response normalization failed."
            )
        }

        error_type, message = error_mapping.get(
            stage,
            (
                "UnexpectedError",
                "Unexpected tool execution error."
            )
        )

        return create_error_response(

            request_id=request_id,

            tool_name=tool_name,

            operation=operation,

            error_type=error_type,

            message=message,

            retryable=False,

            metadata=ToolMetadata(

                execution_time_seconds=(
                    perf_counter() - start_time
                ),

                external_llm_used=(
                    None if engine_started else False
                ),

                external_llm_attempted=(
                    None if engine_started else False
                ),

                llm_call_count=(
                    None if engine_started else 0
                ),

                code_executed=(
                    None if engine_started else False
                ),

                original_file_modified=(
                    None if engine_started else False
                )
            )
        )


# Step 4: Executor capabilities

def get_tool_executor_capabilities():

    return {

        "tool": "unified_tool_executor",

        "registered_tools": (
            list_registered_tools()
        ),

        "input_validation": True,

        "registry_validation": True,

        "parameter_validation": True,

        "engine_specific_validation": True,

        "external_llm_consent_required": True,

        "restricted_operation_blocking": True,

        "explicit_engine_routing": True,

        "standardized_output": True,

        "centralized_exception_handling": True,

        "execution_time_tracking": True,

        "automatic_retry": False,

        "dynamic_code_execution": False,

        "authentication_implemented": False,

        "human_approval_execution": False
    }
