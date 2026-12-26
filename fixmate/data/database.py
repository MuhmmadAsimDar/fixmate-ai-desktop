import os
import sqlite3
import sys
from pathlib import Path
import json
from datetime import datetime, timezone


def _default_db_path():
    """Where history is stored.

    From source: <project>/data/fixmate.db (as before).
    As a packaged .exe: the user's own app-data folder, because the files inside
    a one-file .exe are unpacked to a temporary folder that is deleted on exit.
    FIXMATE_DATA_DIR overrides both.
    """
    override = os.environ.get("FIXMATE_DATA_DIR")
    if override:
        return Path(override) / "fixmate.db"
    if getattr(sys, "frozen", False):
        base = os.environ.get("LOCALAPPDATA") or str(Path.home())
        return Path(base) / "FixMate AI" / "fixmate.db"
    return Path(__file__).resolve().parents[2] / "data" / "fixmate.db"


DB_PATH = _default_db_path()

def connect(db_path=None):
    path = Path(db_path) if db_path else DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(path)

def initialize_database(db_path=None):
    with connect(db_path) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS diagnoses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                problem_title TEXT NOT NULL,
                top_cause TEXT NOT NULL,
                report_json TEXT NOT NULL
            )
        """)

def save_diagnosis(report, db_path=None):
    initialize_database(db_path)
    with connect(db_path) as con:
        cur = con.execute(
            "INSERT INTO diagnoses (created_at, problem_title, top_cause, report_json) VALUES (?, ?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), report["problem_title"], report["top_cause"], json.dumps(report))
        )
        return cur.lastrowid

def get_history(db_path=None, limit=100):
    initialize_database(db_path)
    with connect(db_path) as con:
        rows = con.execute(
            "SELECT id, created_at, problem_title, top_cause, report_json FROM diagnoses ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()
    return [
        {"id": r[0], "created_at": r[1], "problem_title": r[2], "top_cause": r[3], "report": json.loads(r[4])}
        for r in rows
    ]


# ---------------------------------------------------------------------------
# My Computer scans
# ---------------------------------------------------------------------------
def _ensure_scans_table(con):
    con.execute("""
        CREATE TABLE IF NOT EXISTS computer_scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            summary TEXT NOT NULL,
            report_json TEXT NOT NULL
        )
    """)

def save_scan(report, db_path=None):
    """Store a full My Computer scan so it can be viewed or compared later."""
    identity = next((s["summary"] for s in report.get("sections", []) if s.get("key") == "identity"), "Computer")
    with connect(db_path) as con:
        _ensure_scans_table(con)
        cur = con.execute(
            "INSERT INTO computer_scans (created_at, summary, report_json) VALUES (?, ?, ?)",
            (report.get("scanned_at") or datetime.now(timezone.utc).isoformat(), identity, json.dumps(report))
        )
        return cur.lastrowid

def get_scans(db_path=None, limit=50):
    with connect(db_path) as con:
        _ensure_scans_table(con)
        rows = con.execute(
            "SELECT id, created_at, summary, report_json FROM computer_scans ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()
    return [{"id": r[0], "created_at": r[1], "summary": r[2], "report": json.loads(r[3])} for r in rows]
