"""
All database operations (SQLite)
"""
import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional

DB_PATH = Path(__file__).parent.parent / "business_ideas.db"

def init_db():
    """Create tables if they don't exist."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
                   CREATE TABLE IF NOT EXISTS ideas (
                                                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                                                        date TEXT NOT NULL,
                                                        idea_index INTEGER NOT NULL,
                                                        name TEXT,
                                                        tagline TEXT,
                                                        problem TEXT,
                                                        solution TEXT,
                                                        why_now TEXT,
                                                        cost_usd INTEGER,
                                                        launch_days INTEGER,
                                                        role_split TEXT,
                                                        full_json TEXT,
                                                        UNIQUE(date, idea_index)
                   )
                   """)

    cursor.execute("""
                   CREATE TABLE IF NOT EXISTS feedback (
                                                           id INTEGER PRIMARY KEY AUTOINCREMENT,
                                                           idea_id INTEGER NOT NULL,
                                                           user_id TEXT NOT NULL,
                                                           vote INTEGER NOT NULL,
                                                           created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                                                           FOREIGN KEY (idea_id) REFERENCES ideas(id) ON DELETE CASCADE,
                                                           UNIQUE(idea_id, user_id)
                   )
                   """)

    conn.commit()
    conn.close()

def save_ideas_to_db(date: str, ideas: List[Dict]):
    """Store generated ideas in database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    for idx, idea in enumerate(ideas, start=1):
        cursor.execute("""
            INSERT OR REPLACE INTO ideas 
            (date, idea_index, name, tagline, problem, solution, why_now, cost_usd, launch_days, role_split, full_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            date, idx,
            idea.get("name", ""),
            idea.get("tagline", ""),
            idea.get("problem", ""),
            idea.get("solution", ""),
            idea.get("why_now", ""),
            idea.get("estimated_first_month_cost_usd", 0),
            idea.get("time_to_launch_days", 0),
            idea.get("role_split", ""),
            json.dumps(idea)
        ))
    conn.commit()
    conn.close()

def get_recent_ideas(days: int = 7) -> List[Dict]:
    """Fetch ideas from last N days (to avoid repetition)."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    cursor.execute("""
                   SELECT date, name, tagline, problem, solution
                   FROM ideas
                   WHERE date >= ?
                   ORDER BY date DESC, idea_index ASC
                   """, (cutoff,))
    rows = cursor.fetchall()
    conn.close()
    return [{"date": r[0], "name": r[1], "tagline": r[2], "problem": r[3], "solution": r[4]} for r in rows]

def get_liked_ideas(limit: int = 5) -> List[Dict]:
    """Fetch most recent thumbs-up ideas."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
                   SELECT i.name, i.tagline, i.problem, i.solution, f.user_id
                   FROM feedback f
                            JOIN ideas i ON f.idea_id = i.id
                   WHERE f.vote = 1
                   ORDER BY f.created_at DESC
                   LIMIT ?
                   """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [{"name": r[0], "tagline": r[1], "problem": r[2], "solution": r[3], "user": r[4]} for r in rows]

def get_disliked_ideas(limit: int = 5) -> List[Dict]:
    """Fetch most recent thumbs-down ideas."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
                   SELECT i.name, i.tagline, i.problem, i.solution, f.user_id
                   FROM feedback f
                            JOIN ideas i ON f.idea_id = i.id
                   WHERE f.vote = 0
                   ORDER BY f.created_at DESC
                   LIMIT ?
                   """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [{"name": r[0], "tagline": r[1], "problem": r[2], "solution": r[3], "user": r[4]} for r in rows]

def add_feedback(date: str, idea_index: int, user_id: str, vote: int):
    """Record a thumbs up (vote=1) or down (vote=0)."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM ideas WHERE date = ? AND idea_index = ?", (date, idea_index))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise ValueError(f"Idea not found: date={date}, index={idea_index}")
    idea_id = row[0]
    cursor.execute("""
        INSERT OR REPLACE INTO feedback (idea_id, user_id, vote)
        VALUES (?, ?, ?)
    """, (idea_id, user_id, vote))
    conn.commit()
    conn.close()
    print(f"✅ Recorded {'👍' if vote == 1 else '👎'} for idea {idea_index} from user {user_id}")