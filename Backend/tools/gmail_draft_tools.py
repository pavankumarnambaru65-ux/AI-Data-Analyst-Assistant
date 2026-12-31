
from tools.gmail_auth import get_gmail_service

from tools.gmail_message_builder import (
    build_gmail_message,
    build_message_from_reply
)


def create_gmail_draft(
    recipient,
    subject,
    body
):
    """
    Create a Gmail draft without sending it.
    """

    gmail_message = build_gmail_message(
        recipient=recipient,
        subject=subject,
        body=body
    )

    service = get_gmail_service()

    draft = service.users().drafts().create(
        userId="me",
        body={
            "message": gmail_message
        }
    ).execute()

    return {
        "status": "success",
        "tool": "gmail_draft_creation",
        "draft_id": draft["id"],
        "message_id": draft.get(
            "message", {}
        ).get("id"),
        "recipient": recipient,
        "subject": subject,
        "body": body,
        "draft_created": True,
        "email_sent": False,
        "requires_user_review": True,
        "requires_user_approval": True,
        "message": "Gmail draft created successfully."
    }


def create_draft_from_reply(reply):
    """
    Create a Gmail draft from a generated reply.
    """

    gmail_message = build_message_from_reply(
        reply
    )

    service = get_gmail_service()

    draft = service.users().drafts().create(
        userId="me",
        body={
            "message": gmail_message
        }
    ).execute()

    return {
        "status": "success",
        "tool": "gmail_reply_draft_creation",
        "draft_id": draft["id"],
        "message_id": draft.get(
            "message", {}
        ).get("id"),
        "original_message_id": reply.get(
            "message_id"
        ),
        "recipient": reply["recipient"],
        "subject": reply["subject"],
        "body": reply["body"],
        "reply_type": reply.get("reply_type"),
        "draft_created": True,
        "email_sent": False,
        "requires_user_review": True,
        "requires_user_approval": True,
        "message": "Reply draft created successfully."
    }


def get_draft_creation_capabilities():

    return {
        "gmail_draft_creation": True,
        "reply_to_draft_conversion": True,
        "recipient_validation": True,
        "plain_text_email_support": True,
        "attachment_support": False,
        "thread_integration": False,
        "draft_update": False,
        "draft_deletion": False,
        "email_sending": False,
        "user_approval_required_for_sending": True
    }
