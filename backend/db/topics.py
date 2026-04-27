"""
Topics, predictions, signals, probability snapshots.
"""

import json
from .connection import _get_conn, row_to_dict


# ════════════════════════════════════════
# Topics (战略推演)
# ════════════════════════════════════════

def create_topic(name: str, name_en: str, keywords: list[str], mode: str = "monitor", model: str = "deepseek") -> int:
    conn = _get_conn()
    cur = conn.execute(
        "INSERT INTO topics (name, name_en, keywords, mode, default_model) VALUES (?, ?, ?, ?, ?)",
        (name, name_en, json.dumps(keywords, ensure_ascii=False), mode, model),
    )
    conn.commit()
    return cur.lastrowid


def get_all_topics() -> list[dict]:
    conn = _get_conn()
    rows = conn.execute("SELECT * FROM topics WHERE status = 'active' ORDER BY created_at DESC").fetchall()
    result = []
    for r in rows:
        d = dict(r)
        d["keywords"] = json.loads(d.get("keywords", "[]"))
        # Count related events and predictions
        kw_list = d["keywords"]
        event_count = 0
        for kw in kw_list:
            event_count += conn.execute(
                "SELECT COUNT(*) as cnt FROM events WHERE status='approved' AND (title LIKE ? OR title_zh LIKE ? OR summary LIKE ? OR summary_zh LIKE ?)",
                (f"%{kw}%", f"%{kw}%", f"%{kw}%", f"%{kw}%"),
            ).fetchone()["cnt"]
        d["event_count"] = event_count
        d["prediction_count"] = conn.execute(
            "SELECT COUNT(*) as cnt FROM predictions WHERE topic_id = ?", (d["id"],)
        ).fetchone()["cnt"]
        result.append(d)
    return result


def get_topic(topic_id: int) -> dict | None:
    conn = _get_conn()
    row = conn.execute("SELECT * FROM topics WHERE id = ?", (topic_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["keywords"] = json.loads(d.get("keywords", "[]"))
    return d


def get_topic_events(topic_id: int) -> list[dict]:
    """Get events matching a topic's keywords."""
    topic = get_topic(topic_id)
    if not topic:
        return []
    conn = _get_conn()
    conditions = []
    params = []
    for kw in topic["keywords"]:
        conditions.append("(title LIKE ? OR title_zh LIKE ? OR summary LIKE ? OR summary_zh LIKE ?)")
        params.extend([f"%{kw}%"] * 4)
    if not conditions:
        return []
    where = " OR ".join(conditions)
    rows = conn.execute(
        f"SELECT * FROM events WHERE status='approved' AND ({where}) ORDER BY date_time ASC",
        params,
    ).fetchall()
    return [row_to_dict(r) for r in rows]


def delete_topic(topic_id: int):
    conn = _get_conn()
    conn.execute("UPDATE topics SET status = 'archived' WHERE id = ?", (topic_id,))
    conn.commit()


def get_monitor_topics() -> list[dict]:
    """Get all active topics in monitor mode."""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM topics WHERE status = 'active' AND mode = 'monitor' ORDER BY created_at DESC"
    ).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        d["keywords"] = json.loads(d.get("keywords", "[]"))
        result.append(d)
    return result


# ════════════════════════════════════════
# Predictions (预测日志)
# ════════════════════════════════════════

def create_prediction(topic_id: int, model_used: str, report: dict, scenarios: list) -> int:
    conn = _get_conn()
    cur = conn.execute(
        "INSERT INTO predictions (topic_id, model_used, report, scenarios) VALUES (?, ?, ?, ?)",
        (topic_id, model_used, json.dumps(report, ensure_ascii=False), json.dumps(scenarios, ensure_ascii=False)),
    )
    conn.commit()
    return cur.lastrowid


def get_topic_predictions(topic_id: int) -> list[dict]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM predictions WHERE topic_id = ? ORDER BY predicted_at DESC", (topic_id,)
    ).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        for field in ("report", "scenarios"):
            val = d.get(field, "{}")
            if isinstance(val, str):
                try:
                    d[field] = json.loads(val)
                except json.JSONDecodeError:
                    d[field] = {} if field == "report" else []
        result.append(d)
    return result


def update_prediction_retrospect(pred_id: int, actual_result: str, accuracy: float,
                                  retrospect: str, brier_score: float = -1):
    """Update prediction with latest retrospect. Can be called multiple times."""
    conn = _get_conn()
    conn.execute(
        "UPDATE predictions SET actual_result=?, accuracy=?, retrospect=?, retrospect_at=datetime('now'), status='reviewed', brier_score=? WHERE id=?",
        (actual_result, accuracy, retrospect, brier_score, pred_id),
    )
    conn.commit()


def get_model_scores() -> list[dict]:
    """Get average accuracy per model across all reviewed predictions, including Brier Score."""
    conn = _get_conn()
    rows = conn.execute("""
        SELECT model_used, COUNT(*) as total, AVG(accuracy) as avg_accuracy,
               SUM(CASE WHEN accuracy >= 60 THEN 1 ELSE 0 END) as hits,
               AVG(CASE WHEN brier_score >= 0 THEN brier_score ELSE NULL END) as avg_brier
        FROM predictions WHERE status = 'reviewed' AND accuracy >= 0
        GROUP BY model_used ORDER BY avg_accuracy DESC
    """).fetchall()
    return [dict(r) for r in rows]


# ════════════════════════════════════════
# Signals + Probability Snapshots (监控模式)
# ════════════════════════════════════════

def add_signals(topic_id: int, signals: list[dict]) -> int:
    conn = _get_conn()
    count = 0
    for s in signals:
        conn.execute(
            "INSERT INTO signals (topic_id, title, summary, source_url, relevance) VALUES (?, ?, ?, ?, ?)",
            (topic_id, s.get("title", ""), s.get("summary", ""), s.get("url", ""), s.get("relevance", 0.5)),
        )
        count += 1
    conn.commit()
    return count


def get_topic_signals(topic_id: int) -> list[dict]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM signals WHERE topic_id = ? ORDER BY discovered_at ASC", (topic_id,)
    ).fetchall()
    return [dict(r) for r in rows]


def add_probability_snapshot(topic_id: int, probability: float, reasoning: str, signal_count: int, model_used: str):
    conn = _get_conn()
    conn.execute(
        "INSERT INTO probability_snapshots (topic_id, probability, reasoning, signal_count, model_used) VALUES (?, ?, ?, ?, ?)",
        (topic_id, probability, reasoning, signal_count, model_used),
    )
    conn.commit()


def get_probability_history(topic_id: int) -> list[dict]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM probability_snapshots WHERE topic_id = ? ORDER BY snapshot_at ASC", (topic_id,)
    ).fetchall()
    return [dict(r) for r in rows]


def get_topic_lessons(topic_id: int) -> str:
    """Get accumulated lessons from retrospects for a topic, formatted for prompt injection."""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT description FROM evolution_log WHERE topic_id = ? AND action_type = 'retrospect' ORDER BY logged_at DESC LIMIT 5",
        (topic_id,),
    ).fetchall()
    if not rows:
        return ""
    lessons = [r["description"] for r in rows]
    return "\n".join([f"- {l}" for l in lessons])
