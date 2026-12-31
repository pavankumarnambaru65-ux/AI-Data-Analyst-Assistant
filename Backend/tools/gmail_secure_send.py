
from tools.gmail_auth import get_gmail_service

from tools.gmail_approval_db import (
    get_approval_db_connection
)

from tools.gmail_approval_manager import (
    get_approval_request,
    get_current_utc_time
)

from tools.gmail_draft_fingerprint import (
    get_draft_snapshot,
    decode_raw_message,
    generate_content_hash,
    compare_content_hashes,
    validate_identifier
)


def prepare_verified_message(approval, service):

    snapshot = get_draft_snapshot(
        approval["draft_id"],
        service=service
    )

    if (
        snapshot["gmail_account"]
            != approval["gmail_account"]
        or snapshot["message_id"]
            != approval["message_id"]
        or not compare_content_hashes(
            snapshot["content_hash"],
            approval["content_hash"]
        )
    ):
        raise ValueError("Draft fingerprint mismatch.")

    draft = service.users().drafts().get(
        userId="me",
        id=approval["draft_id"],
        format="raw"
    ).execute()

    message = draft["message"]

    raw_bytes = decode_raw_message(
        message["raw"]
    )

    if (
        draft.get("id") != snapshot["draft_id"]
        or message.get("id")
            != snapshot["message_id"]
        or (message.get("threadId") or "")
            != snapshot["thread_id"]
        or generate_content_hash(raw_bytes)
            != snapshot["mime_hash"]
    ):
        raise ValueError(
            "Draft changed during verification."
        )

    verified_message = {
        "raw": message["raw"]
    }

    if snapshot["thread_id"]:
        verified_message["threadId"] = (
            snapshot["thread_id"]
        )

    return verified_message


def claim_approval(approval):

    connection = get_approval_db_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        now = get_current_utc_time().isoformat()

        cursor = connection.execute("""
            UPDATE email_approvals
            SET status = 'processing',
                used_at = ?
            WHERE approval_id = ?
              AND user_id = ?
              AND gmail_account = ?
              AND draft_id = ?
              AND message_id = ?
              AND content_hash = ?
              AND status = 'approved'
              AND approved_at IS NOT NULL
              AND used_at IS NULL
              AND expires_at > ?
              AND NOT EXISTS (
                  SELECT 1
                  FROM email_approvals other
                  WHERE other.gmail_account = ?
                    AND other.draft_id = ?
                    AND other.status IN (
                        'processing',
                        'sent',
                        'unknown'
                    )
              )
        """, (
            now,
            approval["approval_id"],
            approval["user_id"],
            approval["gmail_account"],
            approval["draft_id"],
            approval["message_id"],
            approval["content_hash"],
            now,
            approval["gmail_account"],
            approval["draft_id"]
        ))

        claimed = cursor.rowcount == 1

        connection.commit()

        return claimed

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


def record_send_result(
    approval,
    status,
    sent_message_id=None,
    error_message=None
):

    if status not in (
        "sent", "failed", "unknown"
    ):
        raise ValueError("Invalid execution status.")

    if status == "sent" and not sent_message_id:
        raise ValueError("Sent message ID required.")

    connection = get_approval_db_connection()

    try:

        cursor = connection.execute("""
            UPDATE email_approvals
            SET status = ?,
                sent_at = ?,
                sent_message_id = ?,
                error_message = ?
            WHERE approval_id = ?
              AND user_id = ?
              AND gmail_account = ?
              AND status = 'processing'
        """, (
            status,
            get_current_utc_time().isoformat()
                if status == "sent" else None,
            sent_message_id,
            error_message,
            approval["approval_id"],
            approval["user_id"],
            approval["gmail_account"]
        ))

        if cursor.rowcount != 1:
            raise RuntimeError(
                "Execution status update failed."
            )

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


def send_approved_email(approval_id, user_id):

    approval_id = validate_identifier(
        approval_id, "approval ID"
    )

    user_id = validate_identifier(
        user_id, "user ID"
    )

    result = get_approval_request(
        approval_id,
        user_id
    )

    if result["status"] != "success":
        return result

    approval = result["approval"]

    if (
        approval["status"] != "approved"
        or approval["approved_at"] is None
        or approval["used_at"] is not None
    ):

        return {
            "status": "sending_blocked",
            "approval_status": approval["status"],
            "send_attempted": False,
            "email_sent": False
        }

    service = get_gmail_service()

    try:

        verified_message = prepare_verified_message(
            approval,
            service
        )

    except ValueError:

        return {
            "status": "draft_verification_failed",
            "requires_fresh_approval": True,
            "send_attempted": False,
            "email_sent": False
        }

    if not claim_approval(approval):

        return {
            "status": "approval_claim_failed",
            "message": (
                "Approval expired, consumed, "
                "or draft already processed."
            ),
            "send_attempted": False,
            "email_sent": False
        }

    try:

        sent_message = (
            service.users().messages().send(
                userId="me",
                body=verified_message
            ).execute(num_retries=0)
        )

        sent_message_id = sent_message.get("id")

        if not sent_message_id:
            raise RuntimeError(
                "Gmail send result is incomplete."
            )

    except Exception as error:

        record_send_result(
            approval=approval,
            status="unknown",
            error_message=type(error).__name__
        )

        return {
            "status": "send_outcome_unknown",
            "approval_id": approval_id,
            "send_attempted": True,
            "email_sent": None,
            "automatic_retry_allowed": False,
            "requires_manual_verification": True
        }

    try:

        record_send_result(
            approval=approval,
            status="sent",
            sent_message_id=sent_message_id
        )

    except Exception:

        return {
            "status": "sent_audit_update_failed",
            "approval_id": approval_id,
            "sent_message_id": sent_message_id,
            "send_attempted": True,
            "email_sent": True,
            "automatic_retry_allowed": False,
            "requires_manual_verification": True
        }

    return {
        "status": "success",
        "tool": "gmail_secure_send",
        "approval_id": approval_id,
        "draft_id": approval["draft_id"],
        "sent_message_id": sent_message_id,
        "thread_id": sent_message.get("threadId"),
        "approval_consumed": True,
        "send_attempted": True,
        "email_sent": True,
        "draft_cleanup_required": True,
        "automatic_retry_allowed": False
    }


def get_secure_send_capabilities():

    return {
        "email_sending": True,
        "human_approval_required": True,
        "approval_expiration_enforced": True,
        "gmail_account_verification": True,
        "draft_fingerprint_verification": True,
        "exact_verified_mime_sending": True,
        "atomic_approval_consumption": True,
        "same_draft_duplicate_protection": True,
        "execution_status_tracking": True,
        "automatic_retry": False,
        "automatic_draft_deletion": False
    }
