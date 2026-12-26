
import numpy as np
from google.genai import types
from services.gemini_services import client


EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIMENSION = 768

SUPPORTED_TASK_TYPES = {
    "RETRIEVAL_DOCUMENT",
    "RETRIEVAL_QUERY",
    "SEMANTIC_SIMILARITY",
    "CLASSIFICATION",
    "CLUSTERING"
}


def generate_embedding(
    text: str,
    task_type: str = "RETRIEVAL_DOCUMENT"
):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text cannot be empty.")

    if task_type not in SUPPORTED_TASK_TYPES:
        raise ValueError("Unsupported embedding task type.")

    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=text.strip(),
        config=types.EmbedContentConfig(
            task_type=task_type,
            output_dimensionality=EMBEDDING_DIMENSION
        )
    )

    embedding = response.embeddings[0].values

    if len(embedding) != EMBEDDING_DIMENSION:
        raise ValueError("Unexpected embedding dimension.")

    return list(embedding)


def generate_batch_embeddings(
    texts: list,
    task_type: str = "RETRIEVAL_DOCUMENT"
):
    if not isinstance(texts, list) or not texts:
        raise ValueError(
            "A non-empty list of texts is required."
        )

    if any(
        not isinstance(text, str) or not text.strip()
        for text in texts
    ):
        raise ValueError(
            "All texts must be non-empty strings."
        )

    if task_type not in SUPPORTED_TASK_TYPES:
        raise ValueError(
            "Unsupported embedding task type."
        )

    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=[text.strip() for text in texts],
        config=types.EmbedContentConfig(
            task_type=task_type,
            output_dimensionality=EMBEDDING_DIMENSION
        )
    )

    embeddings = [
        list(item.values)
        for item in response.embeddings
    ]

    if len(embeddings) != len(texts):
        raise ValueError(
            "Unexpected number of embeddings."
        )

    if any(
        len(vector) != EMBEDDING_DIMENSION
        for vector in embeddings
    ):
        raise ValueError(
            "Unexpected embedding dimension."
        )

    return embeddings


def generate_document_embedding(text: str):
    return generate_embedding(
        text,
        task_type="RETRIEVAL_DOCUMENT"
    )


def generate_query_embedding(query: str):
    return generate_embedding(
        query,
        task_type="RETRIEVAL_QUERY"
    )


def generate_document_embeddings(texts: list):
    return generate_batch_embeddings(
        texts,
        task_type="RETRIEVAL_DOCUMENT"
    )


def calculate_cosine_similarity(vector1, vector2):

    v1 = np.asarray(vector1, dtype=float)
    v2 = np.asarray(vector2, dtype=float)

    if v1.ndim != 1 or v2.ndim != 1:
        raise ValueError(
            "Vectors must be one-dimensional."
        )

    if v1.size == 0 or v1.shape != v2.shape:
        raise ValueError(
            "Vectors must have equal, non-zero dimensions."
        )

    if not np.isfinite(v1).all() or not np.isfinite(v2).all():
        raise ValueError(
            "Vectors must contain finite values."
        )

    norm1 = np.linalg.norm(v1)
    norm2 = np.linalg.norm(v2)

    if norm1 == 0 or norm2 == 0:
        raise ValueError(
            "Zero vectors are not supported."
        )

    similarity = np.dot(v1, v2) / (norm1 * norm2)

    return round(
        float(np.clip(similarity, -1, 1)),
        6
    )
