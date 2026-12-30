
import os
import json
import unittest

from unittest.mock import patch, MagicMock

from tools.search_config import (
    get_search_configuration,
    get_search_api_key
)

from tools.web_search_tools import (
    validate_search_query,
    validate_search_topic,
    validate_search_depth,
    validate_max_results,
    search_web
)

from tools.search_result_processor import (
    process_search_results,
    validate_relevance_score,
    extract_source_domain
)

from tools.webpage_extractor import (
    validate_extraction_url,
    clean_webpage_content,
    extract_webpage
)

from tools.search_ranker import (
    rank_search_results,
    domain_matches
)

from tools.citation_tools import (
    build_source_references,
    build_research_context,
    extract_citation_ids,
    validate_answer_citations
)

from tools.web_research_engine import (
    quick_research,
    deep_research,
    validate_research_answer
)


class TestWebResearchTools(unittest.TestCase):

    def setUp(self):

        self.raw_response = {
            "status": "success",
            "provider": "Tavily",
            "query": "Oracle APEX",
            "topic": "general",
            "results": [
                {
                    "title": "Oracle APEX",
                    "url": "https://apex.oracle.com/",
                    "content": "Low-code development platform.",
                    "score": 0.98
                },
                {
                    "title": "Oracle Documentation",
                    "url": "https://docs.oracle.com/apex",
                    "content": "Official technical documentation.",
                    "score": 0.95
                },
                {
                    "title": "Oracle Developer Guide",
                    "url": "https://docs.oracle.com/guide",
                    "content": "Developer reference guide.",
                    "score": 0.85
                },
                {
                    "title": "Technology Blog",
                    "url": "https://example.com/blog",
                    "content": "General technology information.",
                    "score": 0.40
                }
            ]
        }

        self.processed_response = process_search_results(
            self.raw_response
        )

        self.ranked_response = rank_search_results(
            self.processed_response,
            minimum_score=0.5,
            top_n=3
        )

    # TC01: Search configuration

    def test_01_search_configuration(self):

        with patch.dict(
            os.environ,
            {"TAVILY_API_KEY": "mock-api-key"}
        ):

            config = get_search_configuration()

            self.assertEqual(
                config["provider"],
                "Tavily"
            )

            self.assertTrue(
                config["api_key_configured"]
            )

            self.assertEqual(
                config["default_search_depth"],
                "basic"
            )

            self.assertEqual(
                get_search_api_key(),
                "mock-api-key"
            )

        with patch.dict(
            os.environ,
            {"TAVILY_API_KEY": ""}
        ):

            with self.assertRaises(ValueError):

                get_search_api_key()

    # TC02: Input validation

    def test_02_search_input_validation(self):

        self.assertEqual(
            validate_search_query("  Oracle APEX  "),
            "Oracle APEX"
        )

        self.assertEqual(
            validate_search_topic("NEWS"),
            "news"
        )

        self.assertEqual(
            validate_search_depth("BASIC"),
            "basic"
        )

        self.assertEqual(
            validate_max_results(5),
            5
        )

        with self.assertRaises(ValueError):
            validate_search_query("")

        with self.assertRaises(ValueError):
            validate_search_query("a" * 501)

        with self.assertRaises(ValueError):
            validate_search_topic("invalid")

        with self.assertRaises(ValueError):
            validate_search_depth("invalid")

        with self.assertRaises(ValueError):
            validate_max_results(20)

        with self.assertRaises(ValueError):
            validate_max_results(True)

        with patch(
            "tools.web_search_tools.get_search_client"
        ) as mock_client:

            result = search_web("")

            self.assertEqual(
                result["status"],
                "error"
            )

            self.assertEqual(
                result["error_type"],
                "validation_error"
            )

            mock_client.assert_not_called()

    # TC03: Mocked Tavily search

    @patch("tools.web_search_tools.get_search_client")
    def test_03_mocked_web_search(self, mock_client):

        client = MagicMock()

        client.search.return_value = {
            "results": self.raw_response["results"]
        }

        mock_client.return_value = client

        result = search_web(
            "Oracle APEX",
            max_results=3
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["total_results"],
            3
        )

        client.search.assert_called_once_with(
            query="Oracle APEX",
            topic="general",
            search_depth="basic",
            max_results=3,
            include_answer=False,
            include_raw_content=False,
            include_images=False
        )

        client.search.side_effect = RuntimeError(
            "Simulated API failure"
        )

        failed_result = search_web("Oracle APEX")

        self.assertEqual(
            failed_result["status"],
            "error"
        )

        self.assertEqual(
            failed_result["error_type"],
            "search_api_error"
        )

    # TC04: Search result processing

    def test_04_search_result_processing(self):

        sample = {
            **self.raw_response,
            "results": [
                *self.raw_response["results"],
                {
                    "title": "Duplicate",
                    "url": "https://apex.oracle.com/#overview",
                    "content": "Duplicate page.",
                    "score": 0.90
                },
                {
                    "title": "Invalid URL",
                    "url": "javascript:alert(1)",
                    "score": 0.80
                }
            ]
        }

        result = process_search_results(sample)

        self.assertEqual(
            result["total_raw_results"],
            6
        )

        self.assertEqual(
            result["total_processed_results"],
            4
        )

        self.assertEqual(
            result["duplicate_results_removed"],
            1
        )

        self.assertEqual(
            result["invalid_results_removed"],
            1
        )

        self.assertEqual(
            result["results"][0]["result_id"],
            1
        )

        self.assertEqual(
            extract_source_domain(
                "https://docs.oracle.com/apex"
            ),
            "docs.oracle.com"
        )

        self.assertIsNone(
            validate_relevance_score(1.5)
        )

        self.assertIsNone(
            validate_relevance_score(float("nan"))
        )

    # TC05: URL and content validation

    def test_05_webpage_validation(self):

        self.assertEqual(
            validate_extraction_url(
                "https://apex.oracle.com/"
            ),
            "https://apex.oracle.com/"
        )

        invalid_urls = [
            "http://apex.oracle.com/",
            "https://localhost/",
            "https://127.0.0.1/",
            "https://192.168.1.1/",
            "https://server.internal/",
            "https://example.com:8080/",
            "https://user:password@example.com/"
        ]

        for url in invalid_urls:

            with self.subTest(url=url):

                with self.assertRaises(ValueError):

                    validate_extraction_url(url)

        cleaned = clean_webpage_content(
            "Oracle   APEX\n\nLow-code   platform"
        )

        self.assertEqual(
            cleaned,
            "Oracle APEX\nLow-code platform"
        )

        self.assertEqual(
            clean_webpage_content(
                "Oracle APEX",
                max_content_length=6
            ),
            "Oracle"
        )

    # TC06: Mocked webpage extraction

    @patch("tools.webpage_extractor.get_search_client")
    def test_06_mocked_webpage_extraction(
        self,
        mock_client
    ):

        client = MagicMock()

        client.extract.return_value = {
            "results": [
                {
                    "url": "https://apex.oracle.com/",
                    "raw_content": (
                        "Oracle APEX is a low-code "
                        "application development platform."
                    )
                }
            ],
            "failed_results": []
        }

        mock_client.return_value = client

        result = extract_webpage(
            "https://apex.oracle.com/"
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["total_extracted"],
            1
        )

        self.assertEqual(
            result["total_failed"],
            0
        )

        self.assertTrue(
            result["results"][0]["content_is_untrusted"]
        )

        client.extract.assert_called_once_with(
            urls=["https://apex.oracle.com/"],
            extract_depth="basic"
        )

    # TC07: Ranking and source diversity

    def test_07_search_result_ranking(self):

        result = rank_search_results(
            self.processed_response,
            minimum_score=0.8,
            top_n=3,
            max_per_domain=1
        )

        self.assertEqual(
            result["total_input_results"],
            4
        )

        self.assertEqual(
            result["removed_by_score"],
            1
        )

        self.assertEqual(
            result["removed_by_diversity"],
            1
        )

        self.assertEqual(
            result["total_ranked_results"],
            2
        )

        self.assertEqual(
            result["results"][0]["rank"],
            1
        )

        self.assertEqual(
            result["results"][0]["relevance_score"],
            0.98
        )

    # TC08: Domain filtering

    def test_08_domain_filtering(self):

        self.assertTrue(
            domain_matches(
                "docs.oracle.com",
                "oracle.com"
            )
        )

        self.assertFalse(
            domain_matches(
                "fakeoracle.com",
                "oracle.com"
            )
        )

        result = rank_search_results(
            self.processed_response,
            minimum_score=0,
            include_domains=["oracle.com"],
            exclude_domains=["docs.oracle.com"]
        )

        self.assertEqual(
            result["total_ranked_results"],
            1
        )

        self.assertEqual(
            result["results"][0]["domain"],
            "apex.oracle.com"
        )

    # TC09: References and research context

    def test_09_source_references_and_context(self):

        reference_response = build_source_references(
            self.ranked_response
        )

        self.assertEqual(
            reference_response["status"],
            "success"
        )

        self.assertEqual(
            reference_response["total_sources"],
            3
        )

        sources = reference_response["sources"]

        self.assertEqual(
            sources[0]["citation_id"],
            "[1]"
        )

        extracted_pages = [
            {
                "url": "https://apex.oracle.com/",
                "content": "Detailed Oracle APEX content."
            }
        ]

        context = build_research_context(
            sources,
            extracted_pages=extracted_pages
        )

        self.assertEqual(
            context["total_context_sources"],
            3
        )

        self.assertTrue(
            context["content_is_untrusted"]
        )

        entries = json.loads(
            context["research_context"]
        )

        self.assertEqual(
            entries[0]["content"],
            "Detailed Oracle APEX content."
        )

        self.assertEqual(
            entries[0]["content_type"],
            "extracted_webpage"
        )

        self.assertEqual(
            entries[1]["content_type"],
            "search_description"
        )

        limited_context = build_research_context(
            sources,
            max_context_length=100
        )

        self.assertTrue(
            limited_context["context_truncated"]
        )

        self.assertLessEqual(
            limited_context["context_length"],
            100
        )

    # TC10: Citation validation

    def test_10_citation_validation(self):

        available_ids = ["[1]", "[2]", "[3]"]

        answer = "Oracle APEX [1]. Documentation [2]."

        result = validate_answer_citations(
            answer,
            available_ids
        )

        self.assertTrue(
            result["all_citations_valid"]
        )

        self.assertEqual(
            result["unused_citations"],
            ["[3]"]
        )

        invalid_answer = "Oracle APEX [1]. Source [9]."

        invalid_result = validate_answer_citations(
            invalid_answer,
            available_ids
        )

        self.assertFalse(
            invalid_result["all_citations_valid"]
        )

        self.assertEqual(
            invalid_result["invalid_citations"],
            ["[9]"]
        )

        self.assertEqual(
            extract_citation_ids(
                "Oracle [1], APEX [1], Guide [2]"
            ),
            ["[1]", "[2]"]
        )

        no_citations = validate_answer_citations(
            "Answer without references.",
            available_ids
        )

        self.assertFalse(
            no_citations["all_citations_valid"]
        )

    # TC11: Quick research workflow

    @patch("tools.web_research_engine.extract_webpages")
    @patch("tools.web_search_tools.get_search_client")
    def test_11_quick_research_workflow(
        self,
        mock_client,
        mock_extraction
    ):

        client = MagicMock()

        client.search.return_value = {
            "results": self.raw_response["results"]
        }

        mock_client.return_value = client

        result = quick_research(
            "Oracle APEX",
            top_n=3
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["mode"],
            "quick"
        )

        self.assertTrue(
            result["research_ready"]
        )

        self.assertEqual(
            result["total_sources"],
            3
        )

        self.assertFalse(
            result["extraction_metadata"]["attempted"]
        )

        client.search.assert_called_once()

        mock_extraction.assert_not_called()

        answer_result = validate_research_answer(
            "Oracle APEX is low-code [1].",
            result
        )

        self.assertTrue(
            answer_result["answer_citations_valid"]
        )

        self.assertEqual(
            len(answer_result["cited_sources"]),
            1
        )

    # TC12: Deep research and fallback

    @patch("tools.webpage_extractor.get_search_client")
    @patch("tools.web_search_tools.get_search_client")
    def test_12_deep_research_and_fallback(
        self,
        mock_search_client,
        mock_extract_client
    ):

        search_client = MagicMock()

        search_client.search.return_value = {
            "results": self.raw_response["results"]
        }

        mock_search_client.return_value = search_client

        extract_client = MagicMock()

        extract_client.extract.return_value = {
            "results": [
                {
                    "url": "https://apex.oracle.com/",
                    "raw_content": (
                        "Detailed Oracle APEX information."
                    )
                }
            ],
            "failed_results": [
                {
                    "url": "https://docs.oracle.com/apex"
                }
            ]
        }

        mock_extract_client.return_value = extract_client

        result = deep_research(
            "Oracle APEX",
            top_n=3,
            extraction_limit=2
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertTrue(
            result["research_ready"]
        )

        self.assertEqual(
            result["mode"],
            "deep"
        )

        metadata = result["extraction_metadata"]

        self.assertTrue(metadata["attempted"])

        self.assertEqual(
            metadata["requested_urls"],
            2
        )

        self.assertEqual(
            metadata["extracted_pages"],
            1
        )

        self.assertEqual(
            len(metadata["failed_urls"]),
            1
        )

        self.assertTrue(result["warnings"])

        entries = json.loads(
            result["research_context"]
        )

        self.assertEqual(
            entries[0]["content_type"],
            "extracted_webpage"
        )

        self.assertEqual(
            entries[1]["content_type"],
            "search_description"
        )

        # Simulate complete extraction failure.

        extract_client.extract.side_effect = (
            RuntimeError("Simulated extraction failure")
        )

        fallback_result = deep_research(
            "Oracle APEX",
            extraction_limit=2
        )

        self.assertEqual(
            fallback_result["status"],
            "success"
        )

        self.assertTrue(
            fallback_result["research_ready"]
        )

        self.assertEqual(
            fallback_result[
                "extraction_metadata"
            ]["extracted_pages"],
            0
        )

        fallback_entries = json.loads(
            fallback_result["research_context"]
        )

        self.assertTrue(
            all(
                entry["content_type"]
                == "search_description"
                for entry in fallback_entries
            )
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
