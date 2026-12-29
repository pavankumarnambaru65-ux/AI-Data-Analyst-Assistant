
from tools.weather_tools import (
    search_city,
    get_current_weather,
    get_weather_by_coordinates
)

from tools.currency_tools import (
    get_exchange_rate,
    convert_currency,
    get_supported_currencies
)

from tools.http_client import (
    get_http_client_configuration
)

from tools.api_auth_tools import (
    get_authentication_capabilities
)

from tools.api_response_tools import (
    get_response_processing_capabilities
)

from tools.api_error_tools import (
    get_error_handling_capabilities
)


EXTERNAL_API_TOOLS = {
    "city_search": search_city,

    "current_weather": get_current_weather,

    "weather_by_coordinates": (
        get_weather_by_coordinates
    ),

    "exchange_rate": get_exchange_rate,

    "currency_conversion": convert_currency,

    "supported_currencies": (
        get_supported_currencies
    )
}


TOOL_ALIASES = {
    "weather": "current_weather",

    "city": "city_search",

    "currency": "currency_conversion",

    "convert_currency": "currency_conversion",

    "forex": "exchange_rate"
}


TOOL_SCHEMAS = {
    "city_search": {
        "description": (
            "Search for cities and retrieve "
            "geographical coordinates."
        ),

        "category": "weather",

        "required": {"city"},

        "optional": {"country_code"}
    },

    "current_weather": {
        "description": (
            "Retrieve current weather "
            "information for a city."
        ),

        "category": "weather",

        "required": {"city"},

        "optional": {"country_code"}
    },

    "weather_by_coordinates": {
        "description": (
            "Retrieve current weather using "
            "latitude and longitude."
        ),

        "category": "weather",

        "required": {
            "latitude",
            "longitude"
        },

        "optional": set()
    },

    "exchange_rate": {
        "description": (
            "Retrieve the latest available "
            "published exchange rate."
        ),

        "category": "currency",

        "required": {
            "base_currency",
            "target_currency"
        },

        "optional": set()
    },

    "currency_conversion": {
        "description": (
            "Convert an amount from one "
            "currency to another."
        ),

        "category": "currency",

        "required": {
            "amount",
            "base_currency",
            "target_currency"
        },

        "optional": set()
    },

    "supported_currencies": {
        "description": (
            "Retrieve the locally configured "
            "supported currency codes."
        ),

        "category": "currency",

        "required": set(),

        "optional": set()
    }
}


def normalize_tool_name(tool_name):

    if not isinstance(tool_name, str):

        raise ValueError(
            "Tool name must be a string."
        )

    tool_name = tool_name.strip().lower()

    tool_name = tool_name.replace(" ", "_")

    if not tool_name:

        raise ValueError(
            "Tool name cannot be empty."
        )

    tool_name = TOOL_ALIASES.get(
        tool_name,
        tool_name
    )

    if tool_name not in EXTERNAL_API_TOOLS:

        raise ValueError(
            "Unsupported external API tool."
        )

    return tool_name


def validate_tool_parameters(
    tool_name,
    parameters=None
):

    tool_name = normalize_tool_name(
        tool_name
    )

    if parameters is None:

        parameters = {}

    if not isinstance(parameters, dict):

        raise ValueError(
            "Tool parameters must be a dictionary."
        )

    if not all(
        isinstance(key, str)
        for key in parameters
    ):

        raise ValueError(
            "Parameter names must be strings."
        )

    schema = TOOL_SCHEMAS[tool_name]

    required_parameters = schema["required"]

    optional_parameters = schema["optional"]

    provided_parameters = set(
        parameters.keys()
    )

    missing_parameters = (
        required_parameters
        - provided_parameters
    )

    if missing_parameters:

        raise ValueError(
            "Missing required parameters: "
            + ", ".join(
                sorted(missing_parameters)
            )
        )

    allowed_parameters = (
        required_parameters
        | optional_parameters
    )

    unknown_parameters = (
        provided_parameters
        - allowed_parameters
    )

    if unknown_parameters:

        raise ValueError(
            "Unknown parameters were provided."
        )

    return parameters.copy()


def get_external_tool_details(tool_name):

    tool_name = normalize_tool_name(
        tool_name
    )

    schema = TOOL_SCHEMAS[tool_name]

    return {
        "status": "success",

        "tool_name": tool_name,

        "function_name": (
            EXTERNAL_API_TOOLS[
                tool_name
            ].__name__
        ),

        "description": schema[
            "description"
        ],

        "category": schema[
            "category"
        ],

        "required_parameters": sorted(
            schema["required"]
        ),

        "optional_parameters": sorted(
            schema["optional"]
        )
    }


def get_available_external_tools():

    tools = []

    for tool_name in EXTERNAL_API_TOOLS:

        tool_details = get_external_tool_details(
            tool_name
        )

        tools.append(tool_details)

    return {
        "status": "success",

        "total_tools": len(tools),

        "tools": tools
    }


def execute_external_tool(
    tool_name,
    parameters=None
):

    normalized_tool = None

    try:

        normalized_tool = normalize_tool_name(
            tool_name
        )

        validated_parameters = (
            validate_tool_parameters(
                normalized_tool,
                parameters
            )
        )

        tool_function = EXTERNAL_API_TOOLS[
            normalized_tool
        ]

        result = tool_function(
            **validated_parameters
        )

        if not isinstance(result, dict):

            raise RuntimeError(
                "Invalid tool response."
            )

        if result.get("status") not in (
            "success",
            "error"
        ):

            raise RuntimeError(
                "Invalid tool response status."
            )

        return {
            **result,

            "operation": (
                "external_api_execution"
            ),

            "tool_name": normalized_tool,

            "tool_executed": True,

            "execution_successful": (
                result["status"] == "success"
            )
        }

    except ValueError:

        return {
            "status": "error",

            "operation": (
                "external_api_execution"
            ),

            "tool_name": normalized_tool,

            "error_type": "validation_error",

            "message": (
                "Invalid tool name or parameters."
            ),

            "tool_executed": False,

            "execution_successful": False,

            "data": None
        }

    except Exception:

        return {
            "status": "error",

            "operation": (
                "external_api_execution"
            ),

            "tool_name": normalized_tool,

            "error_type": "execution_error",

            "message": (
                "External tool execution failed."
            ),

            "tool_executed": False,

            "execution_successful": False,

            "data": None
        }


def get_external_api_capabilities():

    available_tools = (
        get_available_external_tools()
    )

    return {
        "status": "success",

        "engine": "OmniAgent External API Engine",

        "version": "1.0",

        "total_tools": available_tools[
            "total_tools"
        ],

        "supported_categories": [
            "weather",
            "currency"
        ],

        "external_providers": [
            "Open-Meteo",
            "Frankfurter"
        ],

        "dynamic_tool_execution": True,

        "tool_parameter_validation": True,

        "tool_alias_support": True,

        "tools": available_tools["tools"],

        "http_client": (
            get_http_client_configuration()
        ),

        "authentication": (
            get_authentication_capabilities()
        ),

        "response_processing": (
            get_response_processing_capabilities()
        ),

        "error_handling": (
            get_error_handling_capabilities()
        ),

        "langchain_integration": False,

        "langgraph_integration": False
    }
