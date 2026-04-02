"""
Email Builder — Generates email-safe HTML for the daily research digest.

Uses inline CSS and table-based layout (no JavaScript). Feedback is rendered
as plain <a href> links pointing to the deployed Render web service so it
works in all email clients (Gmail, Apple Mail, Outlook).
"""

import logging
from datetime import datetime
from typing import Dict, List

log = logging.getLogger(__name__)


class EmailBuilder:

    def __init__(self, cfg: dict):
        self.cfg           = cfg
        self.max_findings  = cfg.get("email", {}).get("max_findings_in_email", 5)
        self.feedback_base = cfg.get("feedback_base_url", "").rstrip("/")
        self.title         = cfg.get("report", {}).get("title", "Business Research Report")

    def build(self, findings: List[Dict], topics: List[str]) -> str:
        """Return a fully self-contained email HTML string."""
        run_date     = datetime.now().strftime("%A, %d %B %Y")
        topics_str   = ", ".join(topics[:6]) or "—"
        top          = findings[: self.max_findings]
        total        = len(findings)
        showing_note = (
            f"&nbsp;&nbsp;|&nbsp;&nbsp;Showing top {len(top)}"
            if total > len(top) else ""
        )

        if top:
            cards = "".join(self._card(f) for f in top)
        else:
            cards = """
            <tr><td style="padding:32px 24px;text-align:center;color:#6b6a64;
                           font-size:14px;line-height:1.7;">
              No new findings today. The agent ran successfully — all collected items
              were either seen recently or didn't meet the relevance threshold.
            </td></tr>"""

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <title>{self.title} — {run_date}</title>
</head>
<body style="margin:0;padding:0;background:#f8f7f4;
             font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f8f7f4;">
  <tr><td align="center" style="padding:24px 16px;">
    <table width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;">

      <!-- Header -->
      <tr><td style="background:#2d5a8e;padding:28px 32px;border-radius:10px 10px 0 0;">
        <h1 style="margin:0;color:#fff;font-size:20px;font-weight:600;">
          📊 {self.title}
        </h1>
        <p style="margin:6px 0 0;color:rgba(255,255,255,0.8);font-size:13px;">
          {run_date}
        </p>
        <p style="margin:5px 0 0;color:rgba(255,255,255,0.65);font-size:12px;font-style:italic;">
          Topics: {topics_str}
        </p>
      </td></tr>

      <!-- Stats bar -->
      <tr><td style="background:#e8f0f8;padding:10px 32px;border-bottom:1px solid #e8e5de;">
        <span style="font-size:13px;color:#2d5a8e;font-weight:500;">
          🔍 {total} finding{'s' if total != 1 else ''} today{showing_note}
        </span>
      </td></tr>

      <!-- Finding cards -->
      <tr><td style="background:#ffffff;padding:0;">
        <table width="100%" cellpadding="0" cellspacing="0">
          {cards}
        </table>
      </td></tr>

      <!-- Footer -->
      <tr><td style="background:#f0ede8;padding:20px 32px;
                     border-radius:0 0 10px 10px;border-top:1px solid #e8e5de;">
        <p style="margin:0;font-size:12px;color:#6b6a64;line-height:1.7;">
          Full report attached as
          <strong>report_{datetime.now().strftime('%Y-%m-%d')}.html</strong>.
          Open it in your browser for the complete deep-read view.<br>
          Your 👍 / 👎 clicks are saved to the database and personalise tomorrow's report.
        </p>
      </td></tr>

    </table>
  </td></tr>
</table>
</body>
</html>"""

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _tag_style(self, tag: str):
        """Return (text_color, bg_color) for a relevance tag string."""
        if "High" in tag:
            return "#1a7a4a", "#e6f5ed"
        if "Tangential" in tag:
            return "#6b6a64", "#f0ede8"
        return "#b8860b", "#fdf6e3"

    def _card(self, f: Dict) -> str:
        fid     = f.get("id", "")
        title   = f.get("title", "Untitled")
        summary = f.get("summary", "")
        tag     = f.get("relevance_tag", "🟡 Medium")
        score   = f.get("relevance_score", 5)
        tc, bc  = self._tag_style(tag)

        # Feedback links are only rendered when FEEDBACK_BASE_URL is configured
        feedback_html = ""
        if self.feedback_base and fid:
            up_url   = f"{self.feedback_base}/feedback?id={fid}&vote=up"
            down_url = f"{self.feedback_base}/feedback?id={fid}&vote=down"
            feedback_html = f"""
            <tr><td style="padding:4px 24px 20px;">
              <span style="font-size:12px;color:#6b6a64;margin-right:8px;">
                Was this useful?
              </span>
              <a href="{up_url}"
                 style="display:inline-block;padding:5px 14px;background:#e6f5ed;
                        color:#1a7a4a;border:1px solid #1a7a4a;border-radius:6px;
                        font-size:13px;text-decoration:none;font-weight:500;
                        margin-right:6px;">👍 Useful</a>
              <a href="{down_url}"
                 style="display:inline-block;padding:5px 14px;background:#fdecea;
                        color:#c0392b;border:1px solid #c0392b;border-radius:6px;
                        font-size:13px;text-decoration:none;font-weight:500;">
                👎 Not relevant</a>
            </td></tr>"""

        return f"""
        <tr><td style="padding:20px 24px 8px;">
          <table width="100%" cellpadding="0" cellspacing="0">
            <tr>
              <td style="vertical-align:top;">
                <h3 style="margin:0 0 8px;font-size:15px;font-weight:600;
                           color:#1a1a18;line-height:1.4;">{title}</h3>
              </td>
              <td style="white-space:nowrap;padding-left:12px;vertical-align:top;">
                <span style="display:inline-block;padding:3px 10px;background:{bc};
                             color:{tc};font-size:11px;font-weight:600;
                             border-radius:20px;">{tag}</span>
                <span style="display:inline-block;padding:3px 8px;background:#f8f7f4;
                             color:#6b6a64;font-size:11px;font-weight:600;
                             border-radius:20px;border:1px solid #e8e5de;
                             margin-left:4px;">Score {score}/10</span>
              </td>
            </tr>
          </table>
        </td></tr>
        <tr><td style="padding:0 24px 12px;">
          <p style="margin:0;font-size:14px;color:#4a4a48;line-height:1.7;">{summary}</p>
        </td></tr>
        {feedback_html}
        <tr><td style="padding:0 24px;">
          <div style="height:1px;background:#f0ede8;"></div>
        </td></tr>"""

