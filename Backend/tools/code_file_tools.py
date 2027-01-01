
from pathlib import Path


MAX_CODE_FILE_SIZE = 1024 * 1024


SUPPORTED_CODE_EXTENSIONS = {

    ".py",
    ".sql",
    ".pls",
    ".pks",
    ".pkb",
    ".js",
    ".ts",
    ".java",
    ".html",
    ".css",
    ".c",
    ".cpp",
    ".h",
    ".hpp",
    ".sh"
}


def validate_code_file(filename, file_content):

    if not isinstance(filename, str):

        raise ValueError(
            "Filename must be a string."
        )

    filename = filename.strip()

    if not filename:

        raise ValueError(
            "Filename cannot be empty."
        )

    if (
        "/" in filename
        or "\\" in filename
        or any(ord(char) < 32 for char in filename)
    ):

        raise ValueError(
            "Invalid filename."
        )

    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_CODE_EXTENSIONS:

        raise ValueError(
            f"Unsupported code file extension: {extension}"
        )

    if not isinstance(file_content, bytes):

        raise ValueError(
            "File content must be bytes."
        )

    file_size = len(file_content)

    if file_size == 0:

        raise ValueError(
            "Code file is empty."
        )

    if file_size > MAX_CODE_FILE_SIZE:

        raise ValueError(
            "Code file exceeds the 1 MB limit."
        )

    return {
        "status": "success",
        "filename": filename,
        "extension": extension,
        "file_size_bytes": file_size,
        "file_size_kb": round(
            file_size / 1024, 2
        ),
        "is_valid": True
    }


def decode_code_content(file_content):

    try:

        code = file_content.decode("utf-8-sig")

    except UnicodeDecodeError as error:

        raise ValueError(
            "Unable to decode code file as UTF-8."
        ) from error

    if "\x00" in code:

        raise ValueError(
            "Binary content is not supported."
        )

    if not code.strip():

        raise ValueError(
            "Code file contains no readable content."
        )

    return code


def read_code_file(filename, file_content):

    validation = validate_code_file(
        filename,
        file_content
    )

    code = decode_code_content(
        file_content
    )

    lines = code.splitlines()

    non_empty_lines = [
        line for line in lines
        if line.strip()
    ]

    return {
        "status": "success",
        "tool": "code_file_reader",
        "filename": validation["filename"],
        "extension": validation["extension"],
        "file_size_bytes":
            validation["file_size_bytes"],
        "file_size_kb":
            validation["file_size_kb"],
        "code": code,
        "total_lines": len(lines),
        "non_empty_lines": len(non_empty_lines),
        "empty_lines":
            len(lines) - len(non_empty_lines),
        "character_count": len(code),
        "encoding": "utf-8-sig",
        "code_executed": False,
        "external_llm_used": False,
        "content_is_untrusted": True
    }


def get_code_file_capabilities():

    return {
        "tool": "code_file_reader",
        "supported_extensions": sorted(
            SUPPORTED_CODE_EXTENSIONS
        ),
        "total_supported_extensions": len(
            SUPPORTED_CODE_EXTENSIONS
        ),
        "maximum_file_size_mb": 1,
        "file_validation": True,
        "code_reading": True,
        "line_counting": True,
        "binary_content_rejection": True,
        "code_execution": False,
        "external_llm_required": False
    }
