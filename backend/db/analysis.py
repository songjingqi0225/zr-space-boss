"""
Analysis log, evolution log, data overview.
"""

import json
from .connection import _get_conn


# ════════════════════════════════════════
# Evolution log (track system improvements)
# ════════════════════════════════════════

def add_evolution_log(topic_id: int, action_type: str, description: str,
                      accuracy_before: float = -1, accuracy_after: float = -1):
    conn = _get_conn()
    conn.execute(
        "INSERT INTO evolution_log (topic_id, action_type, description, accuracy_before, accuracy_after) VALUES (?, ?, ?, ?, ?)",
        (topic_id, action_type, description, accuracy_before, accuracy_after),
    )
    conn.commit()


def get_evolution_log(topic_id: int = None) -> list[dict]:
    conn = _get_conn()
    if topic_id:
        rows = conn.execute("SELECT * FROM evolution_log WHERE topic_id = ? ORDER BY logged_at DESC", (topic_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM evolution_log ORDER BY logged_at DESC LIMIT 20").fetchall()
    return [dict(r) for r in rows]


# ════════════════════════════════════════
# Analysis log (every analysis report saved)
# ════════════════════════════════════════

def save_analysis(query: str, model_used: str, mode: str, depth: str,
                   event_count: int, report: dict, debate_rounds: int):
    conn = _get_conn()
    conn.execute(
        "INSERT INTO analysis_log (query, model_used, mode, depth, event_count, report, debate_rounds) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (query, model_used, mode, depth, event_count, json.dumps(report, ensure_ascii=False), debate_rounds),
    )
    conn.commit()


def get_related_analyses(keywords: list[str], limit: int = 10) -> list[dict]:
    """Find analysis_log entries matching any of the keywords."""
    conn = _get_conn()
    if not keywords:
        return []
    conditions = []
    params = []
    for kw in keywords:
        conditions.append("query LIKE ?")
        params.append(f"%{kw}%")
    where = " OR ".join(conditions)
    rows = conn.execute(
        f"SELECT * FROM analysis_log WHERE ({where}) ORDER BY analyzed_at DESC LIMIT ?",
        params + [limit],
    ).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        if isinstance(d.get("report"), str):
            try:
                d["report"] = json.loads(d["report"])
            except json.JSONDecodeError:
                d["report"] = {}
        result.append(d)
    return result


def get_analysis_history(limit: int = 20) -> list[dict]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM analysis_log ORDER BY analyzed_at DESC LIMIT ?", (limit,)
    ).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        if isinstance(d.get("report"), str):
            try:
                d["report"] = json.loads(d["report"])
            except json.JSONDecodeError:
                d["report"] = {}
        result.append(d)
    return result


# ════════════════════════════════════════
# Data overview (global statistics)
# ════════════════════════════════════════

def get_data_overview() -> dict:
    """Global data statistics for the data overview panel."""
    conn = _get_conn()
    total = conn.execute("SELECT COUNT(*) as c FROM events").fetchone()["c"]
    approved = conn.execute("SELECT COUNT(*) as c FROM events WHERE status='approved'").fetchone()["c"]
    pending = conn.execute("SELECT COUNT(*) as c FROM events WHERE status='pending'").fetchone()["c"]

    # Quality distribution
    high_q = conn.execute("SELECT COUNT(*) as c FROM events WHERE quality >= 80").fetchone()["c"]
    med_q = conn.execute("SELECT COUNT(*) as c FROM events WHERE quality >= 60 AND quality < 80").fetchone()["c"]
    low_q = conn.execute("SELECT COUNT(*) as c FROM events WHERE quality < 60").fetchone()["c"]

    # Source distribution
    sources = conn.execute("""
        SELECT source, COUNT(*) as c FROM events GROUP BY source ORDER BY c DESC
    """).fetchall()

    # Type distribution
    types = conn.execute("""
        SELECT event_type, COUNT(*) as c FROM events WHERE status='approved'
        GROUP BY event_type ORDER BY c DESC
    """).fetchall()

    # Time range
    earliest = conn.execute("SELECT MIN(date_time) as d FROM events WHERE status='approved'").fetchone()["d"]
    latest = conn.execute("SELECT MAX(date_time) as d FROM events WHERE status='approved'").fetchone()["d"]

    # Recent events
    recent = conn.execute("""
        SELECT id, title, title_zh, date_time, quality, status, source, created_at
        FROM events ORDER BY created_at DESC LIMIT 10
    """).fetchall()

    # Counts from related tables
    def _safe_count(table):
        try:
            return conn.execute(f"SELECT COUNT(*) as c FROM {table}").fetchone()["c"]
        except Exception:
            return 0

    return {
        "events": {"total": total, "approved": approved, "pending": pending},
        "quality": {"high": high_q, "medium": med_q, "low": low_q},
        "sources": [{"source": r["source"], "count": r["c"]} for r in sources],
        "types": [{"type": r["event_type"], "count": r["c"]} for r in types],
        "time_range": {"earliest": earliest, "latest": latest},
        "recent": [dict(r) for r in recent],
        "counts": {
            "analyses": _safe_count("analysis_log"),
            "signals": _safe_count("signals"),
            "topics": conn.execute("SELECT COUNT(*) as c FROM topics WHERE status='active'").fetchone()["c"],
        },
    }
