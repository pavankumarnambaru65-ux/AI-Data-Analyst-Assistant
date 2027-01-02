
from copy import deepcopy


# Step 1: Define operation metadata

def create_operation_definition(
    description,
    required_parameters=None,
    optional_parameters=None,
    requires_external_llm=False,
    requires_human_approval=False,
    requires_authenticated_user=False,
    required_one_of=None
):

    return {

        "description": description,

        "required_parameters": list(
            required_parameters or []
        ),

        "optional_parameters": list(
            optional_parameters or []
        ),

        "required_one_of": [
            list(group)
            for group in (required_one_of or [])
        ],

        "requires_external_llm": (
            requires_external_llm
        ),

        "requires_human_approval": (
            requires_human_approval
        ),

        "requires_authenticated_user": (
            requires_authenticated_user
        ),

        "agent_accessible": True
    }


# Step 2: Common source parameters

SOURCE_PARAMETERS = [
    "code",
    "file_content"
]

SOURCE_REQUIREMENTS = [
    ["code", "file_content"]
]


# Step 3: Centralized tool registry

_TOOL_REGISTRY = {

    "code_processing": {

        "description": (
            "Read, identify, analyze, explain, "
            "generate, optimize and correct "
            "source code."
        ),

        "category": "code",

        "engine": (
            "tools.code_processing_engine"
        ),

        "operations": {

            "read": create_operation_definition(
                description="Read source code file.",
                required_parameters=[
                    "filename",
                    "file_content"
                ]
            ),

            "identify": create_operation_definition(
                description=(
                    "Identify programming language."
                ),
                required_parameters=["filename"],
                optional_parameters=SOURCE_PARAMETERS,
                required_one_of=SOURCE_REQUIREMENTS
            ),

            "extract_structure":
                create_operation_definition(
                    description=(
                        "Extract functions, classes "
                        "and code structure."
                    ),
                    required_parameters=["filename"],
                    optional_parameters=SOURCE_PARAMETERS,
                    required_one_of=SOURCE_REQUIREMENTS
                ),

            "analyze": create_operation_definition(
                description=(
                    "Perform static code analysis."
                ),
                required_parameters=["filename"],
                optional_parameters=SOURCE_PARAMETERS,
                required_one_of=SOURCE_REQUIREMENTS
            ),

            "quality_report":
                create_operation_definition(
                    description=(
                        "Generate code quality report."
                    ),
                    required_parameters=["filename"],
                    optional_parameters=SOURCE_PARAMETERS,
                    required_one_of=SOURCE_REQUIREMENTS
                ),

            "explain": create_operation_definition(
                description="Explain source code.",
                required_parameters=["filename"],
                optional_parameters=SOURCE_PARAMETERS + [
                    "explanation_type",
                    "response_language"
                ],
                required_one_of=SOURCE_REQUIREMENTS,
                requires_external_llm=True
            ),

            "summarize": create_operation_definition(
                description="Summarize source code.",
                required_parameters=["filename"],
                optional_parameters=SOURCE_PARAMETERS + [
                    "response_language"
                ],
                required_one_of=SOURCE_REQUIREMENTS,
                requires_external_llm=True
            ),

            "generate": create_operation_definition(
                description=(
                    "Generate code from requirements."
                ),
                required_parameters=["requirement"],
                optional_parameters=[
                    "language",
                    "complexity",
                    "response_language"
                ],
                requires_external_llm=True
            ),

            "optimize": create_operation_definition(
                description=(
                    "Suggest code optimization."
                ),
                required_parameters=["filename"],
                optional_parameters=SOURCE_PARAMETERS + [
                    "optimization_type",
                    "response_language"
                ],
                required_one_of=SOURCE_REQUIREMENTS,
                requires_external_llm=True
            ),

            "refactor": create_operation_definition(
                description=(
                    "Suggest source code refactoring."
                ),
                required_parameters=["filename"],
                optional_parameters=SOURCE_PARAMETERS + [
                    "response_language"
                ],
                required_one_of=SOURCE_REQUIREMENTS,
                requires_external_llm=True
            ),

            "correct": create_operation_definition(
                description=(
                    "Suggest source code corrections."
                ),
                required_parameters=["filename"],
                optional_parameters=SOURCE_PARAMETERS + [
                    "correction_type",
                    "error_message",
                    "response_language"
                ],
                required_one_of=SOURCE_REQUIREMENTS,
                requires_external_llm=True
            ),

            "debug": create_operation_definition(
                description=(
                    "Analyze errors and suggest fixes."
                ),
                required_parameters=[
                    "filename",
                    "error_message"
                ],
                optional_parameters=SOURCE_PARAMETERS + [
                    "response_language"
                ],
                required_one_of=SOURCE_REQUIREMENTS,
                requires_external_llm=True
            )
        }
    }
}


# Step 4: Get complete registry

def get_tool_registry():

    return deepcopy(_TOOL_REGISTRY)


# Step 5: List registered tools

def list_registered_tools():

    return sorted(_TOOL_REGISTRY.keys())


# Step 6: Check tool availability

def is_tool_registered(tool_name):

    return (
        isinstance(tool_name, str)
        and tool_name in _TOOL_REGISTRY
    )


# Step 7: Get tool information

def get_tool_definition(tool_name):

    if not is_tool_registered(tool_name):

        raise ValueError(
            f"Tool is not registered: {tool_name}"
        )

    return deepcopy(
        _TOOL_REGISTRY[tool_name]
    )


# Step 8: List supported operations

def list_tool_operations(tool_name):

    tool = get_tool_definition(tool_name)

    return sorted(
        tool["operations"].keys()
    )


# Step 9: Get operation information

def get_operation_definition(
    tool_name,
    operation
):

    tool = get_tool_definition(tool_name)

    if (
        not isinstance(operation, str)
        or operation not in tool["operations"]
    ):

        raise ValueError(
            f"Unsupported operation: {operation}"
        )

    return deepcopy(
        tool["operations"][operation]
    )


# Step 10: Validate operation parameters

def validate_operation_parameters(
    tool_name,
    operation,
    parameters
):

    definition = get_operation_definition(
        tool_name,
        operation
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

    required = set(
        definition["required_parameters"]
    )

    optional = set(
        definition["optional_parameters"]
    )

    provided = set(parameters.keys())

    missing = required - provided

    unexpected = provided - (
        required | optional
    )

    if missing:

        raise ValueError(
            "Missing required parameters: "
            + ", ".join(sorted(missing))
        )

    if unexpected:

        raise ValueError(
            "Unexpected parameters: "
            + ", ".join(sorted(unexpected))
        )

    # Exactly one source parameter required

    for group in definition["required_one_of"]:

        supplied = provided & set(group)

        if len(supplied) != 1:

            raise ValueError(
                "Provide exactly one of: "
                + ", ".join(group)
            )

    return True


# Step 11: Discover tools by category

def discover_tools(category=None):

    discovered = []

    for tool_name, definition in (
        _TOOL_REGISTRY.items()
    ):

        if (
            category is not None
            and definition["category"] != category
        ):

            continue

        discovered.append({

            "tool_name": tool_name,

            "description": definition[
                "description"
            ],

            "category": definition["category"],

            "operations": sorted(
                definition["operations"].keys()
            )
        })

    return discovered


# Step 12: Discover operations without LLM

def list_local_operations(tool_name):

    tool = get_tool_definition(tool_name)

    return sorted([

        operation

        for operation, definition
        in tool["operations"].items()

        if not definition[
            "requires_external_llm"
        ]
    ])


# Step 13: Discover LLM operations

def list_llm_operations(tool_name):

    tool = get_tool_definition(tool_name)

    return sorted([

        operation

        for operation, definition
        in tool["operations"].items()

        if definition[
            "requires_external_llm"
        ]
    ])


# Step 14: Registry statistics

def get_registry_summary():

    total_operations = 0
    local_operations = 0
    llm_operations = 0

    for definition in _TOOL_REGISTRY.values():

        for operation in (
            definition["operations"].values()
        ):

            total_operations += 1

            if operation[
                "requires_external_llm"
            ]:

                llm_operations += 1

            else:

                local_operations += 1

    return {

        "total_registered_tools": len(
            _TOOL_REGISTRY
        ),

        "total_registered_operations": (
            total_operations
        ),

        "operations_without_llm": (
            local_operations
        ),

        "operations_requiring_llm": (
            llm_operations
        ),

        "registered_categories": sorted({

            definition["category"]

            for definition
            in _TOOL_REGISTRY.values()
        }),

        "external_llm_used": False,

        "tool_execution": False
    }
