"""
Memory Store — PostgreSQL-backed persistence via Neon.
Replaces the previous SQLite implementation.

Connection string is read from the NEON_DATABASE_URL environment variable.
Format: postgresql://user:password@host/dbname?sslmode=require
"""

import hashlib
import json
import logging
import os
from datetime import datetime, timedelta
from typing import List, Dict

import psycopg2
import psycopg2.extras
from psycopg2.extensions import connection as PgConnection

log = logging.getLogger(__name__)

CREATE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS raw_items (
    id           TEXT PRIMARY KEY,
    title        TEXT,
    content      TEXT,
    url          TEXT,
    source       TEXT,
    collected_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS findings (
    id              TEXT PRIMARY KEY,
    title           TEXT NOT NULL,
    summary         TEXT,
    deep_analysis   TEXT,
    so_what         TEXT,
    relevance_tag   TEXT,
    relevance_score INTEGER,
    topics          JSONB,
    sources         JSONB,
    memory_note     TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    feedback        TEXT DEFAULT NULL
);

CREATE TABLE IF NOT EXISTS feedback_log (
    finding_id  TEXT,
    vote        TEXT,
    voted_at    TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (finding_id, voted_at)
);
"""


class MemoryStore:

    def __init__(self, cfg: dict = None):
        self.dsn = os.environ.get("NEON_DATABASE_URL")
        if not self.dsn:
            raise EnvironmentError(
                "NEON_DATABASE_URL environment variable is not set. "
                "Add it to your .env file or Render environment. "
                "Format: postgresql://user:password@host/dbname?sslmode=require"
            )

    def _connect(self) -> PgConnection:
        return psycopg2.connect(self.dsn)

    def init_db(self):
        """Create tables if they do not exist."""
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(CREATE_TABLES_SQL)
            conn.commit()
        log.info("  Database tables verified/created")

    @staticmethod
    def _item_hash(item: Dict) -> str:
        key = item.get("url") or f"{item.get('title', '')}::{item.get('source', '')}"
        return hashlib.sha256(key.encode()).hexdigest()[:16]

    def filter_seen(self, items: List[Dict], window_days: int = 30) -> List[Dict]:
        if not items:
            return []
        cutoff = datetime.utcnow() - timedelta(days=window_days)
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM raw_items WHERE collected_at > %s", (cutoff,))
                seen_ids = {r[0] for r in cur.fetchall()}

        new_items = []
        for item in items:
            item_id = self._item_hash(item)
            item["_id"] = item_id
            if item_id not in seen_ids:
                new_items.append(item)

        if new_items:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    psycopg2.extras.execute_batch(
                        cur,
                        """INSERT INTO raw_items (id, title, content, url, source)
                           VALUES (%s, %s, %s, %s, %s)
                           ON CONFLICT (id) DO NOTHING""",
                        [(i["_id"], i.get("title","")[:500], i.get("content","")[:2000],
                          i.get("url",""), i.get("source","")) for i in new_items]
                    )
                conn.commit()
        return new_items

    def save_findings(self, findings: List[Dict]):
        if not findings:
            return
        with self._connect() as conn:
            with conn.cursor() as cur:
                psycopg2.extras.execute_batch(
                    cur,
                    """INSERT INTO findings
                       (id, title, summary, deep_analysis, so_what,
                        relevance_tag, relevance_score, topics, sources, memory_note)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                       ON CONFLICT (id) DO UPDATE SET
                           title=EXCLUDED.title, summary=EXCLUDED.summary,
                           deep_analysis=EXCLUDED.deep_analysis, so_what=EXCLUDED.so_what,
                           relevance_tag=EXCLUDED.relevance_tag,
                           relevance_score=EXCLUDED.relevance_score,
                           topics=EXCLUDED.topics, sources=EXCLUDED.sources,
                           memory_note=EXCLUDED.memory_note""",
                    [(f["id"], f.get("title",""), f.get("summary",""),
                      f.get("deep_analysis",""), f.get("so_what",""),
                      f.get("relevance_tag","🟡 Medium"), f.get("relevance_score",5),
                      json.dumps(f.get("topics",[])), json.dumps(f.get("sources",[])),
                      f.get("memory_note","")) for f in findings]
                )
            conn.commit()

    def save_feedback(self, finding_id: str, vote: str):
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE findings SET feedback=%s WHERE id=%s", (vote, finding_id))
                cur.execute(
                    "INSERT INTO feedback_log (finding_id, vote) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                    (finding_id, vote)
                )
            conn.commit()

    def get_feedback_context(self, limit: int = 20) -> Dict:
        with self._connect() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("SELECT title, topics FROM findings WHERE feedback='up' ORDER BY created_at DESC LIMIT %s", (limit,))
                liked = [dict(r) for r in cur.fetchall()]
                cur.execute("SELECT title, topics FROM findings WHERE feedback='down' ORDER BY created_at DESC LIMIT %s", (limit,))
                disliked = [dict(r) for r in cur.fetchall()]
        return {"liked": liked, "disliked": disliked}

    def get_finding_by_id(self, finding_id: str) -> Dict:
        with self._connect() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("SELECT * FROM findings WHERE id=%s", (finding_id,))
                row = cur.fetchone()
                return dict(row) if row else {}
