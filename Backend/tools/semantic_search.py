
from tools.embedding_tools import (
    generate_query_embedding
)

from tools.vector_db import (
    get_vector_collection,
    DEFAULT_COLLECTION_NAME
)


def semantic_search(
    query: str,
    top_k: int = 5,
    min_similarity: float = 0.0,
    filters: dict = None,
    collection_name: str = DEFAULT_COLLECTION_NAME
):

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty.")

    if type(top_k) is not int or not 1 <= top_k <= 100:
        raise ValueError(
            "Top K must be between 1 and 100."
        )

    if (
        type(min_similarity) not in (int, float)
        or not -1 <= min_similarity <= 1
    ):
        raise ValueError(
            "Minimum similarity must be between -1 and 1."
        )

    if filters is not None and (
        not isinstance(filters, dict) or not filters
    ):
        raise ValueError(
            "Filters must be a non-empty dictionary."
        )

    collection = get_vector_collection(
        collection_name
    )

    total_records = collection.count()

    response = {
        "status": "success",
        "query": query.strip(),
        "collection_name": collection_name,
        "total_collection_records": total_records,
        "requested_results": top_k,
        "minimum_similarity": min_similarity,
        "filters": filters,
        "returned_results": 0,
        "results": []
    }

    if total_records == 0:
        return response

    query_embedding = generate_query_embedding(
        query.strip()
    )

    query_parameters = {
        "query_embeddings": [query_embedding],
        "n_results": min(top_k, total_records),
        "include": [
            "documents",
            "metadatas",
            "distances"
        ]
    }

    if filters is not None:
        query_parameters["where"] = filters

    search_result = collection.query(
        **query_parameters
    )

    results = []

    for record_id, document, metadata, distance in zip(
        search_result["ids"][0],
        search_result["documents"][0],
        search_result["metadatas"][0],
        search_result["distances"][0]
    ):

        similarity = max(
            -1.0,
            min(1.0, 1.0 - float(distance))
        )

        if similarity < min_similarity:
            continue

        results.append({
            "id": record_id,
            "document": document,
            "metadata": metadata,
            "cosine_distance": round(float(distance), 6),
            "similarity_score": round(similarity, 6)
        })

    results.sort(
        key=lambda item: item["similarity_score"],
        reverse=True
    )

    for rank, result in enumerate(results, start=1):
        result["rank"] = rank

    response["returned_results"] = len(results)
    response["results"] = results

    return response
