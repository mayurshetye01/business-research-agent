"""
Email Sender — Sends the daily research report via Twilio SendGrid API.

Attaches the full report.html and includes finding summaries with 👍/👎 feedback
links in the email body. SendGrid free tier: 100 emails/day forever.

Requirements:
    pip install sendgrid

Config keys needed (config.yaml or env vars):
    email.sendgrid_api_key  /  SENDGRID_API_KEY
    email.from_address      /  EMAIL_FROM          (must be a verified SendGrid sender)
    email.from_name         /  EMAIL_FROM_NAME
    email.recipients        /  EMAIL_RECIPIENTS    (comma-separated in env)
    email.subject_prefix    /  EMAIL_SUBJECT_PREFIX
    feedback_base_url       /  FEEDBACK_BASE_URL   (Render web service URL)
"""

import base64
import logging
import os
from datetime import datetime
from typing import Dict, List

from report.email_builder import EmailBuilder

log = logging.getLogger(__name__)


class EmailSender:

    def __init__(self, cfg: dict):
        self.cfg            = cfg
        email_cfg           = cfg.get("email", {})
        self.api_key        = email_cfg.get("sendgrid_api_key", "")
        self.from_address   = email_cfg.get("from_address", "")
        self.from_name      = email_cfg.get("from_name", "Business Research Agent")
        self.recipients     = email_cfg.get("recipients", [])
        self.subject_prefix = email_cfg.get("subject_prefix", "Business Research Report")

    def send(self, findings: List[Dict], report_path: str, topics: List[str]) -> bool:
        """
        Send the report email via SendGrid.
        Returns True on success. Logs warnings/errors and returns False on any failure
        without raising — the agent should continue even if email sending fails.
        """
        if not self.api_key:
            log.warning("  Email: SENDGRID_API_KEY not configured — skipping email")
            return False
        if not self.from_address:
            log.warning("  Email: EMAIL_FROM not configured — skipping email")
            return False
        if not self.recipients:
            log.warning("  Email: no recipients configured — skipping email")
            return False

        try:
            from sendgrid import SendGridAPIClient
            from sendgrid.helpers.mail import (
                Attachment,
                Disposition,
                FileContent,
                FileName,
                FileType,
                Mail,
            )
        except ImportError:
            log.error(
                "  Email: 'sendgrid' package not installed. "
                "Run: pip install sendgrid"
            )
            return False

        count   = len(findings)
        subject = (
            f"{self.subject_prefix} — "
            f"{datetime.now().strftime('%d %b %Y')} — "
            f"{count} finding{'s' if count != 1 else ''}"
        )

        html_body = EmailBuilder(self.cfg).build(findings, topics)

        message = Mail(
            from_email=(self.from_address, self.from_name),
            to_emails=self.recipients,
            subject=subject,
            html_content=html_body,
        )

        # Attach the full report.html so recipients can read the deep analysis
        if report_path and os.path.exists(report_path):
            try:
                with open(report_path, "rb") as fh:
                    data = fh.read()
                encoded = base64.b64encode(data).decode()
                att = Attachment(
                    file_content=FileContent(encoded),
                    file_name=FileName(
                        f"report_{datetime.now().strftime('%Y-%m-%d')}.html"
                    ),
                    file_type=FileType("text/html"),
                    disposition=Disposition("attachment"),
                )
                message.add_attachment(att)
                log.info(f"  Email: report attached ({len(data) // 1024} KB)")
            except Exception as e:
                log.warning(f"  Email: could not attach report — {e}")

        try:
            sg       = SendGridAPIClient(self.api_key)
            response = sg.send(message)
            if response.status_code in (200, 202):
                log.info(
                    f"  Email: sent to {self.recipients} "
                    f"(HTTP {response.status_code})"
                )
                return True
            log.error(
                f"  Email: unexpected HTTP {response.status_code} — {response.body}"
            )
            return False
        except Exception as e:
            log.error(f"  Email: SendGrid API error — {e}")
            return False

