"""
Email Sender — Sends the daily research report via Resend API.
Resend is used instead of SMTP because Render free tier blocks outbound SMTP.
Resend free tier: 3,000 emails/month, no custom domain required.

The from address on free tier without custom domain is: onboarding@resend.dev
Recipients must be verified in your Resend account (one-time setup).

API key is read from the RESEND_API_KEY environment variable.
"""

import logging
import os
from typing import List

import requests

log = logging.getLogger(__name__)

RESEND_API_URL = "https://api.resend.com/emails"


class EmailSender:

    def __init__(self, cfg: dict):
        self.api_key = os.environ.get("RESEND_API_KEY")
        if not self.api_key:
            raise EnvironmentError(
                "RESEND_API_KEY environment variable is not set. "
                "Get your free key at https://resend.com"
            )
        self.recipients = cfg.get("email", {}).get("recipients", [])
        self.from_address = cfg.get("email", {}).get(
            "from_address", "Research Agent <onboarding@resend.dev>"
        )
        self.subject_prefix = cfg.get("email", {}).get(
            "subject_prefix", "📊 Daily Research Report"
        )

    def send_report(self, html_content: str, finding_count: int) -> bool:
        """
        Send the HTML report to all configured recipients.
        Returns True if all emails were sent successfully.
        """
        if not self.recipients:
            log.warning("  No email recipients configured. Skipping email.")
            return False

        subject = (
            f"{self.subject_prefix} — {finding_count} finding{'s' if finding_count != 1 else ''} today"
            if finding_count > 0
            else f"{self.subject_prefix} — No new findings today"
        )

        success = True
        for recipient in self.recipients:
            try:
                response = requests.post(
                    RESEND_API_URL,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "from": self.from_address,
                        "to": [recipient],
                        "subject": subject,
                        "html": html_content,
                    },
                    timeout=15,
                )
                if response.status_code == 200:
                    log.info(f"  Email sent to {recipient}")
                else:
                    log.error(f"  Failed to send to {recipient}: "
                              f"{response.status_code} {response.text}")
                    success = False
            except Exception as e:
                log.error(f"  Email error for {recipient}: {e}")
                success = False

        return success
