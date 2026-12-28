
from tools.pdf_generator import generate_pdf

from tools.word_generator import generate_word

from tools.excel_generator import generate_excel

from tools.ppt_generator import generate_powerpoint

from tools.export_tools import (
    export_csv,
    export_json,
    export_txt
)

from tools.output_manager import (
    validate_file_format,
    get_generated_file_info,
    delete_generated_file
)


FILE_GENERATORS = {
    "pdf": generate_pdf,
    "docx": generate_word,
    "xlsx": generate_excel,
    "pptx": generate_powerpoint,
    "csv": export_csv,
    "json": export_json,
    "txt": export_txt
}


FORMAT_ALIASES = {
    "word": "docx",
    "excel": "xlsx",
    "powerpoint": "pptx",
    "ppt": "pptx",
    "text": "txt",
    "plain text": "txt"
}


FILE_FORMAT_NAMES = {
    "pdf": "PDF Document",
    "docx": "Word Document",
    "xlsx": "Excel Workbook",
    "pptx": "PowerPoint Presentation",
    "csv": "CSV Dataset",
    "json": "JSON Document",
    "txt": "Plain Text Document"
}


PAYLOAD_SCHEMAS = {
    "pdf": {
        "required": {"title", "sections"},
        "optional": {"subtitle", "author"}
    },

    "docx": {
        "required": {"title", "sections"},
        "optional": {"subtitle", "author"}
    },

    "xlsx": {
        "required": {"sheets"},
        "optional": {"title", "author"}
    },

    "pptx": {
        "required": {"slides"},
        "optional": {"title", "author"}
    },

    "csv": {
        "required": {"headers", "rows"},
        "optional": {"delimiter"}
    },

    "json": {
        "required": {"data"},
        "optional": {"indent"}
    },

    "txt": {
        "required": {"content"},
        "optional": {"title"}
    }
}


def normalize_file_format(file_format: str):

    if not isinstance(file_format, str):

        raise ValueError(
            "File format must be a string."
        )

    file_format = (
        file_format.strip().lower().lstrip(".")
    )

    file_format = FORMAT_ALIASES.get(
        file_format,
        file_format
    )

    return validate_file_format(
        file_format
    )


def validate_generation_payload(
    file_format: str,
    payload: dict
):

    file_format = normalize_file_format(
        file_format
    )

    if not isinstance(payload, dict):

        raise ValueError(
            "File generation payload must be a dictionary."
        )

    if not all(
        isinstance(key, str)
        for key in payload
    ):

        raise ValueError(
            "Payload keys must be strings."
        )

    schema = PAYLOAD_SCHEMAS[
        file_format
    ]

    required_parameters = schema["required"]

    optional_parameters = schema["optional"]

    supplied_parameters = set(
        payload.keys()
    )

    missing_parameters = (
        required_parameters
        - supplied_parameters
    )

    if missing_parameters:

        raise ValueError(
            "Missing required parameters: "
            + ", ".join(sorted(missing_parameters))
        )

    allowed_parameters = (
        required_parameters
        | optional_parameters
    )

    unknown_parameters = (
        supplied_parameters
        - allowed_parameters
    )

    if unknown_parameters:

        raise ValueError(
            "Unknown parameters: "
            + ", ".join(sorted(unknown_parameters))
        )

    return payload


def get_supported_file_formats():

    formats = []

    for file_format in FILE_GENERATORS:

        schema = PAYLOAD_SCHEMAS[
            file_format
        ]

        formats.append({
            "file_format": file_format,

            "format_name": FILE_FORMAT_NAMES[
                file_format
            ],

            "generator": FILE_GENERATORS[
                file_format
            ].__name__,

            "required_parameters": sorted(
                schema["required"]
            ),

            "optional_parameters": sorted(
                schema["optional"]
            )
        })

    return {
        "status": "success",
        "total_formats": len(formats),
        "supported_formats": formats
    }


def get_file_format_details(
    file_format: str
):

    file_format = normalize_file_format(
        file_format
    )

    schema = PAYLOAD_SCHEMAS[
        file_format
    ]

    return {
        "status": "success",

        "file_format": file_format,

        "format_name": FILE_FORMAT_NAMES[
            file_format
        ],

        "generator": FILE_GENERATORS[
            file_format
        ].__name__,

        "required_parameters": sorted(
            schema["required"]
        ),

        "optional_parameters": sorted(
            schema["optional"]
        )
    }


def generate_file(
    file_format: str,
    filename: str,
    payload: dict
):

    normalized_format = normalize_file_format(
        file_format
    )

    if not isinstance(filename, str):

        raise ValueError(
            "Filename must be a string."
        )

    if not filename.strip():

        raise ValueError(
            "Filename cannot be empty."
        )

    validated_payload = validate_generation_payload(
        normalized_format,
        payload
    )

    generator = FILE_GENERATORS[
        normalized_format
    ]

    result = generator(
        filename=filename,
        **validated_payload
    )

    if not isinstance(result, dict):

        raise RuntimeError(
            "Invalid file generator response."
        )

    if result.get("status") != "success":

        raise RuntimeError(
            "File generation was unsuccessful."
        )

    return {
        **result,

        "operation": "file_generation",

        "format_name": FILE_FORMAT_NAMES[
            normalized_format
        ],

        "generator": generator.__name__,

        "file_generated": True
    }


def get_file_generation_status(
    filename: str
):

    return get_generated_file_info(
        filename
    )


def remove_generated_file(
    filename: str,
    confirm: bool = False
):

    return delete_generated_file(
        filename=filename,
        confirm=confirm
    )
