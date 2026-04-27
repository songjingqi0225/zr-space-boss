"""
Events table: CRUD, dedup, review, fetch log.
"""

import json
import re
from .connection import _get_conn, insert_one, row_to_dict


# ── Query functions ──

def get_all_events() -> list[dict]:
    """Return approved events sorted by date_time (for the map)."""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM events WHERE status = 'approved' ORDER BY date_time ASC"
    ).fetchall()
    return [row_to_dict(r) for r in rows]


def get_pending_events() -> list[dict]:
    """Return pending events sorted by created_at desc (newest first)."""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM events WHERE status = 'pending' ORDER BY created_at DESC"
    ).fetchall()
    return [row_to_dict(r) for r in rows]


def get_pending_count() -> int:
    conn = _get_conn()
    return conn.execute("SELECT COUNT(*) as cnt FROM events WHERE status = 'pending'").fetchone()["cnt"]


def approve_event(event_id: int) -> bool:
    """Approve a pending event. Returns True if updated."""
    conn = _get_conn()
    cur = conn.execute(
        "UPDATE events SET status = 'approved' WHERE id = ? AND status = 'pending'",
        (event_id,),
    )
    conn.commit()
    return cur.rowcount > 0


def approve_all_pending() -> int:
    """Approve all pending events. Returns count."""
    conn = _get_conn()
    cur = conn.execute("UPDATE events SET status = 'approved' WHERE status = 'pending'")
    conn.commit()
    return cur.rowcount


def reject_event(event_id: int) -> bool:
    """Reject (delete) a pending event."""
    conn = _get_conn()
    cur = conn.execute(
        "DELETE FROM events WHERE id = ? AND status = 'pending'",
        (event_id,),
    )
    conn.commit()
    return cur.rowcount > 0


def get_events_since(since: str) -> list[dict]:
    """Return approved events created after a given ISO timestamp."""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM events WHERE status = 'approved' AND created_at > ? ORDER BY date_time ASC",
        (since,),
    ).fetchall()
    return [row_to_dict(r) for r in rows]


def insert_events(events: list[dict], source: str = "auto") -> int:
    """Insert multiple events as pending, skip duplicates. Returns count of new events."""
    conn = _get_conn()

    # Load existing events for dedup
    existing = conn.execute(
        "SELECT title, title_zh, date_time, country FROM events"
    ).fetchall()
    existing_records = [
        {
            "title": r["title"].lower(),
            "title_zh": (r["title_zh"] or "").lower(),
            "date": (r["date_time"] or "")[:10],
            "country": (r["country"] or "").lower(),
        }
        for r in existing
    ]

    new_count = 0
    for ev in events:
        title = ev.get("title", "").lower()
        title_zh = ev.get("title_zh", "").lower()
        date = (ev.get("date_time", ev.get("event_time", "")) or "")[:10]
        country = (ev.get("country", "") or "").lower()

        if _is_duplicate(title, title_zh, date, country, existing_records):
            continue

        insert_one(conn, ev, source=source, status="pending")
        # Add to existing so we also dedup within the same batch
        existing_records.append({
            "title": title, "title_zh": title_zh,
            "date": date, "country": country,
        })
        new_count += 1

    conn.commit()
    return new_count


def get_event_count() -> int:
    """Count of approved events only."""
    conn = _get_conn()
    return conn.execute("SELECT COUNT(*) as cnt FROM events WHERE status = 'approved'").fetchone()["cnt"]


def log_fetch(query: str, new_count: int, status: str = "ok"):
    """Record a fetch operation."""
    conn = _get_conn()
    conn.execute(
        "INSERT INTO fetch_log (query, new_count, status) VALUES (?, ?, ?)",
        (query, new_count, status),
    )
    conn.commit()


def get_last_fetch() -> dict | None:
    """Return the most recent fetch log entry."""
    conn = _get_conn()
    row = conn.execute(
        "SELECT * FROM fetch_log ORDER BY id DESC LIMIT 1"
    ).fetchone()
    if row:
        return dict(row)
    return None


def find_similar_approved(ev: dict) -> list[dict]:
    """Find approved events similar to a given event (for review UI warnings)."""
    conn = _get_conn()
    date = (ev.get("date_time", "") or "")[:10]
    country = (ev.get("country", "") or "")

    if not date:
        return []

    rows = conn.execute("""
        SELECT id, title, title_zh, date_time, country, city
        FROM events
        WHERE status = 'approved'
          AND substr(date_time, 1, 10) = ?
          AND country = ?
        LIMIT 5
    """, (date, country)).fetchall()

    if not rows:
        return []

    ev_kw = _extract_keywords(ev.get("title", "")) | _extract_keywords(ev.get("title_zh", ""))
    similar = []
    for r in rows:
        r_kw = _extract_keywords(r["title"]) | _extract_keywords(r["title_zh"] or "")
        if ev_kw and r_kw:
            overlap = len(ev_kw & r_kw) / max(len(ev_kw), 1)
            if overlap >= 0.3:
                similar.append({"id": r["id"], "title": r["title"], "title_zh": r["title_zh"]})

    return similar


# ── Dedup helpers ──

_STOP_WORDS = {
    "the", "a", "an", "in", "on", "at", "of", "to", "and", "or", "is", "was",
    "for", "by", "from", "with", "that", "this", "its",
    "的", "了", "在", "是", "和", "与", "为", "被", "将", "对", "等", "已",
}


def _extract_keywords(text: str) -> set:
    """Extract meaningful keywords from a title string."""
    if not text:
        return set()
    tokens = set(re.findall(r'[a-z]{2,}|[\u4e00-\u9fff]', text.lower()))
    return tokens - _STOP_WORDS


def _is_duplicate(title: str, title_zh: str, date: str, country: str,
                  existing: list[dict]) -> bool:
    """
    Smart dedup: skip if any existing event matches by:
    - Exact title match, OR
    - Same date + same country + keyword overlap > 40%
    """
    title_kw = _extract_keywords(title)
    title_zh_kw = _extract_keywords(title_zh)

    for ex in existing:
        # Layer 1: exact title match
        if title and title == ex["title"]:
            return True
        if title_zh and title_zh == ex["title_zh"]:
            return True

        # Layer 2: fuzzy match
        if date and date == ex["date"] and country and country == ex["country"]:
            ex_kw = _extract_keywords(ex["title"]) | _extract_keywords(ex["title_zh"])
            new_kw = title_kw | title_zh_kw
            if new_kw and ex_kw:
                overlap = len(new_kw & ex_kw) / max(len(new_kw), 1)
                if overlap >= 0.4:
                    return True

    return False
