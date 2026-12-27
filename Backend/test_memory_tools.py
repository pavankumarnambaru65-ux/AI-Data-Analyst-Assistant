
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools.memory_db import (
    initialize_memory_database,
    get_memory_database_status,
    get_memory_db_connection
)

from tools.session_manager import (
    create_session,
    get_session,
    list_sessions,
    session_exists,
    rename_session,
    clear_session_messages,
    delete_session
)

from tools.message_manager import (
    add_message,
    save_conversation_turn,
    count_messages
)

from tools.conversation_history import (
    get_conversation_history,
    get_recent_messages,
    get_latest_message,
    get_messages_by_role
)

from tools.context_manager import (
    build_context_window,
    get_conversation_context
)

from tools.memory_engine import (
    prepare_conversation_prompt,
    process_conversation,
    start_conversation,
    get_memory_summary
)


class TestMemoryTools(unittest.TestCase):

    def setUp(self):

        self.temp_directory = TemporaryDirectory()

        self.addCleanup(
            self.temp_directory.cleanup
        )

        self.database_path = (
            Path(self.temp_directory.name)
            / "test_conversation.db"
        )

        self.database_patch = patch(
            "tools.memory_db.MEMORY_DB_PATH",
            self.database_path
        )

        self.database_patch.start()

        self.addCleanup(
            self.database_patch.stop
        )

        initialize_memory_database()

        self.user_id = "U001"

        self.session = create_session(
            self.user_id,
            "Memory Test Session"
        )

        self.session_id = self.session["session_id"]


    def save_sample_conversation(self):

        save_conversation_turn(
            self.session_id,
            self.user_id,
            "What is PL/SQL?",
            "PL/SQL is Oracle's procedural language."
        )

        save_conversation_turn(
            self.session_id,
            self.user_id,
            "What is BULK COLLECT?",
            "It retrieves multiple rows into collections."
        )


    def test_01_database_initialization(self):

        status = get_memory_database_status()

        self.assertEqual(
            status["status"], "connected"
        )

        self.assertIn(
            "sessions", status["tables"]
        )

        self.assertIn(
            "messages", status["tables"]
        )

        self.assertTrue(
            status["foreign_keys_enabled"]
        )

        self.assertEqual(
            status["total_sessions"], 1
        )

        self.assertEqual(
            status["total_messages"], 0
        )

        initialize_memory_database()

        self.assertEqual(
            get_memory_database_status()["total_sessions"],
            1
        )


    def test_02_session_creation_and_pagination(self):

        session = create_session(
            self.user_id,
            "Python Learning"
        )

        self.assertNotEqual(
            session["session_id"],
            self.session_id
        )

        result = get_session(
            session["session_id"],
            self.user_id
        )

        self.assertEqual(
            result["title"],
            "Python Learning"
        )

        page1 = list_sessions(
            self.user_id,
            limit=1,
            offset=0
        )

        page2 = list_sessions(
            self.user_id,
            limit=1,
            offset=1
        )

        self.assertEqual(
            page1["total_sessions"], 2
        )

        self.assertEqual(
            page1["returned_sessions"], 1
        )

        self.assertNotEqual(
            page1["sessions"][0]["session_id"],
            page2["sessions"][0]["session_id"]
        )


    def test_03_session_ownership(self):

        self.assertTrue(
            session_exists(
                self.session_id,
                self.user_id
            )
        )

        self.assertFalse(
            session_exists(
                self.session_id,
                "U002"
            )
        )

        with self.assertRaises(ValueError):

            get_session(
                self.session_id,
                "U002"
            )

        with self.assertRaises(ValueError):

            add_message(
                self.session_id,
                "U002",
                "user",
                "Unauthorized message"
            )

        with self.assertRaises(ValueError):

            get_conversation_history(
                self.session_id,
                "U002"
            )

        self.assertEqual(
            count_messages(
                self.session_id,
                self.user_id
            ),
            0
        )


    def test_04_message_storage_and_validation(self):

        result = add_message(
            self.session_id,
            self.user_id,
            "user",
            "What is Python?"
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertEqual(
            result["role"], "user"
        )

        self.assertEqual(
            count_messages(
                self.session_id,
                self.user_id
            ),
            1
        )

        with self.assertRaises(ValueError):

            add_message(
                self.session_id,
                self.user_id,
                "admin",
                "Invalid role"
            )

        with self.assertRaises(ValueError):

            add_message(
                self.session_id,
                self.user_id,
                "user",
                ""
            )

        self.assertEqual(
            count_messages(
                self.session_id,
                self.user_id
            ),
            1
        )


    def test_05_conversation_turn_and_rollback(self):

        result = save_conversation_turn(
            self.session_id,
            self.user_id,
            "What is SQL?",
            "SQL is Structured Query Language."
        )

        self.assertEqual(
            result["messages_saved"], 2
        )

        self.assertGreater(
            result["assistant_message_id"],
            result["user_message_id"]
        )

        with get_memory_db_connection() as connection:

            connection.execute("""
                CREATE TRIGGER test_assistant_failure

                BEFORE INSERT ON messages

                WHEN NEW.role = 'assistant'

                BEGIN

                    SELECT RAISE(
                        ABORT,
                        'Simulated assistant insert failure'
                    );

                END
            """)

        import sqlite3

        with self.assertRaises(sqlite3.IntegrityError):

            save_conversation_turn(
                self.session_id,
                self.user_id,
                "Another question",
                "Another answer"
            )

        self.assertEqual(
            count_messages(
                self.session_id,
                self.user_id
            ),
            2
        )


    def test_06_conversation_history(self):

        self.save_sample_conversation()

        history = get_conversation_history(
            self.session_id,
            self.user_id
        )

        self.assertEqual(
            history["total_messages"], 4
        )

        self.assertEqual(
            history["returned_messages"], 4
        )

        self.assertEqual(
            history["messages"][0]["content"],
            "What is PL/SQL?"
        )

        page1 = get_conversation_history(
            self.session_id,
            self.user_id,
            limit=2,
            offset=0
        )

        page2 = get_conversation_history(
            self.session_id,
            self.user_id,
            limit=2,
            offset=2
        )

        self.assertTrue(page1["has_more"])

        self.assertFalse(page2["has_more"])

        self.assertEqual(
            page2["messages"][0]["content"],
            "What is BULK COLLECT?"
        )


    def test_07_recent_and_role_based_messages(self):

        self.assertIsNone(
            get_latest_message(
                self.session_id,
                self.user_id
            )
        )

        self.save_sample_conversation()

        recent = get_recent_messages(
            self.session_id,
            self.user_id,
            limit=2
        )

        self.assertEqual(len(recent), 2)

        self.assertEqual(
            recent[0]["role"], "user"
        )

        self.assertEqual(
            recent[1]["role"], "assistant"
        )

        latest = get_latest_message(
            self.session_id,
            self.user_id
        )

        self.assertEqual(
            latest["message_id"],
            recent[1]["message_id"]
        )

        user_messages = get_messages_by_role(
            self.session_id,
            self.user_id,
            "user"
        )

        self.assertEqual(
            len(user_messages), 2
        )

        self.assertTrue(
            all(
                message["role"] == "user"
                for message in user_messages
            )
        )


    def test_08_context_window_management(self):

        self.save_sample_conversation()

        result = get_conversation_context(
            self.session_id,
            self.user_id,
            message_limit=2
        )

        self.assertTrue(
            result["context_available"]
        )

        self.assertEqual(
            result["included_messages"], 2
        )

        self.assertIn(
            "What is BULK COLLECT?",
            result["context"]
        )

        self.assertNotIn(
            "What is PL/SQL?",
            result["context"]
        )

        messages = [
            {
                "role": "system",
                "content": "Internal instructions"
            },
            {
                "role": "user",
                "content": "A" * 200
            },
            {
                "role": "assistant",
                "content": "Short answer"
            }
        ]

        limited = build_context_window(
            messages,
            max_context_chars=100
        )

        self.assertEqual(
            limited["included_messages"], 1
        )

        self.assertEqual(
            limited["excluded_by_role"], 1
        )

        self.assertEqual(
            limited["excluded_by_budget"], 1
        )

        self.assertLessEqual(
            limited["context_length"], 100
        )

        self.assertTrue(
            limited["context_limit_reached"]
        )

        self.assertEqual(
            count_messages(
                self.session_id,
                self.user_id
            ),
            4
        )


    def test_09_session_rename(self):

        self.save_sample_conversation()

        result = rename_session(
            self.session_id,
            self.user_id,
            "Advanced Oracle Learning"
        )

        self.assertEqual(
            result["status"], "success"
        )

        session = get_session(
            self.session_id,
            self.user_id
        )

        self.assertEqual(
            session["title"],
            "Advanced Oracle Learning"
        )

        self.assertEqual(
            count_messages(
                self.session_id,
                self.user_id
            ),
            4
        )

        with self.assertRaises(ValueError):

            rename_session(
                self.session_id,
                "U002",
                "Unauthorized Rename"
            )


    def test_10_clear_and_delete_operations(self):

        self.save_sample_conversation()

        with self.assertRaises(ValueError):

            clear_session_messages(
                self.session_id,
                self.user_id
            )

        with self.assertRaises(ValueError):

            delete_session(
                self.session_id,
                "U002",
                confirm=True
            )

        result = clear_session_messages(
            self.session_id,
            self.user_id,
            confirm=True
        )

        self.assertEqual(
            result["deleted_messages"], 4
        )

        self.assertTrue(
            session_exists(
                self.session_id,
                self.user_id
            )
        )

        self.assertEqual(
            count_messages(
                self.session_id,
                self.user_id
            ),
            0
        )

        self.save_sample_conversation()

        with self.assertRaises(ValueError):

            delete_session(
                self.session_id,
                self.user_id
            )

        result = delete_session(
            self.session_id,
            self.user_id,
            confirm=True
        )

        self.assertEqual(
            result["deleted_messages"], 4
        )

        self.assertFalse(
            session_exists(
                self.session_id,
                self.user_id
            )
        )

        status = get_memory_database_status()

        self.assertEqual(
            status["total_sessions"], 0
        )

        self.assertEqual(
            status["total_messages"], 0
        )


    @patch("tools.memory_engine.ask_gemini")
    def test_11_conversation_memory_engine(
        self,
        mock_gemini
    ):

        session = start_conversation(
            self.user_id,
            "AI Memory Test"
        )

        sid = session["session_id"]

        mock_gemini.side_effect = [
            "Nice to meet you, Pavan!",
            "Your name is Pavan."
        ]

        first = process_conversation(
            sid,
            self.user_id,
            "My name is Pavan."
        )

        self.assertFalse(
            first["memory_used"]
        )

        self.assertEqual(
            first["messages_saved"], 2
        )

        second = process_conversation(
            sid,
            self.user_id,
            "What is my name?"
        )

        self.assertTrue(
            second["memory_used"]
        )

        self.assertEqual(
            second["context_messages"], 2
        )

        self.assertEqual(
            second["answer"],
            "Your name is Pavan."
        )

        self.assertEqual(
            mock_gemini.call_count, 2
        )

        second_prompt = (
            mock_gemini.call_args_list[1].args[0]
        )

        self.assertIn(
            "My name is Pavan.",
            second_prompt
        )

        self.assertIn(
            "What is my name?",
            second_prompt
        )

        summary = get_memory_summary(
            sid,
            self.user_id
        )

        self.assertEqual(
            summary["total_messages"], 4
        )

        self.assertTrue(
            summary["memory_available"]
        )


    @patch("tools.memory_engine.ask_gemini")
    def test_12_gemini_failure_handling(
        self,
        mock_gemini
    ):

        mock_gemini.side_effect = RuntimeError(
            "Simulated Gemini API failure"
        )

        with self.assertRaises(RuntimeError):

            process_conversation(
                self.session_id,
                self.user_id,
                "What is Oracle APEX?"
            )

        self.assertEqual(
            count_messages(
                self.session_id,
                self.user_id
            ),
            0
        )

        mock_gemini.reset_mock()

        with self.assertRaises(ValueError):

            process_conversation(
                self.session_id,
                "U002",
                "Unauthorized question"
            )

        mock_gemini.assert_not_called()

        mock_gemini.side_effect = None

        mock_gemini.return_value = ""

        with self.assertRaises(RuntimeError):

            process_conversation(
                self.session_id,
                self.user_id,
                "What is Python?"
            )

        self.assertEqual(
            count_messages(
                self.session_id,
                self.user_id
            ),
            0
        )


if __name__ == "__main__":

    unittest.main()
