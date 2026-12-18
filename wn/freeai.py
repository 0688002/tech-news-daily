"""免费 AI API 清单：多来源实时模型池 + 免费动态 + 人工维护的免费渠道清单。

和主刊（技术精选）完全独立，只列「哪里能免费调 AI API、哪些免费模型、免费方式、最新动态」，
不调用任何大模型，消息全部由 RSS / HN / Google News 规则筛选。
"""
from __future__ import annotations

import concurrent.futures as futures
import calendar
import json
import math
import re
import time
from datetime import datetime, timezone
from typing import Iterable
from urllib.parse import quote

import feedparser
from bs4 import BeautifulSoup

from .common import clean_html, clean_title, get, log, truncate
from .config import OUTPUT_DIR
from .freeai_power import model_power
from .freeai_sources import (
    AIRFORCE_MODELS,
    FEEDS,
    FREE_TIERS,
    GOOGLE_NEWS,
    GOOGLE_NEWS_URL,
    HN_QUERIES,
    HN_SEARCH,
    KILO_MODELS,
    MODELSCOPE_MODELS,
    OPENCODE_MODELS,
    OPENROUTER_ANNOUNCEMENTS,
    OPENROUTER_MODELS,
    POLLINATIONS_MODELS,
    VERCEL_MODELS,
    FreeFeed,
)
from .rank import dedupe

# 模型来源的展示优先级：合并同一模型时用更靠前的来源做条目主信息
MODEL_SOURCES: tuple[str, ...] = (
    "OpenRouter",
    "魔搭",
    "Vercel",
    "Kilo",
    "OpenCode",
    "AirForce",
    "Pollinations",
)
_SOURCE_PRIORITY = {name: index for index, name in enumerate(MODEL_SOURCES)}

# 模型表里明显不是文本对话的模型 ID 关键词
_NON_TEXT_RE = re.compile(
    r"lyria|suno|whisper|tts|embed|rerank|moderation|image|flux|video|audio|speech|ocr",
    re.I,
)

# ---------------------------------------------------------------- 关键词

STRONG_TERMS: tuple[str, ...] = (
    "free api", "free apis", "free tier", "free tiers", "free token", "free tokens",
    "free credit", "free credits", "free model", "free models", "free llm", "free llms",
    "free inference", "no credit card", "openrouter free", "generous free",
    "免费 api", "免费api", "免费接口", "免费调用", "免费额度", "免费模型", "免费开放",
    "免费领取", "免费试用", "免费token", "免费 token", "免费体验", "白嫖", "限免",
    "赠送额度", "体验金", "免费推理", "免费版 api", "限时免费", "永久免费", "免费使用",
)

PRICE_TERMS: tuple[str, ...] = (
    "price cut", "pricing cut", "price drop", "cuts price", "cuts prices", "price reduction",
    "api pricing", "token pricing", "per-token pricing", "cheaper api",
    "api 价格", "api 定价", "api 降价", "大模型降价", "模型降价", "价格下调", "调用价格",
)

RELEASE_TERMS: tuple[str, ...] = (
    "introducing", "announcing", "launch", "launches", "launched", "release", "releases",
    "released", "unveils", "now available", "now live", "new model", "new models",
    "model release", "发布", "推出", "上线", "开源", "新模型", "模型发布", "全新模型",
    "开放权重",
)

FREE_TERMS: tuple[str, ...] = (
    "free", "免费", "白嫖", "限免", "试用", "体验金", "赠送", "trial", "credits",
)

API_TERMS: tuple[str, ...] = (
    "api", "接口", "调用", "endpoint", "token", "key", "密钥", "开放平台", "sdk",
    "compatible", "推理",
)

# 具体模型 / 厂商词：非官方媒体只有命中这些词 + 发布动词才算「新模型」消息
MODEL_TERMS: tuple[str, ...] = (
    "llm", "llms", "大模型", "语言模型", "推理模型", "多模态模型", "开源模型", "基座模型",
    "模型发布", "新模型", "模型开源", "大模型开源", "ai model", "ai models",
    "foundation model", "frontier model", "open weights", "open-weight", "open weight",
    "gpt", "chatgpt", "openai", "claude", "anthropic", "gemini", "gemma", "qwen", "通义",
    "千问", "deepseek", "glm", "chatglm", "zhipu", "智谱", "kimi", "moonshot", "minimax",
    "doubao", "豆包", "文心", "ernie", "混元", "hunyuan", "llama", "mistral",
    "nemotron", "grok", "xai", "phi-", "intern", "longcat", "step-", "voxtral", "codestral",
    "ministral", "solar", "sarvam", "openrouter", "deepmind",
)

AI_TERMS: tuple[str, ...] = (
    "ai", "llm", "llms", "大模型", "模型", "gpt", "openai", "claude", "gemini", "qwen",
    "通义", "千问", "deepseek", "glm", "智谱", "kimi", "minimax", "doubao", "豆包",
    "文心", "混元", "llama", "mistral", "gemma", "ollama", "hugging", "huggingface",
    "推理", "agent", "智能体", "multimodal", "多模态", "生成式", "生成模型", "reasoning",
    "inference", "openrouter", "grok", "ernie", "nemotron", "open weights",
)


def _hit(term: str, text: str) -> bool:
    """拉丁词按词边界匹配，避免 free 命中 carefree、api 命中 rapid。"""
    if term.isascii():
        return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text) is not None
    return term in text


def _hits(terms: Iterable[str], text: str) -> int:
    return sum(1 for term in terms if _hit(term, text))


def relevance(title: str, summary: str = "", official: bool = False) -> float:
    """返回相关度系数，0 表示与「免费 AI API / 新模型」无关，直接丢弃。"""
    t = (title or "").lower()
    s = (summary or "").lower()
    if not t:
        return 0.0
    model_title = _hits(MODEL_TERMS, t)
    ai_title = _hits(AI_TERMS, t)
    ai_summary = _hits(AI_TERMS, s)
    if not (ai_title or ai_summary or model_title):
        return 0.0

    strong = _hits(STRONG_TERMS, t)
    price = _hits(PRICE_TERMS, t)
    free = _hits(FREE_TERMS, t)
    api_title = _hits(API_TERMS, t)
    api_summary = _hits(API_TERMS, s)
    release = _hits(RELEASE_TERMS, t)

    if strong and (ai_title or ai_summary or model_title):
        return 1.0 + min(strong, 3) * 0.22 + (0.12 if api_title or api_summary else 0.0)
    if price and (ai_title or ai_summary or model_title):
        return 0.85 + min(price, 2) * 0.15
    if free and (ai_title or model_title) and (api_title or api_summary or model_title):
        return 0.75 + min(free, 2) * 0.1 + (0.12 if api_title or api_summary else 0.0)
    if release and (model_title or (official and ai_title)):
        return 0.55 + min(release, 2) * 0.05
    return 0.0


def _news_tag(title: str) -> str:
    t = (title or "").lower()
    if _hits(STRONG_TERMS, t) or _hits(FREE_TERMS, t):
        return "免费"
    if _hits(PRICE_TERMS, t):
        return "调价"
    if _hits(RELEASE_TERMS, t):
        return "新模型"
    return "动态"


# ---------------------------------------------------------------- 抓取工具

def _utc_ts(ts: float | None = None) -> datetime:
    return datetime.fromtimestamp(ts, tz=timezone.utc) if ts else datetime.now(timezone.utc)


def _struct_dt(struct) -> datetime | None:
    try:
        return datetime.fromtimestamp(calendar.timegm(struct), tz=timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def _age_hours(published: datetime | None) -> float:
    if published is None:
        return 12.0
    return max(0.0, (datetime.now(timezone.utc) - published).total_seconds() / 3600)


def _make(
    title: str,
    url: str,
    source: str,
    region: str,
    summary: str,
    published: datetime | None,
    hot: float = 0.0,
    weight: float = 1.0,
    official: bool = False,
) -> dict | None:
    title = clean_title(title)
    url = (url or "").strip()
    if not title or not url.startswith("http"):
        return None
    rel = relevance(title, summary, official=official)
    if rel <= 0:
        return None
    published = published or datetime.now(timezone.utc)
    summary_text = clean_html(summary, 320)
    summary_text = re.sub(r"(点击查看原文|查看原文|阅读原文|查看更多|点击查看)[>》\s]*$", "", summary_text).strip()
    return {
        "title": title,
        "url": url,
        "source": source,
        "region": region,
        "summary": summary_text,
        "tag": _news_tag(title),
        "hot": float(hot or 0),
        "weight": float(weight or 1.0),
        "relevance": rel,
        "published": published.isoformat(),
        "_published_ts": published.timestamp(),
    }


def _score(item: dict) -> float:
    age = _age_hours(datetime.fromisoformat(item["published"]))
    recency = 0.45 + 0.55 * math.exp(-age / 36.0)
    heat = 1.0 + 0.35 * math.log1p(max(item.get("hot", 0.0), 0.0))
    domestic = 1.08 if item.get("region") == "国内" else 1.0
    return item.get("weight", 1.0) * recency * heat * domestic * item.get("relevance", 1.0)


# ---------------------------------------------------------------- 消息源：RSS / HN / Google News / OpenRouter 公告

def _entry_summary(entry: dict) -> str:
    summary = entry.get("summary") or entry.get("description") or ""
    if not summary:
        content = entry.get("content") or []
        if isinstance(content, list) and content:
            summary = content[0].get("value", "") if isinstance(content[0], dict) else ""
    return summary


def fetch_feed(feed: FreeFeed, max_age_hours: float) -> list[dict]:
    try:
        resp = get(feed.url, timeout=14, retries=1)
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
    except Exception as exc:
        log(f"  [跳过] {feed.name}: {type(exc).__name__} {str(exc)[:80]}")
        return []

    items: list[dict] = []
    for entry in (parsed.entries or [])[: feed.limit * 4]:
        published = None
        for key in ("published_parsed", "updated_parsed", "created_parsed"):
            published = _struct_dt(entry.get(key))
            if published:
                break
        if published and _age_hours(published) > max_age_hours:
            continue
        item = _make(
            str(entry.get("title") or ""),
            str(entry.get("link") or ""),
            feed.name,
            feed.region,
            _entry_summary(entry),
            published,
            weight=feed.weight,
            official=feed.official,
        )
        if item:
            items.append(item)
        if len(items) >= feed.limit:
            break
    log(f"  {feed.name}: {len(items)} 条相关")
    return items


def fetch_hn(max_age_hours: float) -> list[dict]:
    since = int(time.time() - max_age_hours * 3600)
    items: list[dict] = []

    def one(query: str) -> list[dict]:
        url = HN_SEARCH.format(query=query.replace(" ", "%20"), since=since)
        try:
            resp = get(url, timeout=12, retries=1)
            hits = (resp.json() or {}).get("hits") or []
        except Exception as exc:
            log(f"  [跳过] HN 搜索「{query}」: {type(exc).__name__}")
            return []
        out: list[dict] = []
        for hit in hits:
            published = _utc_ts(hit.get("created_at_i"))
            if _age_hours(published) > max_age_hours:
                continue
            # 免费 API 关键词很好蹭：0-1 分又没人讨论的帖子直接丢掉
            if int(hit.get("points") or 0) < 2 and int(hit.get("num_comments") or 0) < 1:
                continue
            story_id = hit.get("objectID") or ""
            fallback_url = f"https://news.ycombinator.com/item?id={story_id}"
            title = hit.get("title") or ""
            summary = hit.get("story_text") or ""
            if not summary:
                summary = f"Hacker News 讨论 {hit.get('num_comments', 0)} 条，{hit.get('points', 0)} 分。"
            item = _make(
                title,
                hit.get("url") or fallback_url,
                "Hacker News",
                "海外",
                summary,
                published,
                hot=float(hit.get("points") or 0) * 1.8,
                weight=1.05,
            )
            if item:
                out.append(item)
        return out

    with futures.ThreadPoolExecutor(max_workers=6) as pool:
        for batch in pool.map(one, HN_QUERIES):
            items.extend(batch)
    log(f"  Hacker News 搜索: {len(items)} 条相关")
    return items


def fetch_google_news(max_age_hours: float) -> list[dict]:
    """Google News RSS 搜索：补国内媒体和海外媒体里没被 RSS 覆盖的免费 / 新模型消息。"""

    def one(spec: tuple[str, str, str, str, str]) -> list[dict]:
        query, hl, gl, ceid, region = spec
        url = GOOGLE_NEWS_URL.format(query=quote(query), hl=hl, gl=gl, ceid=ceid)
        try:
            resp = get(url, timeout=10, retries=1)
            parsed = feedparser.parse(resp.content)
        except Exception as exc:
            log(f"  [跳过] Google News「{query}」: {type(exc).__name__}")
            return []
        out: list[dict] = []
        for entry in (parsed.entries or [])[:20]:
            published = None
            for key in ("published_parsed", "updated_parsed"):
                published = _struct_dt(entry.get(key))
                if published:
                    break
            if published and _age_hours(published) > max_age_hours:
                continue
            title = str(entry.get("title") or "")
            media = ""
            if " - " in title:
                title, media = title.rsplit(" - ", 1)
                media = media.strip()
            source = f"Google News·{media}" if media else "Google News"
            item = _make(
                title,
                str(entry.get("link") or ""),
                source,
                region,
                str(entry.get("summary") or ""),
                published,
                weight=0.98,
            )
            if item:
                out.append(item)
        return out

    items: list[dict] = []
    with futures.ThreadPoolExecutor(max_workers=max(1, len(GOOGLE_NEWS))) as pool:
        for batch in pool.map(one, GOOGLE_NEWS):
            items.extend(batch)
    log(f"  Google News 搜索: {len(items)} 条相关")
    return items


def fetch_openrouter_news(max_age_hours: float) -> list[dict]:
    """OpenRouter 公告页：直接解析带日期的公告条目。"""
    try:
        resp = get(OPENROUTER_ANNOUNCEMENTS, timeout=12, retries=1)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
    except Exception as exc:
        log(f"  [跳过] OpenRouter 公告: {type(exc).__name__} {str(exc)[:80]}")
        return []

    now = datetime.now(timezone.utc)
    cutoff = now.timestamp() - max_age_hours * 3600
    out: list[dict] = []
    seen: set[str] = set()
    for link in soup.find_all("a", href=True):
        href = str(link["href"])
        if "/blog/announcements/" not in href or href in seen:
            continue
        article = link.find("article")
        if article is None:
            continue
        heading = article.find(["h2", "h3"]) or link
        title = heading.get_text(" ", strip=True)
        time_el = article.find("time")
        published = None
        if time_el is not None:
            dt_raw = str(time_el.get("datetime") or "")
            try:
                published = datetime.fromisoformat(dt_raw.replace("Z", "+00:00"))
            except ValueError:
                published = None
        if published is None:
            continue
        if published.tzinfo is None:
            published = published.replace(tzinfo=timezone.utc)
        if published.timestamp() < cutoff:
            continue
        para = article.find("p")
        summary = para.get_text(" ", strip=True) if para is not None else ""
        url = href if href.startswith("http") else f"https://openrouter.ai{href}"
        item = _make(
            title, url, "OpenRouter 公告", "海外", summary, published,
            weight=1.08, official=True,
        )
        if item:
            out.append(item)
        seen.add(href)
    log(f"  OpenRouter 公告: {len(out)} 条相关")
    return out


def _safe_news(fn, max_age_hours: float, label: str) -> list[dict]:
    try:
        return fn(max_age_hours)
    except Exception as exc:
        log(f"  [失败] {label}: {type(exc).__name__} {exc}")
        return []


_TOPIC_WORD_RE = re.compile(r"[a-z][a-z0-9]*(?:\.[0-9]+)?|\d+(?:\.\d+)*")
_TOPIC_STOP = {
    "ai", "api", "apis", "llm", "llms", "model", "models", "new", "release", "releases",
    "released", "launch", "launches", "launched", "announce", "announces", "introducing",
    "open", "source", "weight", "weights", "weighted", "free", "token", "tokens", "tier",
    "price", "pricing", "cut", "cuts", "update", "updates", "updated", "available",
    "google", "microsoft", "meta", "nvidia", "amazon", "apple", "alibaba", "tencent",
    "baidu", "bytedance", "anthropic", "openai", "deepmind", "hugging", "face",
    "the", "and", "for", "from", "with", "into", "over", "about", "after", "amid",
    "this", "that", "these", "those", "its", "their", "our", "your", "has", "have",
    "will", "would", "could", "should", "can", "may", "are", "was", "were", "not",
    "more", "most", "than", "then", "just", "now", "still", "also", "only", "via",
    "how", "why", "what", "when", "who", "one", "two", "three", "first", "best", "top",
    "says", "said", "takes", "take", "aim", "against", "dominance", "support", "adds",
}


def _topic_tokens(title: str) -> set[str]:
    """标题主题词：模型 / 厂商词 + 英文实词，去掉版本号与常见停用词。"""
    text = (title or "").lower()
    tokens: set[str] = set()
    for term in MODEL_TERMS:
        if _hit(term, text):
            tokens.add(term.replace(" ", "_"))
    for word in _TOPIC_WORD_RE.findall(text):
        if word in _TOPIC_STOP or re.fullmatch(r"\d+(?:\.\d+)*", word):
            continue
        if len(word) >= 2 and word not in {"models", "model"}:
            tokens.add(word)
    return tokens


def rank_news(items: list[dict], limit: int = 30) -> list[dict]:
    """去重、按相关度 / 时效 / 热度打分，控单源数量，最后按发布时间倒序展示。"""
    items = dedupe([item for item in items if item.get("relevance", 0) > 0 and item.get("url")])
    for item in items:
        item["_score"] = _score(item)
    items.sort(key=lambda x: x["_score"], reverse=True)

    # 同一事件的不同来源标题近似（共享 2 个以上主题词）只保留分高的一条
    kept: list[dict] = []
    topic_sets: list[set[str]] = []
    for item in items:
        tokens = _topic_tokens(item.get("title", ""))
        if tokens and any(len(tokens & prev) >= 2 for prev in topic_sets):
            continue
        kept.append(item)
        topic_sets.append(tokens)
    items = kept

    picked: list[dict] = []
    by_source: dict[str, int] = {}
    for item in items:
        if len(picked) >= limit:
            break
        if by_source.get(item["source"], 0) >= 3:
            continue
        picked.append(item)
        by_source[item["source"]] = by_source.get(item["source"], 0) + 1

    regions = {item["region"] for item in picked}
    if len(regions) == 2:
        for region in ("国内", "海外"):
            if sum(1 for item in picked if item["region"] == region) >= 2:
                continue
            for item in items:
                if len(picked) >= limit:
                    break
                if item["region"] != region or item in picked:
                    continue
                if by_source.get(item["source"], 0) >= 4:
                    continue
                picked.append(item)
                by_source[item["source"]] = by_source.get(item["source"], 0) + 1

    picked.sort(key=lambda item: item.get("published", ""), reverse=True)
    clean: list[dict] = []
    for item in picked:
        row = {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "source": item.get("source", ""),
            "region": item.get("region", ""),
            "tag": item.get("tag", "动态"),
            "published": item.get("published", ""),
            "summary": item.get("summary", ""),
        }
        if item.get("comments_url"):
            row["comments_url"] = item["comments_url"]
        clean.append(row)
    return clean


def fetch_news(max_age_hours: float = 72, limit: int = 30) -> dict:
    """并发抓取全部消息源，规则筛选后返回。不调用任何模型。"""
    started = time.time()
    log(f"抓取免费 / 新模型动态（近 {int(max_age_hours)} 小时）...")
    raw: list[dict] = []
    source_counts: dict[str, int] = {}

    with futures.ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(lambda feed: (feed.name, fetch_feed(feed, max_age_hours)), FEEDS))
    for name, rows in results:
        source_counts[name] = len(rows)
        raw.extend(rows)

    with futures.ThreadPoolExecutor(max_workers=3) as pool:
        hn_fut = pool.submit(_safe_news, fetch_hn, max_age_hours, "Hacker News")
        gn_fut = pool.submit(_safe_news, fetch_google_news, max_age_hours, "Google News")
        or_fut = pool.submit(_safe_news, fetch_openrouter_news, max_age_hours, "OpenRouter 公告")
        hn_items, gn_items, or_items = hn_fut.result(), gn_fut.result(), or_fut.result()
    source_counts["Hacker News"] = len(hn_items)
    source_counts["Google News"] = len(gn_items)
    source_counts["OpenRouter 公告"] = len(or_items)
    raw.extend(hn_items)
    raw.extend(gn_items)
    raw.extend(or_items)

    items = rank_news(raw, limit)
    log(
        f"动态：候选 {len(raw)} 条 → 入选 {len(items)} 条，"
        f"国内 {sum(1 for i in items if i['region'] == '国内')} / 海外 {sum(1 for i in items if i['region'] == '海外')}，"
        f"用时 {time.time() - started:.1f}s"
    )
    return {
        "items": items,
        "count": len(items),
        "window_hours": int(max_age_hours),
        "sources": {name: count for name, count in source_counts.items() if count},
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


# ---------------------------------------------------------------- 模型池：7 个公开接口

def _ts_date(ts) -> str:
    try:
        value = float(ts or 0)
    except (TypeError, ValueError):
        return ""
    if value <= 0:
        return ""
    try:
        return datetime.fromtimestamp(value, tz=timezone.utc).strftime("%Y-%m-%d")
    except (OverflowError, OSError, ValueError):
        return ""


def _is_new_ts(ts, cutoff: float) -> bool:
    try:
        value = float(ts or 0)
    except (TypeError, ValueError):
        return False
    return value > 0 and value >= cutoff


def _empty_pool(source: str, now: datetime) -> dict:
    return {
        "source": source,
        "total": 0,
        "free": 0,
        "new": 0,
        "items": [],
        "fetched_at": now.isoformat(timespec="seconds"),
    }


def _finish_pool(result: dict, source: str, total: int, items: list[dict], new_days: int) -> dict:
    result["total"] = total
    result["free"] = len(items)
    result["new"] = sum(1 for item in items if item.get("is_new"))
    result["items"] = items
    log(f"  {source}: 共 {total} 个模型，免费 {result['free']} 个，近 {new_days} 天新增 {result['new']} 个")
    return result


def fetch_openrouter_free(new_days: int = 7) -> dict:
    """OpenRouter：筛 prompt / completion 都为 0 的文本模型。"""
    now = datetime.now(timezone.utc)
    result = _empty_pool("OpenRouter", now)
    try:
        resp = get(OPENROUTER_MODELS, timeout=25, retries=2)
        resp.raise_for_status()
        models = (resp.json() or {}).get("data") or []
    except Exception as exc:
        log(f"  [跳过] OpenRouter: {type(exc).__name__} {str(exc)[:80]}")
        return result

    cutoff = now.timestamp() - new_days * 86400
    items: list[dict] = []
    for model in models:
        model_id = str(model.get("id") or "")
        if (
            not model_id
            or model_id in {"openrouter/free"}
            or model_id.startswith("~")
            or _NON_TEXT_RE.search(model_id)
        ):
            continue
        pricing = model.get("pricing") or {}
        try:
            prompt = float(pricing.get("prompt") or 1)
            completion = float(pricing.get("completion") or 1)
        except (TypeError, ValueError):
            continue
        if prompt != 0.0 or completion != 0.0:
            continue
        arch = model.get("architecture") or {}
        outputs = arch.get("output_modalities") or []
        if outputs and "text" not in outputs:
            continue
        created = model.get("created") or 0
        params = {str(p).lower() for p in (model.get("supported_parameters") or [])}
        items.append(
            {
                "id": model_id,
                "name": str(model.get("name") or model_id),
                "provider": model_id.split("/")[0],
                "context": int(model.get("context_length") or 0),
                "modality": str(arch.get("modality") or ""),
                "open_weight": bool(model.get("is_open_weight")),
                "reasoning": "reasoning" in params,
                "created": _ts_date(created),
                "is_new": _is_new_ts(created, cutoff),
                "url": f"https://openrouter.ai/{model_id}",
                "description": truncate(clean_html(model.get("description") or "", 280), 150),
            }
        )
    items.sort(key=lambda x: (x["is_new"], x["created"], x["context"]), reverse=True)
    return _finish_pool(result, "OpenRouter", len(models), items, new_days)


def fetch_modelscope_free(new_days: int = 7) -> dict:
    """魔搭免费推理 API：公开模型列表，不需要 Key（仅筛文本模型）。"""
    now = datetime.now(timezone.utc)
    result = _empty_pool("魔搭", now)
    try:
        resp = get(MODELSCOPE_MODELS, timeout=20, retries=2)
        resp.raise_for_status()
        data = (resp.json() or {}).get("data") or []
    except Exception as exc:
        log(f"  [跳过] 魔搭: {type(exc).__name__} {str(exc)[:80]}")
        return result

    cutoff = now.timestamp() - new_days * 86400
    items: list[dict] = []
    for model in data:
        model_id = str(model.get("id") or "")
        if not model_id or _NON_TEXT_RE.search(model_id):
            continue
        created = model.get("created") or 0
        items.append(
            {
                "id": model_id,
                "name": model_id.split("/")[-1],
                "provider": model_id.split("/")[0],
                "context": 0,
                "modality": "",
                "open_weight": False,
                "reasoning": False,
                "created": _ts_date(created),
                "is_new": _is_new_ts(created, cutoff),
                "url": f"https://modelscope.cn/models/{model_id}",
                "description": "",
            }
        )
    items.sort(key=lambda x: (x["is_new"], x["created"]), reverse=True)
    return _finish_pool(result, "魔搭", len(data), items, new_days)


def fetch_vercel_free(new_days: int = 7) -> dict:
    """Vercel AI Gateway：type=language 且 input/output 定价均为 0 的文本模型。"""
    now = datetime.now(timezone.utc)
    result = _empty_pool("Vercel", now)
    try:
        resp = get(VERCEL_MODELS, timeout=20, retries=2)
        resp.raise_for_status()
        models = (resp.json() or {}).get("data") or []
    except Exception as exc:
        log(f"  [跳过] Vercel: {type(exc).__name__} {str(exc)[:80]}")
        return result

    cutoff = now.timestamp() - new_days * 86400
    items: list[dict] = []
    for model in models:
        model_id = str(model.get("id") or "")
        if not model_id or model.get("type") != "language" or _NON_TEXT_RE.search(model_id):
            continue
        pricing = model.get("pricing") or {}
        try:
            price_in = float(pricing.get("input") or 1)
            price_out = float(pricing.get("output") or 1)
        except (TypeError, ValueError):
            continue
        if price_in != 0.0 or price_out != 0.0:
            continue
        modalities = model.get("modalities") or {}
        outputs = modalities.get("output") or []
        if outputs and "text" not in outputs:
            continue
        tags = {str(tag).lower() for tag in (model.get("tags") or [])}
        released = model.get("released") or model.get("created") or 0
        items.append(
            {
                "id": model_id,
                "name": str(model.get("name") or model_id),
                "provider": str(model.get("owned_by") or model_id.split("/")[0]),
                "context": int(model.get("context_window") or 0),
                "modality": "",
                "open_weight": "open-weights" in tags,
                "reasoning": "reasoning" in tags,
                "created": _ts_date(released),
                "is_new": _is_new_ts(released, cutoff),
                "url": f"https://vercel.com/ai-gateway/models/{model_id}",
                "description": truncate(clean_html(model.get("description") or "", 280), 150),
            }
        )
    items.sort(key=lambda x: (x["is_new"], x["created"], x["context"]), reverse=True)
    return _finish_pool(result, "Vercel", len(models), items, new_days)


def fetch_kilo_free(new_days: int = 7) -> dict:
    """Kilo Code Gateway：isFree=true 的文本模型（跳过 ~ 别名与 auto 路由）。"""
    now = datetime.now(timezone.utc)
    result = _empty_pool("Kilo", now)
    try:
        resp = get(KILO_MODELS, timeout=20, retries=2)
        resp.raise_for_status()
        models = (resp.json() or {}).get("data") or []
    except Exception as exc:
        log(f"  [跳过] Kilo: {type(exc).__name__} {str(exc)[:80]}")
        return result

    cutoff = now.timestamp() - new_days * 86400
    skip_ids = {"kilo-auto/free", "openrouter/free", "kilo-auto/efficient", "kilo-auto/balanced", "kilo-auto/cheap"}
    items: list[dict] = []
    for model in models:
        model_id = str(model.get("id") or "")
        if not model_id or not model.get("isFree") or model_id.startswith("~") or model_id in skip_ids:
            continue
        if _NON_TEXT_RE.search(model_id):
            continue
        arch = model.get("architecture") or {}
        outputs = arch.get("output_modalities") or []
        if outputs and "text" not in outputs:
            continue
        created = model.get("created") or 0
        params = {str(p).lower() for p in (model.get("supported_parameters") or [])}
        items.append(
            {
                "id": model_id,
                "name": str(model.get("name") or model_id),
                "provider": model_id.split("/")[0],
                "context": int(model.get("context_length") or 0),
                "modality": "",
                "open_weight": bool(model.get("is_open_weight") or model.get("open_weights")),
                "reasoning": "reasoning" in params,
                "created": _ts_date(created),
                "is_new": _is_new_ts(created, cutoff),
                "url": f"https://kilocode.ai/models/{model_id}",
                "description": truncate(clean_html(model.get("description") or "", 280), 150),
            }
        )
    items.sort(key=lambda x: (x["is_new"], x["created"], x["context"]), reverse=True)
    return _finish_pool(result, "Kilo", len(models), items, new_days)


def _cost_prices(node) -> list[float]:
    """把 OpenCode 嵌套 cost 里所有 price 数值收集出来。"""
    values: list[float] = []

    def walk(value) -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                if key == "price" and isinstance(child, (int, float)):
                    values.append(float(child))
                else:
                    walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(node or {})
    return values


def fetch_opencode_free(new_days: int = 7) -> dict:
    """OpenCode Zen：type=chat 且 cost 中所有 price 均为 0 的模型。"""
    now = datetime.now(timezone.utc)
    result = _empty_pool("OpenCode", now)
    try:
        resp = get(OPENCODE_MODELS, timeout=20, retries=2)
        resp.raise_for_status()
        models = (resp.json() or {}).get("data") or []
    except Exception as exc:
        log(f"  [跳过] OpenCode: {type(exc).__name__} {str(exc)[:80]}")
        return result

    cutoff = now.timestamp() - new_days * 86400
    items: list[dict] = []
    for model in models:
        model_id = str(model.get("id") or "")
        if not model_id or model.get("type") != "chat" or _NON_TEXT_RE.search(model_id):
            continue
        prices = _cost_prices(model.get("cost"))
        if not prices or any(price != 0.0 for price in prices):
            continue
        modalities = model.get("modalities") or {}
        outputs = modalities.get("output") or []
        if outputs and "text" not in outputs:
            continue
        release_date = str(model.get("release_date") or "")
        created = model.get("created") or 0
        created_str = release_date if re.fullmatch(r"\d{4}-\d{2}-\d{2}", release_date) else _ts_date(created)
        caps = model.get("capabilities") or {}
        reasoning = caps.get("reasoning")
        reasoning_on = bool(reasoning.get("supported")) if isinstance(reasoning, dict) else bool(reasoning)
        items.append(
            {
                "id": model_id,
                "name": str(model.get("name") or model_id),
                "provider": str(model.get("owned_by") or "opencode"),
                "context": int((model.get("limit") or {}).get("context") or 0),
                "modality": "",
                "open_weight": bool(model.get("open_weights")),
                "reasoning": reasoning_on,
                "created": created_str,
                "is_new": bool(created_str) and created_str >= _cutoff_date(now, new_days),
                "url": "https://opencode.ai/zen",
                "description": truncate(clean_html(model.get("description") or "", 280), 150),
            }
        )
    items.sort(key=lambda x: (x["is_new"], x["created"]), reverse=True)
    return _finish_pool(result, "OpenCode", len(models), items, new_days)


def _cutoff_date(now: datetime, days: int) -> str:
    return datetime.fromtimestamp(now.timestamp() - days * 86400, tz=timezone.utc).strftime("%Y-%m-%d")


def _airforce_date(model_id: str) -> str:
    """从 AirForce 模型 ID 末尾的 YYMM 推断版本年月，如 -2512 → 2025-12-01。"""
    match = re.search(r"-(\d{2})(0[1-9]|1[0-2])$", model_id or "")
    if not match:
        return ""
    return f"20{match.group(1)}-{match.group(2)}-01"


def fetch_airforce_free(new_days: int = 7) -> dict:
    """AirForce：tier=free 的对话模型，跳过 suno 音乐与重复的日期 / latest 别名。"""
    now = datetime.now(timezone.utc)
    result = _empty_pool("AirForce", now)
    try:
        resp = get(AIRFORCE_MODELS, timeout=20, retries=2)
        resp.raise_for_status()
        models = (resp.json() or {}).get("data") or []
    except Exception as exc:
        log(f"  [跳过] AirForce: {type(exc).__name__} {str(exc)[:80]}")
        return result

    free_models = [
        model for model in models
        if model.get("tier") == "free"
        and "free" in (model.get("access_tiers") or [])
        and model.get("supports_chat")
        and not _NON_TEXT_RE.search(str(model.get("id") or ""))
    ]
    dated_bases: set[str] = set()
    for model in free_models:
        match = re.match(r"^(.*?)-\d{4}$", str(model.get("id") or ""))
        if match:
            dated_bases.add(match.group(1))

    items: list[dict] = []
    for model in free_models:
        model_id = str(model.get("id") or "")
        if not model_id or model_id.endswith("-latest") or model_id.endswith("-fim-latest") or model_id in dated_bases:
            continue
        created = model.get("created") or 0
        # AirForce 的 created 是列表入库时间，真实版本看 ID 末尾的 YYMM（如 -2512）
        dated = _airforce_date(model_id)
        created_str = dated or _ts_date(created)
        items.append(
            {
                "id": model_id,
                "name": str(model.get("display_name") or model_id),
                "provider": str(model.get("owned_by") or model_id.split("-")[0]),
                "context": int(model.get("context_length") or 0),
                "modality": "",
                "open_weight": False,
                "reasoning": bool(model.get("supports_reasoning")),
                "created": created_str,
                "is_new": bool(dated) and dated >= _cutoff_date(now, new_days),
                "url": "https://api.airforce",
                "description": f"Mistral 系免费档 · {model.get('owned_by') or ''}".strip(" ·"),
            }
        )
    items.sort(key=lambda x: (x["is_new"], x["created"]), reverse=True)
    return _finish_pool(result, "AirForce", len(models), items, new_days)


def fetch_pollinations_free(new_days: int = 7) -> dict:
    """Pollinations：text 接口的匿名免费档模型（返回 list 而非 dict）。"""
    now = datetime.now(timezone.utc)
    result = _empty_pool("Pollinations", now)
    try:
        resp = get(POLLINATIONS_MODELS, timeout=20, retries=2)
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:
        log(f"  [跳过] Pollinations: {type(exc).__name__} {str(exc)[:80]}")
        return result

    models = data if isinstance(data, list) else (data or {}).get("data") or []
    items: list[dict] = []
    for model in models:
        if not isinstance(model, dict) or model.get("tier") != "anonymous":
            continue
        model_id = str(model.get("name") or model.get("id") or "")
        if not model_id or _NON_TEXT_RE.search(model_id):
            continue
        outputs = model.get("output_modalities") or []
        if outputs and "text" not in outputs:
            continue
        items.append(
            {
                "id": model_id,
                "name": model_id,
                "provider": "pollinations",
                "context": 0,
                "modality": "",
                "open_weight": False,
                "reasoning": bool(model.get("reasoning")),
                "created": "",
                "is_new": False,
                "url": "https://pollinations.ai",
                "description": truncate(clean_html(model.get("description") or "", 280), 150),
            }
        )
    return _finish_pool(result, "Pollinations", len(models), items, new_days)


# ---------------------------------------------------------------- 合并 / 去重

def model_key(model_id: str) -> str:
    """合并用的规范化键：去 ~ 前缀、:free / -free 后缀与组织前缀。"""
    text = str(model_id or "").strip().lower().lstrip("~")
    text = text.split("/")[-1]
    text = re.sub(r"(:free|-free)$", "", text)
    return text.strip()


def merge_models(source_results: list[dict]) -> list[dict]:
    """跨来源合并同一模型（按规范化键），合并来源、上下文、上架日期，算强度分。"""
    groups: dict[str, list[tuple[str, dict]]] = {}
    for result in source_results:
        source = str(result.get("source") or "")
        for item in result.get("items") or []:
            if not item.get("id"):
                continue
            key = model_key(item["id"])
            if not key:
                continue
            groups.setdefault(key, []).append((source, item))

    merged: list[dict] = []
    for entries in groups.values():
        entries.sort(
            key=lambda pair: (
                _SOURCE_PRIORITY.get(pair[0], 99),
                pair[1].get("id", ""),
            )
        )
        primary_source, primary = entries[0]
        sources: list[str] = []
        for source, _ in entries:
            if source and source not in sources:
                sources.append(source)
        sources.sort(key=lambda name: _SOURCE_PRIORITY.get(name, 99))

        description = ""
        for _, item in entries:
            if item.get("description"):
                description = str(item["description"])
                break

        record = {
            "id": str(primary.get("id") or ""),
            "name": str(primary.get("name") or primary.get("id") or ""),
            "provider": str(primary.get("provider") or ""),
            "url": str(primary.get("url") or ""),
            "source": primary_source,
            "sources": sources,
            "context": max(int(item.get("context") or 0) for _, item in entries),
            "created": max(str(item.get("created") or "") for _, item in entries),
            "is_new": any(bool(item.get("is_new")) for _, item in entries),
            "open_weight": any(bool(item.get("open_weight")) for _, item in entries),
            "reasoning": any(bool(item.get("reasoning")) for _, item in entries),
            "modality": str(primary.get("modality") or ""),
            "description": description,
        }
        record["power"] = model_power(record)
        merged.append(record)

    merged.sort(
        key=lambda row: (
            -int(row.get("power") or 0),
            row.get("created") or "",
            row.get("context") or 0,
            row.get("id") or "",
        )
    )
    return merged


def fetch_pools(new_days: int = 7) -> tuple[dict, dict]:
    """并发拉取全部模型接口，合并去重后返回 (池, 各来源统计)。"""
    started = time.time()
    log(f"拉取 {len(MODEL_SOURCES)} 个公开模型接口的免费模型 ...")
    fetchers = (
        ("OpenRouter", fetch_openrouter_free),
        ("魔搭", fetch_modelscope_free),
        ("Vercel", fetch_vercel_free),
        ("Kilo", fetch_kilo_free),
        ("OpenCode", fetch_opencode_free),
        ("AirForce", fetch_airforce_free),
        ("Pollinations", fetch_pollinations_free),
    )
    now = datetime.now(timezone.utc)
    by_source: dict[str, dict] = {}
    with futures.ThreadPoolExecutor(max_workers=len(fetchers)) as pool:
        future_map = {pool.submit(fn, new_days): name for name, fn in fetchers}
        for future in futures.as_completed(future_map):
            name = future_map[future]
            try:
                by_source[name] = future.result()
            except Exception as exc:
                log(f"  [失败] {name}: {type(exc).__name__} {exc}")
                by_source[name] = _empty_pool(name, now)

    ordered = [by_source[name] for name, _ in fetchers]
    raw_count = sum(len(result.get("items") or []) for result in ordered)
    items = merge_models(ordered)
    model_sources = {
        result["source"]: {
            "total": int(result.get("total") or 0),
            "free": int(result.get("free") or 0),
            "new": int(result.get("new") or 0),
        }
        for result in ordered
    }
    pool = {
        "fetched_at": now.isoformat(timespec="seconds"),
        "total": sum(int(result.get("total") or 0) for result in ordered),
        "free": len(items),
        "new": sum(1 for item in items if item.get("is_new")),
        "raw": raw_count,
        "sources": model_sources,
        "items": items,
    }
    stats = {
        "model_sources": model_sources,
        "model_total": pool["total"],
        "model_merged": len(items),
        "model_raw": raw_count,
        "free_channels": len(FREE_TIERS),
    }
    log(
        f"模型池：原始 {raw_count} 条 → 合并去重 {len(items)} 个免费模型"
        f"（近 {new_days} 天新增 {pool['new']} 个），用时 {time.time() - started:.1f}s"
    )
    return pool, stats


# ---------------------------------------------------------------- 清单 / 汇总 / 对比

def catalog() -> dict[str, list[dict]]:
    """人工维护的免费渠道清单，按地区分组。"""
    groups: dict[str, list[dict]] = {"国内": [], "海外": []}
    for tier in FREE_TIERS:
        groups.setdefault(tier.region, []).append(
            {
                "name": tier.name,
                "region": tier.region,
                "group": tier.group,
                "method": tier.kind,
                "models": tier.models,
                "quota": tier.quota,
                "api_base": tier.api_base,
                "console": tier.console,
                "note": tier.note,
            }
        )
    return groups


def previous_report() -> dict:
    """读上一期 ai.json：用来算免费模型池的新增 / 下架，也用来续写 history。"""
    path = OUTPUT_DIR / "ai.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _prev_is_recent(prev: dict, days: int = 10) -> bool:
    """上一期在最近几天内才适合做「新增 / 下架」对比，隔太久只按 7 天窗口算新增。"""
    try:
        prev_date = datetime.strptime(prev.get("date", ""), "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return False
    return (datetime.now(timezone.utc) - prev_date).days <= days


def diff_pool(prev: dict, pool: dict) -> dict:
    """对比上一期：新增（近 7 天 created 或新出现）与已下架/转收费。"""
    recent = _prev_is_recent(prev)
    current_items = pool.get("items") or []
    current_by_key = {model_key(item.get("id", "")): item for item in current_items if item.get("id")}

    prev_all: list[dict] = []
    if prev.get("models"):
        prev_all = [item for item in prev.get("models") or [] if isinstance(item, dict) and item.get("id")]
    else:  # 兼容旧版 ai.json（free_models.items + domestic.items）
        prev_pool = prev.get("free_models") or {}
        prev_all = [i for i in (prev_pool.get("items") or []) if isinstance(i, dict) and i.get("id")]
        prev_all += [i for i in ((prev_pool.get("domestic") or {}).get("items") or []) if isinstance(i, dict) and i.get("id")]
    # 旧版没有 sources 字段（只抓了 OpenRouter / 魔搭）：首期迁移不用「新出现」硬标新增，只认近 7 天 is_new
    prev_models = prev_all if any("sources" in item for item in prev_all) else []
    prev_keys = {model_key(item.get("id", "")) for item in prev_models if item.get("id")}
    prev_keys.discard("")

    added: list[dict] = []
    for key, item in current_by_key.items():
        if item.get("is_new") or (recent and prev_keys and key not in prev_keys):
            added.append(
                {
                    "id": item.get("id", ""),
                    "name": item.get("name") or item.get("id"),
                    "url": item.get("url", ""),
                    "sources": item.get("sources") or [],
                }
            )
    added.sort(
        key=lambda row: (
            -int(current_by_key.get(model_key(row["id"]), {}).get("power") or 0),
            row["id"],
        )
    )

    removed: list[dict] = []
    if recent and prev_models and prev_keys:
        for item in prev_models:
            key = model_key(item.get("id", ""))
            if not key or key in current_by_key:
                continue
            removed.append(
                {
                    "id": item.get("id", ""),
                    "name": item.get("name") or item.get("id"),
                }
            )
    return {"added": added, "removed": removed, "domestic": {"added": [], "removed": []}}


def unified_models(pool: dict, diff: dict | None = None) -> list[dict]:
    """把合并后的免费模型按强度分由高到低排列，并合并上一期新增标记。"""
    added_keys = {model_key(entry.get("id", "")) for entry in ((diff or {}).get("added") or [])}
    rows: list[dict] = []
    for item in pool.get("items") or []:
        row = dict(item)
        row["is_new"] = bool(item.get("is_new")) or model_key(item.get("id", "")) in added_keys
        rows.append(row)
    rows.sort(
        key=lambda row: (
            -int(row.get("power") or 0),
            row.get("created") or "",
            row.get("context") or 0,
            row.get("id") or "",
        )
    )
    return rows


def history_entry(
    date_str: str,
    title: str,
    channels: dict,
    models: list[dict],
    news: dict,
    prev: dict,
) -> list[dict]:
    """把上一期 history 并进来，按日期倒序保留最近 14 天。"""
    rows = [
        {
            "date": date_str,
            "title": title,
            "channels": sum(len(v or []) for v in channels.values()),
            "models": len(models),
            "new_models": sum(1 for model in models if model.get("is_new")),
            "news": int((news or {}).get("count") or 0),
        }
    ]
    for entry in prev.get("history") or []:
        if not isinstance(entry, dict) or not entry.get("date") or entry["date"] == date_str:
            continue
        rows.append(entry)
    rows.sort(key=lambda e: e.get("date", ""), reverse=True)
    return rows[:14]
