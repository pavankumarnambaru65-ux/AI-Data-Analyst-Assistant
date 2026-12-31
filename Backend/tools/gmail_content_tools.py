
import base64

from tools.gmail_auth import get_gmail_service


def decode_email_data(data):
    """
    Decode Gmail Base64URL encoded content.
    """

    if not data:
        return ""

    padding = "=" * (-len(data) % 4)

    decoded_data = base64.urlsafe_b64decode(
        data + padding
    )

    return decoded_data.decode(
        "utf-8",
        errors="replace"
    )


def extract_email_body(payload):
    """
    Extract plain text and HTML email content.
    """

    plain_text = []
    html_text = []

    def process_part(part):

        filename = part.get("filename", "")

        # Skip file attachments
        if filename:
            return

        mime_type = part.get("mimeType", "")

        body = part.get("body", {})

        data = body.get("data", "")

        if data:

            decoded_content = decode_email_data(data)

            if mime_type == "text/plain":
                plain_text.append(decoded_content)

            elif mime_type == "text/html":
                html_text.append(decoded_content)

        for child_part in part.get("parts", []):
            process_part(child_part)

    process_part(payload)

    return {
        "plain_text": "\n".join(plain_text),
        "html_text": "\n".join(html_text)
    }


def extract_attachment_details(payload):
    """
    Extract attachment metadata from email.
    """

    attachments = []

    def process_part(part):

        filename = part.get("filename", "")

        body = part.get("body", {})

        attachment_id = body.get("attachmentId")

        if filename:

            attachments.append({
                "filename": filename,
                "mime_type": part.get("mimeType"),
                "size_bytes": body.get("size", 0),
                "attachment_id": attachment_id,
                "inline_data_available": bool(
                    body.get("data")
                )
            })

        for child_part in part.get("parts", []):
            process_part(child_part)

    process_part(payload)

    return attachments


def get_full_email(message_id):
    """
    Retrieve complete email content and
    attachment metadata.
    """

    if (
        not isinstance(message_id, str)
        or not message_id.strip()
    ):
        raise ValueError("Message ID is required.")

    service = get_gmail_service()

    message = service.users().messages().get(
        userId="me",
        id=message_id,
        format="full"
    ).execute()

    payload = message.get("payload", {})

    headers = {
        header["name"].lower(): header["value"]
        for header in payload.get("headers", [])
    }

    email_body = extract_email_body(payload)

    attachments = extract_attachment_details(
        payload
    )

    return {
        "status": "success",
        "tool": "gmail_full_email",
        "message_id": message.get("id"),
        "thread_id": message.get("threadId"),
        "sender": headers.get("from", ""),
        "recipient": headers.get("to", ""),
        "subject": headers.get(
            "subject", "No Subject"
        ),
        "date": headers.get("date", ""),
        "snippet": message.get("snippet", ""),
        "body": email_body,
        "has_attachments": bool(attachments),
        "attachment_count": len(attachments),
        "attachments": attachments,
        "content_is_untrusted": True
    }
