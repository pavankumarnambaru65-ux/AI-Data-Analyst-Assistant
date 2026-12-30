
from time import perf_counter

from tools.search_config import SEARCH_PROVIDER

from tools.web_search_tools import (
    validate_search_query,
    validate_search_topic,
    validate_search_depth,
    validate_max_results
)

from tools.search_ranker import (
    search_and_rank,
    validate_minimum_score,
    validate_top_n,
    validate_domain_limit,
    normalize_domain_list
)

from tools.webpage_extractor import (
    extract_webpages,
    validate_extraction_url
)

from tools.citation_tools import (
    build_source_references,
    build_research_context,
    validate_context_length,
    format_reference_list,
    validate_answer_citations,
    get_cited_sources
)


SUPPORTED_RESEARCH_MODES = {
    "quick",
    "deep"
}

DEFAULT_RESEARCH_MODE = "quick"

DEFAULT_EXTRACTION_LIMIT = 3

MAX_EXTRACTION_LIMIT = 5

DEFAULT_RESEARCH_CONTEXT_LENGTH = 20000


def validate_research_mode(mode):

    if not isinstance(mode, str):
        raise ValueError(
            "Research mode must be a string."
        )

    mode = mode.strip().lower()

    if mode not in SUPPORTED_RESEARCH_MODES:
        raise ValueError(
            "Research mode must be quick or deep."
        )

    return mode


def validate_extraction_limit(limit):

    if type(limit) is not int:
        raise ValueError(
            "Extraction limit must be an integer."
        )

    if not 1 <= limit <= MAX_EXTRACTION_LIMIT:
        raise ValueError(
            f"Extraction limit must be between "
            f"1 and {MAX_EXTRACTION_LIMIT}."
        )

    return limit


def format_research_error(
    error_type,
    message,
    stage=None
):

    return {
        "status": "error",
        "tool": "web_research_engine",
        "provider": SEARCH_PROVIDER,
        "error_type": error_type,
        "failed_stage": stage,
        "message": message,
        "results": [],
        "sources": []
    }


def select_extraction_urls(
    ranked_results,
    extraction_limit=DEFAULT_EXTRACTION_LIMIT
):

    extraction_limit = validate_extraction_limit(
        extraction_limit
    )

    selected_urls = []

    for result in ranked_results:

        if not isinstance(result, dict):
            continue

        try:

            url = validate_extraction_url(
                result.get("url")
            )

        except ValueError:

            continue

        if url not in selected_urls:

            selected_urls.append(url)

        if len(selected_urls) >= extraction_limit:
            break

    return selected_urls


def conduct_web_research(
    query,
    mode=DEFAULT_RESEARCH_MODE,
    topic="general",
    search_depth="basic",
    max_results=5,
    top_n=5,
    minimum_score=0.5,
    include_domains=None,
    exclude_domains=None,
    max_per_domain=2,
    extraction_limit=DEFAULT_EXTRACTION_LIMIT,
    max_context_length=DEFAULT_RESEARCH_CONTEXT_LENGTH
):

    start_time = perf_counter()

    execution_steps = []

    warnings = []

    try:

        query = validate_search_query(query)

        mode = validate_research_mode(mode)

        topic = validate_search_topic(topic)

        search_depth = validate_search_depth(
            search_depth
        )

        max_results = validate_max_results(
            max_results
        )

        top_n = validate_top_n(top_n)

        minimum_score = validate_minimum_score(
            minimum_score
        )

        max_per_domain = validate_domain_limit(
            max_per_domain
        )

        include_domains = normalize_domain_list(
            include_domains
        )

        exclude_domains = normalize_domain_list(
            exclude_domains
        )

        extraction_limit = validate_extraction_limit(
            extraction_limit
        )

        max_context_length = validate_context_length(
            max_context_length
        )

    except ValueError as error:

        return format_research_error(
            "validation_error",
            str(error),
            "input_validation"
        )

    execution_steps.append({
        "stage": "input_validation",
        "status": "success"
    })

    # Stage 1: Search, process and rank.

    ranked_response = search_and_rank(
        query=query,
        topic=topic,
        search_depth=search_depth,
        max_results=max_results,
        minimum_score=minimum_score,
        top_n=top_n,
        include_domains=include_domains,
        exclude_domains=exclude_domains,
        max_per_domain=max_per_domain
    )

    if ranked_response.get("status") != "success":

        return format_research_error(
            ranked_response.get(
                "error_type",
                "search_error"
            ),
            ranked_response.get(
                "message",
                "Web search failed."
            ),
            "search_and_ranking"
        )

    ranked_results = ranked_response["results"]

    execution_steps.append({
        "stage": "search_and_ranking",
        "status": "success",
        "total_results": len(ranked_results)
    })

    # Stage 2: Optional webpage extraction.

    extracted_pages = []

    extraction_metadata = {
        "attempted": False,
        "requested_urls": 0,
        "extracted_pages": 0,
        "failed_urls": []
    }

    if mode == "deep" and ranked_results:

        selected_urls = select_extraction_urls(
            ranked_results,
            extraction_limit
        )

        if selected_urls:

            extraction_metadata["attempted"] = True

            extraction_metadata["requested_urls"] = (
                len(selected_urls)
            )

            extraction_response = extract_webpages(
                urls=selected_urls,
                extract_depth="basic",
                max_content_length=10000
            )

            extracted_pages = extraction_response.get(
                "results",
                []
            )

            extraction_metadata["extracted_pages"] = (
                len(extracted_pages)
            )

            extracted_urls = {
                page["url"]
                for page in extracted_pages
            }

            failed_urls = [
                url for url in selected_urls
                if url not in extracted_urls
            ]

            extraction_metadata["failed_urls"] = (
                failed_urls
            )

            if failed_urls:

                warnings.append(
                    "Some webpage content could not "
                    "be extracted. Search descriptions "
                    "will be used as fallback."
                )

            extraction_status = (
                "success"
                if not failed_urls
                else "partial"
                if extracted_pages
                else "failed"
            )

            execution_steps.append({
                "stage": "webpage_extraction",
                "status": extraction_status,
                "total_extracted": len(extracted_pages)
            })

        else:

            warnings.append(
                "No eligible URLs for extraction."
            )

            execution_steps.append({
                "stage": "webpage_extraction",
                "status": "skipped"
            })

    else:

        execution_steps.append({
            "stage": "webpage_extraction",
            "status": "skipped"
        })

    # Stage 3: Build source references.

    citation_response = build_source_references(
        ranked_response
    )

    if citation_response.get("status") != "success":

        return format_research_error(
            "citation_error",
            citation_response.get(
                "message",
                "Source reference generation failed."
            ),
            "source_references"
        )

    sources = citation_response["sources"]

    execution_steps.append({
        "stage": "source_references",
        "status": "success",
        "total_sources": len(sources)
    })

    # Stage 4: Build AI research context.

    context_response = build_research_context(
        sources=sources,
        extracted_pages=extracted_pages,
        max_context_length=max_context_length
    )

    available_ids = context_response[
        "available_citation_ids"
    ]

    context_sources = [
        source
        for source in sources
        if source["citation_id"] in available_ids
    ]

    if context_response["context_truncated"]:

        warnings.append(
            "Some sources were excluded due "
            "to the research context limit."
        )

    execution_steps.append({
        "stage": "research_context",
        "status": "success",
        "context_length": context_response[
            "context_length"
        ]
    })

    if not context_sources:

        warnings.append(
            "No usable research sources are "
            "available for answer generation."
        )

    execution_time = round(
        perf_counter() - start_time,
        3
    )

    return {
        "status": "success",
        "tool": "web_research_engine",
        "provider": SEARCH_PROVIDER,
        "query": query,
        "mode": mode,
        "topic": topic,
        "research_ready": bool(context_sources),
        "total_ranked_results": len(ranked_results),
        "total_sources": len(sources),
        "total_context_sources": len(context_sources),
        "results": ranked_results,
        "sources": sources,
        "context_sources": context_sources,
        "extracted_pages": extracted_pages,
        "research_context": context_response[
            "research_context"
        ],
        "context_length": context_response[
            "context_length"
        ],
        "context_truncated": context_response[
            "context_truncated"
        ],
        "available_citation_ids": available_ids,
        "references": format_reference_list(
            context_sources
        ),
        "extraction_metadata": extraction_metadata,
        "execution_steps": execution_steps,
        "execution_time_seconds": execution_time,
        "warnings": warnings,
        "content_is_untrusted": True,
        "message": (
            "Web research completed successfully."
            if context_sources
            else "Research completed without usable sources."
        )
    }


def quick_research(query, **kwargs):

    return conduct_web_research(
        query=query,
        mode="quick",
        **kwargs
    )


def deep_research(query, **kwargs):

    return conduct_web_research(
        query=query,
        mode="deep",
        **kwargs
    )


def validate_research_answer(
    answer,
    research_response
):

    if not isinstance(research_response, dict):

        return format_research_error(
            "validation_error",
            "Invalid research response.",
            "answer_validation"
        )

    if (
        research_response.get("status") != "success"
        or not research_response.get("research_ready")
    ):

        return format_research_error(
            "research_not_ready",
            "No usable research context.",
            "answer_validation"
        )

    try:

        citation_validation = validate_answer_citations(
            answer,
            research_response["available_citation_ids"]
        )

        cited_sources = get_cited_sources(
            answer,
            research_response["context_sources"]
        )

        return {
            "status": "success",
            "answer": answer,
            "citation_validation": citation_validation,
            "cited_sources": cited_sources,
            "references": format_reference_list(
                cited_sources
            ),
            "answer_citations_valid": (
                citation_validation["all_citations_valid"]
            ),
            "claim_verification_performed": False
        }

    except (ValueError, KeyError, TypeError):

        return format_research_error(
            "answer_validation_error",
            "Unable to validate research answer.",
            "answer_validation"
        )


def get_web_research_capabilities():

    return {
        "status": "success",
        "engine": "Unified Web Research Engine",
        "provider": SEARCH_PROVIDER,
        "supported_modes": sorted(
            SUPPORTED_RESEARCH_MODES
        ),
        "default_mode": DEFAULT_RESEARCH_MODE,
        "web_search": True,
        "result_processing": True,
        "result_ranking": True,
        "domain_filtering": True,
        "webpage_extraction": True,
        "source_citations": True,
        "research_context": True,
        "citation_validation": True,
        "extraction_fallback": True,
        "execution_tracking": True,
        "default_extraction_limit": (
            DEFAULT_EXTRACTION_LIMIT
        ),
        "max_extraction_limit": MAX_EXTRACTION_LIMIT,
        "default_context_length": (
            DEFAULT_RESEARCH_CONTEXT_LENGTH
        ),
        "gemini_integration": False,
        "langchain_integration": False,
        "langgraph_integration": False
    }
