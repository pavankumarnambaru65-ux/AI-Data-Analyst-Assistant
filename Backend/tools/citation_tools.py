
import re
import json

from tools.search_result_processor import (
    normalize_result_url,
    extract_source_domain,
    clean_search_text,
    validate_relevance_score
)


MAX_CITATION_SOURCES = 10

DEFAULT_CONTEXT_LENGTH = 20000

MAX_CONTEXT_LENGTH = 50000

MAX_ANSWER_LENGTH = 50000


def generate_citation_id(index):

    if type(index) is not int:
        raise ValueError(
            "Citation index must be an integer."
        )

    if not 1 <= index <= MAX_CITATION_SOURCES:
        raise ValueError("Invalid citation index.")

    return f"[{index}]"


def build_source_reference(result, index):

    if not isinstance(result, dict):
        return None

    url = normalize_result_url(
        result.get("url")
    )

    if not url:
        return None

    title = clean_search_text(
        result.get("title"),
        300
    )

    description = clean_search_text(
        result.get("description"),
        3000
    )

    published_date = clean_search_text(
        result.get("published_date"),
        100
    )

    return {
        "citation_id": generate_citation_id(index),
        "source_number": index,
        "title": title or "Untitled Source",
        "url": url,
        "domain": extract_source_domain(url),
        "description": description,
        "relevance_score": validate_relevance_score(
            result.get("relevance_score")
        ),
        "published_date": published_date or None
    }


def build_source_references(ranked_response):

    if not isinstance(ranked_response, dict):
        return {
            "status": "error",
            "message": "Invalid ranked response.",
            "sources": []
        }

    if ranked_response.get("status") != "success":
        return {
            "status": "error",
            "message": ranked_response.get(
                "message",
                "Search ranking failed."
            ),
            "sources": []
        }

    results = ranked_response.get("results")

    if not isinstance(results, list):
        return {
            "status": "error",
            "message": "Invalid ranked results.",
            "sources": []
        }

    sources = []

    seen_urls = set()

    for result in results[:MAX_CITATION_SOURCES]:

        source = build_source_reference(
            result,
            len(sources) + 1
        )

        if source is None:
            continue

        if source["url"] in seen_urls:
            continue

        seen_urls.add(source["url"])

        sources.append(source)

    return {
        "status": "success",
        "tool": "citation_tools",
        "query": ranked_response.get("query"),
        "total_sources": len(sources),
        "sources": sources,
        "message": "Source references generated."
    }


def validate_context_length(max_context_length):

    if type(max_context_length) is not int:
        raise ValueError(
            "Context length must be an integer."
        )

    if not 100 <= max_context_length <= MAX_CONTEXT_LENGTH:
        raise ValueError(
            "Invalid research context length."
        )

    return max_context_length


def build_research_context(
    sources,
    extracted_pages=None,
    max_context_length=DEFAULT_CONTEXT_LENGTH
):

    max_context_length = validate_context_length(
        max_context_length
    )

    if not isinstance(sources, list):
        raise ValueError("Sources must be a list.")

    if len(sources) > MAX_CITATION_SOURCES:
        raise ValueError("Too many citation sources.")

    if extracted_pages is None:
        extracted_pages = []

    if not isinstance(extracted_pages, list):
        raise ValueError(
            "Extracted pages must be a list."
        )

    extracted_content = {}

    for page in extracted_pages:

        if not isinstance(page, dict):
            continue

        url = normalize_result_url(
            page.get("url")
        )

        content = page.get("content")

        if url and isinstance(content, str):

            extracted_content[url] = content[:15000]

    context_sources = []

    context_truncated = False

    for source in sources:

        if not isinstance(source, dict):
            continue

        url = normalize_result_url(
            source.get("url")
        )

        if not url:
            continue

        content = extracted_content.get(
            url,
            source.get("description", "")
        )

        if not isinstance(content, str):
            content = ""

        context_entry = {
            "citation_id": source["citation_id"],
            "title": source["title"],
            "url": url,
            "content": content,
            "content_type": (
                "extracted_webpage"
                if url in extracted_content
                else "search_description"
            )
        }

        candidate_sources = (
            context_sources + [context_entry]
        )

        candidate_context = json.dumps(
            candidate_sources,
            ensure_ascii=False
        )

        if len(candidate_context) > max_context_length:

            context_truncated = True

            continue

        context_sources.append(context_entry)

    research_context = json.dumps(
        context_sources,
        ensure_ascii=False
    )

    return {
        "status": "success",
        "research_context": research_context,
        "context_length": len(research_context),
        "total_available_sources": len(sources),
        "total_context_sources": len(context_sources),
        "context_truncated": context_truncated,
        "available_citation_ids": [
            source["citation_id"]
            for source in context_sources
        ],
        "content_is_untrusted": True
    }


def extract_citation_ids(answer):

    if not isinstance(answer, str):
        raise ValueError(
            "Answer must be a string."
        )

    if len(answer) > MAX_ANSWER_LENGTH:
        raise ValueError("Answer is too long.")

    citations = re.findall(
        r"\[(\d+)\]",
        answer
    )

    unique_citations = []

    for citation in citations:

        citation_id = f"[{citation}]"

        if citation_id not in unique_citations:

            unique_citations.append(citation_id)

    return unique_citations


def validate_answer_citations(
    answer,
    available_citation_ids
):

    if not isinstance(available_citation_ids, list):
        raise ValueError(
            "Available citations must be a list."
        )

    used_citations = extract_citation_ids(answer)

    valid_citations = [
        citation
        for citation in used_citations
        if citation in available_citation_ids
    ]

    invalid_citations = [
        citation
        for citation in used_citations
        if citation not in available_citation_ids
    ]

    unused_citations = [
        citation
        for citation in available_citation_ids
        if citation not in used_citations
    ]

    return {
        "status": "success",
        "has_citations": bool(used_citations),
        "all_citations_valid": (
            bool(used_citations)
            and not invalid_citations
        ),
        "total_used_citations": len(used_citations),
        "valid_citations": valid_citations,
        "invalid_citations": invalid_citations,
        "unused_citations": unused_citations
    }


def format_reference_list(sources):

    if not isinstance(sources, list):
        raise ValueError("Sources must be a list.")

    reference_lines = []

    for source in sources:

        reference_lines.append(
            f'{source["citation_id"]} '
            f'{source["title"]} - '
            f'{source["url"]}'
        )

    return "\n".join(reference_lines)


def get_cited_sources(answer, sources):

    used_citations = extract_citation_ids(answer)

    return [
        source
        for source in sources
        if source["citation_id"] in used_citations
    ]


def get_citation_capabilities():

    return {
        "status": "success",
        "citation_id_generation": True,
        "source_reference_generation": True,
        "research_context_generation": True,
        "extracted_content_integration": True,
        "citation_validation": True,
        "reference_list_formatting": True,
        "cited_source_filtering": True,
        "max_citation_sources": MAX_CITATION_SOURCES,
        "default_context_length": DEFAULT_CONTEXT_LENGTH,
        "max_context_length": MAX_CONTEXT_LENGTH,
        "claim_verification": False,
        "llm_integration": False
    }
