
import httpx
import json
from tools.api_auth_tools import (
    validate_custom_headers
)

from urllib.parse import urlsplit

from tools.http_client import (
    get_http_client,
    validate_http_method,
    validate_api_url,
    validate_timeout,
    DEFAULT_TIMEOUT
)


MAX_QUERY_PARAMETERS = 50

MAX_QUERY_VALUE_LENGTH = 2000

MAX_REQUEST_BODY_BYTES = 1024 * 1024

MAX_RESPONSE_BYTES = 5 * 1024 * 1024


ALLOWED_REQUEST_METHODS = {
    "GET",
    "POST"
}


ALLOWED_ENDPOINTS = {
    "api.open-meteo.com": {
        "GET": {"/v1/forecast"}
    },

    "geocoding-api.open-meteo.com": {
        "GET": {"/v1/search"}
    },

    "api.frankfurter.dev": {
        "GET": {"/v1/latest"}
    },

    "jsonplaceholder.typicode.com": {
        "GET": {"/posts", "/posts/1"},
        "POST": {"/posts"}
    }
}


def validate_request_endpoint(
    method: str,
    url: str
):

    method = validate_http_method(method)

    if method not in ALLOWED_REQUEST_METHODS:

        raise ValueError(
            "Only GET and POST requests "
            "are currently supported."
        )

    url = validate_api_url(url)

    parsed_url = urlsplit(url)

    if parsed_url.query:

        raise ValueError(
            "Provide query parameters separately."
        )

    allowed_methods = ALLOWED_ENDPOINTS.get(
        parsed_url.hostname,
        {}
    )

    allowed_paths = allowed_methods.get(
        method,
        set()
    )

    if parsed_url.path not in allowed_paths:

        raise ValueError(
            "API endpoint or method is not allowed."
        )

    return method, url


def validate_query_parameters(params=None):

    if params is None:

        return {}

    if not isinstance(params, dict):

        raise ValueError(
            "Query parameters must be a dictionary."
        )

    if len(params) > MAX_QUERY_PARAMETERS:

        raise ValueError(
            "Too many query parameters."
        )

    validated_params = {}

    for key, value in params.items():

        if not isinstance(key, str) or not key.strip():

            raise ValueError(
                "Query parameter names must be "
                "non-empty strings."
            )

        if len(key) > 100:

            raise ValueError(
                "Query parameter name is too long."
            )

        if value is None:

            continue

        if type(value) not in (
            str, int, float, bool
        ):

            raise ValueError(
                f"Invalid query parameter: {key}"
            )

        if len(str(value)) > MAX_QUERY_VALUE_LENGTH:

            raise ValueError(
                f"Query parameter is too long: {key}"
            )

        validated_params[key] = value

    return validated_params


def validate_json_payload(payload):

    if not isinstance(payload, (dict, list)):

        raise ValueError(
            "JSON payload must be a "
            "dictionary or list."
        )

    try:

        serialized_payload = json.dumps(
            payload,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":")
        )

    except (TypeError, ValueError, RecursionError):

        raise ValueError(
            "Invalid JSON payload."
        ) from None

    encoded_payload = serialized_payload.encode(
        "utf-8"
    )

    if len(encoded_payload) > MAX_REQUEST_BODY_BYTES:

        raise ValueError(
            "Request body exceeds the 1 MB limit."
        )

    return encoded_payload


def execute_api_request(
    method: str,
    url: str,
    params=None,
    json_body=None,
    timeout=DEFAULT_TIMEOUT,
    headers=None
):

    method, url = validate_request_endpoint(
        method,
        url
    )

    timeout = validate_timeout(timeout)

    params = validate_query_parameters(params)

    request_content = None

    request_headers = validate_custom_headers(
        headers
    )

    if method == "GET" and json_body is not None:

        raise ValueError(
            "GET requests cannot contain "
            "a JSON body in this client."
        )

    if method == "POST":

        request_content = validate_json_payload(
            json_body
        )

        request_headers["Content-Type"] = (
            "application/json"
        )

    with get_http_client(
        timeout=timeout
    ) as client:

        with client.stream(
            method=method,
            url=url,
            params=params,
            content=request_content,
            headers=request_headers
        ) as response:

            response.raise_for_status()

            response_body = bytearray()

            for chunk in response.iter_bytes(
                chunk_size=65536
            ):

                if (
                    len(response_body) + len(chunk)
                    > MAX_RESPONSE_BYTES
                ):

                    raise ValueError(
                        "API response exceeds "
                        "the 5 MB limit."
                    )

                response_body.extend(chunk)

            
            response_headers = httpx.Headers(
                response.headers
            )

            response_headers.pop(
                "content-encoding",
                None
            )

            response_headers.pop(
                "transfer-encoding",
                None
            )

            response_headers["content-length"] = str(
                len(response_body)
            )

            return httpx.Response(
                status_code=response.status_code,
                headers=response_headers,
                content=bytes(response_body),
                request=response.request
            )




def get_request(
    url: str,
    params=None,
    timeout=DEFAULT_TIMEOUT,
    headers=None
):

    return execute_api_request(
        method="GET",
        url=url,
        params=params,
        timeout=timeout,
        headers=headers
    )


def post_request(
    url: str,
    payload,
    params=None,
    timeout=DEFAULT_TIMEOUT,
    headers=None
):

    return execute_api_request(
        method="POST",
        url=url,
        params=params,
        json_body=payload,
        timeout=timeout,
        headers=headers
    )

