
from email import policy
from email.parser import BytesParser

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
    get_connected_gmail_account,
    decode_raw_message,
    generate_content_hash,
    compare_content_hashes,
    validate_identifier
)


def get_human_review_preview(approval_id, user_id):

    result = get_approval_request(
        approval_id, user_id
    )

    if result["status"] != "success":
        return result

    approval = result["approval"]

    if approval["status"] != "pending":

        return {
            "status": "approval_not_pending",
            "approval_status": approval["status"],
            "email_sent": False
        }

    service = get_gmail_service()

    snapshot = get_draft_snapshot(
        approval["draft_id"],
        service=service
    )

    if not compare_content_hashes(
        approval["content_hash"],
        snapshot["content_hash"]
    ):

        return {
            "status": "fingerprint_mismatch",
            "requires_fresh_approval": True,
            "email_sent": False
        }

    draft = service.users().drafts().get(
        userId="me",
        id=approval["draft_id"],
        format="raw"
    ).execute()

    message_data = draft["message"]

    raw_bytes = decode_raw_message(
        message_data["raw"]
    )

    # Ensure the displayed content is the
    # same version that was fingerprinted.

    if (
        draft.get("id") != snapshot["draft_id"]
        or message_data.get("id")
            != snapshot["message_id"]
        or (message_data.get("threadId") or "")
            != snapshot["thread_id"]
        or generate_content_hash(raw_bytes)
            != snapshot["mime_hash"]
    ):

        return {
            "status": "fingerprint_mismatch",
            "requires_fresh_approval": True,
            "email_sent": False
        }

    message = BytesParser(
        policy=policy.default
    ).parsebytes(raw_bytes)

    body_part = message.get_body(
        preferencelist=("plain",)
    )

    if body_part is None:

        return {
            "status": "unsupported_email_body",
            "email_sent": False
        }

    attachments = []

    for part in message.iter_attachments():

        content = part.get_payload(
            decode=True
        ) or b""

        attachments.append({
            "filename": part.get_filename(),
            "mime_type": part.get_content_type(),
            "file_size_bytes": len(content),
            "content_hash":
                generate_content_hash(content)
        })

    return {
        "status": "success",
        "approval_id": approval_id,
        "gmail_account": snapshot["gmail_account"],
        "draft_id": snapshot["draft_id"],
        "message_id": snapshot["message_id"],
        "content_hash": snapshot["content_hash"],
        "from": str(message.get("From", "")),
        "recipient": str(message.get("To", "")),
        "cc": str(message.get("Cc", "")),
        "bcc": str(message.get("Bcc", "")),
        "reply_to": str(message.get("Reply-To", "")),
        "subject": str(message.get("Subject", "")),
        "body": body_part.get_content(),
        "attachments": attachments,
        "attachment_count": len(attachments),
        "expires_at": approval["expires_at"],
        "requires_human_approval": True,
        "email_sent": False
    }


def record_human_decision(
    approval_id,
    user_id,
    decision,
    reviewed_content_hash
):

    if decision not in ("approve", "reject"):
        raise ValueError("Invalid human decision.")

    approval_id = validate_identifier(
        approval_id, "approval ID"
    )

    user_id = validate_identifier(
        user_id, "user ID"
    )

    result = get_approval_request(
        approval_id, user_id
    )

    if result["status"] != "success":
        return result

    approval = result["approval"]

    if approval["status"] != "pending":

        return {
            "status": "approval_not_pending",
            "approval_status": approval["status"],
            "email_sent": False
        }

    if not compare_content_hashes(
        reviewed_content_hash,
        approval["content_hash"]
    ):

        return {
            "status": "reviewed_content_mismatch",
            "email_sent": False
        }

    service = get_gmail_service()

    gmail_account = get_connected_gmail_account(
        service
    )

    if gmail_account != approval["gmail_account"]:

        return {
            "status": "account_mismatch",
            "email_sent": False
        }

    if decision == "approve":

        snapshot = get_draft_snapshot(
            approval["draft_id"],
            service=service
        )

        matched = compare_content_hashes(
            approval["content_hash"],
            snapshot["content_hash"]
        )

        new_status = (
            "approved" if matched
            else "invalidated"
        )

    else:

        new_status = "rejected"

    connection = get_approval_db_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        now = get_current_utc_time().isoformat()

        cursor = connection.execute("""
            UPDATE email_approvals
            SET status = ?,
                approved_at = ?,
                rejected_at = ?
            WHERE approval_id = ?
              AND user_id = ?
              AND gmail_account = ?
              AND content_hash = ?
              AND status = 'pending'
              AND expires_at > ?
        """, (
            new_status,
            now if new_status == "approved" else None,
            now if new_status == "rejected" else None,
            approval_id,
            user_id,
            gmail_account,
            reviewed_content_hash,
            now
        ))

        updated = cursor.rowcount == 1

        connection.commit()

        if not updated:

            return {
                "status": "decision_blocked",
                "message":
                    "Approval expired or already processed.",
                "email_sent": False
            }

        return {
            "status": "success",
            "tool": "gmail_human_approval",
            "approval_id": approval_id,
            "approval_status": new_status,
            "human_approved":
                new_status == "approved",
            "human_rejected":
                new_status == "rejected",
            "requires_fresh_approval":
                new_status == "invalidated",
            "email_sent": False
        }

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


def review_and_decide(approval_id, user_id):

    preview = get_human_review_preview(
        approval_id, user_id
    )

    if preview["status"] != "success":
        return preview

    print("\n===== HUMAN APPROVAL REQUIRED =====")

    print("Account:", repr(preview["gmail_account"]))
    print("From:", repr(preview["from"]))
    print("To:", repr(preview["recipient"]))
    print("Cc:", repr(preview["cc"]))
    print("Bcc:", repr(preview["bcc"]))
    print("Reply-To:", repr(preview["reply_to"]))
    print("Subject:", repr(preview["subject"]))
    print("Body:", repr(preview["body"]))

    print("\nAttachments:")

    for attachment in preview["attachments"]:
        print(repr(attachment))

    print("\nExpires at:", preview["expires_at"])

    print("\nType APPROVE or REJECT.")
    print("Any other input cancels the decision.")

    decision = input("Your decision: ").strip()

    if decision not in ("APPROVE", "REJECT"):

        return {
            "status": "decision_cancelled",
            "email_sent": False
        }

    return record_human_decision(
        approval_id=approval_id,
        user_id=user_id,
        decision=decision.lower(),
        reviewed_content_hash=preview["content_hash"]
    )


def get_human_approval_capabilities():

    return {
        "email_preview": True,
        "recipient_review": True,
        "cc_bcc_review": True,
        "attachment_metadata_review": True,
        "reviewed_content_binding": True,
        "terminal_human_confirmation": True,
        "approval_rejection": True,
        "expiration_enforcement": True,
        "atomic_decision_update": True,
        "draft_modification_detection": True,
        "email_sending": False
    }
