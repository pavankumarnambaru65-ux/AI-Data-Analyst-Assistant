
import unittest

from unittest.mock import patch

from tools.gmail_intelligence_engine import (
    analyze_email,
    analyze_email_by_id,
    search_and_analyze_emails
)


class TestGmailIntelligenceIntegration(unittest.TestCase):

    def setUp(self):

        self.sample_email = {
            "message_id": "test_001",
            "thread_id": "thread_001",
            "subject": "Technical Interview Invitation",
            "sender": "HR Team <hr@example.com>",
            "body": {
                "plain_text": (
                    "Dear Pavan. "
                    "Your technical interview is scheduled "
                    "for January 5, 2027 at 11:00 AM IST. "
                    "Please share your updated resume "
                    "before January 3, 2027. "
                    "Kindly confirm your availability."
                ),
                "html_text": ""
            },
            "has_attachments": False,
            "attachment_count": 0
        }

    def test_full_email_analysis(self):

        result = analyze_email(
            email=self.sample_email,
            operation="full_analysis",
            reply_type="interview_confirmation",
            user_name="Pavan Kumar"
        )

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["completed_operations"], 3)
        self.assertEqual(result["failed_operations"], 0)

        self.assertIn("summary", result["results"])
        self.assertIn("information", result["results"])
        self.assertIn("reply", result["results"])

    def test_information_extraction(self):

        result = analyze_email(
            email=self.sample_email,
            operation="extract_information"
        )

        information = result["results"][
            "information"
        ]["information"]

        self.assertIn(
            "January 5, 2027",
            information["dates"]
        )

        self.assertIn(
            "11:00 AM IST",
            information["times"]
        )

        self.assertTrue(information["action_items"])
        self.assertTrue(information["deadlines"])

    def test_reply_safety(self):

        result = analyze_email(
            email=self.sample_email,
            operation="generate_reply",
            reply_type="interview_followup",
            user_name="Pavan Kumar"
        )

        reply = result["results"]["reply"]

        self.assertEqual(
            reply["recipient"],
            "hr@example.com"
        )

        self.assertTrue(
            reply["requires_user_approval"]
        )

        self.assertFalse(reply["draft_created"])
        self.assertFalse(reply["email_sent"])
        self.assertFalse(result["email_sent"])
        self.assertFalse(result["external_llm_used"])

    def test_partial_failure(self):

        empty_email = {
            "message_id": "test_empty",
            "subject": "Interview Update",
            "sender": "HR Team <hr@example.com>",
            "body": {
                "plain_text": "",
                "html_text": ""
            }
        }

        result = analyze_email(
            email=empty_email,
            operation="full_analysis",
            reply_type="acknowledgement",
            user_name="Pavan Kumar"
        )

        self.assertEqual(
            result["status"],
            "partial_success"
        )

        self.assertEqual(
            result["completed_operations"], 1
        )

        self.assertEqual(
            result["failed_operations"], 2
        )

    @patch(
        "tools.gmail_intelligence_engine.get_full_email"
    )
    def test_analysis_by_message_id(self, mock_email):

        mock_email.return_value = self.sample_email

        result = analyze_email_by_id(
            message_id="test_001",
            operation="full_analysis"
        )

        mock_email.assert_called_once_with(
            "test_001"
        )

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["completed_operations"], 2)
        self.assertFalse(result["reply_generated"])

    @patch(
        "tools.gmail_intelligence_engine.get_full_email"
    )
    @patch(
        "tools.gmail_intelligence_engine.search_emails"
    )
    def test_search_and_analysis(
        self,
        mock_search,
        mock_email
    ):

        mock_search.return_value = {
            "messages": [
                {"id": "test_001"},
                {"id": "test_002"}
            ],
            "has_more_results": False
        }

        mock_email.side_effect = [
            self.sample_email,
            {
                **self.sample_email,
                "message_id": "test_002"
            }
        ]

        result = search_and_analyze_emails(
            query="subject:interview",
            max_results=2,
            operation="full_analysis"
        )

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["analyzed_count"], 2)
        self.assertEqual(result["failed_count"], 0)
        self.assertEqual(mock_email.call_count, 2)

    @patch(
        "tools.gmail_intelligence_engine.search_emails"
    )
    def test_batch_reply_restriction(
        self,
        mock_search
    ):

        with self.assertRaises(ValueError):

            search_and_analyze_emails(
                query="subject:interview",
                operation="generate_reply"
            )

        mock_search.assert_not_called()

    @patch(
        "tools.gmail_intelligence_engine.get_full_email"
    )
    def test_invalid_operation(self, mock_email):

        with self.assertRaises(ValueError):

            analyze_email_by_id(
                message_id="test_001",
                operation="send_email"
            )

        mock_email.assert_not_called()


if __name__ == "__main__":

    unittest.main(verbosity=2)
