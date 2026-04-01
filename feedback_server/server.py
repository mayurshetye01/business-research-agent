"""
Feedback Server — Tiny HTTP server that receives thumbs up/down from report.html
and persists them to the SQLite memory store.

Run this in a separate terminal while reading the report:
    python feedback_server/server.py

It listens on port 5001 and handles POST /feedback requests.
This is optional — if not running, feedback is saved to localStorage in the browser.
"""

import json
import sys
import os
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler

# Add parent dir to path so we can import memory.store
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from memory.store import MemoryStore

log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")

PORT = 5001
DB_PATH = "agent_memory.db"


class FeedbackHandler(BaseHTTPRequestHandler):

    def do_OPTIONS(self):
        """Handle CORS preflight."""
        self.send_response(200)
        self._cors_headers()
        self.end_headers()

    def do_POST(self):
        if self.path != "/feedback":
            self.send_response(404)
            self.end_headers()
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            data = json.loads(body)

            finding_id = data.get("id")
            vote = data.get("vote")

            if not finding_id or vote not in ("up", "down"):
                self.send_response(400)
                self._cors_headers()
                self.end_headers()
                self.wfile.write(b'{"error": "invalid input"}')
                return

            store = MemoryStore(DB_PATH)
            store.save_feedback(finding_id, vote)

            emoji = "👍" if vote == "up" else "👎"
            log.info(f"  {emoji}  Feedback saved: {finding_id} → {vote}")

            self.send_response(200)
            self._cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok"}).encode())

        except Exception as e:
            log.error(f"  Feedback error: {e}")
            self.send_response(500)
            self._cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())

    def _cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Type", "application/json")

    def log_message(self, format, *args):
        pass  # suppress default server logs


if __name__ == "__main__":
    log.info(f"Feedback server starting on http://localhost:{PORT}")
    log.info(f"Writing to: {os.path.abspath(DB_PATH)}")
    log.info("Press Ctrl+C to stop.\n")
    server = HTTPServer(("localhost", PORT), FeedbackHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log.info("\nFeedback server stopped.")
