
import unittest
import tempfile
import csv
import json

from pathlib import Path

from unittest.mock import patch

import pymupdf as fitz

from docx import Document

from openpyxl import load_workbook

from pptx import Presentation

from tools.output_manager import (
    initialize_output_directory,
    prepare_output_file,
    get_safe_output_path,
    get_generated_file_info,
    delete_generated_file
)

from tools.pdf_generator import generate_pdf

from tools.word_generator import generate_word

from tools.excel_generator import generate_excel

from tools.ppt_generator import generate_powerpoint

from tools.export_tools import (
    export_csv,
    export_json,
    export_txt
)

from tools.file_generation_engine import (
    generate_file,
    get_supported_file_formats,
    get_file_format_details,
    normalize_file_format
)


class TestFileGenerationTools(unittest.TestCase):

    def setUp(self):

        self.temp_directory = (
            tempfile.TemporaryDirectory()
        )

        self.addCleanup(
            self.temp_directory.cleanup
        )

        self.output_directory = (
            Path(self.temp_directory.name)
            / "generated_files"
        )

        self.output_patch = patch(
            "tools.output_manager.OUTPUT_DIR",
            self.output_directory
        )

        self.output_patch.start()

        self.addCleanup(
            self.output_patch.stop
        )

        initialize_output_directory()

        self.headers = [
            "Employee ID",
            "Name",
            "Salary"
        ]

        self.rows = [
            [101, "Pavan", 60000],
            [102, "Kiran", 50000],
            [103, "Ravi", 55000]
        ]

        self.sections = [
            {
                "type": "heading",
                "text": "Employee Analysis"
            },
            {
                "type": "paragraph",
                "text": "Total employees: 3"
            },
            {
                "type": "table",
                "headers": self.headers,
                "rows": self.rows
            }
        ]
    
    def test_01_output_directory_initialization(self):

        result = initialize_output_directory()

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertTrue(
            self.output_directory.exists()
        )

        self.assertTrue(
            self.output_directory.is_dir()
        )

        self.assertEqual(
            Path(result["output_directory"]),
            self.output_directory
        )

    
    def test_02_unique_filenames_and_path_safety(self):

        first = prepare_output_file(
            "Employee Report",
            "pdf"
        )

        second = prepare_output_file(
            "Employee Report",
            "pdf"
        )

        self.assertNotEqual(
            first["filename"],
            second["filename"]
        )

        self.assertTrue(
            first["filename"].endswith(".pdf")
        )

        self.assertEqual(
            Path(first["file_path"]).parent,
            self.output_directory.resolve()
        )

        self.assertFalse(
            Path(first["file_path"]).exists()
        )

        with self.assertRaises(ValueError):

            get_safe_output_path(
                "../outside.pdf"
            )

        with self.assertRaises(ValueError):

            prepare_output_file(
                "Report",
                "mp4"
            )

    
    def test_03_pdf_generation(self):

        result = generate_pdf(
            filename="Test_PDF",
            title="Employee Report",
            sections=self.sections
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["file_format"],
            "pdf"
        )

        self.assertTrue(
            Path(result["file_path"]).is_file()
        )

        self.assertGreater(
            result["file_size_bytes"],
            0
        )

        with fitz.open(
            result["file_path"]
        ) as document:

            self.assertGreaterEqual(
                len(document),
                1
            )

            text = "\n".join(
                page.get_text()
                for page in document
            )

        self.assertIn(
            "Employee Report",
            text
        )

        self.assertIn(
            "Employee Analysis",
            text
        )

        self.assertIn(
            "Pavan",
            text
        )

        self.assertIn(
            "60000",
            text
        )

    
    def test_04_word_generation(self):

        result = generate_word(
            filename="Test_Word",
            title="Employee Report",
            sections=self.sections
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["file_format"],
            "docx"
        )

        document = Document(
            result["file_path"]
        )

        text = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
        )

        self.assertIn(
            "Employee Report",
            text
        )

        self.assertIn(
            "Total employees: 3",
            text
        )

        self.assertEqual(
            len(document.tables),
            1
        )

        table = document.tables[0]

        self.assertEqual(
            len(table.rows),
            4
        )

        self.assertEqual(
            table.cell(1, 1).text,
            "Pavan"
        )

        self.assertEqual(
            table.cell(1, 2).text,
            "60000"
        )

    
    def test_05_excel_generation(self):

        sheets = [
            {
                "name": "Employees",
                "headers": self.headers,
                "rows": self.rows,

                "summaries": [
                    {
                        "operation": "sum",
                        "column": 3,
                        "label": "Total Salary"
                    }
                ],

                "number_formats": {
                    3: "#,##0.00"
                },

                "chart": {
                    "type": "bar",
                    "category_column": 2,
                    "value_column": 3,
                    "title": "Salary Comparison"
                }
            },

            {
                "name": "Summary",
                "headers": [
                    "Metric",
                    "Value"
                ],
                "rows": [
                    ["Total Employees", 3],
                    ["Total Salary", 165000],
                    ["Formula Text", "=SUM(A1:A5)"]
                ]
            }
        ]

        result = generate_excel(
            filename="Test_Excel",
            sheets=sheets
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["total_sheets"],
            2
        )

        workbook = load_workbook(
            result["file_path"],
            data_only=False
        )

        self.addCleanup(
            workbook.close
        )

        self.assertEqual(
            workbook.sheetnames,
            ["Employees", "Summary"]
        )

        worksheet = workbook["Employees"]

        self.assertEqual(
            worksheet["B2"].value,
            "Pavan"
        )

        self.assertEqual(
            worksheet["C2"].value,
            60000
        )

        self.assertEqual(
            worksheet["C5"].value,
            "=SUM(C2:C4)"
        )

        self.assertEqual(
            worksheet["C5"].data_type,
            "f"
        )

        self.assertEqual(
            worksheet.freeze_panes,
            "A2"
        )

        self.assertEqual(
            worksheet.auto_filter.ref,
            "A1:C4"
        )

        self.assertEqual(
            worksheet["C2"].number_format,
            "#,##0.00"
        )

        self.assertEqual(
            len(worksheet._charts),
            1
        )

        formula_text = workbook["Summary"]["B4"]

        self.assertEqual(
            formula_text.value,
            "=SUM(A1:A5)"
        )

        self.assertEqual(
            formula_text.data_type,
            "s"
        )

    
    def test_06_powerpoint_generation(self):

        slides = [
            {
                "type": "title",
                "title": "Employee Report",
                "subtitle": "Salary Analysis"
            },
            {
                "type": "content",
                "title": "Summary",
                "bullets": [
                    "Total employees: 3",
                    "Total salary: 165000"
                ]
            },
            {
                "type": "table",
                "title": "Employee Details",
                "headers": self.headers,
                "rows": self.rows
            },
            {
                "type": "chart",
                "title": "Salary Comparison",
                "chart_type": "bar",
                "categories": [
                    "Pavan",
                    "Kiran",
                    "Ravi"
                ],
                "values": [
                    60000,
                    50000,
                    55000
                ]
            }
        ]

        result = generate_powerpoint(
            filename="Test_Presentation",
            slides=slides
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["total_slides"],
            4
        )

        presentation = Presentation(
            result["file_path"]
        )

        self.assertEqual(
            len(presentation.slides),
            4
        )

        title_text = "\n".join(
            shape.text
            for shape in presentation.slides[0].shapes
            if shape.has_text_frame
        )

        self.assertIn(
            "Employee Report",
            title_text
        )

        tables = [
            shape.table
            for shape in presentation.slides[2].shapes
            if shape.has_table
        ]

        self.assertEqual(
            len(tables),
            1
        )

        self.assertEqual(
            tables[0].cell(1, 1).text,
            "Pavan"
        )

        charts = [
            shape.chart
            for shape in presentation.slides[3].shapes
            if shape.has_chart
        ]

        self.assertEqual(
            len(charts),
            1
        )

        self.assertEqual(
            list(charts[0].series[0].values),
            [60000, 50000, 55000]
        )

    
    def test_07_csv_export(self):

        result = export_csv(
            filename="Test_CSV",
            headers=["Name", "Value"],
            rows=[
                ["Pavan", 60000],
                ["Formula", "=SUM(A1:A5)"],
                ["Negative Number", -500],
                ["Empty Value", None]
            ]
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["total_rows"],
            4
        )

        self.assertEqual(
            result["total_columns"],
            2
        )

        with open(
            result["file_path"],
            encoding="utf-8-sig",
            newline=""
        ) as file:

            records = list(
                csv.reader(file)
            )

        self.assertEqual(
            records[0],
            ["Name", "Value"]
        )

        self.assertEqual(
            records[1],
            ["Pavan", "60000"]
        )

        self.assertEqual(
            records[2][1],
            "'=SUM(A1:A5)"
        )

        self.assertEqual(
            records[3][1],
            "-500"
        )

        self.assertEqual(
            records[4][1],
            ""
        )

    
    def test_08_json_export(self):

        data = {
            "project": "OmniAgent AI",
            "total_employees": 3,
            "total_salary": 165000,
            "language": "తెలుగు",
            "active": True,
            "description": None
        }

        result = export_json(
            filename="Test_JSON",
            data=data
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["file_format"],
            "json"
        )

        with open(
            result["file_path"],
            encoding="utf-8"
        ) as file:

            loaded_data = json.load(file)

        self.assertEqual(
            loaded_data,
            data
        )

        self.assertEqual(
            loaded_data["language"],
            "తెలుగు"
        )

        self.assertTrue(
            loaded_data["active"]
        )

        self.assertIsNone(
            loaded_data["description"]
        )

    
    def test_09_txt_export(self):

        content = (
            "OmniAgent AI Project\n"
            "File generation module\n"
            "తెలుగు మరియు English"
        )

        result = export_txt(
            filename="Test_TXT",
            title="Project Summary",
            content=content
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["file_format"],
            "txt"
        )

        saved_content = Path(
            result["file_path"]
        ).read_text(
            encoding="utf-8"
        )

        self.assertIn(
            "Project Summary",
            saved_content
        )

        self.assertIn(
            content,
            saved_content
        )

        self.assertEqual(
            result["total_characters"],
            len(saved_content)
        )

        self.assertEqual(
            result["total_words"],
            len(saved_content.split())
        )

        self.assertEqual(
            result["file_size_bytes"],
            len(saved_content.encode("utf-8"))
        )

    
    def test_10_unified_file_generation_engine(self):

        capabilities = get_supported_file_formats()

        self.assertEqual(
            capabilities["total_formats"],
            7
        )

        expected_formats = {
            "pdf",
            "docx",
            "xlsx",
            "pptx",
            "csv",
            "json",
            "txt"
        }

        actual_formats = {
            item["file_format"]
            for item in capabilities["supported_formats"]
        }

        self.assertEqual(
            actual_formats,
            expected_formats
        )

        aliases = {
            "WORD": "docx",
            "Excel": "xlsx",
            "powerpoint": "pptx",
            ".PDF": "pdf",
            "text": "txt"
        }

        for alias, expected in aliases.items():

            with self.subTest(alias=alias):

                self.assertEqual(
                    normalize_file_format(alias),
                    expected
                )

        details = get_file_format_details(
            "word"
        )

        self.assertEqual(
            details["generator"],
            "generate_word"
        )

        self.assertIn(
            "sections",
            details["required_parameters"]
        )

        result = generate_file(
            file_format="text",
            filename="Unified_Test",
            payload={
                "title": "Engine Test",
                "content": "Unified engine works."
            }
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["file_format"],
            "txt"
        )

        self.assertTrue(
            result["file_generated"]
        )

        self.assertEqual(
            result["generator"],
            "export_txt"
        )

        self.assertTrue(
            Path(result["file_path"]).is_file()
        )

    
    def test_11_invalid_requests_and_cleanup(self):

        with self.assertRaises(ValueError):

            generate_file(
                file_format="mp4",
                filename="Invalid",
                payload={}
            )

        with self.assertRaises(ValueError):

            generate_file(
                file_format="pdf",
                filename="Invalid",
                payload={
                    "title": "Missing Sections"
                }
            )

        with self.assertRaises(ValueError):

            generate_file(
                file_format="txt",
                filename="Invalid",
                payload={
                    "content": "Sample",
                    "unknown_parameter": True
                }
            )

        with self.assertRaises(ValueError):

            generate_file(
                file_format="txt",
                filename="",
                payload={
                    "content": "Sample"
                }
            )

        with self.assertRaises(ValueError):

            export_csv(
                filename="Invalid_CSV",
                headers=["Name", "Salary"],
                rows=[
                    ["Pavan", 60000],
                    ["Kiran"]
                ]
            )

        with self.assertRaises(ValueError):

            export_json(
                filename="Invalid_JSON",
                data={
                    "value": float("nan")
                }
            )

        with self.assertRaises(ValueError):

            export_txt(
                filename="Invalid_TXT",
                content=""
            )

        with self.assertRaises(ValueError):

            generate_excel(
                filename="Invalid_Excel",
                sheets=[
                    {
                        "name": "Invalid/Sheet",
                        "headers": ["Name"],
                        "rows": [["Pavan"]]
                    }
                ]
            )

        with self.assertRaises(ValueError):

            generate_powerpoint(
                filename="Invalid_PPT",
                slides=[
                    {
                        "type": "chart",
                        "chart_type": "pie",
                        "categories": ["A", "B"],
                        "values": [100, -50]
                    }
                ]
            )

        remaining_files = list(
            self.output_directory.iterdir()
        )

        self.assertEqual(
            remaining_files,
            []
        )

    
    def test_12_file_metadata_and_deletion(self):

        result = export_txt(
            filename="Deletion_Test",
            content="Temporary test document."
        )

        filename = result["filename"]

        file_path = Path(
            result["file_path"]
        )

        metadata = get_generated_file_info(
            filename
        )

        self.assertEqual(
            metadata["filename"],
            filename
        )

        self.assertEqual(
            metadata["file_format"],
            "txt"
        )

        self.assertEqual(
            metadata["mime_type"],
            "text/plain"
        )

        self.assertEqual(
            metadata["file_size_bytes"],
            file_path.stat().st_size
        )

        with self.assertRaises(ValueError):

            delete_generated_file(
                filename=filename,
                confirm=False
            )

        self.assertTrue(
            file_path.exists()
        )

        deletion = delete_generated_file(
            filename=filename,
            confirm=True
        )

        self.assertEqual(
            deletion["status"],
            "success"
        )

        self.assertFalse(
            file_path.exists()
        )

        with self.assertRaises(FileNotFoundError):

            get_generated_file_info(
                filename
            )


if __name__ == "__main__":

    unittest.main(verbosity=2)
