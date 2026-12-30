
from tools.search_config import (
    get_search_client,
    SEARCH_PROVIDER,
    DEFAULT_SEARCH_DEPTH,
    DEFAULT_MAX_RESULTS,
    MAX_ALLOWED_RESULTS,
    MAX_QUERY_LENGTH,
    SUPPORTED_SEARCH_TOPICS
)


SUPPORTED_SEARCH_DEPTHS = {
    "basic",
    "advanced"
}


def validate_search_query(query):

    if not isinstance(query, str):
        raise ValueError("Search query must be a string.")

    query = query.strip()

    if not query:
        raise ValueError("Search query cannot be empty.")

    if len(query) > MAX_QUERY_LENGTH:
        raise ValueError(
            f"Search query cannot exceed "
            f"{MAX_QUERY_LENGTH} characters."
        )

    return query


def validate_search_topic(topic):

    if not isinstance(topic, str):
        raise ValueError("Search topic must be a string.")

    topic = topic.strip().lower()

    if topic not in SUPPORTED_SEARCH_TOPICS:
        raise ValueError("Unsupported search topic.")

    return topic


def validate_search_depth(search_depth):

    if not isinstance(search_depth, str):
        raise ValueError("Search depth must be a string.")

    search_depth = search_depth.strip().lower()

    if search_depth not in SUPPORTED_SEARCH_DEPTHS:
        raise ValueError("Unsupported search depth.")

    return search_depth


def validate_max_results(max_results):

    if type(max_results) is not int:
        raise ValueError("Max results must be an integer.")

    if not 1 <= max_results <= MAX_ALLOWED_RESULTS:
        raise ValueError(
            f"Max results must be between "
            f"1 and {MAX_ALLOWED_RESULTS}."
        )

    return max_results


def format_search_error(error_type, message):

    return {
        "status": "error",
        "tool": "web_search",
        "provider": SEARCH_PROVIDER,
        "error_type": error_type,
        "message": message,
        "results": []
    }


def search_web(
    query,
    topic="general",
    search_depth=DEFAULT_SEARCH_DEPTH,
    max_results=DEFAULT_MAX_RESULTS
):

    try:

        query = validate_search_query(query)

        topic = validate_search_topic(topic)

        search_depth = validate_search_depth(
            search_depth
        )

        max_results = validate_max_results(
            max_results
        )

    except ValueError as error:

        return format_search_error(
            "validation_error",
            str(error)
        )

    try:

        client = get_search_client()

        response = client.search(
            query=query,
            topic=topic,
            search_depth=search_depth,
            max_results=max_results,
            include_answer=False,
            include_raw_content=False,
            include_images=False
        )

        if not isinstance(response, dict):
            return format_search_error(
                "invalid_response",
                "Invalid search API response."
            )

        results = response.get("results")

        if not isinstance(results, list):
            return format_search_error(
                "invalid_response",
                "Search results are missing or invalid."
            )

        results = results[:max_results]

        return {
            "status": "success",
            "tool": "web_search",
            "provider": SEARCH_PROVIDER,
            "query": query,
            "topic": topic,
            "search_depth": search_depth,
            "total_results": len(results),
            "results": results,
            "message": (
                "Web search completed successfully."
            )
        }

    except Exception:

        return format_search_error(
            "search_api_error",
            "Unable to complete the web search."
        )


def search_news(
    query,
    max_results=DEFAULT_MAX_RESULTS
):

    return search_web(
        query=query,
        topic="news",
        max_results=max_results
    )


def search_finance(
    query,
    max_results=DEFAULT_MAX_RESULTS
):

    return search_web(
        query=query,
        topic="finance",
        max_results=max_results
    )


def get_web_search_capabilities():

    return {
        "status": "success",
        "provider": SEARCH_PROVIDER,
        "supported_topics": sorted(
            SUPPORTED_SEARCH_TOPICS
        ),
        "supported_search_depths": sorted(
            SUPPORTED_SEARCH_DEPTHS
        ),
        "default_search_depth": DEFAULT_SEARCH_DEPTH,
        "default_max_results": DEFAULT_MAX_RESULTS,
        "max_allowed_results": MAX_ALLOWED_RESULTS,
        "input_validation": True,
        "error_handling": True,
        "langchain_integration": False,
        "langgraph_integration": False
    }
