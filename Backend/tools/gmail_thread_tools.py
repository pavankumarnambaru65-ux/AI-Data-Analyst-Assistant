
import re

from email.utils import parseaddr

from tools.gmail_auth import get_gmail_service

from tools.gmail_message_builder import (
    build_mime_message,
    encode_mime_message,
    validate_email_address
)

from tools.gmail_outgoing_attachment_tools import (
    prepare_attachments
)

from tools.gmail_reply_tools import (
    generate_reply_subject
)


MESSAGE_ID_PATTERN = r"<[^<>\s]+>"


def validate_message_id(message_id):

    if not isinstance(message_id, str):
        raise ValueError("Invalid Gmail message ID.")

    if not message_id.strip():
        raise ValueError("Message ID is required.")

    return message_id.strip()


def get_thread_information(message_id):

    message_id = validate_message_id(message_id)

    service = get_gmail_service()

    email = service.users().messages().get(
        userId="me",
        id=message_id,
        format="metadata",
        metadataHeaders=[
            "From",
            "Reply-To",
            "To",
            "Subject",
            "Message-ID",
            "References",
            "In-Reply-To"
        ]
    ).execute()

    headers = {
        header["name"].lower(): header["value"]
        for header in email.get(
            "payload", {}
        ).get("headers", [])
    }

    return {
        "status": "success",
        "message_id": email["id"],
        "thread_id": email.get("threadId"),
        "sender": headers.get("from", ""),
        "reply_to": headers.get("reply-to", ""),
        "recipient": headers.get("to", ""),
        "subject": headers.get("subject", ""),
        "internet_message_id": headers.get(
            "message-id", ""
        ),
        "references": headers.get(
            "references", ""
        ),
        "in_reply_to": headers.get(
            "in-reply-to", ""
        )
    }


def get_thread_messages(thread_id):

    if not isinstance(thread_id, str):
        raise ValueError("Invalid thread ID.")

    if not thread_id.strip():
        raise ValueError("Thread ID is required.")

    service = get_gmail_service()

    thread = service.users().threads().get(
        userId="me",
        id=thread_id.strip(),
        format="metadata",
        metadataHeaders=[
            "From", "To", "Subject", "Date"
        ]
    ).execute()

    messages = []

    for email in thread.get("messages", []):

        headers = {
            header["name"].lower(): header["value"]
            for header in email.get(
                "payload", {}
            ).get("headers", [])
        }

        messages.append({
            "message_id": email["id"],
            "sender": headers.get("from", ""),
            "recipient": headers.get("to", ""),
            "subject": headers.get("subject", ""),
            "date": headers.get("date", ""),
            "labels": email.get("labelIds", [])
        })

    return {
        "status": "success",
        "thread_id": thread["id"],
        "message_count": len(messages),
        "messages": messages
    }


def resolve_reply_recipient(thread_information):

    sender = (
        thread_information.get("reply_to")
        or thread_information.get("sender")
    )

    if not isinstance(sender, str):
        raise ValueError("Invalid reply recipient.")

    if "\r" in sender or "\n" in sender:
        raise ValueError("Invalid recipient header.")

    # This version supports a single recipient.
    if "," in sender or ";" in sender:
        raise ValueError(
            "Multiple reply recipients are not supported."
        )

    _, email_address = parseaddr(sender)

    return validate_email_address(email_address)


def build_reply_references(
    existing_references,
    internet_message_id
):

    if not isinstance(internet_message_id, str):
        raise ValueError("Invalid internet Message-ID.")

    internet_message_id = internet_message_id.strip()

    if not re.fullmatch(
        MESSAGE_ID_PATTERN,
        internet_message_id
    ):
        raise ValueError(
            "Valid original Message-ID is required."
        )

    references = re.findall(
        MESSAGE_ID_PATTERN,
        existing_references or ""
    )

    references.append(internet_message_id)

    references = list(dict.fromkeys(references))

    return " ".join(references)


def build_thread_reply_message(
    thread_information,
    body,
    filenames=None
):

    thread_id = thread_information.get("thread_id")

    if not thread_id:
        raise ValueError("Original thread ID unavailable.")

    recipient = resolve_reply_recipient(
        thread_information
    )

    original_subject = thread_information.get(
        "subject", ""
    )

    if not original_subject.strip():
        raise ValueError(
            "Subjectless replies are not supported yet."
        )

    subject = generate_reply_subject(
        original_subject
    )

    internet_message_id = thread_information.get(
        "internet_message_id", ""
    ).strip()

    references = build_reply_references(
        thread_information.get("references")
        or thread_information.get("in_reply_to", ""),
        internet_message_id
    )

    message = build_mime_message(
        recipient=recipient,
        subject=subject,
        body=body
    )

    message["In-Reply-To"] = internet_message_id

    message["References"] = references

    attachments = prepare_attachments(
        [] if filenames is None else filenames
    )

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
            "raw": encode_mime_message(message),
            "threadId": thread_id
        },
        "recipient": recipient,
        "subject": subject,
        "body": body,
        "thread_id": thread_id,
        "attachments": attachment_metadata,
        "attachment_count": len(attachment_metadata)
    }


def create_thread_reply_draft(
    message_id,
    body,
    filenames=None
):

    thread_information = get_thread_information(
        message_id
    )

    prepared = build_thread_reply_message(
        thread_information=thread_information,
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

    actual_thread_id = draft.get(
        "message", {}
    ).get("threadId")

    thread_verified = (
        actual_thread_id == prepared["thread_id"]
    )

    return {
        "status": (
            "success"
            if thread_verified
            else "thread_verification_required"
        ),
        "tool": "gmail_thread_reply_draft",
        "draft_id": draft["id"],
        "message_id": draft.get(
            "message", {}
        ).get("id"),
        "original_message_id": message_id,
        "expected_thread_id": prepared["thread_id"],
        "thread_id": actual_thread_id,
        "recipient": prepared["recipient"],
        "subject": prepared["subject"],
        "body": prepared["body"],
        "attachments": prepared["attachments"],
        "attachment_count": prepared[
            "attachment_count"
        ],
        "thread_link_verified": thread_verified,
        "draft_created": True,
        "email_sent": False,
        "requires_user_review": True,
        "requires_user_approval": True
    }


def get_thread_integration_capabilities():

    return {
        "thread_information_retrieval": True,
        "thread_message_listing": True,
        "reply_to_header_support": True,
        "in_reply_to_support": True,
        "references_header_support": True,
        "thread_reply_draft_creation": True,
        "attachment_support": True,
        "thread_verification": True,
        "reply_all_support": False,
        "email_sending": False
    }
