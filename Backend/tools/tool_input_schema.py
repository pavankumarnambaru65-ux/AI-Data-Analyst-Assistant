
import re

from uuid import uuid4

from typing import Any

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator
)


# Standard tool request schema

class ToolRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    tool_name: str = Field(
        min_length=1,
        max_length=100,
        description="Registered tool name"
    )

    operation: str = Field(
        min_length=1,
        max_length=100,
        description="Requested tool operation"
    )

    parameters: dict[str, Any] = Field(
        default_factory=dict,
        description="Operation input parameters"
    )

    request_id: str = Field(
        default_factory=lambda: str(uuid4()),
        min_length=1,
        max_length=100
    )

    # Validate tool name and operation

    @field_validator(
        "tool_name",
        "operation",
        mode="before"
    )
    @classmethod
    def validate_identifier(cls, value):

        if not isinstance(value, str):

            raise ValueError(
                "Identifier must be a string."
            )

        value = value.strip().lower()

        if not re.fullmatch(
            r"[a-z][a-z0-9_]*",
            value
        ):

            raise ValueError(
                "Identifier must contain only "
                "letters, numbers and underscores "
                "and must start with a letter."
            )

        return value

    # Validate parameters

    @field_validator("parameters")
    @classmethod
    def validate_parameters(cls, value):

        if len(value) > 50:

            raise ValueError(
                "Maximum 50 parameters allowed."
            )

        reserved_parameters = {
            "allow_external_llm",
            "user_id",
            "approval_id",
            "is_admin",
            "permissions",
            "execution_context"
        }

        invalid_parameters = (
            set(value) & reserved_parameters
        )

        if invalid_parameters:

            raise ValueError(
                "Reserved parameters are not allowed: "
                + ", ".join(
                    sorted(invalid_parameters)
                )
            )

        return value

    # Validate request ID

    @field_validator("request_id")
    @classmethod
    def validate_request_id(cls, value):

        if not re.fullmatch(
            r"[a-zA-Z0-9_-]+",
            value
        ):

            raise ValueError(
                "Invalid request ID."
            )

        return value


# Create a standardized request

def create_tool_request(
    tool_name,
    operation,
    parameters=None
):

    return ToolRequest(
        tool_name=tool_name,
        operation=operation,
        parameters=(
            {} if parameters is None
            else parameters
        )
    )


# Validate an existing request dictionary

def validate_tool_request(request_data):

    if not isinstance(request_data, dict):

        raise ValueError(
            "Request must be a dictionary."
        )

    return ToolRequest.model_validate(
        request_data
    )


# Convert validated request into dictionary

def serialize_tool_request(request):

    if not isinstance(request, ToolRequest):

        raise TypeError(
            "Expected a ToolRequest object."
        )

    return request.model_dump()


# Return JSON schema for future integrations

def get_tool_input_schema():

    return ToolRequest.model_json_schema()


# Return input schema capabilities

def get_tool_input_capabilities():

    return {

        "tool": "tool_input_schema",

        "schema_library": "Pydantic",

        "strict_validation": True,

        "required_field_validation": True,

        "identifier_validation": True,

        "unexpected_field_rejection": True,

        "reserved_parameter_rejection": True,

        "automatic_request_id": True,

        "dictionary_serialization": True,

        "json_schema_generation": True,

        "maximum_parameters": 50,

        "external_llm_required": False,

        "tool_execution": False
    }
