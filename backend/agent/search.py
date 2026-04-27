"""Tavily search with automatic bilingual query (Chinese <-> English)."""
import os
import re
import logging
from tavily import TavilyClient

logger = logging.getLogger("agent.search")


def _is_chinese(text: str) -> bool:
    """Check if text contains Chinese characters."""
    return bool(re.search(r'[\u4e00-\u9fff]', text))


def _translate_query(query: str) -> str | None:
    """
    Generate a bilingual counterpart query.
    Chinese → English, English → Chinese.
    Uses DeepSeek for quick translation.
    """
    try:
        from agent.engine import _call_model
        is_zh = _is_chinese(query)
        if is_zh:
            prompt = f"将以下中文搜索关键词翻译成英文搜索关键词（只输出英文，空格分隔，不要解释）：\n{query}"
        else:
            prompt = f"将以下英文搜索关键词翻译成中文搜索关键词（只输出中文，空格分隔，不要解释）：\n{query}"
        result = _call_model("你是翻译器，只输出翻译结果，不要任何解释。", prompt, "deepseek")
        translated = result.strip().strip('"').strip("'")
        # Sanity check: translation should be different language
        if is_zh and _is_chinese(translated):
            return None  # failed to translate to English
        if not is_zh and not _is_chinese(translated):
            return None  # failed to translate to Chinese
        return translated
    except Exception as e:
        logger.warning(f"Translation failed: {e}")
        return None


def _tavily_single(client, query: str, max_results: int, days: int) -> list[dict]:
    """Single Tavily search call."""
    search_params = {
        "query": query,
        "max_results": max_results,
        "search_depth": "advanced",
        "include_raw_content": False,
    }
    if days:
        search_params["days"] = days

    response = client.search(**search_params)
    results = []
    for item in response.get("results", []):
        url = item.get("url", "")
        results.append({
            "title": item.get("title", ""),
            "url": url,
            "snippet": item.get("content", ""),
            "source": url.split("/")[2] if url else "",
            "published_date": item.get("published_date", ""),
        })
    return results


def tavily_search(query: str, max_results: int = 10, days: int = 7) -> list[dict]:
    """
    Bilingual search: auto-translates query and merges Chinese + English results.
    Deduplicates by URL.
    """
    client = TavilyClient(api_key=os.environ.get("TAVILY_API_KEY", ""))

    # Primary search
    half = max(max_results // 2, 5)
    primary_results = _tavily_single(client, query, half, days)
    logger.info(f"Primary search '{query}': {len(primary_results)} results")

    # Bilingual search
    translated = _translate_query(query)
    secondary_results = []
    if translated:
        try:
            secondary_results = _tavily_single(client, translated, half, days)
            logger.info(f"Bilingual search '{translated}': {len(secondary_results)} results")
        except Exception as e:
            logger.warning(f"Bilingual search failed: {e}")

    # Merge and dedup by URL
    seen_urls = set()
    merged = []
    for item in primary_results + secondary_results:
        url = item.get("url", "")
        if url in seen_urls:
            continue
        seen_urls.add(url)
        merged.append(item)

    logger.info(f"Merged total: {len(merged)} results (primary {len(primary_results)} + bilingual {len(secondary_results)})")
    return merged
