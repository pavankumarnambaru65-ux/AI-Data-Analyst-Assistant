
import base64

import re

from email.message import EmailMessage

from email import policy


MAX_SUBJECT_LENGTH = 998

MAX_BODY_LENGTH = 100000


EMAIL_PATTERN = (
    r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
    r"@[A-Za-z0-9-]+"
    r"(?:\.[A-Za-z0-9-]+)+"
)


def validate_email_address(email_address):

    if not isinstance(email_address, str):

        raise ValueError("Invalid email address.")

    email_address = email_address.strip()

    if not re.fullmatch(
        EMAIL_PATTERN,
        email_address
    ):

        raise ValueError("Invalid email address format.")

    return email_address


def validate_subject(subject):

    if not isinstance(subject, str):

        raise ValueError("Invalid email subject.")

    if "\r" in subject or "\n" in subject:

        raise ValueError("Invalid subject characters.")

    subject = subject.strip()

    if not subject:

        raise ValueError("Email subject is required.")

    if len(subject) > MAX_SUBJECT_LENGTH:

        raise ValueError("Email subject is too long.")

    return subject


def validate_body(body):

    if not isinstance(body, str):

        raise ValueError("Invalid email body.")

    if not body.strip():

        raise ValueError("Email body is required.")

    if len(body) > MAX_BODY_LENGTH:

        raise ValueError("Email body is too long.")

    return body


def build_mime_message(
    recipient,
    subject,
    body
):
    """
    Construct a plain-text MIME email message.
    """

    recipient = validate_email_address(
        recipient
    )

    subject = validate_subject(subject)

    body = validate_body(body)

    message = EmailMessage(
        policy=policy.SMTP
    )

    message["To"] = recipient

    message["Subject"] = subject

    message.set_content(
        body,
        subtype="plain",
        charset="utf-8"
    )

    return message


def encode_mime_message(message):
    """
    Convert MIME message into Gmail API raw format.
    """

    if not isinstance(message, EmailMessage):

        raise ValueError("Invalid MIME message.")

    message_bytes = message.as_bytes()

    encoded_message = base64.urlsafe_b64encode(
        message_bytes
    ).decode("ascii")

    return encoded_message


def build_gmail_message(
    recipient,
    subject,
    body
):

    message = build_mime_message(
        recipient=recipient,
        subject=subject,
        body=body
    )

    encoded_message = encode_mime_message(
        message
    )

    return {
        "raw": encoded_message
    }


def build_message_from_reply(reply):

    if not isinstance(reply, dict):

        raise ValueError("Invalid reply object.")

    if reply.get("status") != "success":

        raise ValueError("Reply generation failed.")

    if reply.get("attachment_required"):

        raise ValueError(
            "Required attachment is missing."
        )

    if reply.get("attachments"):

        raise ValueError(
            "Attachments are not supported yet."
        )

    return build_gmail_message(
        recipient=reply.get("recipient"),
        subject=reply.get("subject"),
        body=reply.get("body")
    )


def get_message_builder_capabilities():

    return {
        "mime_message_creation": True,
        "recipient_validation": True,
        "subject_validation": True,
        "body_validation": True,
        "utf8_support": True,
        "base64_encoding": True,
        "reply_integration": True,
        "html_email_support": False,
        "attachment_support": False,
        "thread_integration": False,
        "draft_creation": False,
        "email_sending": False
    }
