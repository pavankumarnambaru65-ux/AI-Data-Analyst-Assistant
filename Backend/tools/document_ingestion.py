
from uuid import uuid4

from tools.document_tools import (
    chunk_text,
    extract_document_content
)

from tools.embedding_tools import (
    generate_document_embeddings
)

from tools.vector_db import (
    create_vector_collection,
    DEFAULT_COLLECTION_NAME
)


MAX_DOCUMENT_CHUNKS = 20


def store_document_chunks(
    text: str,
    filename: str,
    chunk_size: int = 500,
    overlap: int = 50,
    collection_name: str = DEFAULT_COLLECTION_NAME
):

    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("Filename cannot be empty.")

    chunk_result = chunk_text(
        text,
        chunk_size=chunk_size,
        overlap=overlap
    )

    chunks = chunk_result["chunks"]

    if len(chunks) > MAX_DOCUMENT_CHUNKS:
        raise ValueError(
            f"Document exceeds the maximum limit "
            f"of {MAX_DOCUMENT_CHUNKS} chunks."
        )

    document_id = str(uuid4())

    ids = []
    documents = []
    metadatas = []

    for chunk in chunks:

        chunk_id = (
            f"{document_id}_{chunk['chunk_id']}"
        )

        ids.append(chunk_id)

        documents.append(chunk["text"])

        metadatas.append({
            "document_id": document_id,
            "filename": filename.strip(),
            "chunk_id": chunk["chunk_id"],
            "word_count": chunk["word_count"],
            "start_word": chunk["start_word"],
            "end_word": chunk["end_word"]
        })

    collection = create_vector_collection(
        collection_name
    )

    embeddings = generate_document_embeddings(
        documents
    )

    collection.add(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return {
        "status": "success",
        "document_id": document_id,
        "filename": filename.strip(),
        "collection_name": collection.name,
        "total_words": chunk_result["total_words"],
        "chunk_size": chunk_size,
        "overlap": overlap,
        "stored_chunks": len(chunks),
        "embedding_dimension": len(embeddings[0]),
        "chunk_ids": ids
    }


def ingest_document(
    filename: str,
    contents: bytes,
    chunk_size: int = 500,
    overlap: int = 50,
    collection_name: str = DEFAULT_COLLECTION_NAME
):

    extracted_document = extract_document_content(
        filename,
        contents
    )

    result = store_document_chunks(
        text=extracted_document["text"],
        filename=filename,
        chunk_size=chunk_size,
        overlap=overlap,
        collection_name=collection_name
    )

    result["file_type"] = extracted_document["file_type"]

    result["file_size_bytes"] = (
        extracted_document["file_size_bytes"]
    )

    return result
