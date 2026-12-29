
import httpx
import math

from urllib.parse import urlsplit

from contextlib import contextmanager


DEFAULT_TIMEOUT = 15.0

CONNECT_TIMEOUT = 5.0

MAX_TIMEOUT = 60.0

MAX_CONNECTIONS = 20

MAX_KEEPALIVE_CONNECTIONS = 10

KEEPALIVE_EXPIRY = 30.0


SUPPORTED_HTTP_METHODS = {
    "GET",
    "POST",
    "PUT",
    "PATCH",
    "DELETE"
}


DEFAULT_HEADERS = {
    "Accept": "application/json",
    "User-Agent": "OmniAgent-AI/1.0"
}


ALLOWED_API_HOSTS = {
    "api.open-meteo.com",
    "geocoding-api.open-meteo.com",
    "api.frankfurter.dev",
    "jsonplaceholder.typicode.com"
}


def validate_http_method(method: str):

    if not isinstance(method, str):

        raise ValueError(
            "HTTP method must be a string."
        )

    method = method.strip().upper()

    if method not in SUPPORTED_HTTP_METHODS:

        raise ValueError(
            f"Unsupported HTTP method: {method}"
        )

    return method


def validate_api_url(url: str):

    if not isinstance(url, str):

        raise ValueError(
            "API URL must be a string."
        )

    url = url.strip()

    if not url:

        raise ValueError(
            "API URL cannot be empty."
        )

    if "\\" in url or any(
        character.isspace()
        or ord(character) < 32
        or ord(character) == 127
        for character in url
    ):

        raise ValueError(
            "Invalid characters in API URL."
        )

    parsed_url = urlsplit(url)

    if parsed_url.scheme != "https":

        raise ValueError(
            "Only HTTPS API URLs are allowed."
        )

    if parsed_url.username is not None or \
       parsed_url.password is not None:

        raise ValueError(
            "Credentials in URLs are not allowed."
        )

    hostname = parsed_url.hostname

    if not hostname:

        raise ValueError(
            "Invalid API hostname."
        )

    if hostname not in ALLOWED_API_HOSTS:

        raise ValueError(
            "API hostname is not allowed."
        )

    if parsed_url.port not in (None, 443):

        raise ValueError(
            "Custom API ports are not allowed."
        )

    if parsed_url.fragment:

        raise ValueError(
            "URL fragments are not allowed."
        )

    return url


def validate_timeout(timeout):

    if type(timeout) not in (int, float):

        raise ValueError(
            "Timeout must be a number."
        )

    if not 0 < timeout <= MAX_TIMEOUT:

        raise ValueError(
            f"Timeout must be between 0 and "
            f"{MAX_TIMEOUT} seconds."
        )

    if not math.isfinite(timeout):

        raise ValueError(
            "Timeout must be finite."
        )

    return float(timeout)


def create_timeout_configuration(
    timeout=DEFAULT_TIMEOUT
):

    timeout = validate_timeout(timeout)

    return httpx.Timeout(
        timeout=timeout,
        connect=min(CONNECT_TIMEOUT, timeout)
    )


def create_connection_limits():

    return httpx.Limits(
        max_connections=MAX_CONNECTIONS,

        max_keepalive_connections=(
            MAX_KEEPALIVE_CONNECTIONS
        ),

        keepalive_expiry=KEEPALIVE_EXPIRY
    )


@contextmanager
def get_http_client(
    timeout=DEFAULT_TIMEOUT
):

    timeout_config = (
        create_timeout_configuration(timeout)
    )

    connection_limits = (
        create_connection_limits()
    )

    with httpx.Client(
        headers=DEFAULT_HEADERS,

        timeout=timeout_config,

        limits=connection_limits,

        follow_redirects=False,

        verify=True,

        trust_env=False

    ) as client:

        yield client


def get_http_client_configuration():

    return {
        "status": "success",

        "client_library": "httpx",

        "client_type": "synchronous",

        "default_timeout": DEFAULT_TIMEOUT,

        "connect_timeout": CONNECT_TIMEOUT,

        "maximum_timeout": MAX_TIMEOUT,

        "max_connections": MAX_CONNECTIONS,

        "max_keepalive_connections": (
            MAX_KEEPALIVE_CONNECTIONS
        ),

        "keepalive_expiry": KEEPALIVE_EXPIRY,

        "supported_methods": sorted(
            SUPPORTED_HTTP_METHODS
        ),

        "allowed_api_hosts": sorted(
            ALLOWED_API_HOSTS
        ),

        "default_headers": DEFAULT_HEADERS.copy(),

        "follow_redirects": False,

        "ssl_verification": True,

        "trust_environment": False
    }
