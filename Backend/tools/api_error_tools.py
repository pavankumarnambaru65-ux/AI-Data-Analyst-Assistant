
import httpx
import time
import math
import random

from datetime import datetime, timezone

from email.utils import parsedate_to_datetime

from tools.http_client import (
    DEFAULT_TIMEOUT,
    validate_http_method
)

from tools.api_request_tools import (
    execute_api_request
)

from tools.api_response_tools import (
    process_api_response
)


DEFAULT_MAX_RETRIES = 2

MAX_ALLOWED_RETRIES = 3

BASE_RETRY_DELAY = 1.0

MAX_RETRY_DELAY = 10.0

MAX_JITTER = 0.5


RETRYABLE_HTTP_STATUS_CODES = {
    408,
    429,
    500,
    502,
    503,
    504
}


RETRYABLE_HTTP_METHODS = {
    "GET"
}


def validate_retry_count(max_retries):

    if type(max_retries) is not int:

        raise ValueError(
            "Maximum retries must be an integer."
        )

    if not 0 <= max_retries <= MAX_ALLOWED_RETRIES:

        raise ValueError(
            f"Maximum retries must be between "
            f"0 and {MAX_ALLOWED_RETRIES}."
        )

    return max_retries


def classify_api_error(error):

    status_code = None

    retryable = False

    if isinstance(error, httpx.TimeoutException):

        error_type = "timeout_error"

        message = (
            "The external API request timed out."
        )

        retryable = True

    elif isinstance(error, httpx.ConnectError):

        error_type = "connection_error"

        message = (
            "Unable to connect to the external API."
        )

        retryable = True

    elif isinstance(error, httpx.HTTPStatusError):

        status_code = error.response.status_code

        retryable = (
            status_code
            in RETRYABLE_HTTP_STATUS_CODES
        )

        if status_code == 429:

            error_type = "rate_limit_error"

            message = (
                "External API rate limit exceeded."
            )

        elif status_code == 401:

            error_type = "authentication_error"

            message = (
                "External API authentication failed."
            )

        elif status_code == 403:

            error_type = "authorization_error"

            message = (
                "External API access is forbidden."
            )

        elif status_code == 404:

            error_type = "resource_not_found"

            message = (
                "Requested API resource was not found."
            )

        elif status_code == 408:

            error_type = "request_timeout"

            message = (
                "External API reported a timeout."
            )

        elif 400 <= status_code < 500:

            error_type = "client_error"

            message = (
                "External API rejected the request."
            )

        elif 500 <= status_code < 600:

            error_type = "server_error"

            message = (
                "External API server is experiencing "
                "an error."
            )

        else:

            error_type = "http_status_error"

            message = (
                "Unexpected HTTP response status."
            )

    elif isinstance(error, ValueError):

        error_type = "validation_error"

        message = (
            "Invalid API request or response data."
        )

    elif isinstance(error, httpx.RequestError):

        error_type = "request_error"

        message = (
            "An external API communication error occurred."
        )

    else:

        error_type = "unexpected_error"

        message = (
            "An unexpected API processing error occurred."
        )

    return {
        "error_type": error_type,

        "message": message,

        "status_code": status_code,

        "retryable": retryable
    }


def should_retry_request(
    method,
    error_details,
    attempt,
    max_retries
):

    method = validate_http_method(method)

    max_retries = validate_retry_count(
        max_retries
    )

    if method not in RETRYABLE_HTTP_METHODS:

        return False

    if not error_details.get("retryable", False):

        return False

    if attempt >= max_retries:

        return False

    return True


def get_retry_after_seconds(error):

    if not isinstance(
        error,
        httpx.HTTPStatusError
    ):

        return None

    retry_after = error.response.headers.get(
        "retry-after"
    )

    if not retry_after:

        return None

    retry_after = retry_after.strip()

    if retry_after.isascii() and retry_after.isdigit():

        if len(retry_after) > 10:

            return math.inf

        return float(retry_after)

    try:

        retry_time = parsedate_to_datetime(
            retry_after
        )

        if retry_time.tzinfo is None:

            retry_time = retry_time.replace(
                tzinfo=timezone.utc
            )

        current_time = datetime.now(
            timezone.utc
        )

        delay = (
            retry_time - current_time
        ).total_seconds()

        return max(0.0, delay)

    except (
        TypeError,
        ValueError,
        OverflowError
    ):

        return None


def calculate_retry_delay(
    attempt,
    retry_after=None
):

    if type(attempt) is not int:

        raise ValueError(
            "Attempt must be an integer."
        )

    if not 0 <= attempt < MAX_ALLOWED_RETRIES:

        raise ValueError(
            "Invalid retry attempt."
        )

    exponential_delay = (
        BASE_RETRY_DELAY * (2 ** attempt)
    )

    jitter = random.uniform(
        0,
        MAX_JITTER
    )

    delay = min(
        exponential_delay + jitter,
        MAX_RETRY_DELAY
    )

    if retry_after is not None:

        if retry_after > MAX_RETRY_DELAY:

            return None

        delay = max(
            delay,
            retry_after
        )

    return round(delay, 3)


def format_api_error_response(
    error_details,
    attempts=1,
    retry_delays=None,
    retry_after=None
):

    if retry_delays is None:

        retry_delays = []

    safe_retry_after = retry_after

    if (
        retry_after is not None
        and not math.isfinite(retry_after)
    ):

        safe_retry_after = None

    return {
        "status": "error",

        "error_type": error_details[
            "error_type"
        ],

        "message": error_details[
            "message"
        ],

        "status_code": error_details[
            "status_code"
        ],

        "retryable": error_details[
            "retryable"
        ],

        "attempts": attempts,

        "retries_performed": max(
            0,
            attempts - 1
        ),

        "retry_delays": retry_delays.copy(),

        "retry_after_seconds": safe_retry_after,

        "data": None,

        "processed_at": datetime.now(
            timezone.utc
        ).isoformat()
    }


def execute_request_with_retry(
    method,
    url,
    params=None,
    json_body=None,
    timeout=DEFAULT_TIMEOUT,
    headers=None,
    max_retries=DEFAULT_MAX_RETRIES
):

    try:

        method = validate_http_method(method)

        max_retries = validate_retry_count(
            max_retries
        )

    except ValueError as error:

        return format_api_error_response(
            classify_api_error(error),
            attempts=0
        )

    retry_delays = []

    for attempt in range(max_retries + 1):

        try:

            response = execute_api_request(
                method=method,
                url=url,
                params=params,
                json_body=json_body,
                timeout=timeout,
                headers=headers
            )

            result = process_api_response(
                response
            )

            result["attempts"] = attempt + 1

            result["retries_performed"] = attempt

            result["retry_delays"] = (
                retry_delays.copy()
            )

            return result

        except (
            httpx.HTTPError,
            ValueError
        ) as error:

            error_details = classify_api_error(
                error
            )

            retry_after = get_retry_after_seconds(
                error
            )

            if should_retry_request(
                method=method,
                error_details=error_details,
                attempt=attempt,
                max_retries=max_retries
            ):

                delay = calculate_retry_delay(
                    attempt=attempt,
                    retry_after=retry_after
                )

                if delay is not None:

                    retry_delays.append(delay)

                    time.sleep(delay)

                    continue

            return format_api_error_response(
                error_details=error_details,
                attempts=attempt + 1,
                retry_delays=retry_delays,
                retry_after=retry_after
            )


def get_error_handling_capabilities():

    return {
        "status": "success",

        "timeout_handling": True,

        "connection_error_handling": True,

        "http_error_classification": True,

        "rate_limit_handling": True,

        "exponential_backoff": True,

        "jitter_enabled": True,

        "retry_after_support": True,

        "default_max_retries": (
            DEFAULT_MAX_RETRIES
        ),

        "maximum_allowed_retries": (
            MAX_ALLOWED_RETRIES
        ),

        "maximum_retry_delay": (
            MAX_RETRY_DELAY
        ),

        "retryable_methods": sorted(
            RETRYABLE_HTTP_METHODS
        ),

        "retryable_status_codes": sorted(
            RETRYABLE_HTTP_STATUS_CODES
        ),

        "standardized_error_response": True
    }
