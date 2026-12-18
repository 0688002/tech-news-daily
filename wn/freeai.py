"""免费 AI API 清单：拉 OpenRouter / 魔搭的免费模型池 + 人工维护的免费渠道清单。

和主刊（技术精选）完全独立，只列「哪里能免费调 AI API、免费模型、免费方式、免费量」，不整理新闻。
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone

from .common import clean_html, get, log, truncate
from .config import OUTPUT_DIR
from .freeai_sources import (
    FREE_TIERS,
    METHOD_GROUPS,
    MODELSCOPE_MODELS,
    OPENROUTER_MODELS,
)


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


# ---------------------------------------------------------------- 清单 / 汇总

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


def methods_index(channels: dict[str, list[dict]]) -> list[dict]:
    """按免费方式大类汇总渠道，方便速查。"""
    rows: list[dict] = []
    for group in METHOD_GROUPS:
        items: list[dict] = []
        for region in ("国内", "海外"):
            for ch in channels.get(region) or []:
                if ch.get("group") == group:
                    items.append({"name": ch.get("name", ""), "region": region, "method": ch.get("method", "")})
        if items:
            rows.append({"group": group, "count": len(items), "items": items})
    # 清单里出现但 METHOD_GROUPS 没列到的方式，兜底追加不丢
    known = {row["group"] for row in rows}
    for region in ("国内", "海外"):
        for ch in channels.get(region) or []:
            group = ch.get("group") or "其他"
            if group in known or not group:
                continue
            known.add(group)
            rows.append({"group": group, "count": 1, "items": [{"name": ch.get("name", ""), "region": region, "method": ch.get("method", "")}]})
    return rows


def fetch_pools() -> tuple[dict, dict]:
    """拉免费模型池，返回 (池, 各来源数量统计)。"""
    started = time.time()
    log("拉取 OpenRouter / 魔搭 免费模型池 ...")
    pool = fetch_openrouter_free()
    try:
        pool["domestic"] = fetch_modelscope_free()
    except Exception as exc:
        log(f"  [失败] 魔搭免费推理 API: {type(exc).__name__} {exc}")
        pool["domestic"] = {"items": [], "count": 0, "new": 0}
    stats = {
        "OpenRouter 模型总数": pool.get("total", 0),
        "OpenRouter 免费模型": pool.get("free", 0),
        "魔搭免费模型": (pool.get("domestic") or {}).get("count", 0),
        "清单渠道数": len(FREE_TIERS),
    }
    log(f"完成，用时 {time.time() - started:.1f}s")
    return pool, stats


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


def unified_models(pool: dict, diff: dict | None = None) -> list[dict]:
    """把 OpenRouter 与魔搭的免费模型合成一张列表，按上架时间倒序（最近更新的在前）。"""
    added_ids = set()
    if diff:
        added_ids = {e.get("id") for e in (diff.get("added") or [])}
        added_ids |= {e.get("id") for e in ((diff.get("domestic") or {}).get("added") or [])}
    rows: list[dict] = []
    for item in pool.get("items") or []:
        rows.append(
            {
                "id": item.get("id", ""),
                "url": item.get("url", ""),
                "source": "OpenRouter",
                "context": int(item.get("context") or 0),
                "created": item.get("created", ""),
                "is_new": bool(item.get("is_new")) or item.get("id") in added_ids,
                "open_weight": bool(item.get("open_weight")),
                "modality": str(item.get("modality") or ""),
            }
        )
    for item in ((pool.get("domestic") or {}).get("items")) or []:
        rows.append(
            {
                "id": item.get("id", ""),
                "url": item.get("url", ""),
                "source": "魔搭",
                "context": 0,
                "created": item.get("created", ""),
                "is_new": bool(item.get("is_new")) or item.get("id") in added_ids,
                "open_weight": False,
                "modality": "",
            }
        )
    rows.sort(key=lambda r: (r["created"], r["is_new"], r["context"]), reverse=True)
    return rows


def history_entry(date_str: str, title: str, channels: dict, pool: dict, prev: dict) -> list[dict]:
    """把上一期 history 并进来，按日期倒序保留最近 14 天。"""
    total_channels = sum(len(v or []) for v in channels.values())
    dom = pool.get("domestic") or {}
    rows = [
        {
            "date": date_str,
            "title": title,
            "channels": total_channels,
            "openrouter_free": pool.get("free", 0),
            "modelscope_free": dom.get("count", 0),
        }
    ]
    for entry in prev.get("history") or []:
        if not isinstance(entry, dict) or not entry.get("date") or entry["date"] == date_str:
            continue
        rows.append(entry)
    rows.sort(key=lambda e: e.get("date", ""), reverse=True)
    return rows[:14]
