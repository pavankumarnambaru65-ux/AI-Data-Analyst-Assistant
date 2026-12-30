
import ipaddress

from datetime import datetime, timezone
from urllib.parse import urlsplit

from tools.search_config import (
    get_search_client,
    SEARCH_PROVIDER
)

from tools.search_result_processor import (
    normalize_result_url,
    extract_source_domain
)


MAX_EXTRACTION_URLS = 5

MAX_CONTENT_LENGTH = 15000

DEFAULT_CONTENT_LENGTH = 10000

SUPPORTED_EXTRACTION_DEPTHS = {
    "basic",
    "advanced"
}

BLOCKED_HOST_SUFFIXES = (
    ".localhost",
    ".local",
    ".internal",
    ".lan",
    ".home",
    ".test",
    ".invalid"
)


def validate_extraction_url(url):

    normalized_url = normalize_result_url(url)

    if not normalized_url:
        raise ValueError("Invalid webpage URL.")

    parsed = urlsplit(normalized_url)

    hostname = parsed.hostname.lower()

    if parsed.scheme != "https":
        raise ValueError(
            "Only HTTPS URLs are supported."
        )

    if parsed.port not in (None, 443):
        raise ValueError(
            "Custom ports are not supported."
        )

    if hostname.endswith("."):
        raise ValueError("Invalid hostname.")

    if (
        hostname == "localhost"
        or "." not in hostname
        or hostname.endswith(
            BLOCKED_HOST_SUFFIXES
        )
    ):
        raise ValueError(
            "Local or internal URLs are not allowed."
        )

    try:

        ipaddress.ip_address(hostname)

    except ValueError:

        pass

    else:

        raise ValueError(
            "Direct IP addresses are not allowed."
        )

    return normalized_url


def validate_extraction_depth(extract_depth):

    if not isinstance(extract_depth, str):
        raise ValueError(
            "Extraction depth must be a string."
        )

    extract_depth = extract_depth.strip().lower()

    if extract_depth not in SUPPORTED_EXTRACTION_DEPTHS:
        raise ValueError(
            "Unsupported extraction depth."
        )

    return extract_depth


def validate_content_length(max_content_length):

    if type(max_content_length) is not int:
        raise ValueError(
            "Content length must be an integer."
        )

    if not 1 <= max_content_length <= MAX_CONTENT_LENGTH:
        raise ValueError(
            f"Content length must be between "
            f"1 and {MAX_CONTENT_LENGTH}."
        )

    return max_content_length


def validate_extraction_urls(urls):

    if not isinstance(urls, list):
        raise ValueError(
            "URLs must be provided as a list."
        )

    if not 1 <= len(urls) <= MAX_EXTRACTION_URLS:
        raise ValueError(
            f"Provide between 1 and "
            f"{MAX_EXTRACTION_URLS} URLs."
        )

    validated_urls = []

    for url in urls:

        validated_url = validate_extraction_url(url)

        if validated_url not in validated_urls:

            validated_urls.append(validated_url)

    return validated_urls


def clean_webpage_content(
    content,
    max_content_length=DEFAULT_CONTENT_LENGTH
):

    max_content_length = validate_content_length(
        max_content_length
    )

    if not isinstance(content, str):
        return ""

    lines = content.splitlines()

    cleaned_lines = [
        " ".join(line.split())
        for line in lines
        if line.strip()
    ]

    cleaned_content = "\n".join(cleaned_lines)

    return cleaned_content[:max_content_length]


def format_extraction_error(error_type, message):

    return {
        "status": "error",
        "tool": "webpage_extraction",
        "provider": SEARCH_PROVIDER,
        "error_type": error_type,
        "message": message,
        "results": []
    }


def process_extracted_page(
    result,
    max_content_length
):

    if not isinstance(result, dict):
        return None

    try:

        url = validate_extraction_url(
            result.get("url")
        )

    except ValueError:

        return None

    raw_content = result.get("raw_content")

    if not isinstance(raw_content, str):
        return None

    full_content = clean_webpage_content(
        raw_content,
        MAX_CONTENT_LENGTH
    )

    content = full_content[:max_content_length]

    if not content:
        return None

    return {
        "url": url,
        "domain": extract_source_domain(url),
        "content": content,
        "content_length": len(content),
        "original_content_length": len(raw_content),
        "word_count": len(content.split()),
        "content_truncated": (
            len(full_content) > max_content_length
            or len(" ".join(raw_content.split()))
            > MAX_CONTENT_LENGTH
        ),
        "extracted_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "content_is_untrusted": True
    }


def extract_webpages(
    urls,
    extract_depth="basic",
    max_content_length=DEFAULT_CONTENT_LENGTH
):

    try:

        urls = validate_extraction_urls(urls)

        extract_depth = validate_extraction_depth(
            extract_depth
        )

        max_content_length = validate_content_length(
            max_content_length
        )

    except ValueError as error:

        return format_extraction_error(
            "validation_error",
            str(error)
        )

    try:

        client = get_search_client()

        response = client.extract(
            urls=urls,
            extract_depth=extract_depth
        )

        if not isinstance(response, dict):

            return format_extraction_error(
                "invalid_response",
                "Invalid extraction API response."
            )

        raw_results = response.get("results")

        if not isinstance(raw_results, list):

            return format_extraction_error(
                "invalid_response",
                "Extraction results are missing."
            )

        processed_results = []

        seen_urls = set()

        for result in raw_results[:MAX_EXTRACTION_URLS]:

            processed_page = process_extracted_page(
                result,
                max_content_length
            )

            if processed_page is None:
                continue

            page_url = processed_page["url"]

            if (
                page_url not in urls
                or page_url in seen_urls
            ):
                continue

            seen_urls.add(page_url)

            processed_results.append(
                processed_page
            )

        failed_urls = [
            url for url in urls
            if url not in seen_urls
        ]

        return {
            "status": (
                "success"
                if processed_results
                else "error"
            ),
            "tool": "webpage_extraction",
            "provider": SEARCH_PROVIDER,
            "extract_depth": extract_depth,
            "total_requested": len(urls),
            "total_extracted": len(processed_results),
            "total_failed": len(failed_urls),
            "failed_urls": failed_urls,
            "results": processed_results,
            "message": (
                "Webpage extraction completed."
                if processed_results
                else "No webpage content could be extracted."
            )
        }

    except Exception:

        return format_extraction_error(
            "extraction_api_error",
            "Unable to extract webpage content."
        )


def extract_webpage(
    url,
    extract_depth="basic",
    max_content_length=DEFAULT_CONTENT_LENGTH
):

    return extract_webpages(
        urls=[url],
        extract_depth=extract_depth,
        max_content_length=max_content_length
    )


def get_extraction_capabilities():

    return {
        "status": "success",
        "provider": SEARCH_PROVIDER,
        "single_url_extraction": True,
        "multiple_url_extraction": True,
        "url_validation": True,
        "content_cleaning": True,
        "content_truncation": True,
        "word_count": True,
        "failure_tracking": True,
        "max_extraction_urls": MAX_EXTRACTION_URLS,
        "max_content_length": MAX_CONTENT_LENGTH,
        "default_content_length": DEFAULT_CONTENT_LENGTH,
        "supported_extraction_depths": sorted(
            SUPPORTED_EXTRACTION_DEPTHS
        )
    }
