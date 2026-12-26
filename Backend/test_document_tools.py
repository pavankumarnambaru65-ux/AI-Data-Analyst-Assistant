import unittest
import io
import pymupdf

from docx import Document

from tools.document_tools import (
    get_document_statistics,
    extract_document_content,
    extract_keywords,
    chunk_text,
    extract_structured_information,
    search_document,
    search_pdf_pages,
    compare_documents,
    compare_document_lines
)


class TestDocumentTools(unittest.TestCase):

    def setUp(self):

        self.text = (
            "Oracle supports databases.\n\n"
            "Python supports automation."
        )

    # TC01 - Document Statistics

    def test_document_statistics(self):

        result = get_document_statistics(
            self.text,
            filename="sample.txt"
        )

        self.assertEqual(result["total_words"], 6)
        self.assertEqual(result["unique_words"], 5)
        self.assertEqual(result["total_sentences"], 2)
        self.assertEqual(result["total_paragraphs"], 2)
        self.assertEqual(result["file_type"], "txt")

    # TC02 - Empty Document

    def test_empty_document(self):

        with self.assertRaises(ValueError):

            get_document_statistics("")

    # TC03 - TXT Extraction

    def test_txt_extraction(self):

        contents = self.text.encode("utf-8")

        result = extract_document_content(
            "sample.txt",
            contents
        )

        self.assertEqual(result["file_type"], "txt")
        self.assertEqual(result["text"], self.text)
        self.assertEqual(result["encoding"], "UTF-8")
        self.assertEqual(result["line_count"], 3)

    # TC04 - PDF Extraction

    def test_pdf_extraction(self):

        with pymupdf.open() as pdf:

            page = pdf.new_page()

            page.insert_text(
                (72, 72),
                "Oracle supports databases."
            )

            pdf.new_page()

            pdf.set_metadata({
                "title": "Sample Report",
                "author": "Test Author"
            })

            contents = pdf.tobytes()

        result = extract_document_content(
            "sample.pdf",
            contents
        )

        self.assertEqual(result["page_count"], 2)

        self.assertIn(
            "Oracle",
            result["text"]
        )

        self.assertEqual(
            result["metadata"]["title"],
            "Sample Report"
        )

        self.assertEqual(result["empty_pages"], [2])

    # TC05 - Word Extraction

    def test_word_extraction(self):

        document = Document()

        document.add_heading(
            "Employee Report",
            level=1
        )

        document.add_paragraph(
            "Employee salary information."
        )

        table = document.add_table(
            rows=2,
            cols=2
        )

        table.cell(0, 0).text = "Employee"
        table.cell(0, 1).text = "Salary"
        table.cell(1, 0).text = "Pavan"
        table.cell(1, 1).text = "60000"

        buffer = io.BytesIO()

        document.save(buffer)

        result = extract_document_content(
            "sample.docx",
            buffer.getvalue()
        )

        self.assertEqual(result["heading_count"], 1)
        self.assertEqual(result["table_count"], 1)

        self.assertEqual(
            result["tables"][0]["data"][1],
            ["Pavan", "60000"]
        )

    # TC06 - Unsupported File Type

    def test_unsupported_file_type(self):

        with self.assertRaises(ValueError):

            extract_document_content(
                "sample.exe",
                b"sample content"
            )

    # TC07 - Keyword Extraction

    def test_keyword_extraction(self):

        text = (
            "Python Python Python "
            "SQL SQL Oracle"
        )

        result = extract_keywords(
            text,
            top_n=3
        )

        self.assertEqual(
            result["keywords"][0]["keyword"],
            "python"
        )

        self.assertEqual(
            result["keywords"][0]["frequency"],
            3
        )

        self.assertEqual(
            result["unique_keywords"],
            3
        )

    # TC08 - Custom Stop Words

    def test_custom_stop_words(self):

        text = "Python supports SQL and Oracle."

        result = extract_keywords(
            text,
            custom_stop_words=["supports"]
        )

        keywords = [
            item["keyword"]
            for item in result["keywords"]
        ]

        self.assertNotIn("supports", keywords)
        self.assertNotIn("and", keywords)
        self.assertIn("python", keywords)

    # TC09 - Invalid Top N

    def test_invalid_top_n(self):

        with self.assertRaises(ValueError):

            extract_keywords(
                self.text,
                top_n=0
            )

    # TC10 - Text Chunking with Overlap

    def test_text_chunking(self):

        text = "one two three four five six seven eight"

        result = chunk_text(
            text,
            chunk_size=4,
            overlap=2
        )

        self.assertEqual(result["total_words"], 8)
        self.assertEqual(result["total_chunks"], 3)

        self.assertEqual(
            result["chunks"][0]["text"],
            "one two three four"
        )

        self.assertEqual(
            result["chunks"][1]["text"],
            "three four five six"
        )

        self.assertEqual(
            result["chunks"][-1]["end_word"],
            8
        )

    # TC11 - Chunking Without Overlap

    def test_chunking_without_overlap(self):

        text = "one two three four five six"

        result = chunk_text(
            text,
            chunk_size=3,
            overlap=0
        )

        self.assertEqual(
            result["total_chunks"],
            2
        )

        self.assertEqual(
            result["chunks"][1]["text"],
            "four five six"
        )

    # TC12 - Invalid Chunk Overlap

    def test_invalid_overlap(self):

        with self.assertRaises(ValueError):

            chunk_text(
                self.text,
                chunk_size=5,
                overlap=5
            )

    # TC13 - Structured Information Extraction

    def test_structured_information(self):

        text = (
            "Email: test@example.com. "
            "Phone: +91 98765 43210. "
            "Date: 25/12/2026. "
            "Website: https://example.com. "
            "Salary: INR 1500000. "
            "Growth: 25%. "
            "Experience: 4 years. "
            "Invoice No: INV-2026-101."
        )

        result = extract_structured_information(
            text
        )

        information = result[
            "extracted_information"
        ]

        self.assertEqual(
            information["emails"],
            ["test@example.com"]
        )

        self.assertEqual(
            information["phone_numbers"],
            ["+91 98765 43210"]
        )

        self.assertEqual(
            information["dates"],
            ["25/12/2026"]
        )

        self.assertEqual(
            information["urls"],
            ["https://example.com"]
        )

        self.assertEqual(
            information["currency_amounts"],
            ["INR 1500000"]
        )

        self.assertEqual(
            information["percentages"],
            ["25%"]
        )

        self.assertEqual(
            information["experience"],
            ["4 years"]
        )

        self.assertEqual(
            information["invoice_numbers"],
            ["INV-2026-101"]
        )

        self.assertEqual(
            result["total_items_extracted"],
            8
        )

    # TC14 - Duplicate Information Removal

    def test_duplicate_information(self):

        text = (
            "Contact test@example.com "
            "or test@example.com."
        )

        result = extract_structured_information(
            text,
            information_types=["emails"]
        )

        self.assertEqual(
            result["total_items_extracted"],
            1
        )

    # TC15 - Document Search

    def test_document_search(self):

        text = "Oracle supports SQL.\nOracle supports PL/SQL."

        result = search_document(
            text,
            "oracle"
        )

        self.assertEqual(
            result["total_matches"],
            2
        )

        self.assertTrue(
            result["match_found"]
        )

        line_numbers = [
            item["line_number"]
            for item in result["matches"]
        ]

        self.assertEqual(
            line_numbers,
            [1, 2]
        )

    # TC16 - Whole Word Search

    def test_whole_word_search(self):

        text = "Data Database Metadata data"

        result = search_document(
            text,
            "data",
            whole_word=True
        )

        self.assertEqual(
            result["total_matches"],
            2
        )

    # TC17 - PDF Page Search

    def test_pdf_page_search(self):

        document = {
            "filename": "sample.pdf",
            "file_type": "pdf",
            "pages": [
                {
                    "page_number": 1,
                    "text": "Oracle supports SQL."
                },
                {
                    "page_number": 2,
                    "text": "Python supports automation."
                },
                {
                    "page_number": 3,
                    "text": "Oracle supports PL/SQL."
                }
            ]
        }

        result = search_pdf_pages(
            document,
            "Oracle"
        )

        self.assertEqual(
            result["total_pages"],
            3
        )

        self.assertEqual(
            result["total_matching_pages"],
            2
        )

        self.assertEqual(
            result["total_matches"],
            2
        )

        pages = [
            page["page_number"]
            for page in result["matching_pages"]
        ]

        self.assertEqual(pages, [1, 3])

    # TC18 - Document Comparison

    def test_document_comparison(self):

        text1 = "Oracle SQL Python Tableau"
        text2 = "Oracle SQL Python APEX GenAI"

        result = compare_documents(
            text1,
            text2
        )

        self.assertEqual(
            result["jaccard_similarity"],
            50.0
        )

        self.assertEqual(
            result["common_word_count"],
            3
        )

        self.assertEqual(
            result["added_words"],
            ["apex", "genai"]
        )

        self.assertEqual(
            result["removed_words"],
            ["tableau"]
        )

    # TC19 - Identical Documents

    def test_identical_documents(self):

        result = compare_documents(
            self.text,
            self.text
        )

        self.assertEqual(
            result["jaccard_similarity"],
            100.0
        )

        self.assertEqual(
            result["sequence_similarity"],
            100.0
        )

    # TC20 - Line-by-line Comparison

    def test_line_comparison(self):

        old_text = (
            "Oracle SQL\n"
            "PL/SQL\n"
            "Tableau\n"
            "Oracle EBS"
        )

        new_text = (
            "Oracle SQL\n"
            "PL/SQL\n"
            "Power BI\n"
            "Oracle EBS\n"
            "Python\n"
            "Oracle APEX"
        )

        result = compare_document_lines(
            old_text,
            new_text
        )

        self.assertEqual(
            result["unchanged_lines"],
            3
        )

        self.assertEqual(
            result["added_lines"],
            2
        )

        self.assertEqual(
            result["modified_blocks"],
            1
        )

        self.assertEqual(
            result["total_change_blocks"],
            2
        )


if __name__ == "__main__":

    unittest.main()