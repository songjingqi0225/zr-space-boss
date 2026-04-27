"""Events API: list, approve, reject, refresh, status."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import json
from pathlib import Path

from db import (
    get_all_events, get_events_since, get_event_count, get_last_fetch,
    get_pending_events, get_pending_count,
    approve_event, approve_all_pending, reject_event,
    find_similar_approved,
)

_executor = ThreadPoolExecutor(max_workers=2)

router = APIRouter(tags=["events"])

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "cases" / "middle_east"


@router.get("/events")
def get_events(since: str = None):
    """Return approved events (for the map)."""
    if since:
        return get_events_since(since)
    return get_all_events()


@router.get("/nodes")
def get_nodes():
    with open(DATA_DIR / "nodes.json", "r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/summary")
def get_summary():
    """Dynamic summary based on current event count and last fetch time."""
    count = get_event_count()
    last_fetch = get_last_fetch()

    last_update = "never"
    if last_fetch:
        last_update = last_fetch.get("fetched_at", "unknown")

    return {
        "overview": f"Monitoring {count} events. Regional situation remains tense based on current public events.",
        "overview_zh": f"当前监控 {count} 条事件。根据公开事件分析，地区局势持续紧张。",
        "top_nodes": ["Strait of Hormuz", "Baghdad", "Khuzestan Oil Fields"],
        "top_nodes_zh": ["霍尔木兹海峡", "巴格达", "胡齐斯坦油田"],
        "watch_points": [
            "Energy infrastructure under increased security",
            "Naval activity near key maritime routes",
            "Diplomatic efforts ongoing in Ankara"
        ],
        "watch_points_zh": [
            "能源基础设施安保升级",
            "关键海上航线附近海军活动增加",
            "安卡拉外交斡旋持续进行"
        ],
        "event_count": count,
        "last_update": last_update,
    }


@router.post("/events/refresh")
async def refresh_events():
    """Manually trigger a fetch cycle. Waits for completion."""
    from scheduler import fetch_and_store
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(_executor, fetch_and_store)
    return {"status": "done", "result": result}


@router.get("/events/status")
def events_status():
    """Return current data status."""
    count = get_event_count()
    pending = get_pending_count()
    last_fetch = get_last_fetch()
    return {
        "event_count": count,
        "pending_count": pending,
        "last_fetch": last_fetch,
    }


# ── Review API ──

@router.get("/events/pending")
def list_pending():
    """Return all pending events for review, with similarity warnings."""
    events = get_pending_events()
    for ev in events:
        similar = find_similar_approved(ev)
        ev["similar_existing"] = similar
    return events


class ReviewAction(BaseModel):
    id: int


@router.post("/events/approve")
def do_approve(req: ReviewAction):
    """Approve a single pending event → appears on map."""
    ok = approve_event(req.id)
    if not ok:
        raise HTTPException(status_code=404, detail="Event not found or not pending")
    return {"status": "approved", "id": req.id}


@router.post("/events/approve-all")
def do_approve_all():
    """Approve all pending events at once."""
    count = approve_all_pending()
    return {"status": "approved", "count": count}


@router.post("/events/reject")
def do_reject(req: ReviewAction):
    """Reject (delete) a pending event."""
    ok = reject_event(req.id)
    if not ok:
        raise HTTPException(status_code=404, detail="Event not found or not pending")
    return {"status": "rejected", "id": req.id}
