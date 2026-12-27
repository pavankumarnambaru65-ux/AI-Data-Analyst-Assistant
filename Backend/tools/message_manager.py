
from tools.memory_db import get_memory_db_connection

from tools.session_manager import (
    validate_identifier,
    get_current_timestamp
)


SUPPORTED_ROLES = {
    "user",
    "assistant",
    "system"
}

MAX_MESSAGE_LENGTH = 50000


def validate_message(role: str, content: str):

    if not isinstance(role, str) or role not in SUPPORTED_ROLES:

        raise ValueError("Invalid message role.")

    if not isinstance(content, str) or not content.strip():

        raise ValueError("Message content cannot be empty.")

    if len(content) > MAX_MESSAGE_LENGTH:

        raise ValueError(
            "Message exceeds the maximum allowed length."
        )

    return content


def validate_session_ownership(
    connection,
    session_id: str,
    user_id: str
):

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


def add_message(
    session_id: str,
    user_id: str,
    role: str,
    content: str
):

    session_id = validate_identifier(
        session_id, "Session ID"
    )

    user_id = validate_identifier(
        user_id, "User ID"
    )

    content = validate_message(role, content)

    with get_memory_db_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        validate_session_ownership(
            connection,
            session_id,
            user_id
        )

        timestamp = get_current_timestamp()

        cursor = connection.execute("""

            INSERT INTO messages (
                session_id,
                role,
                content,
                created_at
            )

            VALUES (?, ?, ?, ?)

        """, (
            session_id,
            role,
            content,
            timestamp
        ))

        message_id = cursor.lastrowid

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
        "message_id": message_id,
        "session_id": session_id,
        "role": role,
        "content": content,
        "created_at": timestamp
    }


def save_conversation_turn(
    session_id: str,
    user_id: str,
    question: str,
    answer: str
):

    session_id = validate_identifier(
        session_id, "Session ID"
    )

    user_id = validate_identifier(
        user_id, "User ID"
    )

    question = validate_message("user", question)

    answer = validate_message("assistant", answer)

    with get_memory_db_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        validate_session_ownership(
            connection,
            session_id,
            user_id
        )

        timestamp = get_current_timestamp()

        user_cursor = connection.execute("""

            INSERT INTO messages (
                session_id,
                role,
                content,
                created_at
            )

            VALUES (?, ?, ?, ?)

        """, (
            session_id,
            "user",
            question,
            timestamp
        ))

        assistant_cursor = connection.execute("""

            INSERT INTO messages (
                session_id,
                role,
                content,
                created_at
            )

            VALUES (?, ?, ?, ?)

        """, (
            session_id,
            "assistant",
            answer,
            timestamp
        ))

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

        user_message_id = user_cursor.lastrowid

        assistant_message_id = assistant_cursor.lastrowid

    return {
        "status": "success",
        "session_id": session_id,
        "user_message_id": user_message_id,
        "assistant_message_id": assistant_message_id,
        "messages_saved": 2,
        "created_at": timestamp
    }


def count_messages(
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

        connection.execute("BEGIN")

        validate_session_ownership(
            connection,
            session_id,
            user_id
        )

        result = connection.execute("""

            SELECT COUNT(*)

            FROM messages

            WHERE session_id = ?

        """, (
            session_id,
        )).fetchone()

    return result[0]
