
from uuid import uuid4
from datetime import datetime, timezone

from tools.memory_db import get_memory_db_connection


def get_current_timestamp():

    return datetime.now(timezone.utc).isoformat(
        timespec="microseconds"
    )


def validate_identifier(value, field_name):

    if not isinstance(value, str) or not value.strip():

        raise ValueError(
            f"{field_name} cannot be empty."
        )

    return value.strip()


def create_session(
    user_id: str,
    title: str = "New Conversation"
):

    user_id = validate_identifier(
        user_id, "User ID"
    )

    if not isinstance(title, str) or not title.strip():

        raise ValueError(
            "Session title cannot be empty."
        )

    title = title.strip()

    if len(title) > 200:

        raise ValueError(
            "Session title cannot exceed 200 characters."
        )

    session_id = str(uuid4())

    timestamp = get_current_timestamp()

    with get_memory_db_connection() as connection:

        connection.execute("""

            INSERT INTO sessions (
                session_id,
                user_id,
                title,
                created_at,
                updated_at
            )

            VALUES (?, ?, ?, ?, ?)

        """, (
            session_id,
            user_id,
            title,
            timestamp,
            timestamp
        ))

    return {
        "status": "success",
        "session_id": session_id,
        "user_id": user_id,
        "title": title,
        "created_at": timestamp,
        "updated_at": timestamp
    }


def get_session(
    session_id: str,
    user_id: str
):

    session_id = validate_identifier(
        session_id, "Session ID"
    )

    user_id = validate_identifier(
        user_id, "User ID"
    )

    with get_memory_db_connection() as connection:

        session = connection.execute("""

            SELECT
                session_id,
                user_id,
                title,
                created_at,
                updated_at

            FROM sessions

            WHERE session_id = ?
              AND user_id = ?

        """, (
            session_id,
            user_id
        )).fetchone()

    if session is None:

        raise ValueError(
            "Session not found."
        )

    return dict(session)


def list_sessions(
    user_id: str,
    limit: int = 50,
    offset: int = 0
):

    user_id = validate_identifier(
        user_id, "User ID"
    )

    if type(limit) is not int or not 1 <= limit <= 100:

        raise ValueError(
            "Limit must be between 1 and 100."
        )

    if type(offset) is not int or offset < 0:

        raise ValueError(
            "Offset must be a non-negative integer."
        )

    with get_memory_db_connection() as connection:

        total_sessions = connection.execute("""

            SELECT COUNT(*)

            FROM sessions

            WHERE user_id = ?

        """, (user_id,)).fetchone()[0]

        sessions = connection.execute("""

            SELECT
                session_id,
                user_id,
                title,
                created_at,
                updated_at

            FROM sessions

            WHERE user_id = ?

            ORDER BY updated_at DESC, session_id DESC

            LIMIT ? OFFSET ?

        """, (
            user_id,
            limit,
            offset
        )).fetchall()

    return {
        "user_id": user_id,
        "total_sessions": total_sessions,
        "returned_sessions": len(sessions),
        "limit": limit,
        "offset": offset,
        "sessions": [
            dict(session) for session in sessions
        ]
    }


def session_exists(
    session_id: str,
    user_id: str
):

    session_id = validate_identifier(
        session_id, "Session ID"
    )

    user_id = validate_identifier(
        user_id, "User ID"
    )

    with get_memory_db_connection() as connection:

        result = connection.execute("""

            SELECT 1

            FROM sessions

            WHERE session_id = ?
              AND user_id = ?

            LIMIT 1

        """, (
            session_id,
            user_id
        )).fetchone()

    return result is not None


def rename_session(
    session_id: str,
    user_id: str,
    new_title: str
):

    session_id = validate_identifier(
        session_id, "Session ID"
    )

    user_id = validate_identifier(
        user_id, "User ID"
    )

    if not isinstance(new_title, str) or not new_title.strip():

        raise ValueError(
            "Session title cannot be empty."
        )

    new_title = new_title.strip()

    if len(new_title) > 200:

        raise ValueError(
            "Session title cannot exceed 200 characters."
        )

    with get_memory_db_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        timestamp = get_current_timestamp()

        cursor = connection.execute("""

            UPDATE sessions

            SET title = ?,
                updated_at = ?

            WHERE session_id = ?
              AND user_id = ?

        """, (
            new_title,
            timestamp,
            session_id,
            user_id
        ))

        if cursor.rowcount == 0:

            raise ValueError("Session not found.")

    return {
        "status": "success",
        "session_id": session_id,
        "title": new_title,
        "updated_at": timestamp,
        "message": "Session renamed successfully."
    }


def clear_session_messages(
    session_id: str,
    user_id: str,
    confirm: bool = False
):

    session_id = validate_identifier(
        session_id, "Session ID"
    )

    user_id = validate_identifier(
        user_id, "User ID"
    )

    if confirm is not True:

        raise ValueError(
            "Clearing messages requires confirmation."
        )

    with get_memory_db_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        session = connection.execute("""

            SELECT session_id

            FROM sessions

            WHERE session_id = ?
              AND user_id = ?

        """, (
            session_id,
            user_id
        )).fetchone()

        if session is None:

            raise ValueError("Session not found.")

        cursor = connection.execute("""

            DELETE FROM messages

            WHERE session_id = ?

        """, (session_id,))

        deleted_messages = cursor.rowcount

        timestamp = get_current_timestamp()

        connection.execute("""

            UPDATE sessions

            SET updated_at = ?

            WHERE session_id = ?
              AND user_id = ?

        """, (
            timestamp,
            session_id,
            user_id
        ))

    return {
        "status": "success",
        "session_id": session_id,
        "deleted_messages": deleted_messages,
        "updated_at": timestamp,
        "message": "Conversation messages cleared successfully."
    }


def delete_session(
    session_id: str,
    user_id: str,
    confirm: bool = False
):

    session_id = validate_identifier(
        session_id, "Session ID"
    )

    user_id = validate_identifier(
        user_id, "User ID"
    )

    if confirm is not True:

        raise ValueError(
            "Session deletion requires confirmation."
        )

    with get_memory_db_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        session = connection.execute("""

            SELECT title

            FROM sessions

            WHERE session_id = ?
              AND user_id = ?

        """, (
            session_id,
            user_id
        )).fetchone()

        if session is None:

            raise ValueError("Session not found.")

        total_messages = connection.execute("""

            SELECT COUNT(*)

            FROM messages

            WHERE session_id = ?

        """, (session_id,)).fetchone()[0]

        connection.execute("""

            DELETE FROM sessions

            WHERE session_id = ?
              AND user_id = ?

        """, (
            session_id,
            user_id
        ))

    return {
        "status": "success",
        "session_id": session_id,
        "title": session["title"],
        "deleted_messages": total_messages,
        "message": "Session deleted successfully."
    }
