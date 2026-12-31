
import os
import sqlite3

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

APPROVAL_DB_DIR = BASE_DIR / "approval_store"

APPROVAL_DB_PATH = (
    APPROVAL_DB_DIR / "gmail_approvals.db"
)

APPROVAL_EXPIRY_MINUTES = 10


APPROVAL_STATUSES = {
    "pending",
    "approved",
    "rejected",
    "expired",
    "processing",
    "sent",
    "failed",
    "unknown",
    "invalidated"
}


def get_approval_db_connection():

    APPROVAL_DB_DIR.mkdir(
        parents=True,
        exist_ok=True,
        mode=0o700
    )

    os.chmod(APPROVAL_DB_DIR, 0o700)

    connection = sqlite3.connect(
        str(APPROVAL_DB_PATH),
        timeout=10
    )

    os.chmod(APPROVAL_DB_PATH, 0o600)

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    connection.execute(
        "PRAGMA busy_timeout = 10000"
    )

    return connection


def initialize_approval_database():

    connection = get_approval_db_connection()

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS email_approvals (

                approval_id TEXT PRIMARY KEY NOT NULL,

                user_id TEXT NOT NULL,

                gmail_account TEXT NOT NULL,

                draft_id TEXT NOT NULL,

                message_id TEXT NOT NULL,

                content_hash TEXT NOT NULL
                    CHECK (
                        length(content_hash) = 64
                        AND content_hash NOT GLOB '*[^0-9a-f]*'
                    ),

                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (
                        status IN (
                            'pending',
                            'approved',
                            'rejected',
                            'expired',
                            'processing',
                            'sent',
                            'failed',
                            'unknown',
                            'invalidated'
                        )
                    ),

                created_at TEXT NOT NULL,

                expires_at TEXT NOT NULL,

                approved_at TEXT,

                rejected_at TEXT,

                used_at TEXT,

                sent_at TEXT,

                sent_message_id TEXT,

                error_message TEXT

            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
                idx_approval_user
            ON email_approvals (
                user_id,
                gmail_account
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
                idx_approval_draft
            ON email_approvals (
                gmail_account,
                draft_id
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
                idx_approval_status_expiry
            ON email_approvals (
                status,
                expires_at
            )
        """)

        connection.commit()

        return {
            "status": "success",
            "database_initialized": True,
            "database_name": APPROVAL_DB_PATH.name,
            "table_name": "email_approvals",
            "approval_expiry_minutes":
                APPROVAL_EXPIRY_MINUTES
        }

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


def get_approval_database_information():

    connection = get_approval_db_connection()

    try:

        tables = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
        """).fetchall()

        columns = connection.execute("""
            PRAGMA table_info(email_approvals)
        """).fetchall()

        indexes = connection.execute("""
            PRAGMA index_list(email_approvals)
        """).fetchall()

        return {
            "status": "success",
            "database_exists":
                APPROVAL_DB_PATH.exists(),
            "database_name":
                APPROVAL_DB_PATH.name,
            "tables": [
                row["name"]
                for row in tables
            ],
            "columns": [
                dict(row)
                for row in columns
            ],
            "indexes": [
                dict(row)
                for row in indexes
            ],
            "supported_statuses":
                sorted(APPROVAL_STATUSES)
        }

    finally:

        connection.close()


def get_approval_database_capabilities():

    return {
        "database_type": "SQLite",
        "persistent_storage": True,
        "approval_status_constraint": True,
        "content_hash_storage": True,
        "user_identity_storage": True,
        "gmail_account_storage": True,
        "expiration_tracking": True,
        "approval_consumption_tracking": True,
        "send_result_tracking": True,
        "approval_expiry_minutes":
            APPROVAL_EXPIRY_MINUTES,
        "email_sending": False
    }
