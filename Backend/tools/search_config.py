
import os
from pathlib import Path
from dotenv import load_dotenv
from tavily import TavilyClient


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env", override=False)


SEARCH_PROVIDER = "Tavily"

DEFAULT_SEARCH_DEPTH = "basic"

DEFAULT_MAX_RESULTS = 5

MAX_ALLOWED_RESULTS = 10

MAX_QUERY_LENGTH = 500

SUPPORTED_SEARCH_TOPICS = {
    "general",
    "news",
    "finance"
}


def get_search_api_key():

    api_key = os.getenv("TAVILY_API_KEY", "").strip()

    if not api_key:
        raise ValueError(
            "TAVILY_API_KEY is not configured."
        )

    return api_key


def get_search_client():

    return TavilyClient(
        api_key=get_search_api_key()
    )


def get_search_configuration():

    return {
        "status": "success",
        "provider": SEARCH_PROVIDER,
        "api_key_configured": bool(
            os.getenv("TAVILY_API_KEY", "").strip()
        ),
        "default_search_depth": DEFAULT_SEARCH_DEPTH,
        "default_max_results": DEFAULT_MAX_RESULTS,
        "max_allowed_results": MAX_ALLOWED_RESULTS,
        "max_query_length": MAX_QUERY_LENGTH,
        "supported_topics": sorted(
            SUPPORTED_SEARCH_TOPICS
        )
    }
