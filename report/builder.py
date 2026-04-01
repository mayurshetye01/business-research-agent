"""
Report Builder — Generates a self-contained HTML report with:
- 2-minute summary section
- Deep-read section per finding
- Thumbs up / thumbs down feedback (writes to feedback.json via local server)
"""

import json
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
        self.feedback_server_port = 5001

    def build(self, findings: List[Dict], topics_searched: List[str]) -> str:
        html = self._render_html(findings, topics_searched)
        with open(self.output_file, "w", encoding="utf-8") as f:
            f.write(html)
        return self.output_file

    def _render_html(self, findings: List[Dict], topics: List[str]) -> str:
        run_time = datetime.now().strftime("%A, %d %B %Y — %H:%M")
        summary_findings = findings[:self.max_summary]
        topics_str = ", ".join(topics[:8])
        finding_count = len(findings)

        summary_cards = "".join(self._summary_card(f) for f in summary_findings)
        deep_cards = "".join(self._deep_card(f) for f in findings)

        no_findings_block = ""
        if not findings:
            no_findings_block = """
            <div class="no-findings">
                <div class="no-findings-icon">🔍</div>
                <h3>No new findings today</h3>
                <p>All collected items were either seen recently or did not meet the relevance threshold.
                The agent ran successfully and checked all configured sources.</p>
            </div>"""

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{self.title} — {datetime.now().strftime('%d %b %Y')}</title>
<style>
  :root {{
    --bg: #f8f7f4;
    --card: #ffffff;
    --border: #e8e5de;
    --text: #1a1a18;
    --muted: #6b6a64;
    --accent: #2d5a8e;
    --accent-light: #e8f0f8;
    --green: #1a7a4a;
    --green-light: #e6f5ed;
    --red: #c0392b;
    --red-light: #fdecea;
    --yellow: #b8860b;
    --yellow-light: #fdf6e3;
    --tag-high: #1a7a4a;
    --tag-high-bg: #e6f5ed;
    --tag-med: #b8860b;
    --tag-med-bg: #fdf6e3;
    --tag-tan: #6b6a64;
    --tag-tan-bg: #f0ede8;
    --radius: 10px;
    --shadow: 0 1px 4px rgba(0,0,0,0.07);
  }}

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    font-size: 15px;
    line-height: 1.65;
    padding: 0 0 60px;
  }}

  /* ── Header ── */
  .header {{
    background: var(--accent);
    color: white;
    padding: 28px 40px 24px;
  }}
  .header h1 {{ font-size: 22px; font-weight: 600; margin-bottom: 4px; }}
  .header .meta {{ font-size: 13px; opacity: 0.8; }}
  .header .topics {{
    margin-top: 10px;
    font-size: 12px;
    opacity: 0.7;
    font-style: italic;
  }}

  /* ── Stats bar ── */
  .stats-bar {{
    background: var(--accent-light);
    border-bottom: 1px solid var(--border);
    padding: 10px 40px;
    display: flex;
    gap: 24px;
    font-size: 13px;
    color: var(--accent);
    font-weight: 500;
  }}

  /* ── Section headers ── */
  .section-header {{
    padding: 28px 40px 12px;
  }}
  .section-header h2 {{
    font-size: 18px;
    font-weight: 600;
    color: var(--text);
    margin-bottom: 4px;
  }}
  .section-header p {{
    font-size: 13px;
    color: var(--muted);
  }}

  /* ── Cards container ── */
  .cards {{
    padding: 0 40px;
    display: flex;
    flex-direction: column;
    gap: 14px;
  }}

  /* ── Summary card ── */
  .summary-card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 18px 22px;
    box-shadow: var(--shadow);
  }}
  .summary-card-header {{
    display: flex;
    align-items: flex-start;
    gap: 12px;
    margin-bottom: 8px;
  }}
  .summary-card h3 {{
    font-size: 15px;
    font-weight: 600;
    color: var(--text);
    flex: 1;
  }}
  .summary-card p {{
    color: var(--muted);
    font-size: 14px;
    line-height: 1.6;
  }}
  .summary-card .deep-link {{
    display: inline-block;
    margin-top: 10px;
    font-size: 13px;
    color: var(--accent);
    text-decoration: none;
    font-weight: 500;
  }}
  .summary-card .deep-link:hover {{ text-decoration: underline; }}

  /* ── Deep card ── */
  .deep-card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    overflow: hidden;
    box-shadow: var(--shadow);
  }}
  .deep-card-header {{
    padding: 18px 22px 14px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: flex-start;
    gap: 12px;
  }}
  .deep-card-header h3 {{
    font-size: 16px;
    font-weight: 600;
    flex: 1;
    color: var(--text);
  }}
  .deep-card-body {{ padding: 18px 22px; }}

  .section-label {{
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
    margin-bottom: 6px;
    margin-top: 16px;
  }}
  .section-label:first-child {{ margin-top: 0; }}

  .deep-card-body p {{ font-size: 14px; color: var(--text); line-height: 1.7; }}

  .so-what {{
    background: var(--accent-light);
    border-left: 3px solid var(--accent);
    border-radius: 0 6px 6px 0;
    padding: 12px 16px;
    margin-top: 8px;
  }}
  .so-what p {{ font-size: 14px; color: var(--accent); }}

  .memory-note {{
    background: var(--yellow-light);
    border-left: 3px solid var(--yellow);
    border-radius: 0 6px 6px 0;
    padding: 10px 14px;
    margin-top: 8px;
  }}
  .memory-note p {{ font-size: 13px; color: var(--yellow); }}

  .sources {{ margin-top: 12px; }}
  .sources a {{
    display: inline-block;
    font-size: 12px;
    color: var(--accent);
    text-decoration: none;
    margin-right: 12px;
    margin-bottom: 4px;
    opacity: 0.8;
  }}
  .sources a:hover {{ text-decoration: underline; opacity: 1; }}

  /* ── Tags ── */
  .tag {{
    display: inline-block;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 10px;
    border-radius: 20px;
    white-space: nowrap;
    flex-shrink: 0;
  }}
  .tag-high {{ background: var(--tag-high-bg); color: var(--tag-high); }}
  .tag-med  {{ background: var(--tag-med-bg);  color: var(--tag-med);  }}
  .tag-tan  {{ background: var(--tag-tan-bg);  color: var(--tag-tan);  }}

  /* ── Score badge ── */
  .score {{
    font-size: 11px;
    font-weight: 600;
    color: var(--muted);
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 3px 8px;
    white-space: nowrap;
    flex-shrink: 0;
  }}

  /* ── Feedback buttons ── */
  .feedback {{
    display: flex;
    align-items: center;
    gap: 8px;
    margin-top: 16px;
    padding-top: 14px;
    border-top: 1px solid var(--border);
  }}
  .feedback span {{ font-size: 12px; color: var(--muted); margin-right: 4px; }}

  .btn-feedback {{
    background: none;
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 5px 14px;
    font-size: 13px;
    cursor: pointer;
    transition: all 0.15s;
    display: flex;
    align-items: center;
    gap: 5px;
    color: var(--muted);
  }}
  .btn-feedback:hover {{ border-color: var(--accent); color: var(--accent); }}
  .btn-feedback.voted-up   {{ background: var(--green-light); border-color: var(--green); color: var(--green); }}
  .btn-feedback.voted-down {{ background: var(--red-light);   border-color: var(--red);   color: var(--red);   }}
  .feedback-msg {{ font-size: 12px; color: var(--muted); font-style: italic; display: none; }}

  /* ── Divider ── */
  .section-divider {{
    border: none;
    border-top: 1px solid var(--border);
    margin: 32px 40px;
  }}

  /* ── No findings ── */
  .no-findings {{
    margin: 40px;
    text-align: center;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 48px 32px;
    color: var(--muted);
  }}
  .no-findings-icon {{ font-size: 40px; margin-bottom: 16px; }}
  .no-findings h3 {{ font-size: 17px; color: var(--text); margin-bottom: 8px; }}
  .no-findings p {{ font-size: 14px; }}

  /* ── Feedback status bar ── */
  .feedback-status {{
    position: fixed;
    bottom: 20px;
    right: 24px;
    background: var(--text);
    color: white;
    padding: 10px 18px;
    border-radius: 8px;
    font-size: 13px;
    display: none;
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    z-index: 100;
  }}

  @media (max-width: 700px) {{
    .header, .stats-bar, .section-header, .cards {{ padding-left: 16px; padding-right: 16px; }}
    .section-divider {{ margin-left: 16px; margin-right: 16px; }}
    .no-findings {{ margin: 16px; }}
  }}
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

{f'''
<div class="section-header">
  <h2>⚡ Quick Summary</h2>
  <p>Top {len(summary_findings)} finding{'s' if len(summary_findings) != 1 else ''} — 2 minute read</p>
</div>
<div class="cards">
  {summary_cards}
</div>

<hr class="section-divider">

<div class="section-header">
  <h2>📖 Deep Read</h2>
  <p>Full analysis for each finding</p>
</div>
<div class="cards">
  {deep_cards}
</div>
''' if findings else ''}

<div id="feedback-status" class="feedback-status"></div>

<script>
  const FEEDBACK_FILE = 'feedback.json';
  const feedbackData = {{}};

  function getTagClass(tag) {{
    if (tag.includes('High')) return 'tag-high';
    if (tag.includes('Tangential')) return 'tag-tan';
    return 'tag-med';
  }}

  async function submitFeedback(findingId, vote, btnEl) {{
    const card = btnEl.closest('.feedback');
    const upBtn   = card.querySelector('.btn-up');
    const downBtn = card.querySelector('.btn-down');
    const msg     = card.querySelector('.feedback-msg');

    upBtn.classList.remove('voted-up', 'voted-down');
    downBtn.classList.remove('voted-up', 'voted-down');

    if (vote === 'up')   upBtn.classList.add('voted-up');
    if (vote === 'down') downBtn.classList.add('voted-down');

    feedbackData[findingId] = {{ vote, timestamp: new Date().toISOString() }};
    msg.style.display = 'inline';
    msg.textContent = vote === 'up' ? '✓ Marked as useful' : '✓ Marked as not relevant';

    // Try to persist via feedback server (python feedback_server/server.py)
    try {{
      await fetch(`http://localhost:{self.feedback_server_port}/feedback`, {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ id: findingId, vote }})
      }});
      showStatus(vote === 'up' ? '👍 Feedback saved' : '👎 Feedback saved');
    }} catch (e) {{
      // Server not running — save to localStorage as fallback
      localStorage.setItem('research_feedback', JSON.stringify(feedbackData));
      showStatus('Feedback saved locally (start feedback server to persist to DB)');
    }}
  }}

  function showStatus(msg) {{
    const el = document.getElementById('feedback-status');
    el.textContent = msg;
    el.style.display = 'block';
    setTimeout(() => {{ el.style.display = 'none'; }}, 2500);
  }}

  // Restore any feedback from localStorage on load
  window.addEventListener('load', () => {{
    const saved = localStorage.getItem('research_feedback');
    if (!saved) return;
    const data = JSON.parse(saved);
    for (const [id, {{ vote }}] of Object.entries(data)) {{
      const card = document.querySelector(`[data-id="${{id}}"]`);
      if (!card) continue;
      const upBtn   = card.querySelector('.btn-up');
      const downBtn = card.querySelector('.btn-down');
      const msg     = card.querySelector('.feedback-msg');
      if (vote === 'up')   upBtn.classList.add('voted-up');
      if (vote === 'down') downBtn.classList.add('voted-down');
      if (msg) {{ msg.style.display = 'inline'; msg.textContent = vote === 'up' ? '✓ Marked as useful' : '✓ Marked as not relevant'; }}
    }}
  }});
</script>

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

    def _deep_card(self, f: Dict) -> str:
        tag = f.get("relevance_tag", "🟡 Medium")
        tag_class = self._get_tag_class(tag)
        finding_id = f.get("id", "")
        score = f.get("relevance_score", 5)

        sources_html = ""
        sources = f.get("sources", [])
        if sources:
            links = "".join(
                f'<a href="{s}" target="_blank" rel="noopener">{s[:60]}{"..." if len(s) > 60 else ""}</a>'
                for s in sources if s
            )
            if links:
                sources_html = f'<div class="sources">🔗 {links}</div>'

        memory_note = f.get("memory_note", "")
        memory_html = ""
        if memory_note:
            memory_html = f"""
            <div class="section-label">🧠 Memory note</div>
            <div class="memory-note"><p>{memory_note}</p></div>"""

        topics = f.get("topics", [])
        topics_html = ""
        if topics:
            tags = " ".join(f'<span class="tag tag-tan">{t}</span>' for t in topics)
            topics_html = f'<div style="margin-top:12px;display:flex;flex-wrap:wrap;gap:6px">{tags}</div>'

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

            <div class="feedback" data-id="{finding_id}">
              <span>Was this useful?</span>
              <button class="btn-feedback btn-up"
                      onclick="submitFeedback('{finding_id}', 'up', this)">
                👍 Useful
              </button>
              <button class="btn-feedback btn-down"
                      onclick="submitFeedback('{finding_id}', 'down', this)">
                👎 Not relevant
              </button>
              <span class="feedback-msg"></span>
            </div>
          </div>
        </div>"""
