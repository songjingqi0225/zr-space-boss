"""Strategic wargaming API: topics, predictions, signals, retrospect, What-If, Brier Score, video export."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from db import (
    create_topic, get_all_topics, get_topic, get_topic_events,
    delete_topic, create_prediction, get_topic_predictions,
    update_prediction_retrospect, get_model_scores,
    get_topic_signals, get_probability_history,
    get_data_overview, get_evolution_log,
    get_related_analyses,
)

_executor = ThreadPoolExecutor(max_workers=2)
_video_executor = ThreadPoolExecutor(max_workers=1)  # dedicated pool so video never blocks by scan/predict

router = APIRouter(prefix="/topics", tags=["topics"])


class TopicCreate(BaseModel):
    name: str
    name_en: str = ""
    keywords: list[str]
    mode: str = "snapshot"  # "snapshot" or "monitor"


class PredictRequest(BaseModel):
    topic_id: int
    model: str = "deepseek"
    question: str = ""
    depth: str = "fast"


class RetrospectRequest(BaseModel):
    prediction_id: int


class FromAnalysisRequest(BaseModel):
    model_config = {"protected_namespaces": ()}
    name: str
    keywords: list[str]
    query: str = ""
    report: dict = {}
    debate: list = []
    model_used: str = ""
    existing_topic_id: int | None = None  # push to existing topic instead of creating new


@router.get("")
def list_topics():
    return get_all_topics()


@router.post("")
def new_topic(req: TopicCreate):
    if not req.name.strip():
        raise HTTPException(400, "名称不能为空")
    if not req.keywords:
        raise HTTPException(400, "关键词不能为空")
    tid = create_topic(req.name, req.name_en, req.keywords, req.mode)
    return {"id": tid, "status": "created", "mode": req.mode}


@router.post("/from-analysis")
def from_analysis(req: FromAnalysisRequest):
    """Create a topic or push to existing topic + save prediction."""
    keywords = req.keywords if req.keywords else [w for w in req.query.split() if len(w) > 1]

    # Use existing topic or create new one
    if req.existing_topic_id:
        tid = req.existing_topic_id
        # Verify it exists
        if not get_topic(tid):
            raise HTTPException(404, "专题不存在")
    else:
        if not req.name.strip():
            raise HTTPException(400, "名称不能为空")
        if not keywords:
            raise HTTPException(400, "关键词不能为空")
        tid = create_topic(req.name, req.name, keywords)

    # Save prediction if report exists
    pred_id = None
    if req.report:
        scenarios = req.report.get("scenarios", [])
        pred_id = create_prediction(tid, req.model_used or "unknown", req.report, scenarios)

    return {"topic_id": tid, "prediction_id": pred_id, "status": "created"}


@router.get("/scores/all")
def model_scores():
    return get_model_scores()


@router.get("/data/overview")
def data_overview():
    return get_data_overview()


@router.get("/{topic_id}")
def topic_detail(topic_id: int):
    topic = get_topic(topic_id)
    if not topic:
        raise HTTPException(404, "专题不存在")
    events = get_topic_events(topic_id)
    predictions = get_topic_predictions(topic_id)
    signals = get_topic_signals(topic_id)
    prob_history = get_probability_history(topic_id)
    evolution = get_evolution_log(topic_id)
    related = get_related_analyses(topic.get("keywords", []))
    return {
        "topic": topic, "events": events, "predictions": predictions,
        "signals": signals, "probability_history": prob_history,
        "evolution": evolution, "related_analyses": related,
    }


class UpdateModelRequest(BaseModel):
    topic_id: int
    model: str


@router.post("/update-model")
def update_topic_model(req: UpdateModelRequest):
    from db import _get_conn
    conn = _get_conn()
    conn.execute("UPDATE topics SET default_model = ? WHERE id = ?", (req.model, req.topic_id))
    conn.commit()
    return {"status": "ok"}


class WhatIfRequest(BaseModel):
    condition: str
    topic_id: int | None = None
    model: str = "deepseek"


WHATIF_SYSTEM = """你是一名顶级地缘政治推演分析师。用户给出一个假设条件（What-If），你需要基于历史先例推演出完整的连锁反应链。

你会收到：
1. 假设条件（如"如果伊朗封锁霍尔木兹海峡"）
2. 历史先例搜索结果（类似事件在历史上是怎么发展的）
3. 系统当前追踪的专题列表及其当前概率

【最重要的规则】你必须引用搜索到的历史先例来支撑你的推演。每个impact的reasoning必须包含具体的历史事件/数据。不能凭空想象。

严格按以下JSON格式输出（不要有其他文字）：
{
  "condition_analysis": "对这个假设条件的初步判断（50字）",
  "direct_impacts": [
    {"event": "油价暴涨至$150+", "probability": 85, "reasoning": "霍尔木兹海峡承载全球20%石油运输"},
    {"event": "美军第五舰队进入战备", "probability": 72, "reasoning": "美国在巴林有海军基地，历史上每次海峡危机都会响应"}
  ],
  "cascade_impacts": [
    {"event": "全球经济衰退风险上升", "probability": 40, "reasoning": "油价冲击→通胀→央行加息→衰退", "layer": 2},
    {"event": "中国介入调停", "probability": 65, "reasoning": "中国是伊朗最大石油买家，有直接利益", "layer": 2}
  ],
  "timeline": [
    {"time": "Day 1-3", "events": "油价飙升，全球市场恐慌"},
    {"time": "Week 1", "events": "美军调动，联合国紧急会议"},
    {"time": "Week 2-4", "events": "多边谈判启动或军事对峙升级"},
    {"time": "Month 1-3", "events": "要么谈判解决，要么有限军事冲突"}
  ],
  "topic_impacts": [
    {"topic_name": "伊朗核协议与制裁", "current_prob": 35, "new_prob": 72, "reasoning": "封锁海峡意味着核协议彻底破裂"},
    {"topic_name": "以色列-哈马斯冲突", "current_prob": 45, "new_prob": 58, "reasoning": "伊朗盟友可能趁乱扩大冲突"}
  ],
  "wildcard": "最意想不到的可能：某个看似无关但可能被触发的事件（80字）",
  "confidence": 0.7
}

【规则】
- direct_impacts: 3-5个直接后果，probability 0-100
- cascade_impacts: 3-5个连锁反应（第2-3层），标注layer
- timeline: 4个时间节点（Day/Week/Month）
- topic_impacts: 对系统里每个相关专题的概率影响预估
- wildcard: 一个黑天鹅可能性
- 必须基于历史先例和地缘政治逻辑推演，不能凭空想象
- 每个impact必须有reasoning解释因果链"""


@router.post("/whatif")
async def what_if(req: WhatIfRequest):
    """Run a What-If scenario analysis with historical precedent search."""
    if not req.condition.strip():
        raise HTTPException(400, "假设条件不能为空")

    from agent.engine import _call_model, _parse_json
    from agent.search import tavily_search

    # Build context: all active topics with their latest probability
    topics = get_all_topics()
    topic_context = []
    for t in topics:
        prob_hist = get_probability_history(t["id"])
        latest_prob = prob_hist[-1]["probability"] if prob_hist else "未评估"
        topic_context.append(f"- {t['name']}: 当前概率 {latest_prob}%")

    topics_text = "\n".join(topic_context) if topic_context else "暂无专题"

    loop = asyncio.get_event_loop()

    def _run():
        # Step 1: Search historical precedents
        precedents_text = "（无搜索结果）"
        try:
            results = tavily_search(req.condition + " 历史先例 historical precedent", max_results=6, days=0)
            if results:
                precedents_text = "\n".join([
                    f"- {r['title']}: {r['snippet'][:200]}"
                    for r in results
                ])
        except Exception as e:
            precedents_text = f"（搜索失败: {e}）"

        # Step 2: AI analysis with precedents
        user_prompt = (
            f"【假设条件】{req.condition}\n\n"
            f"【历史先例搜索结果】\n{precedents_text}\n\n"
            f"【系统当前专题及概率】\n{topics_text}\n\n"
            f"请基于历史先例和当前局势，推演完整的连锁反应链。每个判断必须引用历史先例。"
        )

        raw = _call_model(WHATIF_SYSTEM, user_prompt, req.model)
        return _parse_json(raw, {
            "condition_analysis": "分析失败",
            "direct_impacts": [],
            "cascade_impacts": [],
            "timeline": [],
            "topic_impacts": [],
            "wildcard": "",
            "confidence": 0,
        })

    try:
        result = await loop.run_in_executor(_executor, _run)
        result["condition"] = req.condition
        return result
    except Exception as e:
        raise HTTPException(500, f"推演失败: {str(e)}")


class VideoRequest(BaseModel):
    topic_id: int


@router.post("/export/video")
async def export_video(req: VideoRequest):
    """Generate a prediction video for a topic."""
    topic = get_topic(req.topic_id)
    if not topic:
        raise HTTPException(404, "专题不存在")

    signals = get_topic_signals(req.topic_id)
    prob_history = get_probability_history(req.topic_id)
    predictions = get_topic_predictions(req.topic_id)

    from agent.video import generate_video
    loop = asyncio.get_event_loop()

    try:
        video_path = await loop.run_in_executor(
            _video_executor,
            lambda: generate_video(topic, signals, prob_history, predictions)
        )
    except Exception as e:
        raise HTTPException(500, f"视频生成失败: {str(e)}")

    from fastapi.responses import FileResponse
    return FileResponse(video_path, media_type="video/mp4",
                        filename=f"{topic['name']}_prediction.mp4")


@router.delete("/{topic_id}")
def remove_topic(topic_id: int):
    delete_topic(topic_id)
    return {"status": "archived"}


class MonitorScanRequest(BaseModel):
    topic_id: int


@router.post("/monitor/scan")
async def monitor_scan(req: MonitorScanRequest):
    """Manually trigger a monitor scan for a topic."""
    topic = get_topic(req.topic_id)
    if not topic:
        raise HTTPException(404, "专题不存在")

    from agent.search import tavily_search
    from agent.engine import run_monitor_analysis
    from db import add_signals, add_probability_snapshot, get_topic_lessons

    keywords = topic.get("keywords", [])
    query = " ".join(keywords[:3]) + " latest"

    loop = asyncio.get_event_loop()

    def _scan():
        results = tavily_search(query, max_results=5)
        prob_hist = get_probability_history(req.topic_id)
        prev_prob = prob_hist[-1]["probability"] if prob_hist else None
        prev_reasoning = prob_hist[-1]["reasoning"] if prob_hist else ""

        lessons = get_topic_lessons(req.topic_id)

        analysis = run_monitor_analysis(
            topic_name=topic["name"],
            question=topic["name"],
            new_signals=results,
            prev_probability=prev_prob,
            history_summary=prev_reasoning,
            lessons=lessons,
            model="deepseek",
        )

        signal_data = analysis.get("key_signals", [])
        if not signal_data:
            signal_data = [{"title": r["title"], "summary": r["snippet"][:200], "url": r["url"]} for r in results[:3]]
        add_signals(req.topic_id, signal_data)

        prob = analysis.get("probability", prev_prob or 20)
        # Enrich reasoning with calibration data
        reasoning = analysis.get("reasoning", "")
        base_rate = analysis.get("base_rate")
        if base_rate is not None:
            reasoning = f"[基准率:{base_rate}%] {reasoning}"
        anchoring = analysis.get("anchoring_check")
        if anchoring and anchoring.get("triggered"):
            reasoning += f"\n[锚定校准] {anchoring.get('original_probability')}%→{anchoring.get('revised_probability')}%"

        add_probability_snapshot(req.topic_id, prob, reasoning, len(signal_data), "deepseek")

        return analysis

    result = await loop.run_in_executor(_executor, _scan)
    return {"analysis": result}


@router.post("/predict")
async def predict(req: PredictRequest):
    """Run analysis on a topic's events and save prediction."""
    topic = get_topic(req.topic_id)
    if not topic:
        raise HTTPException(404, "专题不存在")

    events = get_topic_events(req.topic_id)
    if not events:
        raise HTTPException(400, "该专题下无相关事件")

    from agent.engine import run_roleplay
    from db import get_topic_lessons
    lessons = get_topic_lessons(req.topic_id)
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        _executor,
        lambda: run_roleplay(events, depth=req.depth, model=req.model,
                            question=req.question or f"分析{topic['name']}的未来走势",
                            lessons=lessons)
    )

    report = result.get("report", {})
    scenarios = report.get("scenarios", [])
    model_used = req.model

    pred_id = create_prediction(req.topic_id, model_used, report, scenarios)
    return {"prediction_id": pred_id, "report": report, "debate": result.get("debate", [])}


@router.post("/retrospect")
async def retrospect(req: RetrospectRequest):
    """Retrospect a prediction: search what actually happened, compare with prediction."""
    from db import _get_conn
    import json

    conn = _get_conn()
    row = conn.execute("SELECT * FROM predictions WHERE id = ?", (req.prediction_id,)).fetchone()
    if not row:
        raise HTTPException(404, "预测记录不存在")

    pred = dict(row)
    report = json.loads(pred.get("report", "{}")) if isinstance(pred.get("report"), str) else pred.get("report", {})
    topic = get_topic(pred["topic_id"])
    if not topic:
        raise HTTPException(404, "专题不存在")

    # Search for what actually happened since the prediction
    from agent.search import tavily_search
    from agent.engine import _call_model

    keywords = " ".join(topic["keywords"][:3])
    loop = asyncio.get_event_loop()

    def _do_retrospect():
        # Search recent events
        results = tavily_search(keywords + " latest", max_results=5)
        recent_text = "\n".join([f"- {r['title']}: {r['snippet'][:200]}" for r in results])

        # Get prediction summary
        pred_summary = report.get("executive_summary", report.get("summary", ""))
        scenarios_text = "\n".join([
            f"- {s.get('name','')}: {s.get('probability',0)}% — {s.get('description','')}"
            for s in report.get("scenarios", [])
        ])

        # AI retrospect
        system = """你是一名情报分析审计师。你会看到一份之前的预测报告和最近实际发生的事件。
请严格按以下 JSON 格式输出（不要有其他文字）：
{
  "actual_summary": "最近实际发生了什么（200字）",
  "accuracy_score": 72,
  "hit_scenarios": ["命中的情景名称"],
  "missed": "预测中没预料到的事（100字）",
  "overestimated": "预测中高估的事（100字）",
  "underestimated": "预测中低估的事（100字）",
  "lesson": "这次预测的教训，下次应该怎么调整（150字）",
  "model_bias": "使用的模型有什么系统性偏差（100字）"
}
accuracy_score 范围 0-100（0=完全错误，100=完全命中）。"""

        user = f"""预测报告摘要：
{pred_summary}

预测情景：
{scenarios_text}

最近实际发生的事件：
{recent_text}

请对比预测和实际情况，给出回溯分析。"""

        raw = _call_model(system, user, pred.get("model_used") or "deepseek")

        # Parse
        import json as json_mod
        text = raw.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text[:-3]
        try:
            result = json_mod.loads(text.strip())
        except:
            result = {"actual_summary": raw, "accuracy_score": 50, "lesson": "解析失败"}

        return result

    result = await loop.run_in_executor(_executor, _do_retrospect)

    # Save retrospect with Brier Score
    accuracy = result.get("accuracy_score", 50)

    # ── Brier Score calculation ──
    # Brier Score = (forecast_probability - actual_outcome)²
    # actual_outcome: 1 if event happened (accuracy >= 60), 0 if not
    # forecast_probability: the predicted probability (0-1 scale)
    # Lower is better: 0 = perfect, 1 = worst
    actual_outcome = 1.0 if accuracy >= 60 else 0.0
    # Get the predicted probability from the report's top scenario
    forecast_prob = 0.5  # default
    if report.get("scenarios"):
        # Use the highest-probability scenario as the forecast
        top_scenario = max(report["scenarios"], key=lambda s: s.get("probability", 0))
        forecast_prob = top_scenario.get("probability", 50) / 100.0
    brier_score = (forecast_prob - actual_outcome) ** 2

    update_prediction_retrospect(
        req.prediction_id,
        actual_result=result.get("actual_summary", ""),
        accuracy=accuracy / 100.0,
        retrospect=json.dumps(result, ensure_ascii=False) if isinstance(result, dict) else str(result),
        brier_score=round(brier_score, 4),
    )

    # Log evolution
    from db import add_evolution_log
    lesson = result.get("lesson", "")
    bias = result.get("model_bias", "")
    desc = f"回溯验证 准确率{accuracy}% Brier:{round(brier_score, 3)} | {lesson} | 模型偏差: {bias}"
    add_evolution_log(pred["topic_id"], "retrospect", desc, -1, accuracy / 100.0)

    return {"retrospect": result, "accuracy": accuracy, "brier_score": round(brier_score, 4)}
