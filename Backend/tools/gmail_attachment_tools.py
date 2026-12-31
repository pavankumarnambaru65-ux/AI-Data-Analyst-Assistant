
import os
import base64
import uuid

from pathlib import Path

from tools.gmail_auth import get_gmail_service
from tools.gmail_content_tools import get_full_email


BASE_DIR = Path(__file__).resolve().parent.parent

ATTACHMENT_DIR = BASE_DIR / "gmail_attachments"

MAX_ATTACHMENT_SIZE = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".xlsx",
    ".csv",
    ".txt",
    ".json"
}


def validate_attachment(filename, size_bytes):
    """
    Validate attachment filename, type and size.
    """

    if not isinstance(filename, str) or not filename:
        raise ValueError("Attachment filename is required.")

    if (
        "/" in filename
        or "\\" in filename
        or any(ord(char) < 32 for char in filename)
        or filename in {".", ".."}
    ):
        raise ValueError("Invalid attachment filename.")

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported attachment type: {extension}"
        )

    if type(size_bytes) is not int or size_bytes < 0:
        raise ValueError("Invalid attachment size.")

    if size_bytes > MAX_ATTACHMENT_SIZE:
        raise ValueError(
            "Attachment exceeds the 10 MB limit."
        )

    return extension


def decode_attachment_data(data):
    """
    Decode Gmail attachment data into bytes.
    """

    if not isinstance(data, str):
        raise ValueError("Invalid attachment data.")

    max_encoded_size = (
        4 * ((MAX_ATTACHMENT_SIZE + 2) // 3)
    )

    if len(data) > max_encoded_size:
        raise ValueError("Encoded attachment is too large.")

    padding = "=" * (-len(data) % 4)

    decoded_data = base64.b64decode(
        data + padding,
        altchars=b"-_",
        validate=True
    )

    if len(decoded_data) > MAX_ATTACHMENT_SIZE:
        raise ValueError("Decoded attachment is too large.")

    return decoded_data


def download_attachment(
    message_id,
    attachment_id,
    filename,
    size_bytes
):
    """
    Download a Gmail attachment securely.
    """

    if not isinstance(message_id, str) or not message_id.strip():
        raise ValueError("Message ID is required.")

    if not isinstance(attachment_id, str) or not attachment_id.strip():
        raise ValueError("Attachment ID is required.")

    extension = validate_attachment(
        filename,
        size_bytes
    )

    service = get_gmail_service()

    response = (
        service.users()
        .messages()
        .attachments()
        .get(
            userId="me",
            messageId=message_id,
            id=attachment_id
        )
        .execute()
    )

    data = response.get("data")

    if data is None:
        raise ValueError("Attachment data not found.")

    file_content = decode_attachment_data(data)

    ATTACHMENT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    os.chmod(ATTACHMENT_DIR, 0o700)

    unique_filename = (
        f"{uuid.uuid4().hex}{extension}"
    )

    file_path = ATTACHMENT_DIR / unique_filename

    fd = os.open(
        file_path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o600
    )

    with os.fdopen(fd, "wb") as file:
        file.write(file_content)

    return {
        "status": "success",
        "tool": "gmail_attachment_download",
        "original_filename": filename,
        "saved_filename": unique_filename,
        "file_path": str(file_path),
        "size_bytes": len(file_content),
        "file_type": extension,
        "content_is_untrusted": True
    }


def download_email_attachments(message_id):
    """
    Download supported attachments from an email.
    """

    email = get_full_email(message_id)

    downloaded_files = []
    skipped_files = []

    for attachment in email["attachments"]:

        filename = attachment["filename"]

        attachment_id = attachment["attachment_id"]

        if not attachment_id:

            skipped_files.append({
                "filename": filename,
                "reason": "No external attachment ID."
            })

            continue

        try:

            result = download_attachment(
                message_id=message_id,
                attachment_id=attachment_id,
                filename=filename,
                size_bytes=attachment["size_bytes"]
            )

            downloaded_files.append(result)

        except Exception as error:

            skipped_files.append({
                "filename": filename,
                "reason": type(error).__name__
            })

    return {
        "status": (
            "success" if downloaded_files
            else "no_files_downloaded"
        ),
        "message_id": message_id,
        "total_attachments": email["attachment_count"],
        "downloaded_count": len(downloaded_files),
        "skipped_count": len(skipped_files),
        "downloaded_files": downloaded_files,
        "skipped_files": skipped_files
    }
