
import io
import json
from pathlib import Path

import pandas as pd
import pymupdf
from docx import Document


# -----------------------------
# File Configuration
# -----------------------------

SUPPORTED_EXTENSIONS = {
    ".csv",
    ".xlsx",
    ".pdf",
    ".docx",
    ".txt",
    ".json"
}

MAX_FILE_SIZE = 10 * 1024 * 1024


# -----------------------------
# File Validation
# -----------------------------

def validate_file(filename, contents):

    if not filename:
        raise ValueError("Filename is missing.")

    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file format: {extension}. "
            f"Supported formats: "
            f"{', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    if not contents:
        raise ValueError("Uploaded file is empty.")

    if len(contents) > MAX_FILE_SIZE:
        raise ValueError(
            "File size exceeds the 10 MB limit."
        )

    return extension


# -----------------------------
# File Processing
# -----------------------------

def process_file(filename, contents):

    extension = validate_file(filename, contents)

    try:

        # CSV File Processing

        if extension == ".csv":

            df = pd.read_csv(io.BytesIO(contents))

            result = {
                "file_type": "csv",
                "content_type": "structured",
                "data": df
            }

        # Excel File Processing

        elif extension == ".xlsx":

            df = pd.read_excel(
                io.BytesIO(contents),
                engine="openpyxl"
            )

            result = {
                "file_type": "excel",
                "content_type": "structured",
                "data": df
            }

        # PDF File Processing

        elif extension == ".pdf":

            with pymupdf.open(
                stream=contents,
                filetype="pdf"
            ) as document:

                if document.needs_pass:
                    raise ValueError(
                        "Password-protected PDFs are not supported."
                    )

                text = "\n".join(
                    page.get_text()
                    for page in document
                )

            result = {
                "file_type": "pdf",
                "content_type": "text",
                "data": text
            }

        # Word File Processing

        elif extension == ".docx":

            document = Document(io.BytesIO(contents))

            text = "\n".join(
                paragraph.text
                for paragraph in document.paragraphs
            )

            result = {
                "file_type": "word",
                "content_type": "text",
                "data": text
            }

        # TXT File Processing

        elif extension == ".txt":

            text = contents.decode("utf-8-sig")

            result = {
                "file_type": "txt",
                "content_type": "text",
                "data": text
            }

        # JSON File Processing

        elif extension == ".json":

            json_data = json.loads(contents)

            if (
                isinstance(json_data, list)
                and json_data
                and all(
                    isinstance(item, dict)
                    for item in json_data
                )
            ):

                df = pd.json_normalize(json_data)

                result = {
                    "file_type": "json",
                    "content_type": "structured",
                    "data": df
                }

            else:

                result = {
                    "file_type": "json",
                    "content_type": "json",
                    "data": json_data
                }

    # -----------------------------
    # Error Handling
    # -----------------------------

    except json.JSONDecodeError as e:

        raise ValueError(
            "Invalid JSON file."
        ) from e

    except UnicodeDecodeError as e:

        raise ValueError(
            "Unable to decode file content."
        ) from e

    except pd.errors.EmptyDataError as e:

        raise ValueError(
            "The uploaded dataset is empty."
        ) from e

    except ValueError:

        raise

    except Exception as e:

        raise ValueError(
            f"Unable to process {extension} file."
        ) from e

    # -----------------------------
    # Content Validation
    # -----------------------------

    if result["content_type"] == "structured":

        if result["data"].empty:

            raise ValueError(
                "The uploaded dataset contains no records."
            )

    elif result["content_type"] == "text":

        if not result["data"].strip():

            raise ValueError(
                "No readable text found. "
                "Scanned or image-based documents "
                "may require OCR."
            )

    # -----------------------------
    # Final Response
    # -----------------------------

    result["filename"] = filename
    result["file_size"] = len(contents)

    return result
