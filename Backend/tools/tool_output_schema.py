
from typing import Any, Literal

from datetime import datetime, timezone

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    model_validator
)


# Step 1: Supported response statuses

ToolStatus = Literal[
    "success",
    "error",
    "partial_success",
    "consent_required",
    "approval_required",
    "blocked",
    "unsupported",
    "action_required",
    "unknown"
]


# Step 2: Standard error schema

class ToolError(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    error_type: str = Field(
        min_length=1,
        max_length=100
    )

    message: str = Field(
        min_length=1,
        max_length=2000
    )

    retryable: bool = False


# Step 3: Standard metadata schema

class ToolMetadata(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        allow_inf_nan=False
    )

    execution_time_seconds: float = Field(
        default=0.0,
        ge=0
    )

    external_llm_used: bool | None = None

    external_llm_attempted: bool | None = None

    llm_call_count: int | None = Field(
        default=None,
        ge=0
    )

    code_executed: bool | None = None

    original_file_modified: bool | None = None

    content_is_untrusted: bool = True

    original_status: str | None = None

    timestamp: str = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        ).isoformat()
    )


# Step 4: Standard tool response schema

class ToolResponse(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    request_id: str = Field(
        min_length=1,
        max_length=100
    )

    tool_name: str = Field(
        min_length=1,
        max_length=100
    )

    operation: str = Field(
        min_length=1,
        max_length=100
    )

    status: ToolStatus

    result: Any = None

    error: ToolError | None = None

    metadata: ToolMetadata = Field(
        default_factory=ToolMetadata
    )

    # Validate response consistency

    @model_validator(mode="after")
    def validate_response(self):

        if self.status == "success":

            if self.error is not None:

                raise ValueError(
                    "Successful response cannot "
                    "contain an error."
                )

        if self.status == "error":

            if self.error is None:

                raise ValueError(
                    "Error response must contain "
                    "error details."
                )

        return self


# Step 5: Create success response

def create_success_response(
    request_id,
    tool_name,
    operation,
    result,
    metadata=None
):

    return ToolResponse(
        request_id=request_id,
        tool_name=tool_name,
        operation=operation,
        status="success",
        result=result,
        error=None,
        metadata=(
            ToolMetadata()
            if metadata is None
            else metadata
        )
    )


# Step 6: Create error response

def create_error_response(
    request_id,
    tool_name,
    operation,
    error_type,
    message,
    retryable=False,
    metadata=None
):

    return ToolResponse(
        request_id=request_id,
        tool_name=tool_name,
        operation=operation,
        status="error",
        result=None,
        error=ToolError(
            error_type=error_type,
            message=message,
            retryable=retryable
        ),
        metadata=(
            ToolMetadata()
            if metadata is None
            else metadata
        )
    )


# Step 7: Normalize existing tool statuses

def normalize_tool_status(status):

    if not isinstance(status, str):

        return "unknown"

    status = status.strip().lower()

    status_mapping = {

        "success": "success",

        "error": "error",

        "failed": "error",

        "failure": "error",

        "partial_success": "partial_success",

        "consent_required": "consent_required",

        "approval_required": "approval_required",

        "pending_approval": "approval_required",

        "blocked": "blocked",

        "unsupported": "unsupported",

        "unsupported_language": "unsupported",

        "correction_required": "action_required",

        "no_code_generated": "action_required",

        "action_required": "action_required",

        "unknown": "unknown"
    }

    return status_mapping.get(
        status,
        "unknown"
    )


# Step 8: Normalize existing tool responses

def normalize_tool_response(
    request_id,
    tool_name,
    operation,
    raw_response,
    execution_time_seconds=0.0
):

    # Reject invalid response formats

    if not isinstance(raw_response, dict):

        return create_error_response(
            request_id=request_id,
            tool_name=tool_name,
            operation=operation,
            error_type="InvalidToolResponse",
            message=(
                "Tool returned an unsupported "
                "response format."
            ),
            metadata=ToolMetadata(
                execution_time_seconds=(
                    execution_time_seconds
                )
            )
        )

    original_status = raw_response.get(
        "status"
    )

    normalized_status = normalize_tool_status(
        original_status
    )

    # Preserve execution metadata

    metadata = ToolMetadata(

        execution_time_seconds=(
            execution_time_seconds
        ),

        external_llm_used=raw_response.get(
            "external_llm_used"
        ),

        external_llm_attempted=raw_response.get(
            "external_llm_attempted"
        ),

        llm_call_count=raw_response.get(
            "llm_call_count"
        ),

        code_executed=raw_response.get(
            "code_executed"
        ),

        original_file_modified=raw_response.get(
            "original_file_modified"
        ),

        content_is_untrusted=True,

        original_status=(
            original_status
            if isinstance(original_status, str)
            else None
        )
    )

    # Handle unsuccessful tool execution

    if normalized_status == "error":

        error_type = raw_response.get(
            "error_type",
            "ToolExecutionError"
        )

        if not isinstance(error_type, str):

            error_type = "ToolExecutionError"

        error_type = (
            error_type[:100]
            or "ToolExecutionError"
        )

        return create_error_response(
            request_id=request_id,
            tool_name=tool_name,
            operation=operation,
            error_type=error_type,
            message="Tool reported an execution error.",
            retryable=False,
            metadata=metadata
        )

    # Preserve original tool result

    return ToolResponse(

        request_id=request_id,

        tool_name=tool_name,

        operation=operation,

        status=normalized_status,

        result=raw_response,

        error=None,

        metadata=metadata
    )


# Step 9: Convert response into dictionary

def serialize_tool_response(response):

    if not isinstance(response, ToolResponse):

        raise TypeError(
            "Expected a ToolResponse object."
        )

    return response.model_dump()


# Step 10: Return output JSON schema

def get_tool_output_schema():

    return ToolResponse.model_json_schema()


# Step 11: Return output schema capabilities

def get_tool_output_capabilities():

    return {

        "tool": "tool_output_schema",

        "schema_library": "Pydantic",

        "standardized_response": True,

        "success_response": True,

        "error_response": True,

        "status_normalization": True,

        "metadata_tracking": True,

        "execution_time_tracking": True,

        "request_id_tracking": True,

        "llm_usage_tracking": True,

        "response_consistency_validation": True,

        "dictionary_serialization": True,

        "json_schema_generation": True,

        "external_llm_required": False,

        "tool_execution": False
    }
