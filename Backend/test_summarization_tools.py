import unittest

from tools.summarization_tools import (
    generate_extractive_summary,
    generate_configurable_summary,
    extract_key_sentences,
    identify_document_topics,
    classify_document,
    summarize_long_document
)

from tools.document_insights import (
    generate_document_insights,
    analyze_document_file
)


class TestSummarizationTools(unittest.TestCase):

    def setUp(self):

        self.text = (
            "Oracle supports database development. "
            "SQL supports database queries. "
            "Python supports data analysis. "
            "Pandas supports data manipulation. "
            "Gemini supports generative AI. "
            "LangChain supports AI applications."
        )

    # TC01 - Extractive summarization

    def test_extractive_summary(self):

        result = generate_extractive_summary(
            self.text,
            num_sentences=3
        )

        self.assertEqual(
            result["summary_sentences"], 3
        )

        self.assertEqual(
            result["original_sentences"], 6
        )

    # TC02 - Configurable summary

    def test_configurable_summary(self):

        result = generate_configurable_summary(
            self.text,
            summary_type="short"
        )

        self.assertEqual(
            result["summary_sentences"], 1
        )

    # TC03 - Custom summary

    def test_custom_summary(self):

        result = generate_configurable_summary(
            self.text,
            summary_type="custom",
            custom_sentences=4
        )

        self.assertEqual(
            result["summary_sentences"], 4
        )

    # TC04 - Key sentence extraction

    def test_key_sentences(self):

        result = extract_key_sentences(
            self.text,
            top_n=3
        )

        self.assertEqual(
            result["returned_sentences"], 3
        )

        self.assertEqual(
            result["key_sentences"][0]["rank"], 1
        )

        self.assertEqual(
            result["key_sentences"][0]["relevance_score"],
            100.0
        )

    # TC05 - Duplicate sentence removal

    def test_duplicate_sentences(self):

        text = (
            "Python supports automation. "
            "Python supports automation. "
            "SQL supports databases."
        )

        result = extract_key_sentences(
            text,
            top_n=10,
            remove_duplicates=True
        )

        self.assertEqual(
            result["returned_sentences"], 2
        )

    # TC06 - Topic identification

    def test_topic_identification(self):

        text = (
            "Oracle SQL and PL/SQL support "
            "database development and query optimization."
        )

        result = identify_document_topics(text)

        self.assertEqual(
            result["primary_topic"],
            "Database Development"
        )

    # TC07 - Resume classification

    def test_resume_classification(self):

        text = (
            "Professional Experience: 4 years. "
            "Technical Skills: Oracle SQL. "
            "Education: Bachelor Degree. "
            "Certifications: Oracle."
        )

        result = classify_document(text)

        self.assertEqual(
            result["primary_category"],
            "Resume"
        )

    # TC08 - Unknown document classification

    def test_unknown_classification(self):

        result = classify_document(
            "The sky is blue."
        )

        self.assertEqual(
            result["primary_category"],
            "Unknown"
        )

    # TC09 - Long document summarization

    def test_long_document_summary(self):

        large_text = " ".join(
            [self.text] * 10
        )

        result = summarize_long_document(
            large_text,
            chunk_size=10,
            sentences_per_chunk=2,
            final_sentences=5
        )

        self.assertEqual(
            result["original_sentences"], 60
        )

        self.assertEqual(
            result["total_chunks"], 6
        )

        self.assertEqual(
            result["intermediate_sentences"], 12
        )

        self.assertEqual(
            result["final_summary_sentences"], 5
        )

    # TC10 - Document intelligence report

    def test_document_insights(self):

        result = generate_document_insights(
            self.text
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertEqual(
            result["report_type"],
            "document_intelligence"
        )

        self.assertEqual(
            result["summary"]["strategy"],
            "direct"
        )

        self.assertIn("keywords", result)

        self.assertIn("insights", result)

    # TC11 - File-based document analysis

    def test_file_analysis(self):

        contents = self.text.encode("utf-8")

        result = analyze_document_file(
            "sample.txt",
            contents
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertEqual(
            result["filename"], "sample.txt"
        )

        self.assertIn(
            "file_information", result
        )

    # TC12 - Empty document validation

    def test_empty_document(self):

        with self.assertRaises(ValueError):

            generate_document_insights("")


if __name__ == "__main__":
    unittest.main()