
from tools.memory_db import get_memory_db_connection

from tools.session_manager import validate_identifier

from tools.message_manager import (
    validate_session_ownership,
    SUPPORTED_ROLES
)


def validate_pagination(limit, offset):

    if type(limit) is not int or not 1 <= limit <= 100:

        raise ValueError(
            "Limit must be between 1 and 100."
        )

    if type(offset) is not int or offset < 0:

        raise ValueError(
            "Offset must be a non-negative integer."
        )


def get_conversation_history(
    session_id: str,
    user_id: str,
    limit: int = 50,
    offset: int = 0
):

    session_id = validate_identifier(
        session_id, "Session ID"
    )

    user_id = validate_identifier(
        user_id, "User ID"
    )

    validate_pagination(limit, offset)

    with get_memory_db_connection() as connection:

        connection.execute("BEGIN")

        validate_session_ownership(
            connection,
            session_id,
            user_id
        )

        total_messages = connection.execute("""

            SELECT COUNT(*)

            FROM messages

            WHERE session_id = ?

        """, (session_id,)).fetchone()[0]

        messages = connection.execute("""

            SELECT
                message_id,
                session_id,
                role,
                content,
                created_at

            FROM messages

            WHERE session_id = ?

            ORDER BY message_id ASC

            LIMIT ? OFFSET ?

        """, (
            session_id,
            limit,
            offset
        )).fetchall()

    return {
        "status": "success",
        "session_id": session_id,
        "total_messages": total_messages,
        "returned_messages": len(messages),
        "limit": limit,
        "offset": offset,
        "has_more": offset + len(messages) < total_messages,
        "messages": [
            dict(message) for message in messages
        ]
    }


def get_recent_messages(
    session_id: str,
    user_id: str,
    limit: int = 10
):

    session_id = validate_identifier(
        session_id, "Session ID"
    )

    user_id = validate_identifier(
        user_id, "User ID"
    )

    validate_pagination(limit, 0)

    with get_memory_db_connection() as connection:

        connection.execute("BEGIN")

        validate_session_ownership(
            connection,
            session_id,
            user_id
        )

        messages = connection.execute("""

            SELECT
                message_id,
                session_id,
                role,
                content,
                created_at

            FROM messages

            WHERE session_id = ?

            ORDER BY message_id DESC

            LIMIT ?

        """, (
            session_id,
            limit
        )).fetchall()

    return [
        dict(message)
        for message in reversed(messages)
    ]


def get_latest_message(
    session_id: str,
    user_id: str
):

    messages = get_recent_messages(
        session_id=session_id,
        user_id=user_id,
        limit=1
    )

    if not messages:

        return None

    return messages[0]


def get_messages_by_role(
    session_id: str,
    user_id: str,
    role: str,
    limit: int = 50,
    offset: int = 0
):

    session_id = validate_identifier(
        session_id, "Session ID"
    )

    user_id = validate_identifier(
        user_id, "User ID"
    )

    if not isinstance(role, str) or role not in SUPPORTED_ROLES:

        raise ValueError("Invalid message role.")

    validate_pagination(limit, offset)

    with get_memory_db_connection() as connection:

        connection.execute("BEGIN")

        validate_session_ownership(
            connection,
            session_id,
            user_id
        )

        messages = connection.execute("""

            SELECT
                message_id,
                session_id,
                role,
                content,
                created_at

            FROM messages

            WHERE session_id = ?
              AND role = ?

            ORDER BY message_id ASC

            LIMIT ? OFFSET ?

        """, (
            session_id,
            role,
            limit,
            offset
        )).fetchall()

    return [
        dict(message) for message in messages
    ]
