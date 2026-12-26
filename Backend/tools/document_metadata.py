
from tools.vector_db import (
    get_vector_collection,
    DEFAULT_COLLECTION_NAME
)


def list_documents(
    collection_name: str = DEFAULT_COLLECTION_NAME
):

    collection = get_vector_collection(
        collection_name
    )

    records = collection.get(
        include=["metadatas"]
    )

    documents = {}

    for metadata in records["metadatas"]:

        document_id = metadata["document_id"]

        if document_id not in documents:

            documents[document_id] = {
                "document_id": document_id,
                "filename": metadata["filename"],
                "total_chunks": 0,
                "total_words": 0
            }

        documents[document_id]["total_chunks"] += 1

        documents[document_id]["total_words"] = max(
            documents[document_id]["total_words"],
            metadata["end_word"]
        )

    return {
        "collection_name": collection_name,
        "total_documents": len(documents),
        "total_chunks": len(records["ids"]),
        "documents": list(documents.values())
    }


def get_document_information(
    document_id: str,
    collection_name: str = DEFAULT_COLLECTION_NAME
):

    if not isinstance(document_id, str) or not document_id.strip():
        raise ValueError("Document ID cannot be empty.")

    collection = get_vector_collection(
        collection_name
    )

    records = collection.get(
        where={"document_id": document_id},
        include=["metadatas"]
    )

    if not records["ids"]:
        raise ValueError("Document not found.")

    metadatas = records["metadatas"]

    return {
        "document_id": document_id,
        "filename": metadatas[0]["filename"],
        "collection_name": collection_name,
        "total_chunks": len(records["ids"]),
        "total_words": max(
            item["end_word"]
            for item in metadatas
        ),
        "chunk_ids": records["ids"]
    }


def get_document_chunks(
    document_id: str,
    collection_name: str = DEFAULT_COLLECTION_NAME
):

    if not isinstance(document_id, str) or not document_id.strip():
        raise ValueError("Document ID cannot be empty.")

    collection = get_vector_collection(
        collection_name
    )

    records = collection.get(
        where={"document_id": document_id},
        include=["documents", "metadatas"]
    )

    if not records["ids"]:
        raise ValueError("Document not found.")

    chunks = []

    for record_id, text, metadata in zip(
        records["ids"],
        records["documents"],
        records["metadatas"]
    ):

        chunks.append({
            "id": record_id,
            "text": text,
            "metadata": metadata
        })

    chunks.sort(
        key=lambda item: item["metadata"]["chunk_id"]
    )

    return {
        "document_id": document_id,
        "total_chunks": len(chunks),
        "chunks": chunks
    }


def filter_document_chunks(
    filters: dict,
    collection_name: str = DEFAULT_COLLECTION_NAME,
    limit: int = 100
):

    if not isinstance(filters, dict) or not filters:
        raise ValueError(
            "A non-empty metadata filter is required."
        )

    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError(
            "Limit must be between 1 and 1000."
        )

    collection = get_vector_collection(
        collection_name
    )

    records = collection.get(
        where=filters,
        limit=limit,
        include=["documents", "metadatas"]
    )

    chunks = []

    for record_id, text, metadata in zip(
        records["ids"],
        records["documents"],
        records["metadatas"]
    ):

        chunks.append({
            "id": record_id,
            "text": text,
            "metadata": metadata
        })

    return {
        "filters": filters,
        "returned_chunks": len(chunks),
        "chunks": chunks
    }


def delete_document(
    document_id: str,
    collection_name: str = DEFAULT_COLLECTION_NAME,
    confirm: bool = False
):

    if confirm is not True:
        raise ValueError(
            "Document deletion requires confirmation."
        )

    information = get_document_information(
        document_id,
        collection_name
    )

    collection = get_vector_collection(
        collection_name
    )

    collection.delete(
        ids=information["chunk_ids"]
    )

    return {
        "status": "success",
        "document_id": document_id,
        "filename": information["filename"],
        "deleted_chunks": information["total_chunks"]
    }
