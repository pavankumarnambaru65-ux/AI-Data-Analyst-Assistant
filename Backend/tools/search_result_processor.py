
import re
import math

from urllib.parse import urlsplit, urlunsplit

from tools.web_search_tools import search_web


MAX_TITLE_LENGTH = 300
MAX_DESCRIPTION_LENGTH = 3000
MAX_URL_LENGTH = 2048
MAX_PROCESSING_RESULTS = 100


def clean_search_text(text, max_length):

    if not isinstance(text, str):
        return ""

    text = re.sub(r"\s+", " ", text).strip()

    return text[:max_length]


def validate_result_url(url):

    if not isinstance(url, str):
        return False

    url = url.strip()

    if not url or len(url) > MAX_URL_LENGTH:
        return False

    if "\\" in url or any(
        char.isspace() or ord(char) < 32
        or ord(char) == 127
        for char in url
    ):
        return False

    try:

        parsed_url = urlsplit(url)

        if parsed_url.scheme not in {"http", "https"}:
            return False

        if not parsed_url.hostname:
            return False

        if parsed_url.username is not None:
            return False

        if parsed_url.password is not None:
            return False

        # Validate port syntax
        _ = parsed_url.port

        return True

    except ValueError:

        return False


def extract_source_domain(url):

    if not validate_result_url(url):
        return None

    return urlsplit(url).hostname.lower()


def normalize_result_url(url):

    if not validate_result_url(url):
        return None

    parsed = urlsplit(url.strip())

    return urlunsplit((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        parsed.path or "/",
        parsed.query,
        ""
    ))


def validate_relevance_score(score):

    if type(score) not in (int, float):
        return None

    if not 0 <= score <= 1:
        return None

    if not math.isfinite(score):
        return None

    return round(float(score), 4)


def process_single_result(result):

    if not isinstance(result, dict):
        return None

    url = normalize_result_url(
        result.get("url")
    )

    if not url:
        return None

    title = clean_search_text(
        result.get("title"),
        MAX_TITLE_LENGTH
    )

    description = clean_search_text(
        result.get("content"),
        MAX_DESCRIPTION_LENGTH
    )

    if not title:
        title = "Untitled Search Result"

    published_date = clean_search_text(
        result.get("published_date"),
        100
    )

    return {
        "title": title,
        "url": url,
        "domain": extract_source_domain(url),
        "description": description,
        "relevance_score": validate_relevance_score(
            result.get("score")
        ),
        "published_date": published_date or None
    }


def remove_duplicate_results(results):

    unique_results = []
    seen_urls = set()

    for result in results:

        url = result["url"]

        if url not in seen_urls:

            seen_urls.add(url)

            unique_results.append(result)

    return unique_results


def process_search_results(search_response):

    if not isinstance(search_response, dict):

        return {
            "status": "error",
            "message": "Invalid search response.",
            "results": []
        }

    if search_response.get("status") != "success":

        return {
            "status": "error",
            "error_type": search_response.get(
                "error_type",
                "search_error"
            ),
            "message": search_response.get(
                "message",
                "Search operation failed."
            ),
            "results": []
        }

    raw_results = search_response.get("results")

    if not isinstance(raw_results, list):

        return {
            "status": "error",
            "message": "Invalid search results.",
            "results": []
        }

    if len(raw_results) > MAX_PROCESSING_RESULTS:

        return {
            "status": "error",
            "message": "Too many search results.",
            "results": []
        }

    processed_results = []

    invalid_results = 0

    for result in raw_results:

        processed_result = process_single_result(
            result
        )

        if processed_result is None:

            invalid_results += 1

            continue

        processed_results.append(
            processed_result
        )

    unique_results = remove_duplicate_results(
        processed_results
    )

    duplicate_count = (
        len(processed_results)
        - len(unique_results)
    )

    final_results = []

    for index, result in enumerate(
        unique_results,
        start=1
    ):

        final_results.append({
            "result_id": index,
            **result
        })

    unique_domains = sorted({
        result["domain"]
        for result in final_results
    })

    return {
        "status": "success",
        "tool": "search_result_processor",
        "provider": search_response.get("provider"),
        "query": search_response.get("query"),
        "topic": search_response.get("topic"),
        "total_raw_results": len(raw_results),
        "total_processed_results": len(final_results),
        "invalid_results_removed": invalid_results,
        "duplicate_results_removed": duplicate_count,
        "unique_source_count": len(unique_domains),
        "source_domains": unique_domains,
        "results": final_results,
        "message": (
            "Search results processed successfully."
        )
    }


def search_and_process(
    query,
    topic="general",
    search_depth="basic",
    max_results=5
):

    search_response = search_web(
        query=query,
        topic=topic,
        search_depth=search_depth,
        max_results=max_results
    )

    return process_search_results(
        search_response
    )


def get_result_processing_capabilities():

    return {
        "status": "success",
        "text_cleaning": True,
        "url_validation": True,
        "url_normalization": True,
        "domain_extraction": True,
        "duplicate_removal": True,
        "score_validation": True,
        "result_id_generation": True,
        "max_title_length": MAX_TITLE_LENGTH,
        "max_description_length": MAX_DESCRIPTION_LENGTH,
        "max_processing_results": MAX_PROCESSING_RESULTS
    }
