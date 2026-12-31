
from datetime import timedelta

from tools.gmail_approval_db import (
    get_approval_db_connection,
    initialize_approval_database
)

from tools.gmail_approval_manager import (
    get_current_utc_time,
    get_approval_request
)

from tools.gmail_draft_fingerprint import (
    get_connected_gmail_account,
    validate_identifier
)


EXECUTION_STATUSES = {
    "processing",
    "sent",
    "failed",
    "unknown"
}

STALE_PROCESSING_MINUTES = 15


def get_execution_history(
    user_id,
    execution_status=None,
    max_results=10
):

    user_id = validate_identifier(
        user_id, "user ID"
    )

    if type(max_results) is not int:
        raise ValueError("Invalid max_results.")

    if not 1 <= max_results <= 100:
        raise ValueError(
            "max_results must be between 1 and 100."
        )

    if execution_status is not None:

        if execution_status not in EXECUTION_STATUSES:
            raise ValueError(
                "Invalid execution status."
            )

    gmail_account = get_connected_gmail_account()

    initialize_approval_database()

    connection = get_approval_db_connection()

    try:

        query = """
            SELECT
                approval_id,
                user_id,
                gmail_account,
                draft_id,
                message_id,
                status,
                approved_at,
                used_at,
                sent_at,
                sent_message_id,
                error_message
            FROM email_approvals
            WHERE user_id = ?
              AND gmail_account = ?
              AND status IN (
                  'processing',
                  'sent',
                  'failed',
                  'unknown'
              )
        """

        parameters = [
            user_id,
            gmail_account
        ]

        if execution_status is not None:

            query += " AND status = ?"

            parameters.append(
                execution_status
            )

        query += """
            ORDER BY used_at DESC
            LIMIT ?
        """

        parameters.append(max_results)

        rows = connection.execute(
            query,
            parameters
        ).fetchall()

        return {
            "status": "success",
            "tool": "gmail_execution_audit",
            "execution_count": len(rows),
            "executions": [
                dict(row) for row in rows
            ]
        }

    finally:

        connection.close()


def get_execution_summary(user_id):

    user_id = validate_identifier(
        user_id, "user ID"
    )

    gmail_account = get_connected_gmail_account()

    initialize_approval_database()

    connection = get_approval_db_connection()

    try:

        rows = connection.execute("""
            SELECT
                status,
                COUNT(*) AS total
            FROM email_approvals
            WHERE user_id = ?
              AND gmail_account = ?
            GROUP BY status
        """, (
            user_id,
            gmail_account
        )).fetchall()

        counts = {
            row["status"]: row["total"]
            for row in rows
        }

        total_attempts = sum(
            counts.get(status, 0)
            for status in EXECUTION_STATUSES
        )

        sent_count = counts.get("sent", 0)

        failed_count = counts.get("failed", 0)

        completed_count = (
            sent_count + failed_count
        )

        success_rate = (
            round(
                sent_count / completed_count * 100,
                2
            )
            if completed_count
            else None
        )

        return {
            "status": "success",
            "tool": "gmail_execution_summary",
            "total_approval_requests":
                sum(counts.values()),
            "pending_approvals":
                counts.get("pending", 0),
            "approved_requests":
                counts.get("approved", 0),
            "rejected_requests":
                counts.get("rejected", 0),
            "expired_requests":
                counts.get("expired", 0),
            "invalidated_requests":
                counts.get("invalidated", 0),
            "total_execution_attempts":
                total_attempts,
            "successful_sends": sent_count,
            "failed_sends": failed_count,
            "unknown_outcomes":
                counts.get("unknown", 0),
            "processing_requests":
                counts.get("processing", 0),
            "completed_execution_success_rate":
                success_rate,
            "automatic_retry_allowed": False
        }

    finally:

        connection.close()


def find_stale_processing_requests(user_id):

    user_id = validate_identifier(
        user_id, "user ID"
    )

    gmail_account = get_connected_gmail_account()

    initialize_approval_database()

    cutoff_time = (
        get_current_utc_time()
        - timedelta(
            minutes=STALE_PROCESSING_MINUTES
        )
    ).isoformat()

    connection = get_approval_db_connection()

    try:

        rows = connection.execute("""
            SELECT
                approval_id,
                draft_id,
                gmail_account,
                status,
                used_at
            FROM email_approvals
            WHERE user_id = ?
              AND gmail_account = ?
              AND status = 'processing'
              AND used_at <= ?
            ORDER BY used_at
        """, (
            user_id,
            gmail_account,
            cutoff_time
        )).fetchall()

        return {
            "status": "success",
            "stale_request_count": len(rows),
            "stale_threshold_minutes":
                STALE_PROCESSING_MINUTES,
            "requests": [
                dict(row) for row in rows
            ],
            "requires_manual_verification":
                bool(rows),
            "automatic_retry_allowed": False
        }

    finally:

        connection.close()


def recover_stale_execution(
    approval_id,
    user_id
):

    approval_id = validate_identifier(
        approval_id, "approval ID"
    )

    user_id = validate_identifier(
        user_id, "user ID"
    )

    gmail_account = get_connected_gmail_account()

    initialize_approval_database()

    cutoff_time = (
        get_current_utc_time()
        - timedelta(
            minutes=STALE_PROCESSING_MINUTES
        )
    ).isoformat()

    connection = get_approval_db_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        cursor = connection.execute("""
            UPDATE email_approvals
            SET status = 'unknown',
                error_message = ?
            WHERE approval_id = ?
              AND user_id = ?
              AND gmail_account = ?
              AND status = 'processing'
              AND used_at <= ?
        """, (
            "StaleProcessingExecution",
            approval_id,
            user_id,
            gmail_account,
            cutoff_time
        ))

        recovered = cursor.rowcount == 1

        connection.commit()

        return {
            "status": (
                "success"
                if recovered
                else "recovery_blocked"
            ),
            "approval_id": approval_id,
            "execution_recovered": recovered,
            "execution_status": (
                "unknown"
                if recovered
                else None
            ),
            "requires_manual_verification":
                recovered,
            "automatic_retry_allowed": False,
            "email_sent": None
        }

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


def get_execution_details(
    approval_id,
    user_id
):

    result = get_approval_request(
        approval_id,
        user_id
    )

    if result["status"] != "success":
        return result

    approval = result["approval"]

    execution_status = approval["status"]

    email_sent = (
        True
        if execution_status == "sent"
        else None
        if execution_status in (
            "processing", "unknown"
        )
        else False
    )

    return {
        "status": "success",
        "tool": "gmail_execution_details",
        "approval_id": approval_id,
        "draft_id": approval["draft_id"],
        "execution_status": execution_status,
        "approved_at": approval["approved_at"],
        "execution_started_at":
            approval["used_at"],
        "sent_at": approval["sent_at"],
        "sent_message_id":
            approval["sent_message_id"],
        "error_message":
            approval["error_message"],
        "email_sent": email_sent,
        "requires_manual_verification":
            execution_status in (
                "processing", "unknown"
            ),
        "automatic_retry_allowed": False
    }


def get_execution_audit_capabilities():

    return {
        "execution_history": True,
        "execution_status_filtering": True,
        "execution_summary": True,
        "success_rate_calculation": True,
        "stale_execution_detection": True,
        "stale_execution_recovery": True,
        "unknown_outcome_tracking": True,
        "user_account_filtering": True,
        "stale_threshold_minutes":
            STALE_PROCESSING_MINUTES,
        "automatic_retry": False,
        "email_sending": False
    }
