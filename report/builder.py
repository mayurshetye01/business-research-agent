"""
Report Builder — Generates self-contained HTML for both:
  1. Email delivery (feedback links point to Render web server)
  2. Local file output (report.html, for debugging/local runs)

The RENDER_APP_URL environment variable controls where feedback links point.
If not set, feedback links fall back to localhost:5001 for local use.
"""

import logging
import os
from datetime import datetime
from typing import List, Dict

log = logging.getLogger(__name__)


class ReportBuilder:

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.output_file = cfg["report"].get("output_file", "report.html")
        self.title = cfg["report"].get("title", "Business Research Report")
        self.max_summary = cfg["report"].get("max_findings_in_summary", 5)
        base_url = os.environ.get("RENDER_APP_URL", "http://localhost:5001").rstrip("/")
        self.feedback_base_url = f"{base_url}/feedback"

    def build(self, findings: List[Dict], topics_searched: List[str], user_id: int = None) -> tuple:
        """
        Returns (html_string, output_file_path).
        html_string is used for email; file is written for local inspection.
        If user_id is provided, feedback links will include it.
        """
        html = self._render_html(findings, topics_searched, user_id=user_id)
        with open(self.output_file, "w", encoding="utf-8") as f:
            f.write(html)
        return html, self.output_file

    def _render_html(self, findings: List[Dict], topics: List[str], user_id: int = None) -> str:
        run_time = datetime.now().strftime("%A, %d %B %Y — %H:%M")
        summary_findings = findings[:self.max_summary]
        topics_str = ", ".join(topics[:8])
        finding_count = len(findings)

        summary_cards = "".join(self._summary_card(f) for f in summary_findings)
        deep_cards = "".join(self._deep_card(f, user_id=user_id) for f in findings)

        no_findings_block = ""
        if not findings:
            no_findings_block = """
            <div class="no-findings">
                <div class="no-findings-icon">🔍</div>
                <h3>No new findings today</h3>
                <p>All collected items were either seen recently or did not meet
                the relevance threshold. The agent ran successfully.</p>
            </div>"""

        findings_block = ""
        if findings:
            findings_block = f"""
            <div class="section-header">
              <h2>⚡ Quick Summary</h2>
              <p>Top {len(summary_findings)} finding{'s' if len(summary_findings) != 1 else ''} — 2 minute read</p>
            </div>
            <div class="cards">{summary_cards}</div>
            <hr class="section-divider">
            <div class="section-header">
              <h2>📖 Deep Read</h2>
              <p>Full analysis for each finding</p>
            </div>
            <div class="cards">{deep_cards}</div>"""

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{self.title} — {datetime.now().strftime('%d %b %Y')}</title>
<style>
  :root {{
    --bg:#f8f7f4;--card:#ffffff;--border:#e8e5de;--text:#1a1a18;
    --muted:#6b6a64;--accent:#2d5a8e;--accent-light:#e8f0f8;
    --green:#1a7a4a;--green-light:#e6f5ed;--red:#c0392b;--red-light:#fdecea;
    --yellow:#b8860b;--yellow-light:#fdf6e3;
    --tag-high:#1a7a4a;--tag-high-bg:#e6f5ed;
    --tag-med:#b8860b;--tag-med-bg:#fdf6e3;
    --tag-tan:#6b6a64;--tag-tan-bg:#f0ede8;
    --radius:10px;--shadow:0 1px 4px rgba(0,0,0,0.07);
  }}
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;font-size:15px;line-height:1.65;padding:0 0 60px}}
  .header{{background:var(--accent);color:white;padding:28px 40px 24px}}
  .header h1{{font-size:22px;font-weight:600;margin-bottom:4px}}
  .header .meta{{font-size:13px;opacity:.8}}
  .header .topics{{margin-top:10px;font-size:12px;opacity:.7;font-style:italic}}
  .stats-bar{{background:var(--accent-light);border-bottom:1px solid var(--border);padding:10px 40px;display:flex;gap:24px;font-size:13px;color:var(--accent);font-weight:500}}
  .section-header{{padding:28px 40px 12px}}
  .section-header h2{{font-size:18px;font-weight:600;color:var(--text);margin-bottom:4px}}
  .section-header p{{font-size:13px;color:var(--muted)}}
  .cards{{padding:0 40px;display:flex;flex-direction:column;gap:14px}}
  .summary-card{{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:18px 22px;box-shadow:var(--shadow)}}
  .summary-card-header{{display:flex;align-items:flex-start;gap:12px;margin-bottom:8px}}
  .summary-card h3{{font-size:15px;font-weight:600;color:var(--text);flex:1}}
  .summary-card p{{color:var(--muted);font-size:14px;line-height:1.6}}
  .summary-card .deep-link{{display:inline-block;margin-top:10px;font-size:13px;color:var(--accent);text-decoration:none;font-weight:500}}
  .deep-card{{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);overflow:hidden;box-shadow:var(--shadow)}}
  .deep-card-header{{padding:18px 22px 14px;border-bottom:1px solid var(--border);display:flex;align-items:flex-start;gap:12px}}
  .deep-card-header h3{{font-size:16px;font-weight:600;flex:1;color:var(--text)}}
  .deep-card-body{{padding:18px 22px}}
  .section-label{{font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin-bottom:6px;margin-top:16px}}
  .section-label:first-child{{margin-top:0}}
  .deep-card-body p{{font-size:14px;color:var(--text);line-height:1.7}}
  .so-what{{background:var(--accent-light);border-left:3px solid var(--accent);border-radius:0 6px 6px 0;padding:12px 16px;margin-top:8px}}
  .so-what p{{font-size:14px;color:var(--accent)}}
  .memory-note{{background:var(--yellow-light);border-left:3px solid var(--yellow);border-radius:0 6px 6px 0;padding:10px 14px;margin-top:8px}}
  .memory-note p{{font-size:13px;color:var(--yellow)}}
  .sources{{margin-top:12px}}
  .sources a{{display:inline-block;font-size:12px;color:var(--accent);text-decoration:none;margin-right:12px;margin-bottom:4px;opacity:.8}}
  .tag{{display:inline-block;font-size:11px;font-weight:600;padding:3px 10px;border-radius:20px;white-space:nowrap;flex-shrink:0}}
  .tag-high{{background:var(--tag-high-bg);color:var(--tag-high)}}
  .tag-med{{background:var(--tag-med-bg);color:var(--tag-med)}}
  .tag-tan{{background:var(--tag-tan-bg);color:var(--tag-tan)}}
  .score{{font-size:11px;font-weight:600;color:var(--muted);background:var(--bg);border:1px solid var(--border);border-radius:20px;padding:3px 8px;white-space:nowrap;flex-shrink:0}}
  .feedback{{display:flex;align-items:center;gap:8px;margin-top:16px;padding-top:14px;border-top:1px solid var(--border)}}
  .feedback span{{font-size:12px;color:var(--muted);margin-right:4px}}
  .btn-feedback{{display:inline-block;padding:6px 16px;border-radius:6px;font-size:13px;font-weight:500;text-decoration:none;border:1px solid var(--border);color:var(--muted);background:white}}
  .btn-up{{margin-right:8px}}
  .section-divider{{border:none;border-top:1px solid var(--border);margin:32px 40px}}
  .no-findings{{margin:40px;text-align:center;background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:48px 32px;color:var(--muted)}}
  .no-findings-icon{{font-size:40px;margin-bottom:16px}}
  .no-findings h3{{font-size:17px;color:var(--text);margin-bottom:8px}}
  @media(max-width:700px){{.header,.stats-bar,.section-header,.cards{{padding-left:16px;padding-right:16px}}.section-divider,.no-findings{{margin-left:16px;margin-right:16px}}}}
</style>
</head>
<body>
<div class="header">
  <h1>📊 {self.title}</h1>
  <div class="meta">Generated on {run_time}</div>
  <div class="topics">Topics searched: {topics_str}</div>
</div>
<div class="stats-bar">
  <span>🔍 {finding_count} finding{'s' if finding_count != 1 else ''} today</span>
  <span>📋 {len(topics)} topics searched</span>
</div>
{no_findings_block}
{findings_block}
</body>
</html>"""

    def _get_tag_class(self, tag: str) -> str:
        if "High" in tag:
            return "tag-high"
        if "Tangential" in tag:
            return "tag-tan"
        return "tag-med"

    def _summary_card(self, f: Dict) -> str:
        tag = f.get("relevance_tag", "🟡 Medium")
        tag_class = self._get_tag_class(tag)
        finding_id = f.get("id", "")
        score = f.get("relevance_score", 5)
        return f"""
        <div class="summary-card">
          <div class="summary-card-header">
            <h3>{f.get('title', '')}</h3>
            <span class="tag {tag_class}">{tag}</span>
            <span class="score">Score {score}/10</span>
          </div>
          <p>{f.get('summary', '')}</p>
          <a class="deep-link" href="#deep-{finding_id}">Read full analysis ↓</a>
        </div>"""

    def _deep_card(self, f: Dict, user_id: int = None) -> str:
        tag = f.get("relevance_tag", "🟡 Medium")
        tag_class = self._get_tag_class(tag)
        finding_id = f.get("id", "")
        score = f.get("relevance_score", 5)

        sources_html = ""
        sources = f.get("sources", [])
        if sources:
            links = "".join(
                f'<a href="{s}" target="_blank" rel="noopener">'
                f'{s[:60]}{"..." if len(s) > 60 else ""}</a>'
                for s in sources if s
            )
            if links:
                sources_html = f'<div class="sources">🔗 {links}</div>'

        memory_html = ""
        memory_note = f.get("memory_note", "")
        if memory_note:
            memory_html = f"""
            <div class="section-label">🧠 Memory note</div>
            <div class="memory-note"><p>{memory_note}</p></div>"""

        topics = f.get("topics", [])
        topics_html = ""
        if topics:
            tags = " ".join(f'<span class="tag tag-tan">{t}</span>' for t in topics)
            topics_html = f'<div style="margin-top:12px;display:flex;flex-wrap:wrap;gap:6px">{tags}</div>'

        up_url = f"{self.feedback_base_url}?id={finding_id}&vote=up"
        down_url = f"{self.feedback_base_url}?id={finding_id}&vote=down"
        if user_id is not None:
            up_url += f"&user_id={user_id}"
            down_url += f"&user_id={user_id}"

        return f"""
        <div class="deep-card" id="deep-{finding_id}">
          <div class="deep-card-header">
            <h3>{f.get('title', '')}</h3>
            <span class="tag {tag_class}">{tag}</span>
            <span class="score">Score {score}/10</span>
          </div>
          <div class="deep-card-body">
            <div class="section-label">Summary</div>
            <p>{f.get('summary', '')}</p>
            <div class="section-label">Deep analysis</div>
            <p>{f.get('deep_analysis', '')}</p>
            <div class="section-label">So what?</div>
            <div class="so-what"><p>{f.get('so_what', '')}</p></div>
            {memory_html}
            {sources_html}
            {topics_html}
            <div class="feedback">
              <span>Was this useful?</span>
              <a class="btn-feedback btn-up" href="{up_url}">👍 Useful</a>
              <a class="btn-feedback btn-down" href="{down_url}">👎 Not relevant</a>
            </div>
          </div>
        </div>"""
