"""
Email Sender — Sends the daily research report via Brevo (formerly Sendinblue) HTTP API.

Why Brevo instead of SMTP or Resend:
  - Render free tier blocks ALL outbound SMTP ports (25, 465, 587).
  - Resend free tier (no custom domain) only allows sending to your own email.
  - Brevo uses a plain HTTPS API call (port 443) — never blocked by Render.
  - Brevo free tier: 300 emails/day, 9,000/month — no custom domain required.
  - You only need to verify your sender *email address* (not a domain) in Brevo.
  - You can send to any recipient (your wife's Gmail, etc.) right away.

Setup (one-time):
  1. Sign up free at https://app.brevo.com
  2. Go to your name (top-right) → SMTP & API → API Keys → Generate a new API key.
  3. Go to Senders & IP → Senders → Add a Sender.
     Use any email address you own (e.g. your Gmail). Click the verification link.
  4. Set environment variables:
       BREVO_API_KEY   — the API key from step 2
       BREVO_SENDER_EMAIL — the verified sender email from step 3 (e.g. you@gmail.com)
       BREVO_SENDER_NAME  — display name, e.g. "Research Agent"  (optional, has default)
"""

import logging
import os

import requests

log = logging.getLogger(__name__)

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


class EmailSender:

    def __init__(self, cfg: dict):
        self.api_key = os.environ.get("BREVO_API_KEY")
        self.sender_email = os.environ.get("BREVO_SENDER_EMAIL")
        self.sender_name = os.environ.get("BREVO_SENDER_NAME", "Research Agent")

        if not self.api_key:
            raise EnvironmentError(
                "BREVO_API_KEY environment variable is not set. "
                "Sign up free at https://app.brevo.com and create an API key under "
                "your account → SMTP & API → API Keys."
            )
        if not self.sender_email:
            raise EnvironmentError(
                "BREVO_SENDER_EMAIL environment variable is not set. "
                "Set it to the verified sender email in your Brevo account "
                "(Senders & IP → Senders)."
            )

        self.recipients = cfg.get("email", {}).get("recipients", [])
        self.subject_prefix = cfg.get("email", {}).get(
            "subject_prefix", "📊 Daily Research Report"
        )

    def send_report(self, html_content: str, finding_count: int) -> bool:
        """
        Send the HTML report to all configured recipients via Brevo API.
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

        headers = {
            "api-key": self.api_key,
            "Content-Type": "application/json",
        }

        success = True
        for recipient in self.recipients:
            try:
                payload = {
                    "sender": {
                        "name": self.sender_name,
                        "email": self.sender_email,
                    },
                    "to": [{"email": recipient}],
                    "subject": subject,
                    "htmlContent": html_content,
                }
                response = requests.post(
                    BREVO_API_URL,
                    headers=headers,
                    json=payload,
                    timeout=15,
                )
                if response.status_code in (200, 201):
                    log.info(f"  Email sent to {recipient}")
                else:
                    log.error(
                        f"  Failed to send to {recipient}: "
                        f"{response.status_code} {response.text}"
                    )
                    success = False
            except Exception as e:
                log.error(f"  Email error for {recipient}: {e}")
                success = False

        return success
