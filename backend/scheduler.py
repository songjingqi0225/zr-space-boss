"""
Scheduled auto-fetch: periodically search for new events via Tavily,
extract structured data with AI, and store in SQLite.
"""

import logging
import time
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler

from agent.search import tavily_search
from agent.extractor import extract_events
from db import insert_events, log_fetch

logger = logging.getLogger("scheduler")

# Search queries to rotate through (covers different angles)
SEARCH_QUERIES = [
    "中东 军事冲突 最新",
    "Middle East military conflict latest",
    "Iran Israel latest news",
    "伊朗 以色列 最新动态",
    "Persian Gulf security incident",
    "中东 外交 谈判",
    "Iraq Syria military operation",
    "Yemen Houthi Red Sea",
    "中东 能源 安全",
    "Lebanon Hezbollah latest",
]

# Track which query to use next (round-robin)
_query_index = 0


def fetch_and_store(queries: list[str] | None = None) -> dict:
    """
    Run one fetch cycle:
    1. Search via Tavily with multiple queries
    2. Extract structured events via AI
    3. Deduplicate and store in SQLite

    Returns summary dict with counts.
    """
    global _query_index

    if queries is None:
        # Use 3 queries per cycle, rotating through the list
        queries = []
        for _ in range(3):
            queries.append(SEARCH_QUERIES[_query_index % len(SEARCH_QUERIES)])
            _query_index += 1

    total_new = 0
    total_searched = 0
    errors = []

    for query in queries:
        try:
            logger.info(f"Searching: {query}")
            results = tavily_search(query, max_results=8)
            total_searched += len(results)

            if not results:
                continue

            # Extract structured events
            events = extract_events(results)
            if not events:
                continue

            # Store in database (dedup happens inside insert_events)
            new_count = insert_events(events, source="auto")
            total_new += new_count
            log_fetch(query, new_count, "ok")

            logger.info(f"  → extracted {len(events)}, new {new_count}")

            # Rate limit between queries
            time.sleep(1)

        except Exception as e:
            error_msg = f"{query}: {str(e)}"
            errors.append(error_msg)
            log_fetch(query, 0, f"error: {str(e)[:200]}")
            logger.error(f"  → error: {e}")

    summary = {
        "queries": len(queries),
        "searched": total_searched,
        "new_events": total_new,
        "errors": errors,
        "timestamp": datetime.utcnow().isoformat(),
    }
    logger.info(f"Fetch cycle done: {total_new} new events from {total_searched} results")
    return summary


# ── Monitor cycle: scan all monitor-mode topics ──

def run_monitor_cycle():
    """For each active monitor-mode topic, search for new signals and update probability."""
    from db import get_monitor_topics, add_signals, add_probability_snapshot, get_probability_history, get_topic_lessons
    from agent.engine import run_monitor_analysis

    topics = get_monitor_topics()
    if not topics:
        return

    logger.info(f"Monitor cycle: {len(topics)} topics to scan")

    for topic in topics:
        try:
            keywords = topic.get("keywords", [])
            if not keywords:
                continue

            query = " ".join(keywords[:3]) + " latest"
            logger.info(f"  Monitoring: {topic['name']} → {query}")

            # Search for new signals
            results = tavily_search(query, max_results=5)
            if not results:
                continue

            # Get previous probability
            history = get_probability_history(topic["id"])
            prev_prob = history[-1]["probability"] if history else None
            history_summary = history[-1]["reasoning"] if history else ""

            # Scan always uses DeepSeek (best at info extraction)
            topic_model = "deepseek"
            # Get historical lessons for self-correction
            lessons = get_topic_lessons(topic["id"])

            analysis = run_monitor_analysis(
                topic_name=topic["name"],
                question=topic["name"],
                new_signals=results,
                prev_probability=prev_prob,
                history_summary=history_summary,
                lessons=lessons,
                model=topic_model,
            )

            # Save signals
            signal_data = analysis.get("key_signals", [])
            if not signal_data:
                signal_data = [{"title": r["title"], "summary": r["snippet"][:200], "url": r["url"], "relevance": 0.5} for r in results[:3]]
            saved = add_signals(topic["id"], signal_data)

            # Save probability snapshot
            prob = analysis.get("probability", prev_prob or 20)
            reasoning = analysis.get("reasoning", "")
            add_probability_snapshot(topic["id"], prob, reasoning, saved, topic_model)

            logger.info(f"  → {topic['name']}: {prev_prob or '?'}% → {prob}% ({analysis.get('direction','?')})")
            time.sleep(2)

        except Exception as e:
            logger.error(f"  → Monitor error for {topic['name']}: {e}")


# ── Auto-retrospect: revisit old predictions ──

def run_auto_retrospect():
    """Automatically retrospect predictions older than 7 days that haven't been reviewed."""
    from db import _get_conn, get_topic, update_prediction_retrospect, add_evolution_log
    from agent.engine import _call_model, _parse_json
    import json

    conn = _get_conn()
    old_preds = conn.execute(
        "SELECT id, topic_id, report FROM predictions WHERE status='pending' AND predicted_at < datetime('now', '-7 days')"
    ).fetchall()

    if not old_preds:
        return

    logger.info(f"Auto-retrospect: {len(old_preds)} predictions to review")

    for pred in old_preds:
        try:
            topic = get_topic(pred['topic_id'])
            if not topic:
                continue

            report = json.loads(pred['report']) if isinstance(pred['report'], str) else (pred['report'] or {})
            keywords = ' '.join(topic['keywords'][:3])

            results = tavily_search(keywords + ' latest', max_results=5, days=14)
            recent_text = '\n'.join([f"- {r['title']}: {r['snippet'][:150]}" for r in results])

            pred_summary = report.get('executive_summary', report.get('summary', ''))[:300]
            scenarios_text = '\n'.join([
                f"- {s.get('name','')}: {s.get('probability',0)}%"
                for s in report.get('scenarios', [])
            ])

            system = """你是情报分析审计师。严格按JSON格式输出：
{"actual_summary":"实际发生了什么(100字)","accuracy_score":65,"hit_scenarios":[],"missed":"没预料到的(50字)","overestimated":"高估的(50字)","underestimated":"低估的(50字)","lesson":"教训(80字)","model_bias":"模型偏差(50字)"}
accuracy_score范围0-100。"""

            user_prompt = f"预测摘要：{pred_summary}\n情景：{scenarios_text}\n\n最近实际：\n{recent_text}"
            raw = _call_model(system, user_prompt, 'deepseek')
            result = _parse_json(raw, {'accuracy_score': 50, 'actual_summary': '', 'lesson': '', 'model_bias': ''})

            accuracy = result.get('accuracy_score', 50)
            actual_outcome = 1.0 if accuracy >= 60 else 0.0
            forecast_prob = 0.5
            if report.get('scenarios'):
                top = max(report['scenarios'], key=lambda s: s.get('probability', 0))
                forecast_prob = top.get('probability', 50) / 100.0
            brier = (forecast_prob - actual_outcome) ** 2

            update_prediction_retrospect(
                pred['id'],
                actual_result=result.get('actual_summary', ''),
                accuracy=accuracy / 100.0,
                retrospect=json.dumps(result, ensure_ascii=False),
                brier_score=round(brier, 4),
            )

            add_evolution_log(pred['topic_id'], 'retrospect',
                f'[AUTO] acc={accuracy}% B={round(brier,3)} | {result.get("lesson","")[:80]}',
                -1, accuracy / 100.0)

            logger.info(f"  → Auto-retrospect pred #{pred['id']}: acc={accuracy}%")
            time.sleep(2)

        except Exception as e:
            logger.error(f"  → Auto-retrospect error for pred #{pred['id']}: {e}")


# ── Scheduler setup ──

_scheduler: BackgroundScheduler | None = None


def start_scheduler(interval_hours: int = None):
    """Start the background scheduler for periodic fetching."""
    from config import FETCH_INTERVAL_HOURS, MONITOR_INTERVAL_HOURS
    if interval_hours is None:
        interval_hours = FETCH_INTERVAL_HOURS

    global _scheduler
    if _scheduler and _scheduler.running:
        return

    _scheduler = BackgroundScheduler()
    from datetime import datetime, timedelta
    _scheduler.add_job(
        fetch_and_store,
        "interval",
        hours=interval_hours,
        id="auto_fetch",
        next_run_time=datetime.now() + timedelta(minutes=1),
    )
    _scheduler.add_job(
        run_monitor_cycle,
        "interval",
        hours=MONITOR_INTERVAL_HOURS,
        id="monitor_topics",
        next_run_time=datetime.now() + timedelta(minutes=5),
    )
    _scheduler.add_job(
        run_auto_retrospect,
        "interval",
        hours=24,
        id="auto_retrospect",
        next_run_time=datetime.now() + timedelta(minutes=10),
    )
    _scheduler.start()
    logger.info(f"Scheduler started: fetch {interval_hours}h, monitor {MONITOR_INTERVAL_HOURS}h, retrospect 24h")


def stop_scheduler():
    """Stop the background scheduler."""
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        _scheduler = None
