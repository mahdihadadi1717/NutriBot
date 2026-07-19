# database.py
# Lightweight SQLite storage so a user's last profile and history survive
# bot restarts (the original version kept everything in a dict in RAM).

import sqlite3
from contextlib import contextmanager
from datetime import datetime

DB_PATH = "nutribot.db"


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                first_name TEXT,
                gender TEXT,
                age INTEGER,
                height REAL,
                weight REAL,
                activity TEXT,
                goal TEXT,
                diet TEXT,
                bmi REAL,
                bmi_status TEXT,
                bmi_category TEXT,
                calories REAL,
                water REAL,
                created_at TEXT
            )
        """)


def save_analysis(user_id: int, first_name: str, profile: dict) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO analyses
                (user_id, first_name, gender, age, height, weight, activity,
                 goal, diet, bmi, bmi_status, bmi_category, calories, water, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id, first_name, profile["gender"], profile["age"],
                profile["height"], profile["weight"], profile["activity"],
                profile["goal"], profile["diet"], profile["bmi"],
                profile["bmi_status"], profile["bmi_category"],
                profile["calories"], profile["water"],
                datetime.now().isoformat(timespec="seconds"),
            ),
        )


def get_last_analysis(user_id: int):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM analyses WHERE user_id = ? ORDER BY id DESC LIMIT 1",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def get_history(user_id: int, limit: int = 5):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM analyses WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
