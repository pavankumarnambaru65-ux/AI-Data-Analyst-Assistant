
import chromadb
from pathlib import Path
from functools import lru_cache


BASE_DIR = Path(__file__).resolve().parent.parent

VECTOR_DB_PATH = BASE_DIR / "vector_store"

DEFAULT_COLLECTION_NAME = "omniagent_documents"


@lru_cache(maxsize=1)
def get_vector_db_client():

    VECTOR_DB_PATH.mkdir(
        parents=True,
        exist_ok=True
    )

    client = chromadb.PersistentClient(
        path=str(VECTOR_DB_PATH)
    )

    return client


def get_vector_db_status():

    client = get_vector_db_client()

    collections = client.list_collections()

    return {
        "status": "connected",
        "database_type": "ChromaDB",
        "storage_type": "persistent",
        "database_path": str(VECTOR_DB_PATH),
        "heartbeat": client.heartbeat(),
        "total_collections": len(collections)
    }


def create_vector_collection(
    collection_name: str = DEFAULT_COLLECTION_NAME
):
    if not isinstance(collection_name, str) or not collection_name.strip():
        raise ValueError("Collection name cannot be empty.")

    client = get_vector_db_client()

    collection = client.get_or_create_collection(
        name=collection_name.strip(),
        embedding_function=None,
        configuration={
            "hnsw": {
                "space": "cosine"
            }
        }
    )

    return collection


def get_vector_collection(
    collection_name: str = DEFAULT_COLLECTION_NAME
):
    client = get_vector_db_client()

    return client.get_collection(
        name=collection_name,
        embedding_function=None
    )


def list_vector_collections():

    client = get_vector_db_client()

    collections = client.list_collections()

    return [
        collection if isinstance(collection, str)
        else collection.name
        for collection in collections
    ]


def get_collection_information(
    collection_name: str = DEFAULT_COLLECTION_NAME
):
    collection = get_vector_collection(collection_name)

    return {
        "collection_name": collection.name,
        "collection_id": str(collection.id),
        "total_records": collection.count(),
        "metadata": collection.metadata,
        "configuration": collection.configuration
    }


def delete_vector_collection(
    collection_name: str,
    confirm: bool = False
):
    if confirm is not True:
        raise ValueError(
            "Collection deletion requires confirmation."
        )

    client = get_vector_db_client()

    client.delete_collection(
        name=collection_name
    )

    return {
        "status": "success",
        "deleted_collection": collection_name
    }
