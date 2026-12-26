
import unittest
import chromadb

from uuid import uuid4
from types import SimpleNamespace
from unittest.mock import patch

from tools.embedding_tools import (
    generate_embedding,
    generate_batch_embeddings,
    calculate_cosine_similarity
)

from tools.vector_db import (
    create_vector_collection,
    get_vector_collection
)

from tools.document_ingestion import (
    store_document_chunks
)

from tools.document_metadata import (
    list_documents,
    get_document_information,
    get_document_chunks,
    delete_document
)

from tools.semantic_search import semantic_search

from tools.document_retrieval import (
    remove_duplicate_chunks,
    build_retrieval_context,
    retrieve_document_context
)


VECTOR_A = [1.0] + [0.0] * 767
VECTOR_B = [0.0, 1.0] + [0.0] * 766


class TestRAGTools(unittest.TestCase):

    def setUp(self):

        self.client = chromadb.EphemeralClient()

        self.collection_name = (
            f"test_rag_{uuid4().hex}"
        )

        self.client_patch = patch(
            "tools.vector_db.get_vector_db_client",
            return_value=self.client
        )

        self.client_patch.start()

        self.addCleanup(self.client_patch.stop)

        self.collection = create_vector_collection(
            self.collection_name
        )

        self.addCleanup(
            self.client.delete_collection,
            name=self.collection_name
        )

    def store_sample_document(self):

        with patch(
            "tools.document_ingestion."
            "generate_document_embeddings",
            side_effect=lambda texts: [
                VECTOR_A.copy() for _ in texts
            ]
        ):

            return store_document_chunks(
                text=(
                    "Employees receive 24 annual "
                    "leave days."
                ),
                filename="employee_policy.txt",
                collection_name=self.collection_name
            )

    # TC01 - Single embedding generation

    def test_single_embedding(self):

        mock_response = SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=VECTOR_A)
            ]
        )

        with patch(
            "tools.embedding_tools.client.models.embed_content",
            return_value=mock_response
        ) as mock_api:

            result = generate_embedding(
                "Oracle PL/SQL Developer"
            )

            self.assertEqual(len(result), 768)
            self.assertEqual(result, VECTOR_A)
            mock_api.assert_called_once()

    # TC02 - Batch embedding generation

    def test_batch_embeddings(self):

        mock_response = SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=VECTOR_A),
                SimpleNamespace(values=VECTOR_B)
            ]
        )

        with patch(
            "tools.embedding_tools.client.models.embed_content",
            return_value=mock_response
        ) as mock_api:

            result = generate_batch_embeddings(
                ["Oracle", "Python"]
            )

            self.assertEqual(len(result), 2)

            self.assertEqual(
                [len(vector) for vector in result],
                [768, 768]
            )

            mock_api.assert_called_once()

    # TC03 - Empty text validation

    def test_empty_embedding_input(self):

        with patch(
            "tools.embedding_tools.client.models.embed_content"
        ) as mock_api:

            with self.assertRaises(ValueError):
                generate_embedding("")

            mock_api.assert_not_called()

    # TC04 - Cosine similarity

    def test_cosine_similarity(self):

        self.assertEqual(
            calculate_cosine_similarity(
                VECTOR_A, VECTOR_A
            ),
            1.0
        )

        self.assertEqual(
            calculate_cosine_similarity(
                VECTOR_A, VECTOR_B
            ),
            0.0
        )

        self.assertEqual(
            calculate_cosine_similarity(
                [1, 0], [-1, 0]
            ),
            -1.0
        )

    # TC05 - Collection creation

    def test_collection_creation(self):

        collection = get_vector_collection(
            self.collection_name
        )

        self.assertEqual(
            collection.name,
            self.collection_name
        )

        self.assertEqual(collection.count(), 0)

        same_collection = create_vector_collection(
            self.collection_name
        )

        self.assertEqual(
            collection.id,
            same_collection.id
        )

    # TC06 - Document chunk storage

    def test_document_chunk_storage(self):

        result = self.store_sample_document()

        self.assertEqual(
            result["status"], "success"
        )

        self.assertEqual(
            result["stored_chunks"], 1
        )

        self.assertEqual(
            result["embedding_dimension"], 768
        )

        self.assertEqual(
            self.collection.count(), 1
        )

    # TC07 - Maximum chunk limit

    def test_maximum_chunk_limit(self):

        with patch(
            "tools.document_ingestion."
            "generate_document_embeddings"
        ) as mock_embeddings:

            with self.assertRaises(ValueError):

                store_document_chunks(
                    text="Oracle " * 1000,
                    filename="large.txt",
                    chunk_size=10,
                    overlap=2,
                    collection_name=self.collection_name
                )

            mock_embeddings.assert_not_called()

    # TC08 - Document metadata retrieval

    def test_document_metadata(self):

        stored = self.store_sample_document()

        document_id = stored["document_id"]

        information = get_document_information(
            document_id,
            self.collection_name
        )

        self.assertEqual(
            information["filename"],
            "employee_policy.txt"
        )

        self.assertEqual(
            information["total_chunks"], 1
        )

        documents = list_documents(
            self.collection_name
        )

        self.assertEqual(
            documents["total_documents"], 1
        )

        chunks = get_document_chunks(
            document_id,
            self.collection_name
        )

        self.assertEqual(
            chunks["total_chunks"], 1
        )

    # TC09 - Document deletion

    def test_document_deletion(self):

        stored = self.store_sample_document()

        document_id = stored["document_id"]

        with self.assertRaises(ValueError):

            delete_document(
                document_id,
                self.collection_name
            )

        self.assertEqual(
            self.collection.count(), 1
        )

        result = delete_document(
            document_id,
            self.collection_name,
            confirm=True
        )

        self.assertEqual(
            result["deleted_chunks"], 1
        )

        self.assertEqual(
            self.collection.count(), 0
        )

    # TC10 - Semantic similarity search

    def test_semantic_search(self):

        self.store_sample_document()

        self.collection.add(
            ids=["unrelated_chunk"],
            documents=["Oracle database development"],
            embeddings=[VECTOR_B],
            metadatas=[{
                "document_id": "unrelated_doc",
                "filename": "oracle.txt",
                "chunk_id": 1
            }]
        )

        with patch(
            "tools.semantic_search.generate_query_embedding",
            return_value=VECTOR_A
        ):

            result = semantic_search(
                query="Annual leave benefits",
                top_k=2,
                min_similarity=0.5,
                collection_name=self.collection_name
            )

        self.assertEqual(
            result["returned_results"], 1
        )

        self.assertEqual(
            result["results"][0]["rank"], 1
        )

        self.assertEqual(
            result["results"][0]["metadata"]["filename"],
            "employee_policy.txt"
        )

        self.assertAlmostEqual(
            result["results"][0]["similarity_score"],
            1.0,
            places=5
        )

    # TC11 - Duplicate chunk removal

    def test_duplicate_removal(self):

        results = [
            {"document": "Oracle PL/SQL"},
            {"document": "Oracle PL/SQL"},
            {"document": "Python"}
        ]

        unique_results = remove_duplicate_chunks(
            results
        )

        self.assertEqual(
            len(unique_results), 2
        )

    # TC12 - Retrieval context and sources

    def test_retrieval_context(self):

        self.store_sample_document()

        with patch(
            "tools.semantic_search.generate_query_embedding",
            return_value=VECTOR_A
        ):

            result = retrieve_document_context(
                query="How many annual leaves?",
                collection_name=self.collection_name
            )

        self.assertTrue(
            result["context_available"]
        )

        self.assertIn(
            "24 annual leave days",
            result["context"]
        )

        self.assertEqual(
            len(result["sources"]), 1
        )

        self.assertEqual(
            result["sources"][0]["filename"],
            "employee_policy.txt"
        )

        self.assertLessEqual(
            len(result["context"]),
            12000
        )

        sample = {
            "id": "large_chunk",
            "document": "Oracle " * 100,
            "metadata": {
                "document_id": "doc_1",
                "filename": "oracle.txt",
                "chunk_id": 1
            },
            "similarity_score": 0.9
        }

        limited = build_retrieval_context(
            [sample],
            max_context_chars=100
        )

        self.assertEqual(
            limited["included_chunks"], 0
        )

        self.assertTrue(
            limited["context_limit_reached"]
        )


if __name__ == "__main__":
    unittest.main()
