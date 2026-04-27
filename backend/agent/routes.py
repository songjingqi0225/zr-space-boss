"""Agent API endpoints: search, analyze (stream/non-stream), followup, TTS, voice intent, speech correction."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import json
import queue
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from openai import OpenAI
from .search import tavily_search
from .extractor import extract_events
from .engine import run_roleplay, stream_roleplay, get_available_models, assign_models, run_followup, run_ultimate
from .export import generate_pdf, generate_word

_search_executor = ThreadPoolExecutor(max_workers=2)
_analyze_executor = ThreadPoolExecutor(max_workers=4)

router = APIRouter(prefix="/agent", tags=["agent"])


class SearchRequest(BaseModel):
    query: str
    max_results: int = 10


class AnalyzeRequest(BaseModel):
    events: list[dict]
    mode: str = "roleplay"
    depth: str = "fast"
    model: str = "kimi"
    question: str = ""


@router.get("/ping")
async def ping():
    return {"status": "ok", "module": "agent"}


@router.get("/history")
async def analysis_history():
    from db import get_analysis_history
    return get_analysis_history(20)


@router.get("/models")
async def models():
    return {"models": get_available_models()}


@router.get("/model-assignment")
async def model_assignment():
    """Preview what models would be assigned in multi_model mode."""
    return assign_models()


def _do_search(query: str, max_results: int):
    """Synchronous search + extract + auto-save to DB."""
    import logging
    from db import insert_events
    logger = logging.getLogger("agent.search")
    results = tavily_search(query, max_results)
    try:
        events = extract_events(results)
        logger.info(f"Extracted {len(events)} events from {len(results)} results")
        # Auto-save to DB (as pending, deduplicated)
        if events:
            saved = insert_events(events, source="agent_search")
            logger.info(f"Saved {saved} new events to DB")
    except Exception as e:
        logger.error(f"Extract failed: {e}", exc_info=True)
        events = []
    return results, events


@router.post("/search")
async def search(req: SearchRequest):
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="关键词不能为空")
    try:
        loop = asyncio.get_event_loop()
        results, events = await loop.run_in_executor(
            _search_executor, _do_search, req.query, req.max_results
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"检索失败: {str(e)}")

    return {
        "query": req.query,
        "search_count": len(results),
        "results": results,
        "event_count": len(events),
        "events": events,
    }


@router.post("/analyze")
async def analyze(req: AnalyzeRequest):
    if not req.events:
        raise HTTPException(status_code=400, detail="事件列表不能为空")
    try:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            _analyze_executor,
            lambda: run_roleplay(req.events, depth=req.depth, model=req.model, question=req.question, mode=req.mode)
        )
        # Auto-save analysis to DB
        try:
            from db import save_analysis
            save_analysis(
                query=req.question, model_used=req.model, mode=req.mode,
                depth=req.depth, event_count=len(req.events),
                report=result.get("report", {}),
                debate_rounds=len(result.get("debate", [])),
            )
        except Exception:
            pass
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/analyze/stream")
async def analyze_stream(req: AnalyzeRequest):
    """SSE streaming version of /analyze. Yields one event per debate step."""
    if not req.events:
        raise HTTPException(status_code=400, detail="事件列表不能为空")

    q: queue.Queue = queue.Queue()

    def _run():
        report_data = None
        debate_count = 0
        try:
            for chunk in stream_roleplay(req.events, depth=req.depth, model=req.model, question=req.question, mode=req.mode):
                q.put(chunk)
                if chunk.get("type") == "debate":
                    debate_count += 1
                elif chunk.get("type") == "report":
                    report_data = chunk.get("report", {})
        except Exception as e:
            q.put({"type": "error", "message": str(e)})
        finally:
            q.put(None)  # sentinel
            # Auto-save analysis to DB
            if report_data:
                try:
                    from db import save_analysis
                    save_analysis(
                        query=req.question or "(stream)",
                        model_used=req.model, mode=req.mode,
                        depth=req.depth, event_count=len(req.events),
                        report=report_data, debate_rounds=debate_count,
                    )
                except Exception:
                    pass

    # Run generator in thread pool
    loop = asyncio.get_event_loop()
    loop.run_in_executor(_analyze_executor, _run)

    async def event_generator():
        while True:
            # Poll queue without blocking the event loop
            while q.empty():
                await asyncio.sleep(0.1)
            chunk = q.get()
            if chunk is None:
                break
            data = json.dumps(chunk, ensure_ascii=False)
            yield f"data: {data}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


class FollowupRequest(BaseModel):
    question: str
    context: str  # 初始报告 + 辩论摘要
    history: list[dict] = []  # 之前的追问对话 [{role, content}]
    model: str = "kimi"


class UltimateRequest(BaseModel):
    initial_report: dict
    followup_history: list[dict]
    events_summary: str
    model: str = "kimi"


@router.post("/followup")
async def followup(req: FollowupRequest):
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="追问不能为空")
    try:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            _analyze_executor,
            lambda: run_followup(req.question, req.context, req.history, req.model)
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"追问失败: {str(e)}")


@router.post("/ultimate")
async def ultimate(req: UltimateRequest):
    try:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            _analyze_executor,
            lambda: run_ultimate(req.initial_report, req.followup_history, req.events_summary, req.model)
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成终极报告失败: {str(e)}")


class ExportRequest(BaseModel):
    report: dict
    metadata: dict = {}


@router.post("/export/pdf")
async def export_pdf(req: ExportRequest):
    try:
        pdf_bytes = generate_pdf(req.report, req.metadata)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=report.pdf"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF生成失败: {str(e)}")


@router.post("/export/word")
async def export_word(req: ExportRequest):
    try:
        word_bytes = generate_word(req.report, req.metadata)
        return Response(
            content=word_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": "attachment; filename=report.docx"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Word生成失败: {str(e)}")


# ── Voice Speech Correction ──

class CorrectionRequest(BaseModel):
    text: str


@router.post("/voice/correct")
async def voice_correct(req: CorrectionRequest):
    """Fix misrecognized Chinese speech. Fast and cheap."""
    if not req.text.strip():
        return {"corrected": req.text}

    from .engine import _call_model
    loop = asyncio.get_event_loop()

    def _correct():
        raw = _call_model(
            "你是语音识别纠错器。用户在一个地缘政治情报分析系统中说话，语音识别可能听错。请纠正错误，只输出纠正后的文本，不要解释。\n\n常见被听错的词：伊朗、以色列、霍尔木兹、哈马斯、真主党、核设施、导弹、制裁、DeepSeek、GPT、Claude、概率、分析、搜索、推演",
            f"语音识别原文：{req.text}",
            "deepseek"
        )
        return raw.strip().strip('"').strip("'")

    try:
        corrected = await loop.run_in_executor(_search_executor, _correct)
        return {"corrected": corrected, "original": req.text}
    except Exception:
        return {"corrected": req.text, "original": req.text}


# ── Voice Intent Recognition ──

class IntentRequest(BaseModel):
    text: str
    context: str = ""  # current report summary for context-aware replies


INTENT_SYSTEM = """你是情报分析系统的语音助手"小峥"。用户通过语音和你交互，你需要判断用户意图并输出JSON。

你有两种模式：
1. **指令模式** — 用户想操作系统（搜索、分析等），执行对应动作
2. **对话模式** — 用户在问问题、闲聊、或讨论分析结果，你直接回答

可用的动作（actions）：
- search: 搜索信息。参数: query(搜索关键词), question(核心问题,可选)
- analyze: 启动分析。参数: model(kimi/deepseek/gpt/claude/gemini,可选), depth(fast/deep,可选)
- select_model: 切换模型。参数: model
- select_all_events: 全选事件。无参数
- add_to_wargame: 加入推演。无参数
- followup: 追问分析报告。参数: question
- read_probability: 读出当前概率。无参数
- read_report: 读出分析报告摘要。无参数
- switch_language: 切换中英文。无参数
- chat: 对话/闲聊/回答问题。参数: 无。reply里直接回答用户（100字以内）

严格按以下JSON格式输出（不要有其他文字）：
{"action": "search", "params": {"query": "伊朗 核设施"}, "reply": "好的，正在搜索伊朗核设施相关信息"}

【规则】
- reply 是你的口语化回复，用于TTS播报
- 指令类动作的reply简短（20字以内），如"好的，正在搜索"
- chat类动作的reply可以长一些（100字以内），要有信息量，像一个专业分析师在回答
- 智能提取关键词：用户说"搜一下最近伊朗和以色列的冲突"→ query应为"伊朗 以色列 冲突 2026"
- 如果用户同时指定了搜索和分析（如"搜伊朗然后深度分析"），拆成action="search"，reply里提示搜完后会分析
- 如果用户说"你好"、"谢谢"、"你是谁"等，用chat模式友好回复
- 如果用户提到了具体的地区/国家/事件（如"伊朗核设施"、"台海局势"），优先用search模式搜索最新信息，而不是chat模式凭记忆回答
- 只有明确的闲聊（"你好"、"谢谢"）或跟情报无关的问题才用chat模式
- 【重要】如果用户只说了一个议题名称（如"伊朗核设施"、"台海冲突"、"俄乌战争"），默认action=search，query=用户说的话。不要当成chat。用户说议题名称的意图就是要搜索。
- 你是小峥，一个专业的情报分析助手，说话干练专业但亲切"""


@router.post("/voice/intent")
async def voice_intent(req: IntentRequest):
    """Parse voice command into structured intent using AI."""
    if not req.text.strip():
        return {"action": "unknown", "params": {}, "reply": "没有听清，请再说一次"}

    from .engine import _call_model, _parse_json
    loop = asyncio.get_event_loop()

    def _parse():
        context_hint = ""
        if req.context:
            context_hint = f"\n\n【当前系统状态】已有分析报告摘要：{req.context[:500]}\n"
        raw = _call_model(INTENT_SYSTEM, f"用户说：{req.text}{context_hint}", "deepseek")
        return _parse_json(raw, {"action": "chat", "params": {}, "reply": "抱歉，没听清楚，请再说一次"})

    try:
        result = await loop.run_in_executor(_search_executor, _parse)
        return result
    except Exception as e:
        return {"action": "unknown", "params": {}, "reply": "识别出错，请再试一次"}


# ── TTS (Text-to-Speech) ──

class TTSRequest(BaseModel):
    text: str
    voice: str = "alloy"  # alloy, echo, fable, onyx, nova, shimmer


@router.post("/tts")
async def tts(req: TTSRequest):
    """Convert text to speech using OpenAI TTS API. Returns audio stream."""
    import os
    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        raise HTTPException(status_code=500, detail="OpenAI API key not configured")

    try:
        client = OpenAI(api_key=api_key)
        response = client.audio.speech.create(
            model="tts-1",
            voice=req.voice,
            input=req.text[:4096],  # TTS limit
            response_format="mp3",
        )
        audio_bytes = response.content
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={"Content-Disposition": "inline; filename=tts.mp3"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS failed: {str(e)}")
