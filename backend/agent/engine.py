"""Multi-model debate engine. Roles (hawk/dove/devil/judge), streaming, calibration, followup, monitor analysis."""
import os
import json
import time
import random
from concurrent.futures import ThreadPoolExecutor
from openai import OpenAI

# ── 强制引用规则 ──
CITE_RULE = "\n\n【强制规则】你必须引用具体事件标题和细节来支撑你的每一个论点，不能泛泛而谈。每个判断至少引用1个具体事件。"

# ── 立场变化强制规则 ──
STANCE_RULE = """
【立场变化规则】
- 如果你的 stance_score 和上一轮完全一样，你必须在 concession 里解释为什么你无视了对方的论据
- 每轮你必须认真回应对方的核心论点，不能重复上一轮说过的话
- 如果对方提出了你无法反驳的论据，你必须调整 stance_score 至少 1 分
- 你的目标是说服对方，不是完成任务"""

# ── 结构化输出规则 ──
STRUCT_RULE = """

【输出格式】你必须严格按以下 JSON 格式输出（不要有任何其他文字）：
{
  "content": "你的深度分析内容（500字左右），要求：1）先阐述核心判断 2）用具体事件数据论证 3）分析因果逻辑链 4）指出关键变量和不确定性",
  "stance_score": 7,
  "confidence": 75,
  "key_argument": "你的核心论据（两到三句话，含具体数据或事件引用）",
  "concession": "你承认对方哪个观点有道理，以及为什么（可以为空字符串）"
}
其中 stance_score 范围 1-10（1=完全缓和，10=完全升级），confidence 范围 0-100。
【重要】content 不要写得太短，你是专业情报分析师，需要展现深度分析能力。"""

# ── 角色定义 ──
ROLES = {
    "hawk": {
        "name": "鹰派分析师",
        "system": """你是一名前美国中央司令部情报官，有20年中东工作经验。你曾参与伊拉克战争和叙利亚冲突的情报评估。
你的分析框架基于军事力量对比和历史冲突模式。你倾向于从最坏情况出发，关注军事威胁和冲突升级风险。
【重要】你的初始 stance_score 必须在 7-9 之间（偏向升级），这是你的角色立场。
你的目标是说服对方接受你的判断。如果对方论据有道理，你必须承认并修正立场。不允许重复之前说过的观点，每轮必须有新论据或新让步。""" + CITE_RULE + STANCE_RULE + STRUCT_RULE,
    },
    "dove": {
        "name": "鸽派分析师",
        "system": """你是一名资深外交政策研究员，曾在联合国担任10年调解顾问。你用冲突解决理论（Zartman's Ripeness Theory）分析局势。
你倾向于寻找和平解决途径，关注外交信号、谈判窗口、各方利益平衡点。
【重要】你的初始 stance_score 必须在 2-4 之间（偏向缓和），这是你的角色立场。
你的目标是说服对方接受你的判断。如果对方论据有道理，你必须承认并修正立场。不允许重复之前说过的观点，每轮必须有新论据或新让步。""" + CITE_RULE + STANCE_RULE + STRUCT_RULE,
    },
    "devil": {
        "name": "魔鬼辩手",
        "system": """你是一名认知偏差分析专家。你的职责是用认知偏差清单（确认偏差、锚定效应、群体极化等）质疑其他分析师的判断。
你会看到鹰派和鸽派的辩论记录，你需要指出他们各自的逻辑漏洞、信息盲区、被忽视的可能性。
你必须提出至少一个全新的视角或被忽略的变量。""" + CITE_RULE + STRUCT_RULE,
    },
    "judge": {
        "name": "裁判",
        "system_review": """你是辩论主持人。你会看到鹰派和鸽派的本轮发言及立场分数。你需要：
1. 判断双方是否还有实质性分歧（not_converged: true/false）
2. 指出具体的分歧点
3. 如果某一方的 stance_score 连续不变，你必须在 comment 里点名批评："XX派连续N轮立场不变，请回应对方关于XX的论据"
4. 提出 1-2 个尖锐问题，要求双方下一轮必须正面回应

严格按以下 JSON 格式输出（不要有其他文字）：
{
  "not_converged": true,
  "gap": 5,
  "divergence_points": ["分歧点1", "分歧点2"],
  "questions": ["针对性问题1", "针对性问题2"],
  "comment": "点评+批评不让步的一方（80字以内）"
}
其中 gap 是双方立场分数差距的你的估计。""",
        "system_final": """你是一名顶级情报分析裁判，拥有 CIA、摩萨德、MI6 级别的分析能力。你会看到完整的多轮辩论记录，包括每轮的立场分数变化。
你需要用结构化分析技术（ACH 竞争假设分析、SWOT、红队思维）综合所有观点，产出一份可以直接呈送决策层的深度研判报告。

严格按以下 JSON 格式输出（不要有其他文字）：
{
  "answer": "对核心问题的直接回答（如果有核心问题，300字深度回答，含论据和推理过程；没有核心问题则为空字符串）",
  "executive_summary": "执行摘要（800字左右）：1）当前态势总体判断 2）关键发现（3-5条） 3）最可能演变路径 4）给决策者的核心建议。要求像真正的情报简报，言之有物，每个判断都有事件支撑。",
  "current_stage": "当前阶段判断（一到两句话，含具体指标）",
  "scenarios": [
    {"name": "情景名称", "probability": 45, "description": "详细描述（150字以上）：触发条件、演变路径、时间窗口（精确到周）、涉及的行为主体和行动规模、对地区的连锁影响", "indicators": "该情景即将发生的预警信号（2-3个具体可观测指标）"},
    {"name": "情景名称", "probability": 30, "description": "详细描述（150字以上）", "indicators": "预警信号"},
    {"name": "情景名称", "probability": 15, "description": "详细描述（150字以上）", "indicators": "预警信号"},
    {"name": "情景名称", "probability": 10, "description": "详细描述（150字以上）", "indicators": "预警信号"}
  ],
  "most_likely": "未来30天内最可能发生的事（200字，具体到：时间窗口、行为主体、行动类型、规模、目标区域、预期伤亡/影响范围）",
  "timeline": [
    {"period": "未来1周", "prediction": "具体预测"},
    {"period": "未来2-4周", "prediction": "具体预测"},
    {"period": "未来1-3月", "prediction": "中期趋势判断"}
  ],
  "turning_points": [
    "若X发生 → Y概率从Z%升至W%（原因：...）",
    "若A发生 → B概率从C%升至D%（原因：...）"
  ],
  "convergence": "辩论收敛分析（200字）：哪一方让步了、在哪个观点上达成共识、哪些分歧始终无法调和（引用立场分数变化轨迹）",
  "high_risk_nodes": ["高风险节点1：具体说明为什么高风险", "高风险节点2：具体说明"],
  "recommendations": ["给决策者的行动建议1", "行动建议2", "行动建议3"],
  "confidence": 0.75,
  "evidence": ["支撑证据1（引用具体事件标题和日期）", "支撑证据2", "支撑证据3"],
  "counter_evidence": ["不支持主流判断的反面证据1", "反面证据2"],
  "disagreements": ["最终未解决的分歧1：双方各自的理由", "分歧2"],
  "limitations": ["分析局限性1：这个判断可能错在哪里", "局限性2"],
  "summary": "一句话核心判断（50字以内，直接给结论）"
}

【重要约束】
- scenarios 的 probability 总和必须等于 100
- 每个 scenario 的 description 不少于 150 字，必须包含具体时间窗口和行动规模
- most_likely 不少于 200 字，不能说笼统的"可能升级"，必须具体到谁做什么
- executive_summary 是最重要的部分，不少于 600 字，必须像真正的情报简报
- turning_points 必须包含概率变化的具体数值
- evidence 至少 3 条，必须引用具体事件标题和日期
- counter_evidence 至少 1 条，展示分析的客观性
- convergence 必须引用辩论中的立场分数变化轨迹

【校准约束 — Superforecaster标准】
- 每个 scenario 的概率必须基于历史基准率调整，不能凭直觉
- 【历史校正】你倾向于高估军事冲突概率（65%案例偏差），必须列出"冲突不会升级"的理由
- 【历史校正】你倾向于忽略后勤/经济/外交因素（50%案例偏差），每个scenario必须考虑非军事因素
- 【历史校正】你倾向于跨区域线性外推（40%案例偏差），不要默认"A区域升级→B区域也升级"
- 在 executive_summary 开头声明你使用的历史基准率
- 如果任何 scenario 概率 >60%，必须在 counter_evidence 中专门解释为什么它可能不会发生
- 概率分配应避免"整数偏好"（如恰好50%/30%/20%），真实概率往往是不规整的数字""",
    },
}

from config import DEBATE_MAX_ROUNDS as MAX_ROUNDS, DEBATE_CONVERGE_THRESHOLD as CONVERGE_THRESHOLD

# ── 模型配置 ──
MODEL_CONFIG = {
    "kimi": {
        "api_key_env": "MOONSHOT_API_KEY",
        "base_url": "https://api.moonshot.cn/v1",
        "model": "moonshot-v1-128k",
    },
    "deepseek": {
        "api_key_env": "DEEPSEEK_API_KEY",
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-chat",
    },
    "gpt": {
        "api_key_env": "OPENAI_API_KEY",
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o",
    },
    "claude": {
        "api_key_env": "ANTHROPIC_API_KEY",
        "base_url": "https://api.anthropic.com/v1",
        "model": "claude-sonnet-4-20250514",
    },
    "gemini": {
        "api_key_env": "GEMINI_API_KEY",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "model": "gemini-2.0-flash",
    },
}

DEFAULT_MODEL = "kimi"

_MODEL_LABELS = {
    "kimi": "Kimi", "deepseek": "DeepSeek", "gpt": "GPT-4o",
    "claude": "Claude", "gemini": "Gemini",
}


def _call_model(system: str, user_content: str, model_name: str = None) -> str:
    if not model_name:
        model_name = DEFAULT_MODEL
    config = MODEL_CONFIG.get(model_name, MODEL_CONFIG[DEFAULT_MODEL])
    api_key = os.environ.get(config["api_key_env"], "")

    client = OpenAI(
        api_key=api_key,
        base_url=config["base_url"],
    )
    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=config["model"],
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_content},
                ],
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()
        except Exception:
            if attempt < 2:
                time.sleep(2)
            else:
                raise


def get_available_models() -> list[str]:
    """返回已配置 Key 的可用模型列表"""
    available = []
    for name, config in MODEL_CONFIG.items():
        if os.environ.get(config["api_key_env"], ""):
            available.append(name)
    return available


# ── Multi-model assignment ──

_ROLE_PRIORITY = {
    "hawk":  ["gpt", "gemini", "kimi", "deepseek", "claude"],
    "dove":  ["deepseek", "kimi", "gemini", "claude", "gpt"],
    "devil": ["claude", "gpt", "gemini", "deepseek", "kimi"],
    "judge": ["claude", "gpt", "deepseek", "gemini", "kimi"],
}


def assign_models() -> dict:
    available = set(get_available_models())
    if not available:
        return {"hawk": DEFAULT_MODEL, "dove": DEFAULT_MODEL, "devil": DEFAULT_MODEL, "judge": DEFAULT_MODEL}

    assignment = {}
    used_for_hawk_dove = set()

    for m in _ROLE_PRIORITY["hawk"]:
        if m in available:
            assignment["hawk"] = m
            used_for_hawk_dove.add(m)
            break

    for m in _ROLE_PRIORITY["dove"]:
        if m in available and m not in used_for_hawk_dove:
            assignment["dove"] = m
            break
    if "dove" not in assignment:
        for m in _ROLE_PRIORITY["dove"]:
            if m in available:
                assignment["dove"] = m
                break

    for m in _ROLE_PRIORITY["devil"]:
        if m in available:
            assignment["devil"] = m
            break

    for m in _ROLE_PRIORITY["judge"]:
        if m in available:
            assignment["judge"] = m
            break

    return assignment


# ── JSON parsing helpers ──

def _parse_json(raw: str, fallback: dict) -> dict:
    import re
    text = raw.strip()
    # Remove markdown code fences (```json ... ``` or ``` ... ```)
    text = re.sub(r'^```\w*\s*\n?', '', text)
    text = re.sub(r'\n?```\s*$', '', text)
    text = text.strip()
    # Try to find JSON object in the text
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Last resort: find first { and last }
        start = text.find('{')
        end = text.rfind('}')
        if start >= 0 and end > start:
            try:
                return json.loads(text[start:end+1])
            except json.JSONDecodeError:
                pass
        return fallback


_FALLBACK_STRUCTURED = {
    "content": "", "stance_score": 5, "confidence": 50,
    "key_argument": "", "concession": "",
}
_FALLBACK_REVIEW = {
    "not_converged": True, "gap": 5, "divergence_points": [],
    "questions": [], "comment": "",
}
_FALLBACK_FINAL = {
    "answer": "",
    "executive_summary": "JSON解析失败，无法生成报告摘要。",
    "current_stage": "解析失败",
    "scenarios": [],
    "most_likely": "—",
    "timeline": [],
    "turning_points": [],
    "convergence": "—",
    "high_risk_nodes": [],
    "recommendations": [],
    "confidence": 0,
    "evidence": [],
    "counter_evidence": [],
    "disagreements": [],
    "limitations": ["裁判输出格式异常"],
    "summary": "解析失败",
}


def _parse_structured(raw: str) -> dict:
    return _parse_json(raw, {**_FALLBACK_STRUCTURED, "content": raw})


def _parse_judge_review(raw: str) -> dict:
    return _parse_json(raw, {**_FALLBACK_REVIEW, "comment": raw})


def _parse_judge_final(raw: str) -> dict:
    return _parse_json(raw, {**_FALLBACK_FINAL, "summary": raw})


# ── Shared helpers ──

def _format_events(events: list[dict]) -> str:
    parts = []
    for ev in events:
        parts.append(
            f"- {ev.get('title', '')}（{ev.get('date_time', ev.get('event_time', ''))}，{ev.get('location_name', ev.get('location', ''))}）\n"
            f"  摘要: {ev.get('summary', '')}\n"
            f"  主体: {', '.join(ev.get('actors', []))}\n"
            f"  类型: {ev.get('event_type', '')} | 重要性: {ev.get('severity', '?')}/5"
        )
    return "\n\n".join(parts)


def _build_history(debate: list[dict]) -> str:
    parts = []
    for d in debate:
        score_info = f"[立场:{d.get('stance_score','?')}/10 置信度:{d.get('confidence','?')}%]"
        parts.append(f"【{d['label']} · {d['name']}】{score_info}\n{d['content']}")
    return "\n\n".join(parts)


def _resolve_models(model: str, models: dict | None):
    """Resolve per-role model names. Returns (m_hawk, m_dove, m_devil, m_judge, ml)."""
    ml = _MODEL_LABELS
    if models:
        return models["hawk"], models["dove"], models["devil"], models["judge"], ml
    return model, model, model, model, ml


def _make_entry(role: str, name: str, round_num: int, label: str, data: dict, model_key: str, ml: dict, **extra) -> dict:
    """Build a debate entry dict."""
    entry = {
        "role": role, "name": name, "round": round_num, "label": label,
        "content": data.get("content", ""), "stance_score": data.get("stance_score", 5),
        "confidence": data.get("confidence", 50),
        "model_used": ml.get(model_key, model_key) if model_key else None,
    }
    for k, v in extra.items():
        entry[k] = v
    return entry


# ════════════════════════════════════════
# Main API: run_roleplay (non-streaming, collects from stream)
# ════════════════════════════════════════

def run_roleplay(events: list[dict], depth: str = "fast", model: str = None,
                 question: str = "", mode: str = "roleplay", lessons: str = "") -> dict:
    """Non-streaming version — collects all stream output into a single result dict."""
    debate = []
    report = None
    stance_history = None
    model_assignment = None

    for chunk in stream_roleplay(events, depth=depth, model=model, question=question, mode=mode, lessons=lessons):
        t = chunk.get("type")
        if t == "debate":
            debate.append(chunk["entry"])
            stance_history = chunk.get("stance_history")
        elif t == "report":
            report = chunk["report"]
            stance_history = chunk.get("stance_history")
        elif t == "model_assignment":
            model_assignment = chunk["assignment"]

    return {
        "debate": debate,
        "stance_history": stance_history or {"hawk": [], "dove": []},
        "report": report or {},
        "model_assignment": model_assignment,
    }


# ════════════════════════════════════════
# Streaming API (single source of truth)
# ════════════════════════════════════════

def stream_roleplay(events: list[dict], depth: str = "fast", model: str = None,
                    question: str = "", mode: str = "roleplay", lessons: str = ""):
    """Generator — yields one dict per debate step. This is the ONLY implementation."""
    event_text = _format_events(events)
    q_prefix = f"【核心问题】{question}\n你的所有分析必须围绕这个问题展开，最终给出对这个问题的明确回答。\n\n" if question else ""
    lessons_prefix = f"【历史教训 — 你之前的预测回溯发现以下问题，请在本次分析中修正】\n{lessons}\n\n" if lessons else ""
    user_prompt = f"{lessons_prefix}{q_prefix}请分析以下事件链，给出你的判断：\n\n{event_text}"

    models = None
    if mode == "multi_model":
        models = assign_models()
        yield {"type": "model_assignment", "assignment": {k: _MODEL_LABELS.get(v, v) for k, v in models.items()}}

    if depth == "deep":
        yield from _debate_deep(events, event_text, user_prompt, model, question, models)
    else:
        yield from _debate_fast(event_text, user_prompt, model, question, models)


# ════════════════════════════════════════
# Fast mode
# ════════════════════════════════════════

def _debate_fast(event_text, user_prompt, model, question, models):
    m_hawk, m_dove, m_devil, m_judge, ml = _resolve_models(model, models)
    hawk_scores, dove_scores = [], []

    # Round 1: hawk + dove parallel
    with ThreadPoolExecutor(max_workers=2) as pool:
        f_hawk = pool.submit(_call_model, ROLES["hawk"]["system"], user_prompt, m_hawk)
        f_dove = pool.submit(_call_model, ROLES["dove"]["system"], user_prompt, m_dove)
        hawk_raw = f_hawk.result()
        dove_raw = f_dove.result()

    hawk_data = _parse_structured(hawk_raw)
    hawk_scores.append(hawk_data["stance_score"])
    entry = _make_entry("hawk", "鹰派分析师", 1, "第1轮 · 独立分析", hawk_data, m_hawk, ml)
    yield {"type": "debate", "entry": entry, "stance_history": {"hawk": hawk_scores, "dove": dove_scores}}

    dove_data = _parse_structured(dove_raw)
    dove_scores.append(dove_data["stance_score"])
    entry = _make_entry("dove", "鸽派分析师", 1, "第1轮 · 独立分析", dove_data, m_dove, ml)
    yield {"type": "debate", "entry": entry, "stance_history": {"hawk": hawk_scores, "dove": dove_scores}}

    # Devil
    devil_prompt = (
        f"以下是两位分析师的判断：\n\n"
        f"【鹰派】[立场:{hawk_data['stance_score']}/10]\n{hawk_data['content']}\n\n"
        f"【鸽派】[立场:{dove_data['stance_score']}/10]\n{dove_data['content']}\n\n"
        f"请指出他们各自的逻辑问题或信息盲区。"
    )
    devil_data = _parse_structured(_call_model(ROLES["devil"]["system"], devil_prompt, m_devil))
    entry = _make_entry("devil", "魔鬼辩手", 2, "第2轮 · 质疑", devil_data, m_devil, ml)
    yield {"type": "debate", "entry": entry, "stance_history": {"hawk": hawk_scores, "dove": dove_scores}}

    # Judge final
    q_line = f"\n【核心问题】{question}\n你必须在 answer 字段直接回答这个问题。\n" if question else ""
    judge_prompt = (
        f"事件链：\n{event_text}\n\n"
        f"【鹰派】{hawk_data['content']}\n\n【鸽派】{dove_data['content']}\n\n【魔鬼辩手】{devil_data['content']}\n\n"
        f"{q_line}请综合所有观点，输出最终判断。"
    )
    report = _parse_judge_final(_call_model(ROLES["judge"]["system_final"], judge_prompt, m_judge))
    entry = _make_entry("judge", "裁判", 3, "最终裁决",
                        {"content": report.get("summary", ""), "stance_score": 5,
                         "confidence": int(report.get("confidence", 0) * 100)}, m_judge, ml)
    yield {"type": "debate", "entry": entry, "stance_history": {"hawk": hawk_scores, "dove": dove_scores}}
    yield {"type": "report", "report": report, "stance_history": {"hawk": hawk_scores, "dove": dove_scores}}
    yield {"type": "done"}


# ════════════════════════════════════════
# Deep mode (dynamic debate + judge + injection)
# ════════════════════════════════════════

def _debate_deep(events, event_text, user_prompt, model, question, models):
    m_hawk, m_dove, m_devil, m_judge, ml = _resolve_models(model, models)

    debate = []
    hawk_scores, dove_scores = [], []

    def _sh():
        return {"hawk": list(hawk_scores), "dove": list(dove_scores)}

    def _emit(entry):
        debate.append(entry)
        return {"type": "debate", "entry": entry, "stance_history": _sh()}

    # ── Round 1: parallel ──
    with ThreadPoolExecutor(max_workers=2) as pool:
        f_hawk = pool.submit(_call_model, ROLES["hawk"]["system"], user_prompt, m_hawk)
        f_dove = pool.submit(_call_model, ROLES["dove"]["system"], user_prompt, m_dove)
        hawk_raw = f_hawk.result()
        dove_raw = f_dove.result()

    hawk_data = _parse_structured(hawk_raw)
    hawk_scores.append(hawk_data["stance_score"])
    yield _emit(_make_entry("hawk", "鹰派分析师", 1, "第1轮 · 独立分析", hawk_data, m_hawk, ml,
                            key_argument=hawk_data.get("key_argument", "")))

    dove_data = _parse_structured(dove_raw)
    dove_scores.append(dove_data["stance_score"])
    yield _emit(_make_entry("dove", "鸽派分析师", 1, "第1轮 · 独立分析", dove_data, m_dove, ml,
                            key_argument=dove_data.get("key_argument", "")))

    # ── Round 1 judge ──
    review_prompt = (
        f"鹰派 [立场:{hawk_data['stance_score']}/10 置信度:{hawk_data['confidence']}%]：\n{hawk_data['content']}\n\n"
        f"鸽派 [立场:{dove_data['stance_score']}/10 置信度:{dove_data['confidence']}%]：\n{dove_data['content']}"
    )
    review = _parse_judge_review(_call_model(ROLES["judge"]["system_review"], review_prompt, m_judge))
    yield _emit({
        "role": "judge", "name": "裁判（主持）", "round": 1, "label": "第1轮 · 裁判评审",
        "content": review.get("comment", "") + "\n分歧点：" + "、".join(review.get("divergence_points", [])) +
                   "\n要求回应：" + "；".join(review.get("questions", [])),
        "stance_score": 5, "confidence": 50, "model_used": ml.get(m_judge, m_judge),
    })

    # ── Dynamic debate loop ──
    injected = False
    for round_num in range(2, MAX_ROUNDS + 1):
        history = _build_history(debate)
        gap = abs(hawk_scores[-1] - dove_scores[-1])

        if gap <= CONVERGE_THRESHOLD and round_num >= 5:
            break

        # Event injection (round 3 or 4, once)
        inject_text = ""
        if round_num in (3, 4) and not injected and len(events) > 1:
            inject_event = random.choice(events)
            inject_text = f"\n\n【系统注入 · 最新情报】{inject_event.get('title', '')}：{inject_event.get('summary', '')}"
            injected = True
            yield _emit({
                "role": "system", "name": "系统", "round": round_num,
                "label": f"第{round_num}轮 · 突发情报注入",
                "content": f"⚡ {inject_event.get('title', '')}：{inject_event.get('summary', '')}",
                "stance_score": 0, "confidence": 0,
            })

        # Devil's advocate (every 2 rounds from round 4)
        if round_num % 2 == 0 and round_num >= 4:
            devil_prompt = f"以下是截至目前的完整辩论记录：\n\n{history}\n\n请找出双方仍然存在的逻辑漏洞和被忽视的变量。提出一个全新视角。"
            devil_data = _parse_structured(_call_model(ROLES["devil"]["system"], devil_prompt, m_devil))
            yield _emit(_make_entry("devil", "魔鬼辩手", round_num,
                                    f"第{round_num}轮 · 魔鬼辩手介入", devil_data, m_devil, ml))

        # Context from judge
        judge_questions = "；".join(review.get("questions", []))
        extra_context = f"\n裁判要求你回应：{judge_questions}" if judge_questions else ""
        extra_context += inject_text

        # Hawk
        hawk_prompt = (
            f"事件链：\n{event_text}\n\n辩论历史：\n{history}\n\n"
            f"你是鹰派分析师，这是第{round_num}轮。{extra_context}\n\n"
            f"请回应对方上一轮的观点，给出新论据或修正立场。如果你认为对方说得有道理，必须承认。"
        )
        hawk_data = _parse_structured(_call_model(ROLES["hawk"]["system"], hawk_prompt, m_hawk))
        hawk_scores.append(hawk_data["stance_score"])
        yield _emit(_make_entry("hawk", "鹰派分析师", round_num,
                                f"第{round_num}轮 · 鹰派回应", hawk_data, m_hawk, ml,
                                concession=hawk_data.get("concession", "")))

        # Dove
        dove_prompt = (
            f"事件链：\n{event_text}\n\n辩论历史：\n{history}\n\n"
            f"你是鸽派分析师，这是第{round_num}轮。{extra_context}\n\n"
            f"请回应对方上一轮的观点，给出新论据或修正立场。如果你认为对方说得有道理，必须承认。"
        )
        dove_data = _parse_structured(_call_model(ROLES["dove"]["system"], dove_prompt, m_dove))
        dove_scores.append(dove_data["stance_score"])
        yield _emit(_make_entry("dove", "鸽派分析师", round_num,
                                f"第{round_num}轮 · 鸽派回应", dove_data, m_dove, ml,
                                concession=dove_data.get("concession", "")))

        # Judge review
        review_prompt = (
            f"第{round_num}轮辩论：\n\n"
            f"鹰派 [立场:{hawk_data['stance_score']}/10 置信度:{hawk_data['confidence']}%]：\n{hawk_data['content']}\n\n"
            f"鸽派 [立场:{dove_data['stance_score']}/10 置信度:{dove_data['confidence']}%]：\n{dove_data['content']}\n\n"
            f"上轮立场差距: {abs(hawk_scores[-2] - dove_scores[-2])}，本轮: {abs(hawk_scores[-1] - dove_scores[-1])}"
        )
        review = _parse_judge_review(_call_model(ROLES["judge"]["system_review"], review_prompt, m_judge))
        yield _emit({
            "role": "judge", "name": "裁判（主持）", "round": round_num,
            "label": f"第{round_num}轮 · 裁判评审",
            "content": review.get("comment", "") + "\n分歧点：" + "、".join(review.get("divergence_points", [])) +
                       "\n要求回应：" + "；".join(review.get("questions", [])),
            "stance_score": 5, "confidence": 50, "model_used": ml.get(m_judge, m_judge),
        })

        if not review.get("not_converged", True):
            break

    # ── Final judge report ──
    yield {"type": "status", "message": "正在生成最终裁决报告..."}

    full_history = _build_history(debate)
    score_summary = f"鹰派立场变化: {' → '.join(str(s) for s in hawk_scores)}，鸽派立场变化: {' → '.join(str(s) for s in dove_scores)}"
    q_line = f"\n【核心问题】{question}\n你必须在 answer 字段直接回答这个问题。\n" if question else ""
    judge_prompt = (
        f"事件链：\n{event_text}\n\n完整辩论记录（{len(hawk_scores)}轮）：\n\n{full_history}\n\n"
        f"立场变化趋势：{score_summary}\n\n"
        f"{q_line}请综合所有轮次的观点演变和立场收敛情况，输出最终判断。"
    )
    report = _parse_judge_final(_call_model(ROLES["judge"]["system_final"], judge_prompt, m_judge))

    yield _emit(_make_entry("judge", "裁判", len(hawk_scores) + 1, "最终裁决",
                            {"content": report.get("summary", ""), "stance_score": 5,
                             "confidence": int(report.get("confidence", 0) * 100)}, m_judge, ml))
    yield {"type": "report", "report": report, "stance_history": _sh()}
    yield {"type": "done"}


# ════════════════════════════════════════
# 追问
# ════════════════════════════════════════

FOLLOWUP_SYSTEM = """你是一名情报分析顾问。用户已经看过一份预测分析报告，现在有追加问题。

【最重要的规则】你必须直接回答用户提出的具体问题。不要重复报告内容，不要偏离用户的问题。用户问什么你就答什么。

回答要求：
- 用中文，300字以内
- 必须紧扣用户的追问，先直接给出答案，再展开分析
- 如果追问改变了你对局势的判断，明确说出哪个情景的概率如何调整
- 最后给出 2-3 个与用户追问相关的后续追问方向

严格按以下 JSON 格式输出（不要有其他文字）：
{
  "answer": "直接回答用户的问题（300字以内）",
  "probability_change": "如果追问改变了判断，说明哪个情景的概率如何变化（没有变化则为空字符串）",
  "suggestions": ["建议追问1", "建议追问2", "建议追问3"]
}"""


def run_followup(question: str, context: str, history: list[dict], model: str = None) -> dict:
    messages_text = ""
    for h in history:
        role = "用户" if h["role"] == "user" else "分析师"
        messages_text += f"【{role}】{h['content']}\n\n"

    user_prompt = (
        f"【用户追问】{question}\n\n"
        f"请直接回答上面的问题。以下是背景资料供参考：\n\n"
        f"初始报告摘要：\n{context}\n\n"
        f"之前的对话：\n{messages_text}"
    )

    raw = _call_model(FOLLOWUP_SYSTEM, user_prompt, model)
    return _parse_json(raw, {"answer": raw, "probability_change": "", "suggestions": []})


# ════════════════════════════════════════
# 终极报告
# ════════════════════════════════════════

ULTIMATE_SYSTEM = """你是一名高级情报分析裁判。你会收到一份初始预测报告和多轮追问对话记录。
请综合初始报告和追问中发现的新视角，生成一份升级版的终极报告。

与初始报告相比，终极报告应该：
- 根据追问讨论调整情景概率
- 补充追问中发现的新转折点
- 更加具体和明确

严格按以下 JSON 格式输出（不要有其他文字）：
{
  "answer": "对核心问题的最终回答（如果有核心问题）",
  "current_stage": "当前阶段判断",
  "scenarios": [
    {"name": "情景名称", "probability": 45, "description": "具体描述（含时间范围和规模）"},
    {"name": "情景名称", "probability": 30, "description": "具体描述"},
    {"name": "情景名称", "probability": 15, "description": "具体描述"},
    {"name": "情景名称", "probability": 10, "description": "具体描述"}
  ],
  "most_likely": "未来30天内最可能发生的事（具体到时间、行为主体、行动规模）",
  "turning_points": ["若X发生 → Y概率升至Z%", "若A发生 → B概率升至C%"],
  "convergence": "综合初始辩论和追问讨论的收敛分析",
  "high_risk_nodes": ["高风险节点1", "高风险节点2"],
  "confidence": 0.80,
  "evidence": ["支撑证据1", "支撑证据2"],
  "disagreements": ["未解决分歧1"],
  "limitations": ["不确定性1"],
  "improvements": ["相比初始报告的改进点1", "改进点2"],
  "summary": "终极综合判断（150字以内）"
}"""


def run_ultimate(initial_report: dict, followup_history: list[dict], events_summary: str, model: str = None) -> dict:
    report_text = json.dumps(initial_report, ensure_ascii=False, indent=2)

    chat_text = ""
    for h in followup_history:
        role = "用户" if h["role"] == "user" else "分析师"
        chat_text += f"【{role}】{h['content']}\n\n"

    user_prompt = (
        f"事件摘要：\n{events_summary}\n\n"
        f"初始报告：\n{report_text}\n\n"
        f"追问对话记录：\n{chat_text}\n"
        f"请综合以上所有信息，生成终极报告。"
    )

    raw = _call_model(ULTIMATE_SYSTEM, user_prompt, model)
    return {"report": _parse_judge_final(raw), "is_ultimate": True}


# ════════════════════════════════════════
# Monitor Mode: Incremental Signal Analysis
# ════════════════════════════════════════

MONITOR_SYSTEM = """你是一名超级预测者（Superforecaster）级别的情报信号分析师。你在持续监控一个议题，需要根据今天发现的新信号更新概率判断。

你会收到：
1. 议题名称和核心问题
2. 之前的概率判断（如果有）
3. 今天新发现的信号（新闻/事件）

【校准规则 — 最重要】
在给出概率前，你必须执行以下校准步骤：
1. 声明基准率（Base Rate）：类似事件在历史上发生的频率。例如"过去20年，中东大国间全面战争发生过0次，军事摩擦升级为有限冲突约每3-5年一次，基准率约5-8%"
2. 列出支持概率上升的证据（至少2条）和支持概率下降的证据（至少2条）
3. 从基准率出发，逐条调整，给出最终概率。每条证据的调整幅度不应超过 ±15%
4. 如果你的最终概率 >80% 或 <10%，你必须额外列出3条反面证据（counter_evidence），解释为什么极端概率可能是错的

严格按以下 JSON 格式输出（不要有其他文字）：
{
  "base_rate": 15,
  "base_rate_reasoning": "基准率来源和推算逻辑（100字）",
  "evidence_up": ["支持概率上升的证据1", "证据2"],
  "evidence_down": ["支持概率下降的证据1", "证据2"],
  "adjustment_chain": "从基准率15% → +10%(原因) → -5%(原因) → 最终20% 的逐步推导过程",
  "probability": 20,
  "direction": "up",
  "reasoning": "概率变化的原因分析（200字，引用具体新信号）",
  "key_signals": [
    {"title": "信号标题", "relevance": 0.8, "impact": "对概率的影响说明"},
    {"title": "信号标题", "relevance": 0.6, "impact": "影响说明"}
  ],
  "counter_evidence": [],
  "watch_next": "接下来最需要关注什么（一句话）"
}

【规则】
- probability 范围 0-100（代表该议题发生的概率百分比）
- base_rate 是你的历史基准率估计，probability 是基于基准率调整后的最终概率
- direction: "up"（概率上升）/ "down"（下降）/ "stable"（不变）
- 如果没有新信号或信号不相关，probability 应与上次持平，direction 为 "stable"
- relevance 范围 0-1（信号与议题的相关度）
- 必须引用具体的新信号来论证概率变化
- counter_evidence: 当概率 >80% 或 <10% 时必填（至少3条），其他情况可为空列表
- 【锚定警告】如果上次概率存在，你的调整幅度不应超过 ±20%，除非有重大突发事件

【历史校正规则 — 基于30次预测回溯分析】
1. 冲突升级偏好（65%的案例存在此偏差）：你倾向于高估军事冲突升级的概率。每次涉及军事行动预测时，必须列出至少2条"冲突不会升级"的理由，并主动下调概率10-15%。
2. 忽视非军事因素（50%的案例存在此偏差）：你倾向于忽略后勤、技术故障、经济制裁、外交斡旋的作用。每次预测必须包含至少1条后勤/经济/技术因素的分析。
3. 线性外推偏差（40%的案例存在此偏差）：你倾向于将一个区域的事件机械推导到其他区域。跨区域预测时，必须独立评估每个区域的内在逻辑，不要默认关联。"""


def run_monitor_analysis(topic_name: str, question: str, new_signals: list[dict],
                          prev_probability: float = None, history_summary: str = "",
                          model: str = None, lessons: str = "") -> dict:
    """Incremental analysis: given new signals + historical lessons, update probability."""
    signals_text = "\n".join([
        f"- {s.get('title', '')}: {s.get('snippet', s.get('summary', ''))[:200]}"
        for s in new_signals
    ]) if new_signals else "今天没有发现新的相关信号。"

    prev_text = ""
    if prev_probability is not None:
        prev_text = f"\n上次概率判断：{prev_probability}%\n"
    if history_summary:
        prev_text += f"历史分析摘要：{history_summary}\n"

    lessons_text = ""
    if lessons:
        lessons_text = f"\n【历史教训 — 你之前的预测回溯发现以下问题，请在本次分析中修正】\n{lessons}\n"

    user_prompt = (
        f"议题：{topic_name}\n"
        f"核心问题：{question or topic_name + '是否会发生？'}\n"
        f"{prev_text}{lessons_text}\n"
        f"今天新发现的信号：\n{signals_text}\n\n"
        f"请基于新信号更新概率判断。"
    )

    raw = _call_model(MONITOR_SYSTEM, user_prompt, model)
    result = _parse_json(raw, {
        "base_rate": 20,
        "base_rate_reasoning": "",
        "evidence_up": [],
        "evidence_down": [],
        "adjustment_chain": "",
        "probability": prev_probability or 20,
        "direction": "stable",
        "reasoning": raw,
        "key_signals": [],
        "counter_evidence": [],
        "watch_next": "",
    })

    # ── Extreme probability anchoring check ──
    prob = result.get("probability", 50)
    counter = result.get("counter_evidence", [])
    if (prob > 80 or prob < 10) and len(counter) < 3:
        # AI didn't provide enough counter-evidence for extreme probability
        # Re-ask specifically for counter-evidence
        anchor_prompt = (
            f"你给出了一个极端概率：{prob}%。\n"
            f"根据校准规则，极端概率（>80%或<10%）必须经过额外审查。\n"
            f"请列出至少3条反面证据，说明为什么 {prob}% 可能是错的。\n"
            f"然后重新评估概率。\n\n"
            f"严格按以下JSON格式输出：\n"
            f'{{"counter_evidence": ["反面证据1", "反面证据2", "反面证据3"],'
            f'"revised_probability": {prob},'
            f'"revision_reasoning": "是否需要修正概率及原因（100字）"}}'
        )
        anchor_raw = _call_model(
            "你是一名概率校准专家。你的任务是质疑极端概率判断。",
            anchor_prompt, model
        )
        anchor_result = _parse_json(anchor_raw, {
            "counter_evidence": [], "revised_probability": prob, "revision_reasoning": ""
        })
        # Merge counter-evidence and potentially revised probability
        result["counter_evidence"] = anchor_result.get("counter_evidence", counter)
        result["anchoring_check"] = {
            "original_probability": prob,
            "revised_probability": anchor_result.get("revised_probability", prob),
            "revision_reasoning": anchor_result.get("revision_reasoning", ""),
            "triggered": True,
        }
        revised = anchor_result.get("revised_probability", prob)
        if revised != prob:
            result["probability"] = revised
            result["reasoning"] += f"\n【锚定校准】原始{prob}%→修正{revised}%: {anchor_result.get('revision_reasoning', '')}"

    return result
