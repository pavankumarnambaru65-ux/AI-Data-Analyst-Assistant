
import unittest

from unittest.mock import patch

from email import policy
from email.parser import BytesParser

from tools.gmail_message_builder import (
    validate_email_address,
    build_gmail_message
)

from tools.gmail_draft_fingerprint import (
    generate_content_hash,
    compare_content_hashes,
    decode_raw_message
)

from tools.gmail_hitl_engine import (
    execute_agent_hitl_operation,
    execute_human_hitl_operation
)

from tools.gmail_automation_engine import (
    execute_gmail_automation,
    prepare_email_reply
)


class TestGmailAutomationTools(unittest.TestCase):

    def setUp(self):

        self.user_id = "test_user"

        self.email = "test@example.com"

        self.message_id = "message_001"

        self.draft_id = "draft_001"

        self.approval_id = "approval_001"


    # Test 1
    def test_valid_email_address(self):

        result = validate_email_address(
            self.email
        )

        self.assertEqual(
            result,
            self.email
        )


    # Test 2
    def test_invalid_email_address(self):

        with self.assertRaises(ValueError):

            validate_email_address(
                "invalid-email"
            )


    # Test 3
    def test_mime_message_generation(self):

        result = build_gmail_message(
            recipient=self.email,
            subject="Unit Test",
            body="Testing Gmail message."
        )

        self.assertIn("raw", result)

        raw_message = decode_raw_message(
            result["raw"]
        )

        message = BytesParser(
            policy=policy.default
        ).parsebytes(raw_message)

        self.assertEqual(
            str(message["To"]),
            self.email
        )

        self.assertEqual(
            str(message["Subject"]),
            "Unit Test"
        )

        self.assertEqual(
            message.get_content().strip(),
            "Testing Gmail message."
        )


    # Test 4
    def test_content_fingerprint(self):

        first_hash = generate_content_hash(
            "Original email content"
        )

        second_hash = generate_content_hash(
            "Original email content"
        )

        self.assertEqual(
            len(first_hash),
            64
        )

        self.assertTrue(
            compare_content_hashes(
                first_hash,
                second_hash
            )
        )


    # Test 5
    def test_modified_content_detection(self):

        original_hash = generate_content_hash(
            "Original email"
        )

        modified_hash = generate_content_hash(
            "Modified email"
        )

        self.assertFalse(
            compare_content_hashes(
                original_hash,
                modified_hash
            )
        )


    # Test 6
    @patch(
        "tools.gmail_automation_engine."
        "search_and_retrieve_emails"
    )
    def test_gmail_search(self, mock_search):

        mock_search.return_value = {
            "status": "success",
            "messages": [
                {
                    "message_id": self.message_id,
                    "subject": "Interview Invitation"
                }
            ]
        }

        result = execute_gmail_automation(
            operation="search_emails",
            user_id=self.user_id,
            parameters={
                "query": "interview",
                "max_results": 5
            }
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertFalse(
            result["send_attempted"]
        )

        mock_search.assert_called_once_with(
            query="interview",
            max_results=5
        )


    # Test 7
    @patch(
        "tools.gmail_automation_engine."
        "get_full_email"
    )
    def test_email_retrieval(self, mock_get):

        mock_get.return_value = {
            "status": "success",
            "message_id": self.message_id,
            "subject": "Interview Invitation",
            "body": {
                "plain_text": "Interview scheduled."
            }
        }

        result = execute_gmail_automation(
            operation="get_email",
            user_id=self.user_id,
            parameters={
                "message_id": self.message_id
            }
        )

        self.assertEqual(
            result["status"],
            "success"
        )

        self.assertEqual(
            result["result"]["message_id"],
            self.message_id
        )

        mock_get.assert_called_once_with(
            message_id=self.message_id
        )


    # Test 8
    def test_unsupported_operation(self):

        with self.assertRaises(ValueError):

            execute_gmail_automation(
                operation="send_email",
                user_id=self.user_id
            )


    # Test 9
    def test_agent_approval_restriction(self):

        with self.assertRaises(ValueError):

            execute_agent_hitl_operation(
                operation="review_and_decide",
                user_id=self.user_id,
                parameters={
                    "approval_id": self.approval_id
                }
            )


    # Test 10
    def test_agent_sending_restriction(self):

        with self.assertRaises(ValueError):

            execute_agent_hitl_operation(
                operation="send_approved_email",
                user_id=self.user_id,
                parameters={
                    "approval_id": self.approval_id
                }
            )


    # Test 11
    @patch(
        "tools.gmail_hitl_engine."
        "initialize_approval_database"
    )
    @patch(
        "tools.gmail_hitl_engine."
        "get_approval_request"
    )
    @patch(
        "tools.gmail_hitl_engine."
        "send_approved_email"
    )
    def test_pending_approval_blocks_sending(
        self,
        mock_send,
        mock_approval,
        mock_initialize
    ):

        mock_approval.return_value = {
            "status": "success",
            "approval": {
                "approval_id": self.approval_id,
                "status": "pending"
            }
        }

        result = execute_human_hitl_operation(
            operation="send_approved_email",
            user_id=self.user_id,
            parameters={
                "approval_id": self.approval_id
            }
        )

        self.assertEqual(
            result["status"],
            "sending_blocked"
        )

        self.assertFalse(
            result["email_sent"]
        )

        mock_send.assert_not_called()


    # Test 12
    @patch(
        "tools.gmail_automation_engine."
        "analyze_email_by_id"
    )
    @patch(
        "tools.gmail_automation_engine."
        "execute_draft_operation"
    )
    @patch(
        "tools.gmail_automation_engine."
        "execute_agent_hitl_operation"
    )
    def test_automated_reply_workflow(
        self,
        mock_approval,
        mock_draft,
        mock_analysis
    ):

        mock_analysis.return_value = {
            "status": "success",
            "results": {
                "reply": {
                    "status": "success",
                    "body": "Thank you for the update.",
                    "attachment_required": False
                }
            }
        }

        mock_draft.return_value = {
            "status": "success",
            "result": {
                "draft_id": self.draft_id,
                "draft_created": True,
                "email_sent": False
            }
        }

        mock_approval.return_value = {
            "status": "success",
            "result": {
                "approval_id": self.approval_id,
                "approval_status": "pending"
            }
        }

        result = prepare_email_reply(
            user_id=self.user_id,
            message_id=self.message_id,
            reply_type="interview_followup",
            user_name="Test User"
        )

        self.assertEqual(
            result["status"],
            "awaiting_human_approval"
        )

        self.assertTrue(
            result["draft_created"]
        )

        self.assertTrue(
            result["requires_human_approval"]
        )

        self.assertFalse(
            result["email_sent"]
        )

        self.assertEqual(
            result["approval_id"],
            self.approval_id
        )

        mock_analysis.assert_called_once()

        mock_draft.assert_called_once_with(
            operation="create_thread_reply",
            parameters={
                "message_id": self.message_id,
                "body": "Thank you for the update.",
                "filenames": []
            }
        )

        mock_approval.assert_called_once_with(
            operation="create_approval",
            user_id=self.user_id,
            parameters={
                "draft_id": self.draft_id
            }
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
