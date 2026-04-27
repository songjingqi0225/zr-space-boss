"""AI event extraction from search results. Quality scoring, dedup, geocoding."""
import os
import json
import uuid
import time
import urllib.request
import urllib.parse
from openai import OpenAI

SYSTEM_PROMPT = """你是一个专业的情报事件抽取系统。从给定的新闻检索结果中提取重要事件。

【输出格式】严格返回 JSON 数组，不要有任何其他文字、解释或 markdown 标记。

【字段要求】每个事件必须严格按以下格式，所有字段必须存在：
{
  "id": "evt_0001",
  "title": "事件标题（15字以内，必须中文）",
  "summary": "事件摘要（50字以内，必须中文）",
  "source_name": "来源站点名",
  "source_url": "https://...",
  "event_time": "YYYY-MM-DD",
  "location": "地点（中文）",
  "actors": ["主体1", "主体2"],
  "event_type": "military_action",
  "severity": 4,
  "confidence": 0.85,
  "quality": 80
}

【严格约束】
- severity 必须是数字 1-5（不是中文，不是字符串，是纯数字）
- confidence 必须是 0 到 1 之间的小数（如 0.85，不是中文，不是百分比）
- event_type 只能是以下之一：military_action / diplomatic / economic / political / humanitarian / other
- actors 必须是数组
- 输入可能是英文或中文，但输出的 title 和 summary 必须是中文
- 只提取真正重要的事件，合并重复事件
- 尽量多提取相关事件，至少提取 5 个
- quality 是数据质量评分（0-100），评分标准：
  · 有明确时间+地点+主体 → 基础60分
  · 摘要与标题一致、不是推测或评论 → +20分
  · 来源可靠（官方媒体/通讯社） → +10分
  · 有具体数据（伤亡人数/武器型号/规模） → +10分
  · 内容模糊、疑似旧闻、无法确认 → 扣分
  · 低于60分的事件不要输出，直接过滤掉

【示例输出】
[{"id":"evt_0001","title":"伊朗核设施遭空袭","summary":"以色列对伊朗纳坦兹核设施发动空袭，造成设施损毁","source_name":"Reuters","source_url":"https://reuters.com/...","event_time":"2026-03-01","location":"伊朗纳坦兹","actors":["以色列空军","伊朗革命卫队"],"event_type":"military_action","severity":5,"confidence":0.9,"quality":90}]
"""


def extract_events(search_results: list[dict]) -> list[dict]:
    """调用 Kimi 从检索结果中抽取结构化事件"""
    if not search_results:
        return []

    # 优先用 DeepSeek（JSON 输出更稳定），没有 Key 则用 Kimi
    ds_key = os.environ.get("DEEPSEEK_API_KEY", "")
    if ds_key:
        client = OpenAI(api_key=ds_key, base_url="https://api.deepseek.com")
        model_name = "deepseek-chat"
    else:
        client = OpenAI(
            api_key=os.environ.get("MOONSHOT_API_KEY", ""),
            base_url="https://api.moonshot.cn/v1",
        )
        model_name = "moonshot-v1-128k"

    # 拼接检索结果为文本（限制最多 10 条避免超长 prompt）
    text_parts = []
    for i, r in enumerate(search_results[:10], 1):
        snippet = r['snippet'][:300]  # truncate long snippets
        text_parts.append(f"[{i}] {r['title']}\n来源: {r['source']} | {r.get('published_date', '')}\n链接: {r['url']}\n内容: {snippet}\n")

    user_content = "以下是检索到的新闻结果，请提取重要事件：\n\n" + "\n".join(text_parts)

    # 最多重试 3 次
    raw = None
    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_content},
                ],
                temperature=0.3,
            )
            raw = response.choices[0].message.content.strip()
            break
        except Exception:
            if attempt < 2:
                time.sleep(2)
            else:
                return []

    if not raw:
        return []

    # 清理可能的 markdown 代码块包裹
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    raw = raw.strip()

    try:
        events = json.loads(raw)
    except json.JSONDecodeError:
        return []

    # 确保每个事件格式正确
    for ev in events:
        if not ev.get("id"):
            ev["id"] = f"evt_{uuid.uuid4().hex[:4]}"
        # severity 容错：中文/字符串 → 数字
        sev = ev.get("severity", 3)
        if isinstance(sev, str):
            sev_map = {"极高": 5, "高": 4, "中高": 4, "中": 3, "中低": 2, "低": 1}
            sev = sev_map.get(sev, 3)
        try:
            ev["severity"] = int(sev)
        except (ValueError, TypeError):
            ev["severity"] = 3
        # confidence 容错
        conf = ev.get("confidence", 0.8)
        if isinstance(conf, str):
            conf_map = {"极高": 0.95, "高": 0.85, "中高": 0.75, "中": 0.6, "中低": 0.4, "低": 0.2}
            conf = conf_map.get(conf, 0.7)
        try:
            ev["confidence"] = float(conf)
        except (ValueError, TypeError):
            ev["confidence"] = 0.7
        # event_type 容错
        etype = ev.get("event_type", "other")
        type_map = {"军事行动": "military_action", "武装冲突": "military_action", "外交": "diplomatic",
                     "经济": "economic", "政治": "political", "人道主义": "humanitarian"}
        ev["event_type"] = type_map.get(etype, etype)
        # actors 确保是列表
        actors = ev.get("actors", [])
        if isinstance(actors, str):
            ev["actors"] = [a.strip() for a in actors.split(",")]
        # quality 容错
        from config import QUALITY_DEFAULT, QUALITY_THRESHOLD
        q = ev.get("quality", QUALITY_DEFAULT)
        try:
            ev["quality"] = int(q)
        except (ValueError, TypeError):
            ev["quality"] = QUALITY_DEFAULT

    # Filter out low quality events
    events = [ev for ev in events if ev.get("quality", QUALITY_DEFAULT) >= QUALITY_THRESHOLD]

    # Post-process: add fields needed by the map (without burdening the AI prompt)
    enrich_map_fields(events)

    # Enrich with geocoding for events missing coordinates
    enrich_coordinates(events)

    return events


def enrich_map_fields(events: list[dict]):
    """Add map-required fields from the basic extracted fields."""
    for ev in events:
        # date_time from event_time
        if not ev.get("date_time") and ev.get("event_time"):
            ev["date_time"] = ev["event_time"] + "T00:00:00"

        # title_zh / summary_zh: original title/summary are already Chinese
        if not ev.get("title_zh"):
            ev["title_zh"] = ev.get("title", "")
        if not ev.get("summary_zh"):
            ev["summary_zh"] = ev.get("summary", "")

        # location_name from location
        if not ev.get("location_name"):
            ev["location_name"] = ev.get("location", "")

        # risk_level from severity
        if not ev.get("risk_level"):
            sev = ev.get("severity", 3)
            if sev >= 4:
                ev["risk_level"] = "high"
            elif sev >= 3:
                ev["risk_level"] = "medium"
            else:
                ev["risk_level"] = "low"

        # target_type default
        if not ev.get("target_type"):
            ev["target_type"] = "other"

        # country / city: try to parse from location string
        if not ev.get("country") or not ev.get("city"):
            _guess_country_city(ev)


# Country keywords to guess from Chinese location strings
_COUNTRY_KEYWORDS = {
    "伊朗": "Iran", "以色列": "Israel", "伊拉克": "Iraq", "叙利亚": "Syria",
    "黎巴嫩": "Lebanon", "约旦": "Jordan", "卡塔尔": "Qatar", "阿联酋": "UAE",
    "沙特": "Saudi Arabia", "科威特": "Kuwait", "也门": "Yemen", "土耳其": "Turkey",
    "埃及": "Egypt", "巴基斯坦": "Pakistan", "阿富汗": "Afghanistan",
}


def _guess_country_city(ev: dict):
    """Try to extract country/city from the Chinese location string."""
    location = ev.get("location", "") + " " + ev.get("title", "")
    for zh, en in _COUNTRY_KEYWORDS.items():
        if zh in location:
            if not ev.get("country"):
                ev["country"] = en
            break


# ── Geocoding ──

# Common Middle East city coordinates (fallback when Nominatim is unavailable)
_CITY_COORDS = {
    "tehran": (35.6892, 51.3890, "Iran", "Tehran"),
    "baghdad": (33.3152, 44.3661, "Iraq", "Baghdad"),
    "damascus": (33.5138, 36.2765, "Syria", "Damascus"),
    "riyadh": (24.7136, 46.6753, "Saudi Arabia", "Riyadh"),
    "ankara": (39.9334, 32.8597, "Turkey", "Ankara"),
    "jerusalem": (31.7683, 35.2137, "Israel", "Jerusalem"),
    "tel aviv": (32.0853, 34.7818, "Israel", "Tel Aviv"),
    "cairo": (30.0444, 31.2357, "Egypt", "Cairo"),
    "beirut": (33.8938, 35.5018, "Lebanon", "Beirut"),
    "amman": (31.9454, 35.9284, "Jordan", "Amman"),
    "doha": (25.2854, 51.5310, "Qatar", "Doha"),
    "abu dhabi": (24.4539, 54.3773, "UAE", "Abu Dhabi"),
    "dubai": (25.2048, 55.2708, "UAE", "Dubai"),
    "kuwait city": (29.3759, 47.9774, "Kuwait", "Kuwait City"),
    "muscat": (23.5880, 58.3829, "Oman", "Muscat"),
    "sanaa": (15.3694, 44.1910, "Yemen", "Sanaa"),
    "aden": (12.7855, 45.0187, "Yemen", "Aden"),
    "isfahan": (32.6546, 51.6680, "Iran", "Isfahan"),
    "tabriz": (38.0800, 46.2919, "Iran", "Tabriz"),
    "shiraz": (29.5918, 52.5837, "Iran", "Shiraz"),
    "basra": (30.5085, 47.7804, "Iraq", "Basra"),
    "mosul": (36.3350, 43.1189, "Iraq", "Mosul"),
    "haifa": (32.7940, 34.9896, "Israel", "Haifa"),
    "natanz": (33.5130, 51.9160, "Iran", "Natanz"),
    "qom": (34.6401, 50.8764, "Iran", "Qom"),
    "hormuz": (27.0600, 56.4600, "Iran", "Strait of Hormuz"),
    "strait of hormuz": (27.0600, 56.4600, "Iran", "Strait of Hormuz"),
    "霍尔木兹海峡": (27.0600, 56.4600, "Iran", "Strait of Hormuz"),
    "德黑兰": (35.6892, 51.3890, "Iran", "Tehran"),
    "巴格达": (33.3152, 44.3661, "Iraq", "Baghdad"),
    "大马士革": (33.5138, 36.2765, "Syria", "Damascus"),
    "利雅得": (24.7136, 46.6753, "Saudi Arabia", "Riyadh"),
    "耶路撒冷": (31.7683, 35.2137, "Israel", "Jerusalem"),
    "特拉维夫": (32.0853, 34.7818, "Israel", "Tel Aviv"),
    "开罗": (30.0444, 31.2357, "Egypt", "Cairo"),
    "贝鲁特": (33.8938, 35.5018, "Lebanon", "Beirut"),
    "安卡拉": (39.9334, 32.8597, "Turkey", "Ankara"),
    "多哈": (25.2854, 51.5310, "Qatar", "Doha"),
    "迪拜": (25.2048, 55.2708, "UAE", "Dubai"),
}


def _geocode_nominatim(query: str) -> tuple | None:
    """Query Nominatim for coordinates. Returns (lat, lon) or None."""
    try:
        params = urllib.parse.urlencode({
            "q": query, "format": "json", "limit": 1,
            "accept-language": "en",
        })
        url = f"https://nominatim.openstreetmap.org/search?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": "SpatialSituationDemo/1.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            if data:
                return float(data[0]["lat"]), float(data[0]["lon"])
    except Exception:
        pass
    return None


def enrich_coordinates(events: list[dict]):
    """Add latitude/longitude to events that are missing coordinates."""
    for ev in events:
        if ev.get("latitude") and ev.get("longitude"):
            continue

        # Try local lookup first
        location = ev.get("location", "")
        city = ev.get("city", "")
        country = ev.get("country", "")

        coords = None
        for key in [city.lower(), location.lower(), location]:
            if key in _CITY_COORDS:
                lat, lon, c, ct = _CITY_COORDS[key]
                coords = (lat, lon)
                if not country:
                    ev["country"] = c
                if not city:
                    ev["city"] = ct
                break

        # Fallback to Nominatim
        if not coords:
            query = f"{city} {country}" if city and country else location
            if query.strip():
                coords = _geocode_nominatim(query)

        if coords:
            ev["latitude"] = coords[0]
            ev["longitude"] = coords[1]
