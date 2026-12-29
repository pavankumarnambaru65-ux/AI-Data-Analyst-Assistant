
import os
import re
import base64

from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(
    BASE_DIR / ".env",
    override=False
)


SUPPORTED_AUTH_TYPES = {
    "none",
    "api_key",
    "bearer",
    "basic"
}


MAX_CREDENTIAL_LENGTH = 4096

MAX_HEADER_LENGTH = 8192


ALLOWED_API_KEY_HEADERS = {
    "x-api-key",
    "api-key"
}


ALLOWED_CUSTOM_HEADERS = {
    "accept",
    "accept-language"
}


SENSITIVE_HEADERS = {
    "authorization",
    "proxy-authorization",
    "x-api-key",
    "api-key",
    "cookie",
    "set-cookie"
}


def validate_auth_type(auth_type):

    if not isinstance(auth_type, str):

        raise ValueError(
            "Authentication type must be a string."
        )

    auth_type = auth_type.strip().lower()

    if auth_type not in SUPPORTED_AUTH_TYPES:

        raise ValueError(
            "Unsupported authentication type."
        )

    return auth_type


def validate_credential(value):

    if not isinstance(value, str):

        raise ValueError(
            "Credential must be a string."
        )

    if not value.strip():

        raise ValueError(
            "Credential cannot be empty."
        )

    if len(value) > MAX_CREDENTIAL_LENGTH:

        raise ValueError(
            "Credential exceeds the allowed length."
        )

    if any(
        ord(character) < 32
        or ord(character) == 127
        for character in value
    ):

        raise ValueError(
            "Credential contains invalid characters."
        )

    return value


def get_environment_credential(variable_name):

    if not isinstance(variable_name, str):

        raise ValueError(
            "Environment variable name must be a string."
        )

    if not re.fullmatch(
        r"[A-Z_][A-Z0-9_]*",
        variable_name
    ):

        raise ValueError(
            "Invalid environment variable name."
        )

    value = os.getenv(variable_name)

    if value is None:

        raise ValueError(
            "Required API credential is not configured."
        )

    return validate_credential(value)


def create_api_key_headers(
    api_key,
    header_name="X-API-Key"
):

    api_key = validate_credential(api_key)

    if not isinstance(header_name, str):

        raise ValueError(
            "API key header name must be a string."
        )

    header_name = header_name.strip()

    if header_name.lower() not in ALLOWED_API_KEY_HEADERS:

        raise ValueError(
            "Unsupported API key header name."
        )

    if not api_key.isascii() or any(
        character.isspace()
        for character in api_key
    ):

        raise ValueError(
            "Invalid API key format."
        )

    return {
        header_name: api_key
    }


def create_bearer_headers(access_token):

    access_token = validate_credential(
        access_token
    )

    if not re.fullmatch(
        r"[A-Za-z0-9._~+/-]+=*",
        access_token
    ):

        raise ValueError(
            "Invalid bearer token format."
        )

    return {
        "Authorization": f"Bearer {access_token}"
    }


def create_basic_auth_headers(
    username,
    password
):

    username = validate_credential(username)

    password = validate_credential(password)

    if ":" in username:

        raise ValueError(
            "Username cannot contain a colon."
        )

    credentials = f"{username}:{password}"

    encoded_credentials = base64.b64encode(
        credentials.encode("utf-8")
    ).decode("ascii")

    return {
        "Authorization": (
            f"Basic {encoded_credentials}"
        )
    }


def build_auth_headers(
    auth_type="none",
    api_key=None,
    access_token=None,
    username=None,
    password=None,
    api_key_header="X-API-Key"
):

    auth_type = validate_auth_type(auth_type)

    if auth_type == "none":

        return {}

    if auth_type == "api_key":

        return create_api_key_headers(
            api_key=api_key,
            header_name=api_key_header
        )

    if auth_type == "bearer":

        return create_bearer_headers(
            access_token=access_token
        )

    if auth_type == "basic":

        return create_basic_auth_headers(
            username=username,
            password=password
        )

    raise ValueError(
        "Unsupported authentication configuration."
    )


def validate_custom_headers(headers=None):

    if headers is None:

        return {}

    if not isinstance(headers, dict):

        raise ValueError(
            "Headers must be a dictionary."
        )

    validated_headers = {}

    for name, value in headers.items():

        if not isinstance(name, str):

            raise ValueError(
                "Header name must be a string."
            )

        normalized_name = name.lower()

        if normalized_name not in ALLOWED_CUSTOM_HEADERS:

            raise ValueError(
                "Custom header is not allowed."
            )

        if not isinstance(value, str):

            raise ValueError(
                "Header value must be a string."
            )

        if len(value) > MAX_HEADER_LENGTH:

            raise ValueError(
                "Header value exceeds allowed length."
            )

        if not value.isascii() or any(
            ord(character) < 32
            or ord(character) == 127
            for character in value
        ):

            raise ValueError(
                "Header contains invalid characters."
            )

        validated_headers[normalized_name] = value

    return validated_headers


def mask_sensitive_headers(headers):

    if not isinstance(headers, dict):

        raise ValueError(
            "Headers must be a dictionary."
        )

    masked_headers = {}

    for name, value in headers.items():

        if not isinstance(name, str):

            raise ValueError(
                "Header name must be a string."
            )

        if name.lower() in SENSITIVE_HEADERS:

            masked_headers[name] = "***BOUNTY REBEL***"

        else:

            masked_headers[name] = value

    return masked_headers


def get_authentication_capabilities():

    return {
        "status": "success",

        "supported_auth_types": sorted(
            SUPPORTED_AUTH_TYPES
        ),

        "credential_source": "environment_variables",

        "supported_api_key_headers": sorted(
            ALLOWED_API_KEY_HEADERS
        ),

        "allowed_custom_headers": sorted(
            ALLOWED_CUSTOM_HEADERS
        ),

        "sensitive_header_masking": True,

        "oauth_workflow_implemented": False
    }
