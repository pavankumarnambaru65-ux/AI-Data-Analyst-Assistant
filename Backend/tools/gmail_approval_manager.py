
from uuid import uuid4
from datetime import datetime, timezone, timedelta

from tools.gmail_approval_db import (
    get_approval_db_connection,
    initialize_approval_database,
    APPROVAL_EXPIRY_MINUTES
)

from tools.gmail_draft_fingerprint import (
    get_draft_snapshot,
    get_connected_gmail_account,
    validate_identifier
)


def get_current_utc_time():

    return datetime.now(timezone.utc)


def generate_approval_id():

    return str(uuid4())


def create_approval_request(user_id, draft_id):

    user_id = validate_identifier(
        user_id, "user ID"
    )

    draft_id = validate_identifier(
        draft_id, "draft ID"
    )

    initialize_approval_database()

    snapshot = get_draft_snapshot(draft_id)

    approval_id = generate_approval_id()

    current_time = get_current_utc_time()

    expiry_time = current_time + timedelta(
        minutes=APPROVAL_EXPIRY_MINUTES
    )

    connection = get_approval_db_connection()

    try:

        connection.execute("""
            INSERT INTO email_approvals (
                approval_id,
                user_id,
                gmail_account,
                draft_id,
                message_id,
                content_hash,
                status,
                created_at,
                expires_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            approval_id,
            user_id,
            snapshot["gmail_account"],
            snapshot["draft_id"],
            snapshot["message_id"],
            snapshot["content_hash"],
            "pending",
            current_time.isoformat(),
            expiry_time.isoformat()
        ))

        connection.commit()

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()

    return {
        "status": "success",
        "tool": "gmail_approval_manager",
        "approval_id": approval_id,
        "user_id": user_id,
        "gmail_account": snapshot["gmail_account"],
        "draft_id": snapshot["draft_id"],
        "message_id": snapshot["message_id"],
        "content_hash": snapshot["content_hash"],
        "approval_status": "pending",
        "created_at": current_time.isoformat(),
        "expires_at": expiry_time.isoformat(),
        "expiry_minutes": APPROVAL_EXPIRY_MINUTES,
        "requires_human_approval": True,
        "email_sent": False
    }


def expire_approval_requests(
    connection,
    user_id,
    gmail_account
):

    current_time = get_current_utc_time().isoformat()

    cursor = connection.execute("""
        UPDATE email_approvals
        SET status = 'expired'
        WHERE user_id = ?
          AND gmail_account = ?
          AND status IN ('pending', 'approved')
          AND expires_at <= ?
    """, (
        user_id,
        gmail_account,
        current_time
    ))

    return cursor.rowcount


def get_approval_request(approval_id, user_id):

    approval_id = validate_identifier(
        approval_id, "approval ID"
    )

    user_id = validate_identifier(
        user_id, "user ID"
    )

    gmail_account = get_connected_gmail_account()

    initialize_approval_database()

    connection = get_approval_db_connection()

    try:

        expire_approval_requests(
            connection,
            user_id,
            gmail_account
        )

        row = connection.execute("""
            SELECT *
            FROM email_approvals
            WHERE approval_id = ?
              AND user_id = ?
              AND gmail_account = ?
        """, (
            approval_id,
            user_id,
            gmail_account
        )).fetchone()

        connection.commit()

        if row is None:

            return {
                "status": "not_found",
                "approval_id": approval_id,
                "email_sent": False
            }

        approval = dict(row)

        expiry_time = datetime.fromisoformat(
            approval["expires_at"]
        )

        remaining_seconds = max(
            0,
            int(
                (
                    expiry_time -
                    get_current_utc_time()
                ).total_seconds()
            )
        )

        return {
            "status": "success",
            "tool": "gmail_approval_manager",
            "approval": approval,
            "remaining_seconds": remaining_seconds,
            "is_expired": (
                approval["status"] == "expired"
            ),
            "awaiting_approval": (
                approval["status"] == "pending"
            )
        }

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


def list_approval_requests(
    user_id,
    approval_status=None,
    max_results=10
):

    user_id = validate_identifier(
        user_id, "user ID"
    )

    if type(max_results) is not int:
        raise ValueError("Invalid max_results.")

    if not 1 <= max_results <= 50:
        raise ValueError(
            "max_results must be between 1 and 50."
        )

    from tools.gmail_approval_db import (
        APPROVAL_STATUSES
    )

    if approval_status is not None:

        if approval_status not in APPROVAL_STATUSES:
            raise ValueError("Invalid approval status.")

    gmail_account = get_connected_gmail_account()

    initialize_approval_database()

    connection = get_approval_db_connection()

    try:

        expired_count = expire_approval_requests(
            connection,
            user_id,
            gmail_account
        )

        query = """
            SELECT *
            FROM email_approvals
            WHERE user_id = ?
              AND gmail_account = ?
        """

        parameters = [
            user_id,
            gmail_account
        ]

        if approval_status is not None:

            query += " AND status = ?"

            parameters.append(approval_status)

        query += """
            ORDER BY created_at DESC
            LIMIT ?
        """

        parameters.append(max_results)

        rows = connection.execute(
            query,
            parameters
        ).fetchall()

        connection.commit()

        return {
            "status": "success",
            "tool": "gmail_approval_manager",
            "approval_count": len(rows),
            "expired_requests_updated": expired_count,
            "approvals": [
                dict(row) for row in rows
            ]
        }

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


def get_approval_manager_capabilities():

    return {
        "approval_request_creation": True,
        "unique_approval_id_generation": True,
        "draft_fingerprint_binding": True,
        "persistent_approval_storage": True,
        "user_id_filtering": True,
        "gmail_account_filtering": True,
        "approval_retrieval": True,
        "approval_listing": True,
        "expiration_validation": True,
        "expiry_minutes": APPROVAL_EXPIRY_MINUTES,
        "human_approval_execution": False,
        "email_sending": False
    }
