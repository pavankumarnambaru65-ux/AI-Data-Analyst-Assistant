
import base64

from email import policy
from email.parser import BytesParser

from tools.gmail_auth import get_gmail_service

from tools.gmail_message_builder import (
    validate_email_address,
    validate_subject,
    validate_body,
    encode_mime_message
)

from tools.gmail_outgoing_attachment_tools import (
    build_message_with_attachments
)


def validate_draft_id(draft_id):

    if not isinstance(draft_id, str):
        raise ValueError("Invalid draft ID.")

    if not draft_id.strip():
        raise ValueError("Draft ID is required.")

    return draft_id.strip()


def list_gmail_drafts(max_results=10):

    if type(max_results) is not int:
        raise ValueError("Invalid max_results.")

    if not 1 <= max_results <= 50:
        raise ValueError(
            "max_results must be between 1 and 50."
        )

    service = get_gmail_service()

    response = service.users().drafts().list(
        userId="me",
        maxResults=max_results
    ).execute()

    drafts = response.get("drafts", [])

    return {
        "status": "success",
        "tool": "gmail_draft_listing",
        "draft_count": len(drafts),
        "drafts": drafts,
        "has_more_results": bool(
            response.get("nextPageToken")
        )
    }


def get_raw_draft(draft_id):

    draft_id = validate_draft_id(draft_id)

    service = get_gmail_service()

    draft = service.users().drafts().get(
        userId="me",
        id=draft_id,
        format="raw"
    ).execute()

    raw = draft.get("message", {}).get("raw")

    if not raw:
        raise ValueError("Draft content unavailable.")

    padding = "=" * (-len(raw) % 4)

    decoded = base64.urlsafe_b64decode(
        raw + padding
    )

    message = BytesParser(
        policy=policy.default
    ).parsebytes(decoded)

    return draft, message


def get_gmail_draft(draft_id):

    draft, message = get_raw_draft(draft_id)

    body_part = message.get_body(
        preferencelist=("plain", "html")
    )

    body = (
        body_part.get_content()
        if body_part is not None
        else ""
    )

    attachments = []

    for attachment in message.iter_attachments():

        content = (
            attachment.get_payload(decode=True)
            or b""
        )

        attachments.append({
            "filename": attachment.get_filename(),
            "mime_type": attachment.get_content_type(),
            "file_size_bytes": len(content)
        })

    return {
        "status": "success",
        "tool": "gmail_draft_retrieval",
        "draft_id": draft["id"],
        "message_id": draft.get(
            "message", {}
        ).get("id"),
        "thread_id": draft.get(
            "message", {}
        ).get("threadId"),
        "recipient": str(message.get("To", "")),
        "subject": str(message.get("Subject", "")),
        "body": body,
        "attachments": attachments,
        "attachment_count": len(attachments),
        "email_sent": False
    }


def update_gmail_draft(
    draft_id,
    recipient=None,
    subject=None,
    body=None,
    filenames=None
):

    draft_id = validate_draft_id(draft_id)

    draft, message = get_raw_draft(draft_id)

    if all(
        value is None
        for value in (
            recipient, subject, body, filenames
        )
    ):
        raise ValueError("No changes provided.")

    if recipient is not None:

        recipient = validate_email_address(
            recipient
        )

        if "To" in message:
            message.replace_header("To", recipient)
        else:
            message["To"] = recipient

    if subject is not None:

        subject = validate_subject(subject)

        if "Subject" in message:
            message.replace_header(
                "Subject", subject
            )
        else:
            message["Subject"] = subject

    if body is not None:

        body = validate_body(body)

        body_part = message.get_body(
            preferencelist=("plain",)
        )

        if body_part is None:
            raise ValueError(
                "Plain-text body unavailable."
            )

        if message.get_body(
            preferencelist=("html",)
        ) is not None:
            raise ValueError(
                "HTML draft body updates "
                "are not supported yet."
            )

        body_part.set_content(
            body,
            subtype="plain",
            charset="utf-8"
        )

    if filenames is not None:

        # Rebuild only supported standalone drafts.

        unsupported_headers = (
            "Cc", "Bcc", "Reply-To",
            "In-Reply-To", "References"
        )

        if any(
            message.get(header)
            for header in unsupported_headers
        ):
            raise ValueError(
                "Complex draft attachment updates "
                "are not supported yet."
            )

        if message.get_body(
            preferencelist=("html",)
        ) is not None:
            raise ValueError(
                "HTML attachment updates "
                "are not supported yet."
            )

        current_body = message.get_body(
            preferencelist=("plain",)
        )

        if current_body is None:
            raise ValueError(
                "Plain-text body unavailable."
            )

        prepared = build_message_with_attachments(
            recipient=str(message.get("To", "")),
            subject=str(message.get("Subject", "")),
            body=current_body.get_content(),
            filenames=filenames
        )

        gmail_message = prepared["gmail_message"]

    else:

        gmail_message = {
            "raw": encode_mime_message(message)
        }

    thread_id = draft.get(
        "message", {}
    ).get("threadId")

    if thread_id:
        gmail_message["threadId"] = thread_id

    service = get_gmail_service()

    updated = service.users().drafts().update(
        userId="me",
        id=draft_id,
        body={
            "message": gmail_message
        }
    ).execute()

    return {
        "status": "success",
        "tool": "gmail_draft_update",
        "draft_id": updated["id"],
        "message_id": updated.get(
            "message", {}
        ).get("id"),
        "draft_updated": True,
        "email_sent": False,
        "requires_user_review": True,
        "requires_user_approval": True
    }


def delete_gmail_draft(
    draft_id,
    confirmed=False
):

    draft_id = validate_draft_id(draft_id)

    if confirmed is not True:

        return {
            "status": "confirmation_required",
            "draft_id": draft_id,
            "draft_deleted": False,
            "message": (
                "Confirm before deleting this draft."
            )
        }

    service = get_gmail_service()

    service.users().drafts().delete(
        userId="me",
        id=draft_id
    ).execute()

    return {
        "status": "success",
        "tool": "gmail_draft_deletion",
        "draft_id": draft_id,
        "draft_deleted": True,
        "message": "Gmail draft deleted successfully."
    }


def get_draft_management_capabilities():

    return {
        "draft_listing": True,
        "draft_retrieval": True,
        "recipient_update": True,
        "subject_update": True,
        "plain_text_body_update": True,
        "attachment_replacement": True,
        "draft_deletion": True,
        "deletion_confirmation_required": True,
        "email_sending": False
    }
