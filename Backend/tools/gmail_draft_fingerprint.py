
import base64
import hashlib
import hmac
import json

from tools.gmail_auth import get_gmail_service


MAX_RAW_MESSAGE_SIZE = 35 * 1024 * 1024


def validate_identifier(value, field_name):

    if not isinstance(value, str):
        raise ValueError(f"Invalid {field_name}.")

    if not value.strip():
        raise ValueError(f"{field_name} is required.")

    return value.strip()


def decode_raw_message(raw_message):

    if not isinstance(raw_message, str):
        raise ValueError("Invalid raw MIME message.")

    if not raw_message.strip():
        raise ValueError("Raw MIME message is empty.")

    max_encoded_size = (
        4 * ((MAX_RAW_MESSAGE_SIZE + 2) // 3)
    )

    if len(raw_message) > max_encoded_size:
        raise ValueError("Raw message exceeds size limit.")

    padding = "=" * (-len(raw_message) % 4)

    try:

        decoded = base64.b64decode(
            raw_message + padding,
            altchars=b"-_",
            validate=True
        )

    except (ValueError, TypeError) as error:

        raise ValueError(
            "Invalid Base64 MIME message."
        ) from error

    if not decoded:
        raise ValueError("Decoded message is empty.")

    if len(decoded) > MAX_RAW_MESSAGE_SIZE:
        raise ValueError("Decoded message exceeds size limit.")

    return decoded


def generate_content_hash(content):

    if isinstance(content, str):
        content = content.encode("utf-8")

    if not isinstance(content, bytes):
        raise ValueError(
            "Content must be a string or bytes."
        )

    return hashlib.sha256(content).hexdigest()


def get_connected_gmail_account(service=None):

    if service is None:
        service = get_gmail_service()

    profile = service.users().getProfile(
        userId="me"
    ).execute()

    return validate_identifier(
        profile.get("emailAddress"),
        "Gmail account"
    ).lower()


def get_draft_snapshot(draft_id, service=None):

    draft_id = validate_identifier(
        draft_id,
        "draft ID"
    )

    if service is None:
        service = get_gmail_service()

    gmail_account = get_connected_gmail_account(
        service
    )

    draft = service.users().drafts().get(
        userId="me",
        id=draft_id,
        format="raw"
    ).execute()

    actual_draft_id = validate_identifier(
        draft.get("id"),
        "returned draft ID"
    )

    if actual_draft_id != draft_id:
        raise ValueError("Draft ID mismatch.")

    message = draft.get("message", {})

    message_id = validate_identifier(
        message.get("id"),
        "message ID"
    )

    thread_id = message.get("threadId") or ""

    raw_message = message.get("raw")

    decoded_message = decode_raw_message(
        raw_message
    )

    mime_hash = generate_content_hash(
        decoded_message
    )

    fingerprint_data = {
        "gmail_account": gmail_account,
        "draft_id": actual_draft_id,
        "message_id": message_id,
        "thread_id": thread_id,
        "mime_hash": mime_hash
    }

    serialized_data = json.dumps(
        fingerprint_data,
        sort_keys=True,
        separators=(",", ":")
    )

    content_hash = generate_content_hash(
        serialized_data
    )

    return {
        "status": "success",
        "tool": "gmail_draft_fingerprint",
        "gmail_account": gmail_account,
        "draft_id": actual_draft_id,
        "message_id": message_id,
        "thread_id": thread_id,
        "mime_hash": mime_hash,
        "content_hash": content_hash,
        "message_size_bytes": len(decoded_message),
        "hash_algorithm": "SHA-256",
        "email_sent": False
    }


def compare_content_hashes(
    original_hash,
    current_hash
):

    for value in (original_hash, current_hash):

        if not isinstance(value, str):
            raise ValueError("Invalid content hash.")

        if len(value) != 64:
            raise ValueError("Invalid SHA-256 hash length.")

        if any(
            char not in "0123456789abcdef"
            for char in value
        ):
            raise ValueError("Invalid SHA-256 hash format.")

    return hmac.compare_digest(
        original_hash,
        current_hash
    )


def verify_draft_fingerprint(
    draft_id,
    expected_content_hash,
    service=None
):

    # Validate expected hash before calling Gmail.
    compare_content_hashes(
        expected_content_hash,
        expected_content_hash
    )

    snapshot = get_draft_snapshot(
        draft_id,
        service=service
    )

    matched = compare_content_hashes(
        expected_content_hash,
        snapshot["content_hash"]
    )

    return {
        "status": (
            "success"
            if matched
            else "fingerprint_mismatch"
        ),
        "tool": "gmail_draft_fingerprint_verification",
        "draft_id": draft_id,
        "gmail_account": snapshot["gmail_account"],
        "message_id": snapshot["message_id"],
        "expected_content_hash": expected_content_hash,
        "current_content_hash": snapshot["content_hash"],
        "fingerprint_matched": matched,
        "draft_integrity_verified": matched,
        "requires_fresh_approval": not matched,
        "email_sent": False
    }


def get_fingerprint_capabilities():

    return {
        "hash_algorithm": "SHA-256",
        "hash_length": 64,
        "raw_mime_hashing": True,
        "recipient_integrity": True,
        "subject_integrity": True,
        "body_integrity": True,
        "attachment_integrity": True,
        "draft_identity_binding": True,
        "message_version_binding": True,
        "thread_identity_binding": True,
        "gmail_account_binding": True,
        "fingerprint_verification": True,
        "email_sending": False
    }
