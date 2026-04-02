"""
Flask Web Server — Handles two routes:

  GET /feedback?id=<finding_id>&vote=<up|down>
      Called when user clicks 👍 or 👎 in the email.
      Writes vote to Neon database. Returns a thank-you HTML page.
      No auth required — the finding ID acts as an implicit token.

  GET /run?token=<RUN_TOKEN>
      Manually triggers the full research pipeline immediately.
      Protected by a secret token defined in RUN_TOKEN env variable.
      Designed to be called from a browser address bar.

  GET /health
      Simple health check. Returns 200 OK. Used by UptimeRobot to keep
      the Render service awake. No auth required.
"""

import logging
import os
import threading

from flask import Flask, request, jsonify
from dotenv import load_dotenv

from memory.store import MemoryStore

load_dotenv()

log = logging.getLogger(__name__)

app = Flask(__name__)

# Lazy import to avoid circular dependency — pipeline is imported at request time
_pipeline_fn = None


def set_pipeline(fn):
    """Called from scheduler.py to register the pipeline function."""
    global _pipeline_fn
    _pipeline_fn = fn


# ── /health ───────────────────────────────────────────────────────────────────

@app.route("/health")
def health():
    return jsonify({"status": "ok"}), 200


# ── /feedback ─────────────────────────────────────────────────────────────────

@app.route("/feedback")
def feedback():
    finding_id = request.args.get("id", "").strip()
    vote = request.args.get("vote", "").strip().lower()
    user_id = request.args.get("user_id", "").strip()

    if not finding_id or vote not in ("up", "down") or not user_id or not user_id.isdigit():
        return _html_page(
            "❌ Invalid request",
            "The feedback link appears to be malformed or missing user information. Please use the links in your email.",
            "#c0392b"
        ), 400

    user_id = int(user_id)
    try:
        store = MemoryStore()
        store.save_feedback(finding_id, user_id, vote)
        emoji = "👍" if vote == "up" else "👎"
        message = "Marked as useful. The agent will surface more findings like this." \
            if vote == "up" else \
            "Marked as not relevant. The agent will deprioritise similar findings."
        log.info(f"  Feedback saved: {finding_id} (user {user_id}) → {vote}")
        return _html_page(f"{emoji} Feedback recorded", message, "#2d5a8e")
    except Exception as e:
        log.error(f"  Feedback error: {e}")
        return _html_page(
            "⚠️ Error",
            f"Could not save feedback: {str(e)}",
            "#c0392b"
        ), 500


# ── /run ──────────────────────────────────────────────────────────────────────

@app.route("/run")
def run_pipeline():
    expected_token = os.environ.get("RUN_TOKEN", "")
    if not expected_token:
        return _html_page(
            "⚠️ Not configured",
            "RUN_TOKEN environment variable is not set on the server.",
            "#b8860b"
        ), 500

    provided_token = request.args.get("token", "").strip()
    if provided_token != expected_token:
        return _html_page(
            "🔒 Unauthorised",
            "Invalid or missing token. Add ?token=your_secret_token to the URL.",
            "#c0392b"
        ), 401

    if _pipeline_fn is None:
        return _html_page(
            "⚠️ Not ready",
            "Pipeline function is not registered. The server may still be starting up.",
            "#b8860b"
        ), 503

    # Run pipeline in background thread so the HTTP response returns immediately
    def run_in_background():
        try:
            log.info("  Manual /run triggered via HTTP")
            _pipeline_fn()
        except Exception as e:
            log.error(f"  Pipeline error during manual run: {e}")

    thread = threading.Thread(target=run_in_background, daemon=True)
    thread.start()

    return _html_page(
        "🚀 Pipeline started",
        "The research pipeline is now running in the background. "
        "You will receive an email when it completes (usually 2–4 minutes).",
        "#1a7a4a"
    ), 202


# ── HTML helper ───────────────────────────────────────────────────────────────

def _html_page(title: str, message: str, color: str = "#2d5a8e") -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: #f8f7f4; display: flex; align-items: center;
      justify-content: center; min-height: 100vh; margin: 0;
    }}
    .card {{
      background: white; border-radius: 12px; padding: 48px 40px;
      text-align: center; max-width: 420px; width: 90%;
      box-shadow: 0 2px 12px rgba(0,0,0,0.08);
    }}
    h2 {{ font-size: 22px; color: {color}; margin-bottom: 12px; }}
    p  {{ font-size: 15px; color: #6b6a64; line-height: 1.6; }}
  </style>
</head>
<body>
  <div class="card">
    <h2>{title}</h2>
    <p>{message}</p>
  </div>
</body>
</html>"""
