
from pathlib import Path

from tools.gmail_auth import get_gmail_service

from tools.gmail_message_builder import (
    build_mime_message,
    encode_mime_message
)


BASE_DIR = Path(__file__).resolve().parent.parent

OUTGOING_ATTACHMENT_DIR = (
    BASE_DIR / "gmail_outgoing_attachments"
)

MAX_ATTACHMENT_SIZE = 10 * 1024 * 1024

MAX_TOTAL_ATTACHMENT_SIZE = 15 * 1024 * 1024

MAX_ATTACHMENTS = 5


SUPPORTED_MIME_TYPES = {
    ".pdf": "application/pdf",
    ".docx": (
        "application/vnd.openxmlformats-"
        "officedocument.wordprocessingml.document"
    ),
    ".xlsx": (
        "application/vnd.openxmlformats-"
        "officedocument.spreadsheetml.sheet"
    ),
    ".csv": "text/csv",
    ".txt": "text/plain",
    ".json": "application/json"
}


def validate_attachment_file(filename):

    if not isinstance(filename, str):
        raise ValueError("Invalid attachment filename.")

    if not filename.strip():
        raise ValueError("Attachment filename is required.")

    if (
        "/" in filename
        or "\\" in filename
        or filename in {".", ".."}
        or any(ord(c) < 32 or ord(c) == 127
               for c in filename)
    ):
        raise ValueError("Invalid attachment filename.")

    root = OUTGOING_ATTACHMENT_DIR.resolve()

    path = (root / filename).resolve()

    if not path.is_relative_to(root):
        raise ValueError("Invalid attachment location.")

    if not path.is_file():
        raise FileNotFoundError(
            "Attachment file not found."
        )

    extension = path.suffix.lower()

    if extension not in SUPPORTED_MIME_TYPES:
        raise ValueError("Unsupported attachment type.")

    file_size = path.stat().st_size

    if file_size == 0:
        raise ValueError("Attachment file is empty.")

    if file_size > MAX_ATTACHMENT_SIZE:
        raise ValueError(
            "Attachment exceeds the 10 MB limit."
        )

    return {
        "filename": filename,
        "file_path": path,
        "file_size_bytes": file_size,
        "mime_type": SUPPORTED_MIME_TYPES[extension]
    }


def read_attachment_file(filename):

    metadata = validate_attachment_file(filename)

    with metadata["file_path"].open("rb") as file:

        content = file.read(
            MAX_ATTACHMENT_SIZE + 1
        )

    if not content:
        raise ValueError("Attachment file is empty.")

    if len(content) > MAX_ATTACHMENT_SIZE:
        raise ValueError("Attachment exceeds size limit.")

    return {
        "filename": metadata["filename"],
        "file_size_bytes": len(content),
        "mime_type": metadata["mime_type"],
        "content": content
    }


def prepare_attachments(filenames):

    if not isinstance(filenames, list):
        raise ValueError(
            "Attachments must be provided as a list."
        )

    if len(filenames) > MAX_ATTACHMENTS:
        raise ValueError(
            "Maximum 5 attachments allowed."
        )

    if any(not isinstance(name, str)
           for name in filenames):
        raise ValueError("Invalid attachment filename.")

    filenames = list(dict.fromkeys(filenames))

    attachments = []

    total_size = 0

    for filename in filenames:

        attachment = read_attachment_file(filename)

        total_size += attachment["file_size_bytes"]

        if total_size > MAX_TOTAL_ATTACHMENT_SIZE:
            raise ValueError(
                "Combined attachments exceed 15 MB."
            )

        attachments.append(attachment)

    return attachments


def build_message_with_attachments(
    recipient,
    subject,
    body,
    filenames
):

    message = build_mime_message(
        recipient=recipient,
        subject=subject,
        body=body
    )

    attachments = prepare_attachments(filenames)

    attachment_metadata = []

    for attachment in attachments:

        maintype, subtype = attachment[
            "mime_type"
        ].split("/", 1)

        message.add_attachment(
            attachment["content"],
            maintype=maintype,
            subtype=subtype,
            filename=attachment["filename"]
        )

        attachment_metadata.append({
            "filename": attachment["filename"],
            "mime_type": attachment["mime_type"],
            "file_size_bytes": attachment[
                "file_size_bytes"
            ]
        })

    return {
        "gmail_message": {
            "raw": encode_mime_message(message)
        },
        "attachments": attachment_metadata,
        "attachment_count": len(attachment_metadata),
        "total_attachment_size_bytes": sum(
            item["file_size_bytes"]
            for item in attachment_metadata
        )
    }


def create_draft_with_attachments(
    recipient,
    subject,
    body,
    filenames
):

    prepared = build_message_with_attachments(
        recipient=recipient,
        subject=subject,
        body=body,
        filenames=filenames
    )

    service = get_gmail_service()

    draft = service.users().drafts().create(
        userId="me",
        body={
            "message": prepared["gmail_message"]
        }
    ).execute()

    return {
        "status": "success",
        "tool": "gmail_draft_with_attachments",
        "draft_id": draft["id"],
        "message_id": draft.get(
            "message", {}
        ).get("id"),
        "recipient": recipient,
        "subject": subject,
        "body": body,
        "attachments": prepared["attachments"],
        "attachment_count": prepared[
            "attachment_count"
        ],
        "total_attachment_size_bytes": prepared[
            "total_attachment_size_bytes"
        ],
        "draft_created": True,
        "email_sent": False,
        "requires_user_review": True,
        "requires_user_approval": True
    }


def create_reply_draft_with_attachments(
    reply,
    filenames
):

    if not isinstance(reply, dict):
        raise ValueError("Invalid reply object.")

    if reply.get("status") != "success":
        raise ValueError("Reply generation failed.")

    if reply.get("attachment_required") and not filenames:
        raise ValueError("Required attachment is missing.")

    result = create_draft_with_attachments(
        recipient=reply.get("recipient"),
        subject=reply.get("subject"),
        body=reply.get("body"),
        filenames=filenames
    )

    result["original_message_id"] = reply.get(
        "message_id"
    )

    result["reply_type"] = reply.get("reply_type")

    return result


def get_outgoing_attachment_capabilities():

    return {
        "supported_extensions": sorted(
            SUPPORTED_MIME_TYPES
        ),
        "max_attachment_size_mb": 10,
        "max_total_attachment_size_mb": 15,
        "max_attachments": MAX_ATTACHMENTS,
        "multiple_attachments": True,
        "mime_attachment_support": True,
        "reply_integration": True,
        "gmail_draft_creation": True,
        "email_sending": False
    }
