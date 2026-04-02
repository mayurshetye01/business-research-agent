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
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email TEXT UNIQUE NOT NULL
);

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
    created_at      TIMESTAMPTZ DEFAULT NOW()
    -- feedback column deprecated
);

CREATE TABLE IF NOT EXISTS feedback_log (
    finding_id  TEXT,
    user_id     INTEGER REFERENCES users(id),
    vote        TEXT,
    voted_at    TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (finding_id, user_id)
);
"""


class MemoryStore:

    def upsert_users_and_get_ids(self, emails: list) -> dict:
        """
        Upsert users from the given email list and return a mapping: email -> user_id
        """
        if not emails:
            return {}
        email_to_id = {}
        with self._connect() as conn:
            with conn.cursor() as cur:
                # Upsert users
                psycopg2.extras.execute_batch(
                    cur,
                    """
                    INSERT INTO users (email) VALUES (%s)
                    ON CONFLICT (email) DO NOTHING
                    """,
                    [(email,) for email in emails]
                )
                conn.commit()
                # Fetch user ids
                cur.execute(
                    "SELECT id, email FROM users WHERE email = ANY(%s)", (emails,)
                )
                for user_id, email in cur.fetchall():
                    email_to_id[email] = user_id
        return email_to_id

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

    def save_feedback(self, finding_id: str, user_id: int, vote: str):
        with self._connect() as conn:
            with conn.cursor() as cur:
                # Insert or update feedback_log for this finding_id and user_id
                cur.execute(
                    """
                    INSERT INTO feedback_log (finding_id, user_id, vote)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (finding_id, user_id) DO UPDATE SET vote=EXCLUDED.vote, voted_at=NOW()
                    """,
                    (finding_id, user_id, vote)
                )
            conn.commit()

    def get_feedback_context(self, limit: int = 20) -> Dict:
        # Aggregates feedback from feedback_log for analysis
        with self._connect() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                # Example: get findings with at least one 'up' or 'down' vote
                cur.execute("""
                    SELECT f.title, f.topics,
                        SUM(CASE WHEN fl.vote = 'up' THEN 1 ELSE 0 END) AS upvotes,
                        SUM(CASE WHEN fl.vote = 'down' THEN 1 ELSE 0 END) AS downvotes
                    FROM findings f
                    LEFT JOIN feedback_log fl ON f.id = fl.finding_id
                    GROUP BY f.id
                    ORDER BY f.created_at DESC
                    LIMIT %s
                """, (limit,))
                feedback_summary = [dict(r) for r in cur.fetchall()]
        return {"feedback_summary": feedback_summary}

    def get_finding_by_id(self, finding_id: str) -> Dict:
        with self._connect() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("SELECT * FROM findings WHERE id=%s", (finding_id,))
                row = cur.fetchone()
                return dict(row) if row else {}
