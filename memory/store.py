"""
Memory Store — SQLite-backed persistence for findings, dedup, and feedback.
"""

import sqlite3
import hashlib
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any

log = logging.getLogger(__name__)


class MemoryStore:

    def __init__(self, db_path: str = "agent_memory.db"):
        self.db_path = db_path

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        """Create tables if they don't exist."""
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS raw_items (
                    id          TEXT PRIMARY KEY,
                    title       TEXT,
                    content     TEXT,
                    url         TEXT,
                    source      TEXT,
                    collected_at TEXT
                );

                CREATE TABLE IF NOT EXISTS findings (
                    id              TEXT PRIMARY KEY,
                    title           TEXT NOT NULL,
                    summary         TEXT,
                    deep_analysis   TEXT,
                    so_what         TEXT,
                    relevance_tag   TEXT,
                    relevance_score INTEGER,
                    topics          TEXT,
                    sources         TEXT,
                    memory_note     TEXT,
                    created_at      TEXT,
                    feedback        TEXT DEFAULT NULL
                );

                CREATE TABLE IF NOT EXISTS feedback_log (
                    finding_id  TEXT,
                    vote        TEXT,
                    voted_at    TEXT,
                    PRIMARY KEY (finding_id, voted_at)
                );
            """)

    # ── Deduplication ──────────────────────────────────────────────────────────

    @staticmethod
    def _item_hash(item: Dict) -> str:
        """Stable hash based on URL or title+source."""
        key = item.get("url") or f"{item.get('title', '')}::{item.get('source', '')}"
        return hashlib.sha256(key.encode()).hexdigest()[:16]

    def filter_seen(self, items: List[Dict], window_days: int = 30) -> List[Dict]:
        """Return only items not seen in the last window_days."""
        if not items:
            return []

        cutoff = (datetime.utcnow() - timedelta(days=window_days)).isoformat()

        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id FROM raw_items WHERE collected_at > ?", (cutoff,)
            ).fetchall()
            seen_ids = {r["id"] for r in rows}

        new_items = []
        for item in items:
            item_id = self._item_hash(item)
            item["_id"] = item_id
            if item_id not in seen_ids:
                new_items.append(item)

        # Persist new items so future runs know about them
        with self._connect() as conn:
            for item in new_items:
                conn.execute(
                    """INSERT OR IGNORE INTO raw_items
                       (id, title, content, url, source, collected_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        item["_id"],
                        item.get("title", "")[:500],
                        item.get("content", "")[:2000],
                        item.get("url", ""),
                        item.get("source", ""),
                        datetime.utcnow().isoformat()
                    )
                )

        return new_items

    # ── Findings ───────────────────────────────────────────────────────────────

    def save_findings(self, findings: List[Dict]):
        with self._connect() as conn:
            for f in findings:
                conn.execute(
                    """INSERT OR REPLACE INTO findings
                       (id, title, summary, deep_analysis, so_what,
                        relevance_tag, relevance_score, topics, sources,
                        memory_note, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        f["id"],
                        f.get("title", ""),
                        f.get("summary", ""),
                        f.get("deep_analysis", ""),
                        f.get("so_what", ""),
                        f.get("relevance_tag", "🟡"),
                        f.get("relevance_score", 5),
                        json.dumps(f.get("topics", [])),
                        json.dumps(f.get("sources", [])),
                        f.get("memory_note", ""),
                        datetime.utcnow().isoformat()
                    )
                )

    def save_feedback(self, finding_id: str, vote: str):
        """Save a thumbs up/down vote."""
        with self._connect() as conn:
            conn.execute(
                "UPDATE findings SET feedback = ? WHERE id = ?",
                (vote, finding_id)
            )
            conn.execute(
                """INSERT OR IGNORE INTO feedback_log (finding_id, vote, voted_at)
                   VALUES (?, ?, ?)""",
                (finding_id, vote, datetime.utcnow().isoformat())
            )

    def get_feedback_context(self, limit: int = 20) -> Dict:
        """Return recent liked/disliked finding titles for LLM context."""
        with self._connect() as conn:
            liked = conn.execute(
                """SELECT title, topics FROM findings
                   WHERE feedback = 'up'
                   ORDER BY created_at DESC LIMIT ?""",
                (limit,)
            ).fetchall()

            disliked = conn.execute(
                """SELECT title, topics FROM findings
                   WHERE feedback = 'down'
                   ORDER BY created_at DESC LIMIT ?""",
                (limit,)
            ).fetchall()

        return {
            "liked": [dict(r) for r in liked],
            "disliked": [dict(r) for r in disliked]
        }
