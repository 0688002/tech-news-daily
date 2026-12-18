"""免费 AI API 日报：抓取免费额度 / 免费模型相关消息 + OpenRouter 免费模型池。

和主刊（技术精选）完全独立的一条流水线，只关心「哪里能免费调 AI API」。
"""
from __future__ import annotations

import calendar
import concurrent.futures as futures
import json
import math
import re
import time
from datetime import datetime, timezone
from typing import Iterable
from urllib.parse import quote

import feedparser

from .common import clean_html, clean_title, get, log, truncate
from .config import OUTPUT_DIR
from .freeai_sources import (
    FEEDS,
    FREE_TIERS,
    GOOGLE_NEWS,
    GOOGLE_NEWS_URL,
    HN_QUERIES,
    HN_SEARCH,
    MODELSCOPE_MODELS,
    OPENROUTER_MODELS,
    FreeFeed,
)
from .rank import dedupe

# ---------------------------------------------------------------- 关键词

STRONG_TERMS: tuple[str, ...] = (
    "free api", "free apis", "free tier", "free tiers", "free token", "free tokens",
    "free credit", "free credits", "free model", "free models", "free llm", "free llms",
    "free inference", "no credit card", "openrouter free", "generous free",
    "免费 api", "免费api", "免费接口", "免费调用", "免费额度", "免费模型", "免费开放",
    "免费领取", "免费试用", "免费token", "免费 token", "免费体验", "白嫖", "限免",
    "赠送额度", "体验金", "免费推理", "免费版 api", "限时免费", "永久免费", "免费使用",
    "api pricing", "price cut", "pricing cut", "api 价格", "api 定价", "api 降价",
)
FREE_TERMS: tuple[str, ...] = ("free", "免费", "白嫖", "限免", "试用", "体验金", "赠送", "trial", "credits")
API_TERMS: tuple[str, ...] = (
    "api", "接口", "调用", "endpoint", "token", "key", "密钥", "开放平台", "sdk", "compatible",
)
AI_TERMS: tuple[str, ...] = (
    "ai", "llm", "大模型", "模型", "gpt", "openai", "claude", "gemini", "qwen", "通义",
    "deepseek", "glm", "智谱", "kimi", "minimax", "doubao", "豆包", "文心", "混元", "llama",
    "mistral", "gemma", "ollama", "hugging", "huggingface", "推理", "agent", "智能体",
    "multimodal", "多模态", "生成式", "生成模型",
)


def _hit(term: str, text: str) -> bool:
    """拉丁词按词边界匹配，避免 free 命中 carefree、api 命中 rapid。"""
    if term.isascii():
        return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text) is not None
    return term in text


def _hits(terms: Iterable[str], text: str) -> int:
    return sum(1 for term in terms if _hit(term, text))


def relevance(title: str, summary: str = "") -> float:
    """返回相关度系数，0 表示与「免费 AI API」无关，直接丢弃。

    只看标题里的「免费」信号，摘要只用来补 AI / API 语境：
    摘要里顺带提一句 free 的文章太多，放进来全是噪声。
    """
    t = (title or "").lower()
    s = (summary or "").lower()
    if not t:
        return 0.0
    ai_in_title = _hits(AI_TERMS, t)
    ai_in_summary = _hits(AI_TERMS, s)
    if ai_in_title == 0 and ai_in_summary == 0:
        return 0.0

    strong = _hits(STRONG_TERMS, t)
    free = _hits(FREE_TERMS, t)
    api_title = _hits(API_TERMS, t)
    api_summary = _hits(API_TERMS, s)

    if strong and (ai_in_title or ai_in_summary):
        return 1.0 + min(strong, 3) * 0.22 + (0.12 if api_title or api_summary else 0.0)
    if free and ai_in_title and (api_title or api_summary):
        return 0.55 + (0.1 if api_title else 0.0)
    return 0.0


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
) -> dict | None:
    title = clean_title(title)
    url = (url or "").strip()
    if not title or not url.startswith("http"):
        return None
    rel = relevance(title, summary)
    if rel <= 0:
        return None
    published = published or datetime.now(timezone.utc)
    return {
        "title": title,
        "url": url,
        "source": source,
        "region": region,
        "summary": clean_html(summary, 360),
        "hot": float(hot or 0),
        "weight": float(weight or 1.0),
        "relevance": rel,
        "published": published.isoformat(),
    }


def _score(item: dict) -> float:
    age = _age_hours(datetime.fromisoformat(item["published"]))
    recency = 0.45 + 0.55 * math.exp(-age / 36.0)
    heat = 1.0 + 0.35 * math.log1p(max(item.get("hot", 0.0), 0.0))
    domestic = 1.08 if item.get("region") == "国内" else 1.0
    return item.get("weight", 1.0) * recency * heat * domestic * item.get("relevance", 1.0)


# ---------------------------------------------------------------- RSS

def fetch_feed(feed: FreeFeed, max_age_hours: float) -> list[dict]:
    try:
        resp = get(feed.url, timeout=25, retries=1)
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
    except Exception as exc:
        log(f"  [跳过] {feed.name}: {type(exc).__name__} {str(exc)[:80]}")
        return []

    items: list[dict] = []
    for entry in (parsed.entries or [])[: feed.limit * 3]:
        published = None
        for key in ("published_parsed", "updated_parsed", "created_parsed"):
            published = _struct_dt(entry.get(key))
            if published:
                break
        if published and _age_hours(published) > max_age_hours:
            continue
        summary = entry.get("summary") or entry.get("description") or ""
        if not summary:
            content = entry.get("content") or []
            if isinstance(content, list) and content:
                summary = content[0].get("value", "")
        item = _make(
            entry.get("title", ""),
            entry.get("link", ""),
            feed.name,
            feed.region,
            summary,
            published,
            hot=0,
            weight=feed.weight,
        )
        if item:
            items.append(item)
        if len(items) >= feed.limit:
            break
    log(f"  {feed.name}: {len(items)} 条相关")
    return items


# ---------------------------------------------------------------- Hacker News

def fetch_hn(max_age_hours: float) -> list[dict]:
    since = int(time.time() - max_age_hours * 3600)
    items: list[dict] = []

    def one(query: str) -> list[dict]:
        url = HN_SEARCH.format(query=query.replace(" ", "%20"), since=since)
        try:
            resp = get(url, timeout=25, retries=2)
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
                if hit.get("url"):
                    item["comments_url"] = fallback_url
                out.append(item)
        return out

    with futures.ThreadPoolExecutor(max_workers=4) as pool:
        for batch in pool.map(one, HN_QUERIES):
            items.extend(batch)
    log(f"  Hacker News 搜索: {len(items)} 条相关")
    return items


# ---------------------------------------------------------------- Google News

def fetch_google_news(max_age_hours: float) -> list[dict]:
    """Google News RSS 搜索：补国内媒体和海外媒体里没被 RSS 覆盖的免费 API 消息。"""

    def one(spec: tuple[str, str, str, str, str]) -> list[dict]:
        query, hl, gl, ceid, region = spec
        url = GOOGLE_NEWS_URL.format(query=quote(query), hl=hl, gl=gl, ceid=ceid)
        try:
            resp = get(url, timeout=25, retries=1)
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
                entry.get("link", ""),
                source,
                region,
                entry.get("summary") or "",
                published,
                hot=0,
                weight=0.98,
            )
            if item:
                out.append(item)
        return out

    items: list[dict] = []
    with futures.ThreadPoolExecutor(max_workers=4) as pool:
        for batch in pool.map(one, GOOGLE_NEWS):
            items.extend(batch)
    log(f"  Google News 搜索: {len(items)} 条相关")
    return items


# ---------------------------------------------------------------- OpenRouter 免费模型池

def _free_model(model: dict) -> bool:
    pricing = model.get("pricing") or {}
    try:
        prompt = float(pricing.get("prompt") or 1)
        completion = float(pricing.get("completion") or 1)
    except (TypeError, ValueError):
        return False
    return prompt == 0.0 and completion == 0.0


def fetch_openrouter_free(new_days: int = 7) -> dict:
    """实时拉 OpenRouter 模型表，筛出 prompt / completion 都为 0 的文本模型。"""
    now = datetime.now(timezone.utc)
    result = {"items": [], "total": 0, "free": 0, "new": 0, "fetched_at": now.isoformat(timespec="seconds")}
    try:
        resp = get(OPENROUTER_MODELS, timeout=45, retries=2)
        resp.raise_for_status()
        models = (resp.json() or {}).get("data") or []
    except Exception as exc:
        log(f"  [跳过] OpenRouter 模型表: {type(exc).__name__} {str(exc)[:80]}")
        return result

    result["total"] = len(models)
    recent_cutoff = now.timestamp() - new_days * 86400
    items: list[dict] = []
    for model in models:
        model_id = str(model.get("id") or "")
        if not model_id or model_id.startswith("~") or not _free_model(model):
            continue
        arch = model.get("architecture") or {}
        outputs = arch.get("output_modalities") or []
        if outputs and "text" not in outputs:
            continue  # 音乐 / 图像类免费模型不进 API 池
        created = model.get("created") or 0
        try:
            created_dt = datetime.fromtimestamp(float(created), tz=timezone.utc)
        except (TypeError, ValueError, OverflowError):
            created_dt = now
        items.append(
            {
                "id": model_id,
                "name": str(model.get("name") or model_id),
                "provider": model_id.split("/")[0],
                "context": int(model.get("context_length") or 0),
                "modality": str(arch.get("modality") or ""),
                "open_weight": bool(model.get("is_open_weight")),
                "created": created_dt.strftime("%Y-%m-%d"),
                "is_new": float(created) >= recent_cutoff,
                "url": f"https://openrouter.ai/{model_id}",
                "description": truncate(clean_html(model.get("description") or "", 280), 150),
            }
        )
    items.sort(key=lambda x: (x["is_new"], x["created"], x["context"]), reverse=True)
    result.update(
        {
            "items": items,
            "free": len(items),
            "new": sum(1 for item in items if item["is_new"]),
        }
    )
    log(f"  OpenRouter: 共 {result['total']} 个模型，免费 {result['free']} 个，近 {new_days} 天新增 {result['new']} 个")
    return result


def fetch_modelscope_free(new_days: int = 7) -> dict:
    """魔搭免费推理 API 的可用模型列表（公开接口，不需要 Key）。"""
    now = datetime.now(timezone.utc)
    result = {
        "source": "魔搭 ModelScope 免费推理 API",
        "endpoint": "https://api-inference.modelscope.cn/v1",
        "items": [],
        "count": 0,
        "new": 0,
        "fetched_at": now.isoformat(timespec="seconds"),
    }
    try:
        resp = get(MODELSCOPE_MODELS, timeout=30, retries=2)
        resp.raise_for_status()
        data = (resp.json() or {}).get("data") or []
    except Exception as exc:
        log(f"  [跳过] 魔搭免费推理 API: {type(exc).__name__} {str(exc)[:80]}")
        return result

    cutoff = now.timestamp() - new_days * 86400
    items: list[dict] = []
    for model in data:
        model_id = str(model.get("id") or "")
        if not model_id:
            continue
        try:
            created_dt = datetime.fromtimestamp(float(model.get("created") or 0), tz=timezone.utc)
        except (TypeError, ValueError, OverflowError):
            created_dt = now
        items.append(
            {
                "id": model_id,
                "name": model_id.split("/")[-1],
                "provider": model_id.split("/")[0],
                "created": created_dt.strftime("%Y-%m-%d"),
                "is_new": float(model.get("created") or 0) >= cutoff,
                "url": f"https://modelscope.cn/models/{model_id}",
            }
        )
    items.sort(key=lambda x: (x["is_new"], x["created"]), reverse=True)
    result.update(
        {
            "items": items,
            "count": len(items),
            "new": sum(1 for item in items if item["is_new"]),
        }
    )
    log(f"  魔搭免费推理 API: {result['count']} 个可用模型，近 {new_days} 天新增 {result['new']} 个")
    return result


# ---------------------------------------------------------------- 汇总 / 排序

def catalog() -> dict[str, list[dict]]:
    """人工维护的免费额度清单，按地区分组。"""
    groups: dict[str, list[dict]] = {"国内": [], "海外": []}
    for tier in FREE_TIERS:
        groups.setdefault(tier.region, []).append(
            {
                "name": tier.name,
                "region": tier.region,
                "kind": tier.kind,
                "models": tier.models,
                "quota": tier.quota,
                "api_base": tier.api_base,
                "console": tier.console,
                "note": tier.note,
            }
        )
    return groups


def collect(settings) -> tuple[list[dict], dict, dict]:
    """抓 RSS + HN + OpenRouter，返回 (候选消息, 免费模型池, 各源统计)。"""
    started = time.time()
    stats: dict[str, int] = {}
    raw: list[dict] = []

    log("抓取免费 AI API 相关 RSS ...")
    with futures.ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda f: (f.name, fetch_feed(f, settings.max_age_hours)), FEEDS))
    for name, items in results:
        stats[name] = len(items)
        raw.extend(items)

    log("搜索 Hacker News / Google News ...")

    def _safe(fn, label: str) -> list[dict]:
        try:
            return fn(settings.max_age_hours)
        except Exception as exc:
            log(f"  [失败] {label}: {type(exc).__name__} {exc}")
            return []

    with futures.ThreadPoolExecutor(max_workers=2) as pool_ex:
        hn_fut = pool_ex.submit(_safe, fetch_hn, "Hacker News")
        gn_fut = pool_ex.submit(_safe, fetch_google_news, "Google News")
        hn_items = hn_fut.result()
        gn_items = gn_fut.result()
    stats["Hacker News"] = len(hn_items)
    stats["Google News"] = len(gn_items)
    raw.extend(hn_items)
    raw.extend(gn_items)

    log("拉取 OpenRouter / 魔搭 免费模型池 ...")
    pool = fetch_openrouter_free()
    try:
        pool["domestic"] = fetch_modelscope_free()
    except Exception as exc:
        log(f"  [失败] 魔搭免费推理 API: {type(exc).__name__} {exc}")
        pool["domestic"] = {"items": [], "count": 0, "new": 0}
    stats["OpenRouter 免费模型"] = pool.get("free", 0)
    stats["魔搭免费模型"] = (pool.get("domestic") or {}).get("count", 0)

    log(f"抓取完成：{len(raw)} 条相关候选，用时 {time.time() - started:.1f}s")
    return raw, pool, stats


def rank(items: list[dict], limit: int) -> list[dict]:
    """去重、打分、控配额：单源最多 3 条，尽量国内海外都有。"""
    items = [item for item in dedupe(items) if item.get("relevance", 0) > 0]
    for item in items:
        item["_score"] = _score(item)
    items.sort(key=lambda x: x["_score"], reverse=True)

    picked: list[dict] = []
    by_source: dict[str, int] = {}
    for item in items:
        if len(picked) >= limit:
            break
        if by_source.get(item["source"], 0) >= 3:
            continue
        picked.append(item)
        by_source[item["source"]] = by_source.get(item["source"], 0) + 1

    # 两个地区都出现过才考虑均衡；某一区确实没有相关新闻就不硬凑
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

    log(
        "相关候选分布："
        + "、".join(f"{k} {v}" for k, v in sorted(by_source.items(), key=lambda kv: -kv[1]))
        + f"；国内 {sum(1 for i in picked if i['region'] == '国内')} 条"
    )
    return picked


def previous_report() -> dict:
    """读上一期 ai.json：用来算免费模型池的下架项，也用来续写 history。"""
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
    prev_pool = prev.get("free_models") or {}
    recent = _prev_is_recent(prev)

    prev_items = prev_pool.get("items") or []
    prev_ids = {str(item.get("id")) for item in prev_items if item.get("id")}
    current_ids = {item["id"] for item in pool.get("items", [])}
    added = [
        {"id": item["id"], "name": item["name"], "url": item["url"]}
        for item in pool.get("items", [])
        if item.get("is_new") or (recent and prev_ids and item["id"] not in prev_ids)
    ]
    removed = (
        [
            {"id": item.get("id"), "name": item.get("name") or item.get("id")}
            for item in prev_items
            if item.get("id") and str(item.get("id")) not in current_ids
        ]
        if recent
        else []
    )

    # 魔搭（国内免费推理 API）
    prev_dom = ((prev_pool.get("domestic") or {}).get("items")) or []
    dom_items = (pool.get("domestic") or {}).get("items") or []
    prev_dom_ids = {str(item.get("id")) for item in prev_dom if item.get("id")}
    dom_ids = {item["id"] for item in dom_items}
    dom_added = [
        {"id": item["id"], "name": item["name"], "url": item["url"]}
        for item in dom_items
        if item.get("is_new") or (recent and prev_dom_ids and item["id"] not in prev_dom_ids)
    ]
    dom_removed = (
        [
            {"id": item.get("id"), "name": item.get("name") or item.get("id")}
            for item in prev_dom
            if item.get("id") and str(item.get("id")) not in dom_ids
        ]
        if recent
        else []
    )
    return {
        "added": added,
        "removed": removed,
        "domestic": {"added": dom_added, "removed": dom_removed},
    }


def history_entry(date_str: str, report: dict, prev: dict) -> list[dict]:
    """把上一期 history 并进来，按日期倒序保留最近 14 天。"""
    rows = [
        {
            "date": date_str,
            "title": report.get("title", ""),
            "highlights": [h.get("headline", "") for h in report.get("highlights", [])][:8],
        }
    ]
    for entry in prev.get("history") or []:
        if not isinstance(entry, dict) or not entry.get("date") or entry["date"] == date_str:
            continue
        rows.append(entry)
    rows.sort(key=lambda e: e.get("date", ""), reverse=True)
    return rows[:14]
