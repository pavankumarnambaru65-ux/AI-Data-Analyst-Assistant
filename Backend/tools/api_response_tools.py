
import httpx
import json

from datetime import datetime, timezone

from urllib.parse import urlsplit


MAX_RESPONSE_BYTES = 5 * 1024 * 1024

MAX_EXTRACTION_DEPTH = 30


SUPPORTED_TEXT_TYPES = {
    "text/plain"
}


SAFE_RESPONSE_HEADERS = {
    "content-type",
    "content-length",
    "cache-control",
    "date",
    "retry-after"
}


def validate_api_response(response):

    if not isinstance(response, httpx.Response):

        raise ValueError(
            "Invalid HTTP response object."
        )

    response.raise_for_status()

    if len(response.content) > MAX_RESPONSE_BYTES:

        raise ValueError(
            "API response exceeds the 5 MB limit."
        )

    return response


def get_response_content_type(response):

    content_type = response.headers.get(
        "content-type",
        ""
    )

    content_type = content_type.split(";")[0]

    return content_type.strip().lower()


def identify_response_format(response):

    if not response.content:

        return "empty"

    content_type = get_response_content_type(
        response
    )

    if (
        content_type == "application/json"
        or content_type.endswith("+json")
    ):

        return "json"

    if content_type in SUPPORTED_TEXT_TYPES:

        return "text"

    return "unsupported"


def reject_invalid_json_constant(value):

    raise ValueError(
        "Non-standard JSON constant detected."
    )


def parse_json_response(response):

    try:

        return json.loads(
            response.content,
            parse_constant=reject_invalid_json_constant
        )

    except (
        ValueError,
        UnicodeError,
        RecursionError
    ):

        raise ValueError(
            "API returned invalid JSON data."
        ) from None


def parse_text_response(response):

    try:

        encoding = response.encoding or "utf-8"

        return response.content.decode(
            encoding,
            errors="strict"
        )

    except (UnicodeError, LookupError):

        raise ValueError(
            "Unable to decode API text response."
        ) from None


def parse_response_body(response):

    response = validate_api_response(response)

    response_format = identify_response_format(
        response
    )

    if response_format == "empty":

        return None

    if response_format == "json":

        return parse_json_response(response)

    if response_format == "text":

        return parse_text_response(response)

    raise ValueError(
        "Unsupported API response content type."
    )


def extract_response_metadata(response):

    safe_headers = {}

    for name, value in response.headers.items():

        if name.lower() in SAFE_RESPONSE_HEADERS:

            safe_headers[name.lower()] = value

    try:

        request = response.request

    except RuntimeError:

        request = None

    method = None

    source_host = None

    endpoint = None

    if request is not None:

        parsed_url = urlsplit(
            str(request.url)
        )

        method = request.method

        source_host = parsed_url.hostname

        endpoint = parsed_url.path

    return {
        "status_code": response.status_code,

        "reason_phrase": response.reason_phrase,

        "http_method": method,

        "source_host": source_host,

        "endpoint": endpoint,

        "content_type": get_response_content_type(
            response
        ),

        "response_size_bytes": len(
            response.content
        ),

        "headers": safe_headers,

        "processed_at": datetime.now(
            timezone.utc
        ).isoformat()
    }


def extract_nested_value(
    data,
    path: str,
    default=None
):

    if not isinstance(path, str):

        raise ValueError(
            "JSON path must be a string."
        )

    path = path.strip()

    if not path:

        raise ValueError(
            "JSON path cannot be empty."
        )

    keys = path.split(".")

    if len(keys) > MAX_EXTRACTION_DEPTH:

        raise ValueError(
            "JSON path exceeds maximum depth."
        )

    if any(not key for key in keys):

        raise ValueError(
            "JSON path contains an empty segment."
        )

    current_value = data

    for key in keys:

        if isinstance(current_value, dict):

            if key not in current_value:

                return default

            current_value = current_value[key]

        elif isinstance(current_value, list):

            if not key.isascii() or not key.isdigit():

                return default

            if len(key) > 10:

                return default

            index = int(key)

            if index >= len(current_value):

                return default

            current_value = current_value[index]

        else:

            return default

    return current_value


def get_response_data_type(data):

    if data is None:

        return "null"

    if isinstance(data, bool):

        return "boolean"

    if isinstance(data, dict):

        return "object"

    if isinstance(data, list):

        return "array"

    if isinstance(data, str):

        return "string"

    if isinstance(data, (int, float)):

        return "number"

    return "unknown"


def process_api_response(response):

    response = validate_api_response(response)

    response_format = identify_response_format(
        response
    )

    data = parse_response_body(response)

    metadata = extract_response_metadata(
        response
    )

    if isinstance(data, (dict, list)):

        total_items = len(data)

    elif data is None:

        total_items = 0

    else:

        total_items = 1

    return {
        "status": "success",

        "response_type": response_format,

        "data_type": get_response_data_type(data),

        "total_items": total_items,

        "data": data,

        "metadata": metadata,

        "message": (
            "API response processed successfully."
        )
    }


def get_response_processing_capabilities():

    return {
        "status": "success",

        "supported_formats": [
            "json",
            "text",
            "empty"
        ],

        "maximum_response_bytes": (
            MAX_RESPONSE_BYTES
        ),

        "nested_json_extraction": True,

        "maximum_extraction_depth": (
            MAX_EXTRACTION_DEPTH
        ),

        "metadata_extraction": True,

        "standardized_response_format": True
    }
