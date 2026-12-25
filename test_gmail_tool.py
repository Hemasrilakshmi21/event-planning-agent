import os
import unittest
from unittest.mock import patch

from tools import gmail_tool


class GmailToolTests(unittest.TestCase):
    def setUp(self):
        self.event_plan = {
            "requirements": {
                "event_name": "AI Workshop",
                "event_date": "2030-05-10",
                "venue": "Seminar Hall",
                "start_time": "09:00",
                "end_time": "12:00",
                "activities": ["Talk", "Workshop"],
            },
            "budget_plan": {
                "total": 25000,
                "breakdown": [{"Category": "Venue", "Amount": "₹6,250"}],
            },
            "venue_schedule": {
                "calendar_check": {"available": True},
                "schedule": ["09:00 - Registration"],
            },
            "workflow": [
                {
                    "step": 1,
                    "task": "Confirm venue",
                    "owner": "Venue Team",
                    "timeline": "T-12 days",
                }
            ],
        }

    @patch.dict(
        os.environ,
        {"GMAIL_ADDRESS": "", "GMAIL_APP_PASSWORD": ""},
    )
    def test_requires_gmail_configuration(self):
        with self.assertRaisesRegex(RuntimeError, "Gmail is not configured"):
            gmail_tool("student@example.com", self.event_plan)

    @patch("tools.smtplib.SMTP_SSL")
    @patch.dict(
        os.environ,
        {
            "GMAIL_ADDRESS": "organizer@gmail.com",
            "GMAIL_APP_PASSWORD": "test-app-password",
        },
    )
    def test_sends_plan_to_recipients_without_exposing_addresses(
        self,
        smtp_ssl,
    ):
        smtp = smtp_ssl.return_value.__enter__.return_value
        smtp.send_message.return_value = {}

        result = gmail_tool(
            "student1@example.com\nstudent2@example.com",
            self.event_plan,
        )

        message = smtp.send_message.call_args.args[0]
        smtp_ssl.assert_called_once_with("smtp.gmail.com", 465)
        smtp.login.assert_called_once_with(
            "organizer@gmail.com",
            "test-app-password",
        )
        self.assertEqual(message["To"], "undisclosed-recipients:;")
        self.assertEqual(
            message["Bcc"],
            "student1@example.com, student2@example.com",
        )
        body = message.get_content()
        self.assertIn("AI Workshop", body)
        self.assertIn("Venue", body)
        self.assertIn("Registration", body)
        self.assertIn("Confirm venue", body)
        self.assertEqual(result["sent"], 2)

    @patch("tools.st.secrets", {
        "GMAIL_ADDRESS": "organizer@gmail.com",
        "GMAIL_APP_PASSWORD": "test-app-password",
    })
    @patch.dict(os.environ, {}, clear=True)
    @patch("tools.smtplib.SMTP_SSL")
    def test_reads_gmail_configuration_from_streamlit_secrets(
        self,
        smtp_ssl,
    ):
        smtp = smtp_ssl.return_value.__enter__.return_value
        smtp.send_message.return_value = {}

        gmail_tool("student@example.com", self.event_plan)

        smtp.login.assert_called_once_with(
            "organizer@gmail.com",
            "test-app-password",
        )

    @patch("tools.smtplib.SMTP_SSL")
    def test_rejects_invalid_addresses_before_connecting(self, smtp_ssl):
        with self.assertRaisesRegex(ValueError, "Invalid email"):
            gmail_tool("not-an-email", self.event_plan)

        smtp_ssl.assert_not_called()


if __name__ == "__main__":
    unittest.main()
