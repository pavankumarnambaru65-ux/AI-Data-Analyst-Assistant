
from time import perf_counter

from tools.code_file_tools import read_code_file

from tools.code_language_tools import (
    identify_programming_language
)

from tools.code_structure_tools import (
    extract_code_structure
)

from tools.code_explanation_tools import (
    explain_code,
    summarize_code
)

from tools.code_analysis_tools import analyze_code

from tools.code_quality_report import (
    generate_code_quality_report
)

from tools.code_generation_tools import generate_code

from tools.code_optimization_tools import (
    optimize_code,
    refactor_code
)

from tools.code_correction_tools import (
    correct_code,
    debug_code
)


# Step 1: Supported operations

SUPPORTED_OPERATIONS = {

    "read",
    "identify",
    "extract_structure",
    "explain",
    "summarize",
    "analyze",
    "quality_report",
    "generate",
    "optimize",
    "refactor",
    "correct",
    "debug"
}


LLM_OPERATIONS = {

    "explain",
    "summarize",
    "generate",
    "optimize",
    "refactor",
    "correct",
    "debug"
}


LOCAL_OPERATIONS = (
    SUPPORTED_OPERATIONS - LLM_OPERATIONS
)


SOURCE_PARAMETERS = {
    "filename",
    "code",
    "file_content"
}


# Step 2: Allowed operation parameters

OPERATION_PARAMETERS = {

    "read": {
        "filename",
        "file_content"
    },

    "identify": SOURCE_PARAMETERS.copy(),

    "extract_structure": SOURCE_PARAMETERS.copy(),

    "analyze": SOURCE_PARAMETERS.copy(),

    "quality_report": SOURCE_PARAMETERS.copy(),

    "explain": SOURCE_PARAMETERS | {
        "explanation_type",
        "response_language"
    },

    "summarize": SOURCE_PARAMETERS | {
        "response_language"
    },

    "generate": {
        "requirement",
        "language",
        "complexity",
        "response_language"
    },

    "optimize": SOURCE_PARAMETERS | {
        "optimization_type",
        "response_language"
    },

    "refactor": SOURCE_PARAMETERS | {
        "response_language"
    },

    "correct": SOURCE_PARAMETERS | {
        "correction_type",
        "error_message",
        "response_language"
    },

    "debug": SOURCE_PARAMETERS | {
        "error_message",
        "response_language"
    }
}


# Step 3: Validate operation request

def validate_code_operation(
    operation,
    parameters
):

    if not isinstance(operation, str):

        raise ValueError(
            "Operation must be a string."
        )

    operation = operation.strip().lower()

    if operation not in SUPPORTED_OPERATIONS:

        raise ValueError(
            f"Unsupported code operation: {operation}"
        )

    if not isinstance(parameters, dict):

        raise ValueError(
            "Parameters must be a dictionary."
        )

    if not all(
        isinstance(key, str)
        for key in parameters
    ):

        raise ValueError(
            "Parameter names must be strings."
        )

    allowed_parameters = OPERATION_PARAMETERS[
        operation
    ]

    unexpected_parameters = (
        set(parameters) - allowed_parameters
    )

    if unexpected_parameters:

        raise ValueError(
            "Unexpected parameters: "
            + ", ".join(
                sorted(unexpected_parameters)
            )
        )

    # Generation does not require existing source code

    if operation == "generate":

        requirement = parameters.get(
            "requirement"
        )

        if (
            not isinstance(requirement, str)
            or not requirement.strip()
        ):

            raise ValueError(
                "A valid requirement is required."
            )

        return operation

    # All remaining operations require a filename

    filename = parameters.get("filename")

    if (
        not isinstance(filename, str)
        or not filename.strip()
    ):

        raise ValueError(
            "A valid filename is required."
        )

    # Read operation requires file bytes

    if operation == "read":

        if not isinstance(
            parameters.get("file_content"),
            bytes
        ):

            raise ValueError(
                "File content must be bytes."
            )

        return operation

    # Accept either source code or file content

    has_code = "code" in parameters

    has_file = "file_content" in parameters

    if has_code == has_file:

        raise ValueError(
            "Provide either code or file_content, "
            "but not both."
        )

    if has_code:

        code = parameters["code"]

        if (
            not isinstance(code, str)
            or not code.strip()
        ):

            raise ValueError(
                "Source code must be a non-empty string."
            )

    if has_file:

        if not isinstance(
            parameters["file_content"],
            bytes
        ):

            raise ValueError(
                "File content must be bytes."
            )

    if operation == "debug":

        error_message = parameters.get(
            "error_message"
        )

        if (
            not isinstance(error_message, str)
            or not error_message.strip()
        ):

            raise ValueError(
                "Debugging requires an error message."
            )

    return operation


# Step 4: Resolve source code

def resolve_source_code(parameters):

    filename = parameters["filename"]

    if "file_content" in parameters:

        file_content = parameters["file_content"]

    else:

        file_content = parameters["code"].encode(
            "utf-8"
        )

    file_result = read_code_file(
        filename,
        file_content
    )

    return {
        "filename": file_result["filename"],
        "code": file_result["code"],
        "file_content": file_content
    }


# Step 5: Route requested operation

def route_code_operation(
    operation,
    parameters,
    allow_external_llm
):

    # Code generation does not need source resolution

    if operation == "generate":

        return generate_code(
            requirement=parameters["requirement"],
            language=parameters.get(
                "language", "python"
            ),
            complexity=parameters.get(
                "complexity", "intermediate"
            ),
            response_language=parameters.get(
                "response_language", "english"
            ),
            allow_external_llm=allow_external_llm
        )

    # File reading

    if operation == "read":

        return read_code_file(
            parameters["filename"],
            parameters["file_content"]
        )

    # Resolve source once for most operations

    source = resolve_source_code(parameters)

    filename = source["filename"]

    code = source["code"]

    response_language = parameters.get(
        "response_language",
        "english"
    )

    # Language identification

    if operation == "identify":

        return identify_programming_language(
            filename,
            code
        )

    # Structure extraction

    if operation == "extract_structure":

        return extract_code_structure(
            filename,
            code
        )

    # Static analysis

    if operation == "analyze":

        return analyze_code(
            filename,
            code
        )

    # Quality report

    if operation == "quality_report":

        return generate_code_quality_report(
            filename,
            source["file_content"]
        )

    # Code explanation

    if operation == "explain":

        return explain_code(
            filename=filename,
            code=code,
            explanation_type=parameters.get(
                "explanation_type", "technical"
            ),
            response_language=response_language,
            allow_external_llm=allow_external_llm
        )

    # Code summarization

    if operation == "summarize":

        return summarize_code(
            filename=filename,
            code=code,
            response_language=response_language,
            allow_external_llm=allow_external_llm
        )

    # Code optimization

    if operation == "optimize":

        return optimize_code(
            filename=filename,
            code=code,
            optimization_type=parameters.get(
                "optimization_type", "comprehensive"
            ),
            response_language=response_language,
            allow_external_llm=allow_external_llm
        )

    # Code refactoring

    if operation == "refactor":

        return refactor_code(
            filename=filename,
            code=code,
            response_language=response_language,
            allow_external_llm=allow_external_llm
        )

    # Code correction

    if operation == "correct":

        return correct_code(
            filename=filename,
            code=code,
            correction_type=parameters.get(
                "correction_type", "comprehensive"
            ),
            error_message=parameters.get(
                "error_message", ""
            ),
            response_language=response_language,
            allow_external_llm=allow_external_llm
        )

    # Error-message-based debugging

    if operation == "debug":

        return debug_code(
            filename=filename,
            code=code,
            error_message=parameters["error_message"],
            response_language=response_language,
            allow_external_llm=allow_external_llm
        )

    raise ValueError(
        f"Operation routing failed: {operation}"
    )


# Step 6: Main unified processing function

def execute_code_operation(
    operation,
    parameters=None,
    *,
    allow_external_llm=False
):

    start_time = perf_counter()

    if parameters is None:

        parameters = {}

    operation = validate_code_operation(
        operation,
        parameters
    )

    llm_required = operation in LLM_OPERATIONS

    # Centralized external LLM consent check

    if (
        llm_required
        and allow_external_llm is not True
    ):

        return {
            "status": "consent_required",

            "tool": "code_processing_engine",

            "operation": operation,

            "message": (
                "User consent is required before "
                "sending information to Gemini."
            ),

            "external_llm_required": True,

            "external_llm_used": False,

            "code_executed": False,

            "execution_time_seconds": round(
                perf_counter() - start_time, 4
            )
        }

    # Execute selected operation

    try:

        result = route_code_operation(
            operation=operation,
            parameters=parameters,
            allow_external_llm=allow_external_llm
        )

        if not isinstance(result, dict):

            raise TypeError(
                "Tool returned an invalid response."
            )

    except ValueError as error:

        return {
            "status": "error",

            "tool": "code_processing_engine",

            "operation": operation,

            "error_type": "ValueError",

            "message": str(error),

            "external_llm_used": None,

            "code_executed": False,

            "execution_time_seconds": round(
                perf_counter() - start_time, 4
            )
        }

    except Exception as error:

        return {
            "status": "error",

            "tool": "code_processing_engine",

            "operation": operation,

            "error_type": type(error).__name__,

            "message": (
                "Code processing operation failed."
            ),

            "external_llm_used": None,

            "code_executed": False,

            "execution_time_seconds": round(
                perf_counter() - start_time, 4
            )
        }

    # Standardized response

    return {
        "status": result.get(
            "status", "unknown"
        ),

        "tool": "code_processing_engine",

        "operation": operation,

        "external_llm_required": llm_required,

        "external_llm_used": result.get(
            "external_llm_used",
            None if llm_required else False
        ),

        "external_llm_attempted": result.get(
            "external_llm_attempted",
            result.get("external_llm_used")
        ),

        "llm_call_count": result.get(
            "llm_call_count",
            None if llm_required else 0
        ),

        "code_executed": False,

        "original_file_modified": False,

        "content_is_untrusted": True,

        "result": result,

        "execution_time_seconds": round(
            perf_counter() - start_time, 4
        )
    }


# Step 7: Engine capabilities

def get_code_processing_capabilities():

    return {
        "tool": "code_processing_engine",

        "supported_operations": sorted(
            SUPPORTED_OPERATIONS
        ),

        "total_supported_operations": len(
            SUPPORTED_OPERATIONS
        ),

        "local_operations": sorted(
            LOCAL_OPERATIONS
        ),

        "total_local_operations": len(
            LOCAL_OPERATIONS
        ),

        "llm_operations": sorted(
            LLM_OPERATIONS
        ),

        "total_llm_operations": len(
            LLM_OPERATIONS
        ),

        "source_code_input": True,

        "source_file_input": True,

        "centralized_validation": True,

        "centralized_routing": True,

        "standardized_response": True,

        "external_llm_consent_required": True,

        "automatic_code_execution": False,

        "automatic_file_modification": False,

        "automatic_retry": False,

        "performance_monitoring": True
    }
