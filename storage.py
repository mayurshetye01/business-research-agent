# storage.py
# Handles all interactions with Neon DB.
# Responsibilities:
#   - Create the sent_ideas table if it doesn't exist
#   - Fetch all previously sent idea titles
#   - Save newly sent idea titles after a successful email

import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import date
from config import NEON_DATABASE_URL, IDEAS_TABLE


def get_connection():
    """Open and return a new database connection."""
    return psycopg2.connect(NEON_DATABASE_URL)


def initialise_db():
    """
    Create the sent_ideas table if it doesn't already exist.
    Call this once at the start of main.py every run — it is safe to call repeatedly.
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS {IDEAS_TABLE} (
                    id SERIAL PRIMARY KEY,
                    title TEXT NOT NULL UNIQUE,
                    sent_date DATE NOT NULL
                );
            """)
        conn.commit()


def fetch_past_idea_titles() -> list[str]:
    """
    Return a list of all idea titles previously sent.
    Used to populate the {{past_ideas}} placeholder in the LLM prompt.
    """
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(f"SELECT title FROM {IDEAS_TABLE} ORDER BY sent_date DESC;")
            rows = cur.fetchall()
    return [row["title"] for row in rows]


def save_idea_titles(titles: list[str]):
    """
    Save a list of idea titles to the database after a successful email send.
    Duplicate titles are ignored (ON CONFLICT DO NOTHING).
    """
    today = date.today()
    with get_connection() as conn:
        with conn.cursor() as cur:
            for title in titles:
                cur.execute(f"""
                    INSERT INTO {IDEAS_TABLE} (title, sent_date)
                    VALUES (%s, %s)
                    ON CONFLICT (title) DO NOTHING;
                """, (title, today))
        conn.commit()