
from pathlib import Path

from tools.gmail_attachment_tools import (
    ATTACHMENT_DIR,
    MAX_ATTACHMENT_SIZE,
    download_email_attachments
)

from tools.document_insights import (
    analyze_document_file
)

from tools.file_tools import process_file

from tools.data_tools import get_dataset_overview


DOCUMENT_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt"
}

DATA_EXTENSIONS = {
    ".csv",
    ".xlsx",
    ".json"
}


def identify_attachment_type(filename):
    """
    Identify attachment processing category.
    """

    if not isinstance(filename, str):
        raise ValueError("Invalid filename.")

    extension = Path(filename).suffix.lower()

    if extension in DOCUMENT_EXTENSIONS:
        return "document"

    if extension in DATA_EXTENSIONS:
        return "data"

    raise ValueError(
        f"Unsupported attachment type: {extension}"
    )


def process_downloaded_attachment(
    file_path,
    original_filename=None
):
    """
    Process a downloaded Gmail attachment.
    """

    path = Path(file_path).resolve()

    attachment_directory = ATTACHMENT_DIR.resolve()

    # Restrict processing to Gmail attachment folder

    if not path.is_relative_to(attachment_directory):
        raise ValueError(
            "File is outside the Gmail attachment directory."
        )

    if not path.is_file():
        raise FileNotFoundError(
            "Downloaded attachment not found."
        )

    if path.stat().st_size > MAX_ATTACHMENT_SIZE:
        raise ValueError(
            "Attachment exceeds the 10 MB limit."
        )

    filename = original_filename or path.name

    if (
        Path(filename).suffix.lower()
        != path.suffix.lower()
    ):
        raise ValueError("File extension mismatch.")

    attachment_type = identify_attachment_type(
        filename
    )

    with path.open("rb") as file:
        contents = file.read(MAX_ATTACHMENT_SIZE + 1)

    if not contents:
        raise ValueError("Attachment is empty.")

    if len(contents) > MAX_ATTACHMENT_SIZE:
        raise ValueError("Attachment is too large.")

    # Document processing

    if attachment_type == "document":

        analysis = analyze_document_file(
            filename=filename,
            contents=contents,
            summary_type="medium",
            top_keywords=10,
            top_topics=5,
            top_sentences=5,
            include_structured_information=True
        )

        processing_type = "document_analysis"

    # Data processing

    else:

        processed_file = process_file(
            filename=filename,
            contents=contents
        )

        if processed_file["content_type"] == "structured":

            dataframe = processed_file["data"]

            analysis = {
                "dataset_overview": (
                    get_dataset_overview(dataframe)
                )
            }

            processing_type = "structured_data_analysis"

        elif processed_file["content_type"] == "json":

            json_data = processed_file["data"]

            analysis = {
                "json_type": type(json_data).__name__,
                "total_items": (
                    len(json_data)
                    if isinstance(json_data, (dict, list))
                    else None
                ),
                "top_level_keys": (
                    list(json_data.keys())[:50]
                    if isinstance(json_data, dict)
                    else []
                )
            }

            processing_type = "json_analysis"

        else:

            raise ValueError(
                "Unsupported processed content type."
            )

    return {
        "status": "success",
        "tool": "gmail_document_processor",
        "filename": filename,
        "attachment_type": attachment_type,
        "processing_type": processing_type,
        "file_size_bytes": len(contents),
        "analysis": analysis,
        "content_is_untrusted": True
    }


def process_email_attachments(message_id):
    """
    Download and analyze supported email attachments.
    """

    download_result = download_email_attachments(
        message_id
    )

    processed_files = []
    failed_files = []

    for attachment in download_result["downloaded_files"]:

        try:

            result = process_downloaded_attachment(
                file_path=attachment["file_path"],
                original_filename=attachment[
                    "original_filename"
                ]
            )

            processed_files.append(result)

        except Exception as error:

            failed_files.append({
                "filename": attachment[
                    "original_filename"
                ],
                "error_type": type(error).__name__
            })

    return {
        "status": (
            "success"
            if processed_files
            else "no_files_processed"
        ),
        "tool": "gmail_attachment_analysis",
        "message_id": message_id,
        "total_attachments": download_result[
            "total_attachments"
        ],
        "downloaded_count": download_result[
            "downloaded_count"
        ],
        "processed_count": len(processed_files),
        "failed_count": len(failed_files),
        "skipped_count": download_result[
            "skipped_count"
        ],
        "processed_files": processed_files,
        "failed_files": failed_files,
        "skipped_files": download_result[
            "skipped_files"
        ]
    }


def get_attachment_processing_capabilities():
    """
    Return supported attachment capabilities.
    """

    return {
        "document_extensions": sorted(
            DOCUMENT_EXTENSIONS
        ),
        "data_extensions": sorted(
            DATA_EXTENSIONS
        ),
        "max_file_size_mb": 10,
        "document_analysis": True,
        "document_summarization": True,
        "keyword_extraction": True,
        "structured_information_extraction": True,
        "dataset_overview": True,
        "json_analysis": True,
        "external_llm_required": False
    }
