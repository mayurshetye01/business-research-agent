"""
Memory Store — Persistence for findings, dedup, and feedback.

Locally uses SQLite (default, no setup needed).
On Render / cloud, uses PostgreSQL when DATABASE_URL env var is set.
No code changes are required to switch modes — just set or unset DATABASE_URL.

SQL uses standard ON CONFLICT syntax (SQLite 3.24+ / PostgreSQL 9.5+)
so the same statements run on both engines.
"""

import hashlib
import json
import logging
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Dict, List, Optional

log = logging.getLogger(__name__)


class MemoryStore:

    def __init__(self, db_path: str = "agent_memory.db"):
        self.db_path = db_path
        self._db_url: Optional[str] = os.environ.get("DATABASE_URL")
        self.use_pg = bool(self._db_url)

        if self.use_pg:
            try:
                import psycopg2  # noqa: F401
            except ImportError:
                raise ImportError(
                    "psycopg2-binary is required when DATABASE_URL is set. "
                    "Run: pip install psycopg2-binary"
                )
            log.info("  MemoryStore: using PostgreSQL (DATABASE_URL detected)")
        else:
            log.info(f"  MemoryStore: using SQLite ({db_path})")

    # ── Connection context manager ─────────────────────────────────────────────

    @contextmanager
    def _conn(self):
        """Yield a live connection; commit on success, rollback on error."""
        if self.use_pg:
            import psycopg2
            conn = psycopg2.connect(self._db_url)
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
        else:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def _exec(self, conn, sql: str, params=()):
        """Execute SQL, swapping ? → %s for PostgreSQL. Returns the cursor."""
        if self.use_pg:
            import psycopg2.extras
            cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            cur.execute(sql.replace("?", "%s"), params)
        else:
            cur = conn.execute(sql, params)
        return cur

    @staticmethod
    def _rows(cur) -> List[Dict]:
        """Fetch all rows from a cursor as plain dicts."""
        return [dict(r) for r in cur.fetchall()]

    # ── Schema init ────────────────────────────────────────────────────────────

    def init_db(self):
        """Create tables if they don't exist."""
        stmts = [
            """
            CREATE TABLE IF NOT EXISTS raw_items (
                id           TEXT PRIMARY KEY,
                title        TEXT,
                content      TEXT,
                url          TEXT,
                source       TEXT,
                collected_at TEXT
            )
            """,
            """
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
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS feedback_log (
                finding_id  TEXT,
                vote        TEXT,
                voted_at    TEXT,
                PRIMARY KEY (finding_id, voted_at)
            )
            """,
        ]
        with self._conn() as conn:
            for stmt in stmts:
                self._exec(conn, stmt)

    # ── Deduplication ──────────────────────────────────────────────────────────

    @staticmethod
    def _item_hash(item: Dict) -> str:
        """Stable hash based on URL, falling back to title::source."""
        key = item.get("url") or f"{item.get('title', '')}::{item.get('source', '')}"
        return hashlib.sha256(key.encode()).hexdigest()[:16]

    def filter_seen(self, items: List[Dict], window_days: int = 30) -> List[Dict]:
        """Return only items not seen within the last window_days."""
        if not items:
            return []

        cutoff = (datetime.utcnow() - timedelta(days=window_days)).isoformat()

        with self._conn() as conn:
            cur = self._exec(
                conn,
                "SELECT id FROM raw_items WHERE collected_at > ?",
                (cutoff,),
            )
            seen_ids = {r["id"] for r in self._rows(cur)}

        new_items = []
        for item in items:
            item_id = self._item_hash(item)
            item["_id"] = item_id
            if item_id not in seen_ids:
                new_items.append(item)

        # Persist new items so future runs recognise them as seen
        with self._conn() as conn:
            for item in new_items:
                self._exec(
                    conn,
                    """
                    INSERT INTO raw_items (id, title, content, url, source, collected_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT (id) DO NOTHING
                    """,
                    (
                        item["_id"],
                        item.get("title", "")[:500],
                        item.get("content", "")[:2000],
                        item.get("url", ""),
                        item.get("source", ""),
                        datetime.utcnow().isoformat(),
                    ),
                )

        return new_items

    # ── Findings ───────────────────────────────────────────────────────────────

    def save_findings(self, findings: List[Dict]):
        with self._conn() as conn:
            for f in findings:
                self._exec(
                    conn,
                    """
                    INSERT INTO findings
                        (id, title, summary, deep_analysis, so_what,
                         relevance_tag, relevance_score, topics, sources,
                         memory_note, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT (id) DO UPDATE SET
                        title           = excluded.title,
                        summary         = excluded.summary,
                        deep_analysis   = excluded.deep_analysis,
                        so_what         = excluded.so_what,
                        relevance_tag   = excluded.relevance_tag,
                        relevance_score = excluded.relevance_score,
                        topics          = excluded.topics,
                        sources         = excluded.sources,
                        memory_note     = excluded.memory_note,
                        created_at      = excluded.created_at
                    """,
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
                        datetime.utcnow().isoformat(),
                    ),
                )

    def save_feedback(self, finding_id: str, vote: str):
        """Persist a thumbs-up or thumbs-down vote."""
        with self._conn() as conn:
            self._exec(
                conn,
                "UPDATE findings SET feedback = ? WHERE id = ?",
                (vote, finding_id),
            )
            self._exec(
                conn,
                """
                INSERT INTO feedback_log (finding_id, vote, voted_at)
                VALUES (?, ?, ?)
                ON CONFLICT (finding_id, voted_at) DO NOTHING
                """,
                (finding_id, vote, datetime.utcnow().isoformat()),
            )

    def get_feedback_context(self, limit: int = 20) -> Dict:
        """Return recent liked/disliked finding titles for injection into the LLM prompt."""
        with self._conn() as conn:
            liked_cur = self._exec(
                conn,
                """
                SELECT title, topics FROM findings
                WHERE feedback = 'up'
                ORDER BY created_at DESC LIMIT ?
                """,
                (limit,),
            )
            liked = self._rows(liked_cur)

            disliked_cur = self._exec(
                conn,
                """
                SELECT title, topics FROM findings
                WHERE feedback = 'down'
                ORDER BY created_at DESC LIMIT ?
                """,
                (limit,),
            )
            disliked = self._rows(disliked_cur)

        return {"liked": liked, "disliked": disliked}
