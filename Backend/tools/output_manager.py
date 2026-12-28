
import re

from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parent.parent

OUTPUT_DIR = BASE_DIR / "generated_files"

SUPPORTED_FORMATS = {
    "pdf",
    "docx",
    "xlsx",
    "pptx",
    "csv",
    "json",
    "txt"
}

MIME_TYPES = {
    "pdf": "application/pdf",

    "docx": (
        "application/vnd.openxmlformats-"
        "officedocument.wordprocessingml.document"
    ),

    "xlsx": (
        "application/vnd.openxmlformats-"
        "officedocument.spreadsheetml.sheet"
    ),

    "pptx": (
        "application/vnd.openxmlformats-"
        "officedocument.presentationml.presentation"
    ),

    "csv": "text/csv",

    "json": "application/json",

    "txt": "text/plain"
}


def initialize_output_directory():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    return {
        "status": "success",
        "output_directory": str(OUTPUT_DIR),
        "message": "Output directory initialized successfully."
    }


def validate_file_format(file_format: str):

    if not isinstance(file_format, str):

        raise ValueError(
            "File format must be a string."
        )

    file_format = (
        file_format.strip()
        .lower()
        .lstrip(".")
    )

    if file_format not in SUPPORTED_FORMATS:

        raise ValueError(
            f"Unsupported file format: {file_format}"
        )

    return file_format


def sanitize_filename(filename: str):

    if not isinstance(filename, str):

        raise ValueError(
            "Filename must be a string."
        )

    if not filename.strip():

        raise ValueError(
            "Filename cannot be empty."
        )

    filename = filename.strip()

    filename = re.sub(
        r"[^a-zA-Z0-9_-]",
        "_",
        filename
    )

    filename = re.sub(
        r"_+",
        "_",
        filename
    )

    filename = filename.strip("_-")

    if not filename:

        filename = "generated_file"

    return filename[:100]


def generate_unique_filename(
    filename: str,
    file_format: str
):

    file_format = validate_file_format(
        file_format
    )

    filename = sanitize_filename(
        filename
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S")

    unique_id = uuid4().hex

    unique_filename = (
        f"{filename}_{timestamp}_"
        f"{unique_id}.{file_format}"
    )

    return unique_filename


def get_safe_output_path(filename: str):

    if not isinstance(filename, str):

        raise ValueError(
            "Filename must be a string."
        )

    if not filename.strip():

        raise ValueError(
            "Filename cannot be empty."
        )

    if (
        "/" in filename
        or "\\" in filename
        or filename in {".", ".."}
        or "\x00" in filename
    ):

        raise ValueError(
            "Invalid filename."
        )

    initialize_output_directory()

    output_directory = OUTPUT_DIR.resolve()

    candidate = output_directory / filename

    if candidate.is_symlink():

        raise ValueError(
            "Symbolic links are not allowed."
        )

    file_path = candidate.resolve()

    if file_path.parent != output_directory:

        raise ValueError(
            "Invalid output file path."
        )

    return file_path


def prepare_output_file(
    filename: str,
    file_format: str
):

    file_format = validate_file_format(
        file_format
    )

    unique_filename = generate_unique_filename(
        filename,
        file_format
    )

    file_path = get_safe_output_path(
        unique_filename
    )

    return {
        "status": "success",
        "filename": unique_filename,
        "file_path": str(file_path),
        "file_format": file_format,
        "mime_type": MIME_TYPES[file_format]
    }


def get_generated_file_info(filename: str):

    file_path = get_safe_output_path(
        filename
    )

    if not file_path.is_file():

        raise FileNotFoundError(
            "Generated file not found."
        )

    file_format = validate_file_format(
        file_path.suffix
    )

    file_stats = file_path.stat()

    modified_at = datetime.fromtimestamp(
        file_stats.st_mtime,
        tz=timezone.utc
    ).isoformat()

    return {
        "status": "success",
        "filename": file_path.name,
        "file_path": str(file_path),
        "file_format": file_format,
        "mime_type": MIME_TYPES[file_format],
        "file_size_bytes": file_stats.st_size,
        "file_size_kb": round(
            file_stats.st_size / 1024,
            2
        ),
        "modified_at": modified_at
    }


def delete_generated_file(
    filename: str,
    confirm: bool = False
):

    if confirm is not True:

        raise ValueError(
            "File deletion requires confirmation."
        )

    file_path = get_safe_output_path(
        filename
    )

    if not file_path.is_file():

        raise FileNotFoundError(
            "Generated file not found."
        )

    validate_file_format(
        file_path.suffix
    )

    file_path.unlink()

    return {
        "status": "success",
        "filename": filename,
        "message": "Generated file deleted successfully."
    }
