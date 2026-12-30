
import math
import re

from tools.search_result_processor import (
    search_and_process,
    validate_relevance_score,
    extract_source_domain
)


DEFAULT_MINIMUM_SCORE = 0.5

DEFAULT_TOP_RESULTS = 5

MAX_TOP_RESULTS = 10

DEFAULT_RESULTS_PER_DOMAIN = 2

MAX_RANKING_RESULTS = 100


def validate_minimum_score(minimum_score):

    if type(minimum_score) not in (int, float):
        raise ValueError(
            "Minimum score must be numeric."
        )

    if not 0 <= minimum_score <= 1:
        raise ValueError(
            "Minimum score must be between 0 and 1."
        )

    if not math.isfinite(minimum_score):
        raise ValueError(
            "Minimum score must be finite."
        )

    return float(minimum_score)


def validate_top_n(top_n):

    if type(top_n) is not int:
        raise ValueError(
            "Top N must be an integer."
        )

    if not 1 <= top_n <= MAX_TOP_RESULTS:
        raise ValueError(
            f"Top N must be between "
            f"1 and {MAX_TOP_RESULTS}."
        )

    return top_n


def validate_domain_limit(max_per_domain):

    if type(max_per_domain) is not int:
        raise ValueError(
            "Domain limit must be an integer."
        )

    if not 1 <= max_per_domain <= MAX_TOP_RESULTS:
        raise ValueError(
            "Invalid domain limit."
        )

    return max_per_domain


def normalize_domain_list(domains):

    if domains is None:
        return []

    if not isinstance(domains, list):
        raise ValueError(
            "Domains must be provided as a list."
        )

    if len(domains) > 50:
        raise ValueError(
            "Too many domain filters."
        )

    normalized_domains = []

    for domain in domains:

        if not isinstance(domain, str):
            raise ValueError(
                "Domain must be a string."
            )

        domain = domain.strip().lower().rstrip(".")

        if not domain or len(domain) > 253:
            raise ValueError("Invalid domain.")

        labels = domain.split(".")

        if len(labels) < 2 or any(
            not re.fullmatch(
                r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",
                label
            )
            for label in labels
        ):
            raise ValueError(
                "Invalid domain format."
            )

        if domain not in normalized_domains:

            normalized_domains.append(domain)

    return normalized_domains


def domain_matches(domain, target_domain):

    domain = domain.lower().rstrip(".")

    return (
        domain == target_domain
        or domain.endswith("." + target_domain)
    )


def filter_by_relevance(
    results,
    minimum_score=DEFAULT_MINIMUM_SCORE
):

    minimum_score = validate_minimum_score(
        minimum_score
    )

    filtered_results = []

    for result in results:

        if not isinstance(result, dict):
            continue

        score = validate_relevance_score(
            result.get("relevance_score")
        )

        if score is None:
            continue

        if score >= minimum_score:

            filtered_results.append(result)

    return filtered_results


def filter_by_domains(
    results,
    include_domains=None,
    exclude_domains=None
):

    include_domains = normalize_domain_list(
        include_domains
    )

    exclude_domains = normalize_domain_list(
        exclude_domains
    )

    filtered_results = []

    for result in results:

        if not isinstance(result, dict):
            continue

        domain = extract_source_domain(
            result.get("url")
        )

        if not domain:
            continue

        if include_domains:

            included = any(
                domain_matches(domain, target)
                for target in include_domains
            )

            if not included:
                continue

        excluded = any(
            domain_matches(domain, target)
            for target in exclude_domains
        )

        if excluded:
            continue

        filtered_results.append({
            **result,
            "domain": domain
        })

    return filtered_results


def sort_by_relevance(results):

    valid_results = filter_by_relevance(
        results,
        minimum_score=0
    )

    return sorted(
        valid_results,
        key=lambda result: result["relevance_score"],
        reverse=True
    )


def limit_results_per_domain(
    results,
    max_per_domain=DEFAULT_RESULTS_PER_DOMAIN
):

    max_per_domain = validate_domain_limit(
        max_per_domain
    )

    domain_counts = {}

    selected_results = []

    for result in results:

        domain = extract_source_domain(
            result.get("url")
        )

        if not domain:
            continue

        domain = domain.lower().rstrip(".")

        current_count = domain_counts.get(
            domain,
            0
        )

        if current_count >= max_per_domain:
            continue

        selected_results.append(result)

        domain_counts[domain] = current_count + 1

    return selected_results


def rank_search_results(
    processed_response,
    minimum_score=DEFAULT_MINIMUM_SCORE,
    top_n=DEFAULT_TOP_RESULTS,
    include_domains=None,
    exclude_domains=None,
    max_per_domain=DEFAULT_RESULTS_PER_DOMAIN
):

    try:

        minimum_score = validate_minimum_score(
            minimum_score
        )

        top_n = validate_top_n(top_n)

        max_per_domain = validate_domain_limit(
            max_per_domain
        )

        include_domains = normalize_domain_list(
            include_domains
        )

        exclude_domains = normalize_domain_list(
            exclude_domains
        )

        if not isinstance(processed_response, dict):
            raise ValueError(
                "Invalid processed response."
            )

        if processed_response.get("status") != "success":

            return {
                "status": "error",
                "tool": "search_ranker",
                "error_type": processed_response.get(
                    "error_type",
                    "search_error"
                ),
                "message": processed_response.get(
                    "message",
                    "Search processing failed."
                ),
                "results": []
            }

        results = processed_response.get("results")

        if not isinstance(results, list):
            raise ValueError(
                "Search results must be a list."
            )

        if len(results) > MAX_RANKING_RESULTS:
            raise ValueError(
                "Too many results for ranking."
            )

        relevance_filtered = filter_by_relevance(
            results,
            minimum_score
        )

        domain_filtered = filter_by_domains(
            relevance_filtered,
            include_domains,
            exclude_domains
        )

        sorted_results = sort_by_relevance(
            domain_filtered
        )

        diverse_results = limit_results_per_domain(
            sorted_results,
            max_per_domain
        )

        top_results = diverse_results[:top_n]

        ranked_results = [
            {
                **result,
                "rank": index
            }
            for index, result in enumerate(
                top_results,
                start=1
            )
        ]

        unique_domains = sorted({
            result["domain"]
            for result in ranked_results
        })

        return {
            "status": "success",
            "tool": "search_ranker",
            "provider": processed_response.get(
                "provider"
            ),
            "query": processed_response.get("query"),
            "topic": processed_response.get("topic"),
            "total_input_results": len(results),
            "removed_by_score": (
                len(results) - len(relevance_filtered)
            ),
            "removed_by_domain": (
                len(relevance_filtered)
                - len(domain_filtered)
            ),
            "removed_by_diversity": (
                len(sorted_results)
                - len(diverse_results)
            ),
            "removed_by_top_n": (
                len(diverse_results)
                - len(top_results)
            ),
            "total_ranked_results": len(ranked_results),
            "unique_source_count": len(unique_domains),
            "source_domains": unique_domains,
            "ranking_configuration": {
                "minimum_score": minimum_score,
                "top_n": top_n,
                "include_domains": include_domains,
                "exclude_domains": exclude_domains,
                "max_per_domain": max_per_domain
            },
            "results": ranked_results,
            "message": (
                "Search results ranked successfully."
                if ranked_results
                else "No results matched the filters."
            )
        }

    except ValueError as error:

        return {
            "status": "error",
            "tool": "search_ranker",
            "error_type": "validation_error",
            "message": str(error),
            "results": []
        }


def search_and_rank(
    query,
    topic="general",
    search_depth="basic",
    max_results=10,
    minimum_score=DEFAULT_MINIMUM_SCORE,
    top_n=DEFAULT_TOP_RESULTS,
    include_domains=None,
    exclude_domains=None,
    max_per_domain=DEFAULT_RESULTS_PER_DOMAIN
):

    # Validate ranking parameters before API usage.

    try:

        validate_minimum_score(minimum_score)
        validate_top_n(top_n)
        validate_domain_limit(max_per_domain)
        normalize_domain_list(include_domains)
        normalize_domain_list(exclude_domains)

    except ValueError as error:

        return {
            "status": "error",
            "tool": "search_ranker",
            "error_type": "validation_error",
            "message": str(error),
            "results": []
        }

    processed_response = search_and_process(
        query=query,
        topic=topic,
        search_depth=search_depth,
        max_results=max_results
    )

    return rank_search_results(
        processed_response=processed_response,
        minimum_score=minimum_score,
        top_n=top_n,
        include_domains=include_domains,
        exclude_domains=exclude_domains,
        max_per_domain=max_per_domain
    )


def get_ranking_capabilities():

    return {
        "status": "success",
        "relevance_filtering": True,
        "domain_inclusion": True,
        "domain_exclusion": True,
        "descending_score_sorting": True,
        "source_diversity": True,
        "top_n_selection": True,
        "ranking_metadata": True,
        "default_minimum_score": DEFAULT_MINIMUM_SCORE,
        "default_top_results": DEFAULT_TOP_RESULTS,
        "max_top_results": MAX_TOP_RESULTS,
        "default_results_per_domain": (
            DEFAULT_RESULTS_PER_DOMAIN
        )
    }
