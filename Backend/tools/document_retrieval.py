
from tools.semantic_search import semantic_search

from tools.vector_db import DEFAULT_COLLECTION_NAME


DEFAULT_CONTEXT_LIMIT = 12000


def remove_duplicate_chunks(results: list):

    unique_results = []
    seen_content = set()

    for result in results:

        normalized_text = " ".join(
            result["document"].lower().split()
        )

        if not normalized_text:
            continue

        if normalized_text in seen_content:
            continue

        seen_content.add(normalized_text)

        unique_results.append(result)

    return unique_results


def build_retrieval_context(
    results: list,
    max_context_chars: int = DEFAULT_CONTEXT_LIMIT,
    remove_duplicates: bool = True
):

    if not isinstance(results, list):
        raise ValueError("Results must be a list.")

    if (
        type(max_context_chars) is not int
        or not 100 <= max_context_chars <= 50000
    ):
        raise ValueError(
            "Context limit must be between "
            "100 and 50000 characters."
        )

    if type(remove_duplicates) is not bool:
        raise ValueError(
            "Remove duplicates must be a boolean."
        )

    original_count = len(results)

    if remove_duplicates:
        results = remove_duplicate_chunks(results)

    duplicate_count = original_count - len(results)

    context_parts = []
    sources = []

    current_length = 0
    skipped_chunks = 0

    for result in results:

        metadata = result["metadata"]

        source_number = len(sources) + 1

        source_header = (
            f"[Source {source_number}]\n"
            f"Filename: {metadata['filename']}\n"
            f"Chunk: {metadata['chunk_id']}\n"
        )

        context_part = (
            source_header
            + result["document"]
        )

        separator_length = 2 if context_parts else 0

        required_length = (
            len(context_part) + separator_length
        )

        if (
            current_length + required_length
            > max_context_chars
        ):
            skipped_chunks += 1
            continue

        context_parts.append(context_part)

        current_length += required_length

        sources.append({
            "source_number": source_number,
            "record_id": result["id"],
            "document_id": metadata["document_id"],
            "filename": metadata["filename"],
            "chunk_id": metadata["chunk_id"],
            "similarity_score": result["similarity_score"]
        })

    context = "\n\n".join(context_parts)

    return {
        "context": context,
        "context_length": len(context),
        "maximum_context_length": max_context_chars,
        "original_chunks": original_count,
        "duplicate_chunks_removed": duplicate_count,
        "chunks_skipped_due_to_limit": skipped_chunks,
        "included_chunks": len(sources),
        "context_limit_reached": skipped_chunks > 0,
        "sources": sources
    }


def retrieve_document_context(
    query: str,
    top_k: int = 5,
    min_similarity: float = 0.0,
    max_context_chars: int = DEFAULT_CONTEXT_LIMIT,
    filters: dict = None,
    remove_duplicates: bool = True,
    collection_name: str = DEFAULT_COLLECTION_NAME
):

    if (
        type(max_context_chars) is not int
        or not 100 <= max_context_chars <= 50000
    ):
        raise ValueError(
            "Context limit must be between "
            "100 and 50000 characters."
        )

    if type(remove_duplicates) is not bool:
        raise ValueError(
            "Remove duplicates must be a boolean."
        )

    search_result = semantic_search(
        query=query,
        top_k=top_k,
        min_similarity=min_similarity,
        filters=filters,
        collection_name=collection_name
    )

    context_result = build_retrieval_context(
        results=search_result["results"],
        max_context_chars=max_context_chars,
        remove_duplicates=remove_duplicates
    )

    context_available = bool(
        context_result["context"]
    )

    return {
        "status": "success",
        "query": query.strip(),
        "collection_name": collection_name,
        "retrieval_method": "semantic_search",
        "context_available": context_available,
        "message": (
            "Document context retrieved successfully."
            if context_available
            else "No suitable document context was retrieved."
        ),
        "requested_results": top_k,
        "minimum_similarity": min_similarity,
        "retrieved_chunks": search_result["returned_results"],
        "context": context_result["context"],
        "sources": context_result["sources"],
        "statistics": {
            "context_length": context_result["context_length"],
            "maximum_context_length": max_context_chars,
            "included_chunks": context_result["included_chunks"],
            "duplicate_chunks_removed": context_result[
                "duplicate_chunks_removed"
            ],
            "chunks_skipped_due_to_limit": context_result[
                "chunks_skipped_due_to_limit"
            ],
            "context_limit_reached": context_result[
                "context_limit_reached"
            ]
        }
    }
