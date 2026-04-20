# email_sender.py
# Builds the HTML email and sends it via Brevo.

from datetime import date

import httpx

from config import (
    BREVO_API_KEY,
    EMAIL_SENDER,
    EMAIL_SENDER_NAME,
    EMAIL_RECIPIENTS,
    EMAIL_SUBJECT_TEMPLATE,
)

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


def parse_ideas(ideas_text: str) -> list[dict]:
    """
    Parse LLM output into a list of ideas.
    Each idea is a dict with 'title' and 'body'.
    The first sentence of each paragraph is treated as the title.
    """
    ideas = []
    paragraphs = [p.strip() for p in ideas_text.split("\n\n") if p.strip()]
    for paragraph in paragraphs:
        sentences = paragraph.split(".")
        title = sentences[0].strip()
        body = ".".join(sentences[1:]).strip()
        if title and body:
            ideas.append({"title": title, "body": body})
    return ideas


def build_summary_html(ideas: list[dict]) -> str:
    items = ""
    for idea in ideas:
        sentences = [s.strip() for s in idea["body"].split(".") if s.strip()]
        problem_line = sentences[0] + "." if len(sentences) > 0 else ""
        solution_line = sentences[1] + "." if len(sentences) > 1 else ""
        items += f"""
        <tr>
            <td style="padding: 12px 0; border-bottom: 1px solid #f0f0f0; vertical-align: top;">
                <p style="font-weight: bold; color: #1a1a1a; margin: 0 0 4px 0;">{idea['title']}</p>
                <p style="color: #555; margin: 0 0 2px 0; font-size: 14px;">⚠️ {problem_line}</p>
                <p style="color: #2a7a2a; margin: 0; font-size: 14px;">✅ {solution_line}</p>
            </td>
        </tr>
        """
    return f"""
    <table width="100%" cellpadding="0" cellspacing="0" border="0">
        {items}
    </table>
    """


def build_ideas_html(ideas: list[dict]) -> str:
    blocks = ""
    for i, idea in enumerate(ideas, start=1):
        blocks += f"""
        <div style="margin-bottom: 36px; padding-bottom: 36px; border-bottom: 1px solid #f0f0f0;">
            <p style="font-size: 11px; font-weight: bold; color: #888; text-transform: uppercase; 
                      letter-spacing: 1px; margin: 0 0 8px 0;">Idea {i}</p>
            <p style="font-size: 18px; font-weight: bold; color: #1a1a1a; margin: 0 0 16px 0;">
                {idea['title']}
            </p>
            <p style="font-size: 15px; line-height: 1.8; color: #333; margin: 0;">
                {idea['body']}
            </p>
        </div>
        """
    return blocks


def build_html(ideas_text: str) -> str:
    ideas = parse_ideas(ideas_text)
    summary_html = build_summary_html(ideas)
    ideas_html = build_ideas_html(ideas)
    today = date.today().strftime("%A, %d %B %Y")

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="margin: 0; padding: 0; background-color: #fafaf8; font-family: Georgia, serif;">
        <div style="max-width: 640px; margin: 40px auto; background-color: #ffffff;
                    border-radius: 8px; border: 1px solid #e5e5e5;">

            <!-- Header -->
            <div style="padding: 36px 40px 24px 40px; border-bottom: 2px solid #1a1a1a;">
                <h1 style="font-size: 22px; font-weight: bold; margin: 0 0 6px 0; color: #1a1a1a;">
                    Business Ideas
                </h1>
                <p style="font-size: 13px; color: #888; margin: 0;">{today}</p>
            </div>

            <!-- Summary Section -->
            <div style="padding: 28px 40px; background-color: #f7f7f5;
                        border-bottom: 2px solid #e5e5e5;">
                <p style="font-size: 11px; font-weight: bold; color: #888; text-transform: uppercase;
                          letter-spacing: 1px; margin: 0 0 16px 0;">Today's Ideas at a Glance</p>
                {summary_html}
            </div>

            <!-- Full Ideas Section -->
            <div style="padding: 36px 40px;">
                <p style="font-size: 11px; font-weight: bold; color: #888; text-transform: uppercase;
                          letter-spacing: 1px; margin: 0 0 28px 0;">Full Breakdown</p>
                {ideas_html}
            </div>

            <!-- Footer -->
            <div style="padding: 20px 40px; border-top: 1px solid #e5e5e5; text-align: center;">
                <p style="font-size: 12px; color: #aaa; margin: 0;">
                    Generated daily by your Business Research Agent.
                </p>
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
    </head>
    <body style="font-family: Georgia, serif; background-color: #fafaf8; color: #1a1a1a; padding: 40px;">
        <div style="max-width: 640px; margin: auto; background: #fff; border: 1px solid #e5e5e5;
                    border-radius: 8px; padding: 40px;">
            <h1 style="font-size: 18px; color: #cc0000;">
                ⚠️ Business Research Agent — Run Failed
            </h1>
            <p>The agent encountered an error on <strong>{date.today().strftime("%d %B %Y")}</strong>
               and could not send today's ideas.</p>
            <pre style="background: #f5f5f5; padding: 16px; border-radius: 4px;
                        font-size: 13px; white-space: pre-wrap;">{error_message}</pre>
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