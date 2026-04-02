import json
import logging
import os
from typing import Optional

from flask import Flask, Response, request

from config_loader import load_config
from memory.store import MemoryStore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)
app = Flask(__name__)

_cfg: Optional[dict] = None


def get_cfg() -> dict:
    global _cfg
    if _cfg is None:
        _cfg = load_config()
    return _cfg


def get_store() -> MemoryStore:
    cfg = get_cfg()
    store = MemoryStore(cfg["memory"]["db_file"])
    store.init_db()
    return store


@app.route("/health")
def health():
    return "OK", 200


@app.route("/feedback", methods=["GET"])
def feedback_get():
    finding_id = request.args.get("id", "").strip()
    vote = request.args.get("vote", "").strip().lower()
    if not finding_id or vote not in ("up", "down"):
        return Response(_page("Invalid Link", "This feedback link is invalid.", "#c0392b"), status=400, mimetype="text/html")
    try:
        get_store().save_feedback(finding_id, vote)
        label = "Useful" if vote == "up" else "Not relevant"
        color = "#1a7a4a" if vote == "up" else "#c0392b"
        log.info(f"  Feedback saved: {finding_id} -> {vote}")
        return Response(_page("Feedback Saved", f"Marked as <strong>{label}</strong>. Thank you \u2014 this improves tomorrow\u2019s report.", color), status=200, mimetype="text/html")
    except Exception as exc:
        log.error(f"  Feedback GET error: {exc}")
        return Response(_page("Error", "Something went wrong. Please try again.", "#b8860b"), status=500, mimetype="text/html")


@app.route("/feedback", methods=["POST"])
def feedback_post():
    try:
        data = request.get_json(force=True) or {}
        finding_id = data.get("id", "").strip()
        vote = data.get("vote", "").strip().lower()
        if not finding_id or vote not in ("up", "down"):
            return Response(json.dumps({"error": "invalid input"}), status=400, mimetype="application/json")
        get_store().save_feedback(finding_id, vote)
        log.info(f"  Feedback (POST): {finding_id} -> {vote}")
        return Response(json.dumps({"status": "ok"}), status=200, mimetype="application/json")
    except Exception as exc:
        log.error(f"  Feedback POST error: {exc}")
        return Response(json.dumps({"error": str(exc)}), status=500, mimetype="application/json")


def _page(heading: str, message: str, color: str) -> str:
    return (
        "<!DOCTYPE html><html lang='en'><head>"
        "<meta charset='UTF-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1.0'>"
        f"<title>{heading}</title></head>"
        "<body style='margin:0;padding:0;background:#f8f7f4;"
        "font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;'>"
        "<div style='display:flex;align-items:center;justify-content:center;min-height:100vh;'>"
        "<div style='text-align:center;max-width:420px;padding:40px 24px;'>"
        f"<h2 style='margin:0 0 12px;font-size:21px;color:{color};'>{heading}</h2>"
        f"<p style='margin:0;font-size:15px;color:#6b6a64;line-height:1.65;'>{message}</p>"
        "<p style='margin:28px 0 0;font-size:12px;color:#aaa;'>Business Research Agent</p>"
        "</div></div></body></html>"
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    log.info(f"Feedback API starting on http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)

