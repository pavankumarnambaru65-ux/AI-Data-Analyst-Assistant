
import sqlite3

from pathlib import Path
from contextlib import contextmanager


BASE_DIR = Path(__file__).resolve().parent.parent

MEMORY_DB_PATH = (
    BASE_DIR / "memory_store" / "conversation.db"
)


@contextmanager
def get_memory_db_connection():

    MEMORY_DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        str(MEMORY_DB_PATH),
        timeout=10
    )

    connection.row_factory = sqlite3.Row

    try:

        connection.execute(
            "PRAGMA foreign_keys = ON"
        )

        yield connection

        connection.commit()

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


def initialize_memory_database():

    with get_memory_db_connection() as connection:

        connection.execute("""

            CREATE TABLE IF NOT EXISTS sessions (

                session_id TEXT PRIMARY KEY,

                user_id TEXT NOT NULL,

                title TEXT NOT NULL,

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL

            )

        """)

        connection.execute("""

            CREATE TABLE IF NOT EXISTS messages (

                message_id INTEGER PRIMARY KEY AUTOINCREMENT,

                session_id TEXT NOT NULL,

                role TEXT NOT NULL
                    CHECK (role IN ('user', 'assistant', 'system')),

                content TEXT NOT NULL,

                created_at TEXT NOT NULL,

                FOREIGN KEY (session_id)
                    REFERENCES sessions(session_id)
                    ON DELETE CASCADE

            )

        """)

        connection.execute("""

            CREATE INDEX IF NOT EXISTS idx_sessions_user

            ON sessions(user_id, updated_at)

        """)

        connection.execute("""

            CREATE INDEX IF NOT EXISTS idx_messages_session

            ON messages(session_id, message_id)

        """)

    return {
        "status": "success",
        "database_type": "SQLite",
        "database_path": str(MEMORY_DB_PATH),
        "tables": ["sessions", "messages"],
        "message": "Memory database initialized successfully."
    }


def get_memory_database_status():

    with get_memory_db_connection() as connection:

        tables = connection.execute("""

            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name

        """).fetchall()

        indexes = connection.execute("""

            SELECT name
            FROM sqlite_master
            WHERE type = 'index'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name

        """).fetchall()

        foreign_keys = connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0]

        total_sessions = connection.execute(
            "SELECT COUNT(*) FROM sessions"
        ).fetchone()[0]

        total_messages = connection.execute(
            "SELECT COUNT(*) FROM messages"
        ).fetchone()[0]

    return {
        "status": "connected",
        "database_type": "SQLite",
        "sqlite_version": sqlite3.sqlite_version,
        "database_path": str(MEMORY_DB_PATH),
        "foreign_keys_enabled": bool(foreign_keys),
        "tables": [row["name"] for row in tables],
        "indexes": [row["name"] for row in indexes],
        "total_sessions": total_sessions,
        "total_messages": total_messages
    }
