"""RECON satellite imagery analysis API: multi-model vision, PINs, history."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from pathlib import Path
from dotenv import load_dotenv
import json
import uuid
import os
import base64
from datetime import datetime
from openai import OpenAI

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

router = APIRouter(prefix="/vision", tags=["vision"])

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "recon"
PINS_FILE = DATA_DIR / "pins.json"

# ── 模型配置（复用 engine.py 的配置） ──
VISION_MODELS = {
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
    "kimi": {
        "api_key_env": "MOONSHOT_API_KEY",
        "base_url": "https://api.moonshot.cn/v1",
        "model": "moonshot-v1-128k",
    },
}

VISION_PROMPT_ZH = """你是一名卫星影像分析师。请分析提供的卫星图像，输出结构化 JSON 报告。

位置信息：中心坐标约 ({lat}, {lon})，缩放级别 {zoom}。

你必须只输出以下 JSON 格式（不要有任何其他文字）：
{{
  "facilities": ["设施描述1", "设施描述2"],
  "locations": [
    {{"name": "跑道", "icon": "runway", "x": 30, "y": 60, "w": 40, "h": 5}},
    {{"name": "码头", "icon": "port", "x": 70, "y": 40, "w": 10, "h": 15}}
  ],
  "layout": "空间布局描述：朝向、地形、关键特征（100字以内）",
  "risk_assessment": "军事/战略意义评估（80字以内）",
  "confidence": 0.75
}}

规则：
- 图片上叠加了 10×10 的参考网格线，数字标注表示百分比坐标（10、20、30...90）。请利用网格线精确估算每个设施的位置和范围
- facilities：列出每个可识别的设施（跑道、码头、建筑、雷达、储油罐等），标注数量
- locations：利用网格线标注每个主要设施的位置和范围。x、y 是设施中心点的百分比坐标（0-100，参考网格刻度），w、h 是设施的宽度和高度百分比。例如一条横向跑道可能是 w:40 h:3，一架飞机可能是 w:2 h:2，一个建筑可能是 w:5 h:5。icon 必须是以下之一：runway（跑道）、port（码头/港口）、radar（雷达）、building（建筑）、storage（储罐）、vehicle（车辆）、ship（舰船）、aircraft（飞机）、other（其他）
- layout：描述朝向、地形、空间关系
- risk_assessment：评估军事/战略意义，如为民用设施请说明
- confidence：0.0-1.0，基于图像清晰度和你的确定程度
- 如果图像不清楚或没有显著特征，请如实说明

【最重要的规则】你必须用中文回答！所有 JSON 字段值都必须是中文（icon 字段除外）！不允许使用英文！例如 facilities 里写"跑道×1"而不是"Runway×1"。"""

VISION_PROMPT_EN = """You are a satellite imagery analyst. Analyze the satellite image provided and output a structured JSON report.

Location context: center approximately ({lat}, {lon}), zoom level {zoom}.

You MUST output ONLY valid JSON with this exact structure (no other text):
{{
  "facilities": ["facility description 1", "facility description 2"],
  "locations": [
    {{"name": "Runway", "icon": "runway", "x": 30, "y": 60, "w": 40, "h": 5}},
    {{"name": "Pier", "icon": "port", "x": 70, "y": 40, "w": 10, "h": 15}}
  ],
  "layout": "Description of the spatial layout, orientation, key features visible (100 words max)",
  "risk_assessment": "Assessment of military/strategic significance if any (80 words max)",
  "confidence": 0.75
}}

Rules:
- The image has a 10x10 reference grid overlay with percentage labels (10, 20, 30...90). Use the grid lines to precisely estimate each facility's position and size
- facilities: list each identifiable structure (runways, piers, buildings, radar, storage tanks, etc.) with count
- locations: use the grid to mark each major facility's position and bounding box. x, y are center point percentages (0-100, reference the grid ticks). w, h are width and height percentages. E.g. a horizontal runway might be w:40 h:3, an aircraft w:2 h:2, a building w:5 h:5. icon must be one of: runway, port, radar, building, storage, vehicle, ship, aircraft, other
- layout: describe orientation, terrain, spatial relationships
- risk_assessment: assess strategic/military significance, or note if civilian
- confidence: 0.0-1.0 based on image clarity and your certainty
- Answer in English
- If the image is unclear or shows nothing notable, say so honestly"""


def _ensure_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not PINS_FILE.exists():
        PINS_FILE.write_text("[]", encoding="utf-8")


def _load_pins() -> list:
    _ensure_dir()
    return json.loads(PINS_FILE.read_text(encoding="utf-8"))


def _save_pins(pins: list):
    _ensure_dir()
    PINS_FILE.write_text(json.dumps(pins, ensure_ascii=False, indent=2), encoding="utf-8")


# ═══════════════════════════════════════
# PIN 标注接口
# ═══════════════════════════════════════

class PinCreate(BaseModel):
    name: str
    pin_type: str = "other"
    lat: float
    lon: float


@router.get("/pins")
async def get_pins():
    return _load_pins()


@router.post("/pins")
async def create_pin(pin: PinCreate):
    pins = _load_pins()
    new_pin = {
        "id": str(uuid.uuid4())[:8],
        "name": pin.name,
        "pin_type": pin.pin_type,
        "lat": pin.lat,
        "lon": pin.lon,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    pins.append(new_pin)
    _save_pins(pins)
    return new_pin


@router.delete("/pins/{pin_id}")
async def delete_pin(pin_id: str):
    pins = _load_pins()
    new_pins = [p for p in pins if p["id"] != pin_id]
    if len(new_pins) == len(pins):
        raise HTTPException(status_code=404, detail="标注不存在")
    _save_pins(new_pins)
    return {"deleted": pin_id}


# ═══════════════════════════════════════
# 视觉分析接口
# ═══════════════════════════════════════

class AnalyzeRequest(BaseModel):
    image: str  # base64 data URL
    bounds: dict  # {north, south, east, west}
    center: dict  # {lat, lon}
    zoom: int
    model: str = "gpt"
    lang: str = "zh"  # zh / en


def _call_vision(image_b64: str, lat: float, lon: float, zoom: int, model_name: str, lang: str = "zh") -> dict:
    config = VISION_MODELS.get(model_name, VISION_MODELS["gpt"])
    api_key = os.environ.get(config["api_key_env"], "")
    if not api_key:
        raise HTTPException(status_code=500, detail=f"{model_name} API key not configured")

    client = OpenAI(api_key=api_key, base_url=config["base_url"])

    # 去掉 data:image/jpeg;base64, 前缀（如果有）
    if "," in image_b64:
        image_b64 = image_b64.split(",", 1)[1]

    tpl = VISION_PROMPT_ZH if lang == "zh" else VISION_PROMPT_EN
    prompt = tpl.format(lat=lat, lon=lon, zoom=zoom)

    system_msg = "你是一名专业卫星影像分析师。你必须用中文输出所有内容。" if lang == "zh" else "You are a professional satellite imagery analyst."

    response = client.chat.completions.create(
        model=config["model"],
        messages=[
            {"role": "system", "content": system_msg},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_b64}",
                        },
                    },
                ],
            }
        ],
        temperature=0.3,
        max_tokens=1000,
    )

    raw = response.choices[0].message.content.strip()

    # 解析 JSON
    text = raw
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {
            "facilities": [],
            "layout": raw,
            "risk_assessment": "",
            "confidence": 0.3,
        }


@router.post("/analyze")
async def analyze(req: AnalyzeRequest):
    try:
        result = _call_vision(
            req.image,
            req.center.get("lat", 0),
            req.center.get("lon", 0),
            req.zoom,
            req.model,
            req.lang,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")

    # 生成记录 ID 并保存
    record_id = f"recon_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    record = {
        "id": record_id,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "bounds": req.bounds,
        "center": req.center,
        "zoom": req.zoom,
        "model": req.model,
        **result,
    }

    # 保存到文件
    _ensure_dir()
    record_file = DATA_DIR / f"{record_id}.json"
    record_file.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

    return record


# ═══════════════════════════════════════
# 历史记录接口
# ═══════════════════════════════════════

@router.get("/history")
async def get_history():
    _ensure_dir()
    records = []
    for f in sorted(DATA_DIR.glob("recon_*.json"), reverse=True):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            records.append({
                "id": data.get("id", f.stem),
                "timestamp": data.get("timestamp", ""),
                "center": data.get("center", {}),
                "bounds": data.get("bounds", {}),
                "model": data.get("model", ""),
                "facilities": data.get("facilities", []),
                "locations": data.get("locations", []),
            })
        except Exception:
            continue
    return records


@router.get("/history/{record_id}")
async def get_history_record(record_id: str):
    _ensure_dir()
    record_file = DATA_DIR / f"{record_id}.json"
    if not record_file.exists():
        raise HTTPException(status_code=404, detail="记录不存在")
    return json.loads(record_file.read_text(encoding="utf-8"))


@router.delete("/history/{record_id}")
async def delete_history_record(record_id: str):
    _ensure_dir()
    record_file = DATA_DIR / f"{record_id}.json"
    if not record_file.exists():
        raise HTTPException(status_code=404, detail="记录不存在")
    record_file.unlink()
    return {"deleted": record_id}
