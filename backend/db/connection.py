"""
Core database connection, table creation, migrations, and shared helpers.
"""

import sqlite3
import json
import threading
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "events.db"
SEED_JSON = Path(__file__).resolve().parent.parent / "data" / "cases" / "middle_east" / "events.json"

_local = threading.local()


def _get_conn() -> sqlite3.Connection:
    """One connection per thread (SQLite requirement)."""
    if not hasattr(_local, "conn"):
        _local.conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        _local.conn.row_factory = sqlite3.Row
        _local.conn.execute("PRAGMA journal_mode=WAL")
    return _local.conn


def init_db():
    """Create tables, run migrations, seed from events.json if empty."""
    conn = _get_conn()

    # ── Events ──
    conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT NOT NULL,
            title_zh    TEXT DEFAULT '',
            date_time   TEXT NOT NULL,
            country     TEXT DEFAULT '',
            city        TEXT DEFAULT '',
            location_name TEXT DEFAULT '',
            latitude    REAL,
            longitude   REAL,
            event_type  TEXT DEFAULT 'other',
            target_type TEXT DEFAULT '',
            summary     TEXT DEFAULT '',
            summary_zh  TEXT DEFAULT '',
            source_name TEXT DEFAULT '',
            source_url  TEXT DEFAULT '',
            risk_level  TEXT DEFAULT 'medium',
            tags        TEXT DEFAULT '[]',
            actors      TEXT DEFAULT '[]',
            severity    INTEGER DEFAULT 3,
            confidence  REAL DEFAULT 0.8,
            quality     INTEGER DEFAULT 70,
            created_at  TEXT DEFAULT (datetime('now')),
            source      TEXT DEFAULT 'manual',
            status      TEXT DEFAULT 'approved'
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS fetch_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            fetched_at  TEXT DEFAULT (datetime('now')),
            query       TEXT,
            new_count   INTEGER DEFAULT 0,
            status      TEXT DEFAULT 'ok'
        )
    """)
    conn.commit()

    # ── Topics (战略推演) ──
    conn.execute("""
        CREATE TABLE IF NOT EXISTS topics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            name_en     TEXT DEFAULT '',
            keywords    TEXT DEFAULT '[]',
            mode        TEXT DEFAULT 'monitor',
            monitor_freq TEXT DEFAULT 'daily',
            default_model TEXT DEFAULT 'deepseek',
            created_at  TEXT DEFAULT (datetime('now')),
            status      TEXT DEFAULT 'active'
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id    INTEGER NOT NULL,
            predicted_at TEXT DEFAULT (datetime('now')),
            model_used  TEXT DEFAULT '',
            report      TEXT DEFAULT '{}',
            scenarios   TEXT DEFAULT '[]',
            status      TEXT DEFAULT 'pending',
            actual_result TEXT DEFAULT '',
            accuracy    REAL DEFAULT -1,
            brier_score REAL DEFAULT -1,
            retrospect  TEXT DEFAULT '',
            retrospect_at TEXT DEFAULT '',
            FOREIGN KEY (topic_id) REFERENCES topics(id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS signals (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id    INTEGER NOT NULL,
            discovered_at TEXT DEFAULT (datetime('now')),
            title       TEXT DEFAULT '',
            summary     TEXT DEFAULT '',
            source_url  TEXT DEFAULT '',
            relevance   REAL DEFAULT 0.5,
            FOREIGN KEY (topic_id) REFERENCES topics(id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS probability_snapshots (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id    INTEGER NOT NULL,
            snapshot_at TEXT DEFAULT (datetime('now')),
            probability REAL DEFAULT 0,
            reasoning   TEXT DEFAULT '',
            signal_count INTEGER DEFAULT 0,
            model_used  TEXT DEFAULT '',
            FOREIGN KEY (topic_id) REFERENCES topics(id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS evolution_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id    INTEGER,
            logged_at   TEXT DEFAULT (datetime('now')),
            action_type TEXT DEFAULT '',
            description TEXT DEFAULT '',
            accuracy_before REAL DEFAULT -1,
            accuracy_after  REAL DEFAULT -1,
            FOREIGN KEY (topic_id) REFERENCES topics(id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS analysis_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            analyzed_at TEXT DEFAULT (datetime('now')),
            query       TEXT DEFAULT '',
            model_used  TEXT DEFAULT '',
            mode        TEXT DEFAULT 'roleplay',
            depth       TEXT DEFAULT 'fast',
            event_count INTEGER DEFAULT 0,
            report      TEXT DEFAULT '{}',
            debate_rounds INTEGER DEFAULT 0
        )
    """)
    conn.commit()

    # ── Migrations (add columns if missing) ──
    _migrate(conn, "events", "status", "TEXT DEFAULT 'approved'")
    _migrate(conn, "topics", "mode", "TEXT DEFAULT 'monitor'")
    _migrate(conn, "topics", "monitor_freq", "TEXT DEFAULT 'daily'")
    _migrate(conn, "topics", "default_model", "TEXT DEFAULT 'deepseek'")
    _migrate(conn, "events", "quality", "INTEGER DEFAULT 70")
    _migrate(conn, "predictions", "brier_score", "REAL DEFAULT -1")
    _migrate(conn, "predictions", "expires_at", "TEXT")

    # ── Indexes ──
    conn.execute("CREATE INDEX IF NOT EXISTS idx_events_status ON events(status)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_events_date ON events(date_time)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_events_created ON events(created_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_events_status_date ON events(status, date_time)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_topics_status ON topics(status)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_predictions_topic ON predictions(topic_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_predictions_topic_date ON predictions(topic_id, predicted_at DESC)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_signals_topic_date ON signals(topic_id, discovered_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_evolution_topic_type ON evolution_log(topic_id, action_type)")
    conn.commit()

    # ── Seed from JSON if empty ──
    row = conn.execute("SELECT COUNT(*) as cnt FROM events").fetchone()
    if row["cnt"] == 0 and SEED_JSON.exists():
        _seed_from_json(conn)


def _migrate(conn, table: str, column: str, col_def: str):
    """Add a column if it doesn't exist yet."""
    try:
        conn.execute(f"SELECT {column} FROM {table} LIMIT 1")
    except sqlite3.OperationalError:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_def}")
        conn.commit()


def _seed_from_json(conn: sqlite3.Connection):
    """Import initial data from events.json."""
    with open(SEED_JSON, "r", encoding="utf-8") as f:
        events = json.load(f)
    for ev in events:
        insert_one(conn, ev, source="seed", status="approved")
    conn.commit()


# ── Shared insert / conversion helpers ──

def insert_one(conn: sqlite3.Connection, ev: dict, source: str = "auto", status: str = "pending"):
    """Insert a single event dict into the database."""
    tags = ev.get("tags", [])
    if isinstance(tags, list):
        tags = json.dumps(tags, ensure_ascii=False)
    actors = ev.get("actors", [])
    if isinstance(actors, list):
        actors = json.dumps(actors, ensure_ascii=False)

    conn.execute("""
        INSERT INTO events
            (title, title_zh, date_time, country, city, location_name,
             latitude, longitude, event_type, target_type,
             summary, summary_zh, source_name, source_url,
             risk_level, tags, actors, severity, confidence, quality, source, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        ev.get("title", ""),
        ev.get("title_zh", ""),
        ev.get("date_time", ev.get("event_time", "")),
        ev.get("country", ""),
        ev.get("city", ""),
        ev.get("location_name", ev.get("location", "")),
        ev.get("latitude"),
        ev.get("longitude"),
        ev.get("event_type", "other"),
        ev.get("target_type", ""),
        ev.get("summary", ""),
        ev.get("summary_zh", ""),
        ev.get("source_name", ""),
        ev.get("source_url", ""),
        ev.get("risk_level", severity_to_risk(ev.get("severity", 3))),
        tags,
        actors,
        ev.get("severity", 3),
        ev.get("confidence", 0.8),
        ev.get("quality", 70),
        source,
        status,
    ))


def severity_to_risk(severity: int) -> str:
    """Convert numeric severity (1-5) to risk_level string."""
    if severity >= 4:
        return "high"
    if severity >= 3:
        return "medium"
    return "low"


def row_to_dict(row: sqlite3.Row) -> dict:
    """Convert a database row to a dict, parsing JSON fields."""
    d = dict(row)
    for field in ("tags", "actors"):
        val = d.get(field, "[]")
        if isinstance(val, str):
            try:
                d[field] = json.loads(val)
            except json.JSONDecodeError:
                d[field] = []
    return d
