# email_sender.py
# Builds the HTML email and sends it via Brevo (formerly Sendinblue).

import httpx
from datetime import date
from config import (
    BREVO_API_KEY,
    EMAIL_SENDER,
    EMAIL_SENDER_NAME,
    EMAIL_RECIPIENTS,
    EMAIL_SUBJECT_TEMPLATE,
)

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


def build_html(ideas_text: str) -> str:
    paragraphs = [p.strip() for p in ideas_text.split("\n\n") if p.strip()]
    ideas_html = "".join(f"<p>{p}</p>" for p in paragraphs)
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body {{
                font-family: Georgia, serif;
                background-color: #fafaf8;
                color: #1a1a1a;
                margin: 0;
                padding: 0;
            }}
            .container {{
                max-width: 640px;
                margin: 40px auto;
                background-color: #ffffff;
                border-radius: 8px;
                padding: 40px;
                border: 1px solid #e5e5e5;
            }}
            .header {{
                border-bottom: 2px solid #1a1a1a;
                padding-bottom: 16px;
                margin-bottom: 32px;
            }}
            .header h1 {{
                font-size: 20px;
                font-weight: bold;
                margin: 0;
                color: #1a1a1a;
            }}
            .header p {{
                font-size: 13px;
                color: #888;
                margin: 6px 0 0 0;
            }}
            .ideas p {{
                font-size: 16px;
                line-height: 1.8;
                color: #1a1a1a;
                margin-bottom: 28px;
                padding-bottom: 28px;
                border-bottom: 1px solid #f0f0f0;
            }}
            .ideas p:last-child {{
                border-bottom: none;
                margin-bottom: 0;
                padding-bottom: 0;
            }}
            .footer {{
                margin-top: 32px;
                padding-top: 16px;
                border-top: 1px solid #e5e5e5;
                font-size: 12px;
                color: #aaa;
                text-align: center;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Business Ideas</h1>
                <p>{date.today().strftime("%A, %d %B %Y")}</p>
            </div>
            <div class="ideas">
                {ideas_html}
            </div>
            <div class="footer">
                Generated daily by your Business Research Agent.
            </div>
        </div>
    </body>
    </html>
    """


def build_error_html(error_message: str) -> str:
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: Georgia, serif; background-color: #fafaf8; color: #1a1a1a; padding: 40px; }}
            .container {{ max-width: 640px; margin: auto; background: #fff; border: 1px solid #e5e5e5; border-radius: 8px; padding: 40px; }}
            h1 {{ font-size: 18px; color: #cc0000; }}
            pre {{ background: #f5f5f5; padding: 16px; border-radius: 4px; font-size: 13px; white-space: pre-wrap; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>⚠️ Business Research Agent — Run Failed</h1>
            <p>The agent encountered an error on <strong>{date.today().strftime("%d %B %Y")}</strong> and could not send today's ideas.</p>
            <pre>{error_message}</pre>
            <p>Please check the GitHub Actions run log for details.</p>
        </div>
    </body>
    </html>
    """


def _send(subject: str, html: str):
    headers = {
        "api-key": BREVO_API_KEY,
        "Content-Type": "application/json",
    }
    payload = {
        "sender": {"name": EMAIL_SENDER_NAME, "email": EMAIL_SENDER},
        "to": [{"email": recipient} for recipient in EMAIL_RECIPIENTS],
        "subject": subject,
        "htmlContent": html,
    }
    response = httpx.post(BREVO_API_URL, headers=headers, json=payload, timeout=15)
    response.raise_for_status()


def send_ideas_email(ideas_text: str):
    subject = EMAIL_SUBJECT_TEMPLATE.format(date=date.today().strftime("%d %B %Y"))
    _send(subject, build_html(ideas_text))


def send_error_email(error_message: str):
    subject = f"⚠️ Business Agent Failed — {date.today().strftime('%d %B %Y')}"
    _send(subject, build_error_html(error_message))