"""
Database package — re-exports all public functions.

Usage unchanged: `from db import get_all_events, init_db` etc.
"""

# ── Connection & setup ──
from .connection import _get_conn, init_db

# ── Events ──
from .events import (
    get_all_events, get_pending_events, get_pending_count,
    approve_event, approve_all_pending, reject_event,
    get_events_since, insert_events, get_event_count,
    log_fetch, get_last_fetch, find_similar_approved,
)

# ── Topics, predictions, signals ──
from .topics import (
    create_topic, get_all_topics, get_topic, get_topic_events,
    delete_topic, get_monitor_topics,
    create_prediction, get_topic_predictions,
    update_prediction_retrospect, get_model_scores,
    add_signals, get_topic_signals,
    add_probability_snapshot, get_probability_history,
    get_topic_lessons,
)

# ── Analysis & evolution ──
from .analysis import (
    add_evolution_log, get_evolution_log,
    save_analysis, get_related_analyses, get_analysis_history,
    get_data_overview,
)
