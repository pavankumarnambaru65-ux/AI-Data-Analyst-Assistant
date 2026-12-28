
import csv
import json
import math

from pathlib import Path
from datetime import date, datetime

from tools.output_manager import (
    prepare_output_file,
    get_generated_file_info
)


MAX_CSV_ROWS = 100000

MAX_CSV_COLUMNS = 100

MAX_EXPORT_BYTES = 10 * 1024 * 1024

SUPPORTED_DELIMITERS = {
    ",",
    ";",
    "\t",
    "|"
}


def validate_export_size(file_path):

    file_path = Path(file_path)

    file_size = file_path.stat().st_size

    if file_size > MAX_EXPORT_BYTES:

        raise ValueError(
            "Export file exceeds the maximum 10 MB limit."
        )

    return file_size


def sanitize_csv_value(value):

    if value is None:

        return ""

    if isinstance(value, bool):

        return value

    if isinstance(value, (int, float)):

        if isinstance(value, float):

            if not math.isfinite(value):

                return ""

        return value

    if isinstance(value, (date, datetime)):

        return value.isoformat()

    if not isinstance(value, str):

        raise ValueError(
            f"Unsupported CSV value type: {type(value).__name__}"
        )

    if value.lstrip().startswith(
        ("=", "+", "-", "@")
    ) or value.startswith(
        ("\t", "\r", "\n")
    ):

        return "'" + value

    return value


def export_csv(
    filename: str,
    headers: list,
    rows: list,
    delimiter: str = ","
):

    if not isinstance(headers, list) or not headers:

        raise ValueError(
            "CSV headers cannot be empty."
        )

    if not isinstance(rows, list):

        raise ValueError(
            "CSV rows must be a list."
        )

    if len(headers) > MAX_CSV_COLUMNS:

        raise ValueError(
            "Maximum CSV column limit exceeded."
        )

    if len(rows) > MAX_CSV_ROWS:

        raise ValueError(
            "Maximum CSV row limit exceeded."
        )

    if delimiter not in SUPPORTED_DELIMITERS:

        raise ValueError(
            "Unsupported CSV delimiter."
        )

    for header in headers:

        if not isinstance(header, str) or not header.strip():

            raise ValueError(
                "CSV headers must be non-empty strings."
            )

    output = prepare_output_file(
        filename,
        "csv"
    )

    try:

        with open(
            output["file_path"],
            mode="w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            writer = csv.writer(
                file,
                delimiter=delimiter
            )

            writer.writerow([
                sanitize_csv_value(header)
                for header in headers
            ])

            for row in rows:

                if not isinstance(row, (list, tuple)):

                    raise ValueError(
                        "Each CSV row must be a list or tuple."
                    )

                if len(row) != len(headers):

                    raise ValueError(
                        "Row length must match headers."
                    )

                safe_row = [
                    sanitize_csv_value(value)
                    for value in row
                ]

                writer.writerow(safe_row)

                if file.tell() > MAX_EXPORT_BYTES:

                    raise ValueError(
                        "CSV export exceeds the size limit."
                    )

        validate_export_size(
            output["file_path"]
        )

        file_info = get_generated_file_info(
            output["filename"]
        )

    except Exception:

        Path(output["file_path"]).unlink(
            missing_ok=True
        )

        raise

    return {
        **file_info,
        "total_rows": len(rows),
        "total_columns": len(headers),
        "delimiter": delimiter,
        "encoding": "utf-8-sig",
        "message": "CSV exported successfully."
    }


def json_serializer(value):

    if isinstance(value, (date, datetime)):

        return value.isoformat()

    raise TypeError(
        f"Object of type {type(value).__name__} "
        "is not JSON serializable."
    )


def export_json(
    filename: str,
    data,
    indent: int = 4
):

    if not isinstance(data, (dict, list)):

        raise ValueError(
            "JSON export requires a dictionary or list."
        )

    if type(indent) is not int or not 0 <= indent <= 8:

        raise ValueError(
            "JSON indentation must be between 0 and 8."
        )

    output = prepare_output_file(
        filename,
        "json"
    )

    try:

        encoder = json.JSONEncoder(
            ensure_ascii=False,
            indent=indent,
            default=json_serializer,
            allow_nan=False
        )

        total_bytes = 0

        with open(
            output["file_path"],
            mode="w",
            encoding="utf-8",
            newline=""
        ) as file:

            for chunk in encoder.iterencode(data):

                total_bytes += len(
                    chunk.encode("utf-8")
                )

                if total_bytes > MAX_EXPORT_BYTES:

                    raise ValueError(
                        "JSON export exceeds the size limit."
                    )

                file.write(chunk)

        validate_export_size(
            output["file_path"]
        )

        file_info = get_generated_file_info(
            output["filename"]
        )

    except Exception:

        Path(output["file_path"]).unlink(
            missing_ok=True
        )

        raise

    return {
        **file_info,
        "data_type": type(data).__name__,
        "total_items": len(data),
        "indentation": indent,
        "encoding": "utf-8",
        "message": "JSON exported successfully."
    }


def export_txt(
    filename: str,
    content: str,
    title: str = ""
):

    if not isinstance(content, str):

        raise ValueError(
            "TXT content must be a string."
        )

    if not content.strip():

        raise ValueError(
            "TXT content cannot be empty."
        )

    if not isinstance(title, str):

        raise ValueError(
            "TXT title must be a string."
        )

    if title.strip():

        final_content = (
            title.strip()
            + "\n"
            + "=" * min(len(title.strip()), 80)
            + "\n\n"
            + content
        )

    else:

        final_content = content

    content_size = len(
        final_content.encode("utf-8")
    )

    if content_size > MAX_EXPORT_BYTES:

        raise ValueError(
            "TXT content exceeds the size limit."
        )

    output = prepare_output_file(
        filename,
        "txt"
    )

    try:

        with open(
            output["file_path"],
            mode="w",
            encoding="utf-8",
            newline=""
        ) as file:

            file.write(final_content)

        validate_export_size(
            output["file_path"]
        )

        file_info = get_generated_file_info(
            output["filename"]
        )

    except Exception:

        Path(output["file_path"]).unlink(
            missing_ok=True
        )

        raise

    return {
        **file_info,
        "document_title": title,
        "total_characters": len(final_content),
        "total_words": len(final_content.split()),
        "total_lines": len(final_content.splitlines()),
        "encoding": "utf-8",
        "message": "TXT exported successfully."
    }
