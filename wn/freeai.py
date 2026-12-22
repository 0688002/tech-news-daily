"""免费 AI API 清单：多来源实时模型池 + 人工维护的免费渠道清单。

只列「哪里能免费调 AI API、哪些免费模型、免费方式、免费量」，
不调用任何大模型；模型按上架时间由新到旧排列。
"""
from __future__ import annotations

import concurrent.futures as futures
import json
import re
import time
from datetime import datetime, timezone
from urllib.parse import quote

from .common import clean_html, get, log, truncate
from .config import OUTPUT_DIR
from .freeai_discover import discover_channels
from .freeai_quota import SOURCE_CHANNELS, platform_name, quota_for
from .freeai_sources import (
    AIRFORCE_MODELS,
    KILO_MODELS,
    MODELSCOPE_MODELS,
    MODELSCOPE_MODEL_DETAIL,
    OPENCODE_MODELS,
    OPENROUTER_MODELS,
    POLLINATIONS_MODELS,
    VERCEL_MODELS,
)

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

# ---------------------------------------------------------------- 免费模型筛选
# 清单只留「今天就能免费调、且值得推荐」的通用对话模型：
# 小参数模型、非对话专用模型、查不到出处的匿名代号模型都筛掉。

# 总参数下限：低于这个量级的模型能力有限，不如直接用大模型
MIN_TOTAL_PARAMS_B = 20.0

# 页面「近期大参数模型」的展示门槛：最近多少天内上架 + 至少多大参数
FEATURED_DAYS = 30
LARGE_PARAMS_B = 100.0

# 名字里的总参数，如 35B / 1.7b / 550B；前面带 A 的是激活参数（A3B、A10B），不算总参数
_TOTAL_PARAMS_RE = re.compile(r"(?<![Aa\d.])(\d+(?:\.\d+)?)\s*[bB](?![a-zA-Z0-9])")

# 小参数档位词；MiniMax 是品牌名，不能当小模型处理
_SMALL_WORD_RE = re.compile(r"mini|lite|nano|tiny|small", re.I)
_SMALL_WORD_EXEMPT_RE = re.compile(r"minimax", re.I)

# 非对话 / 专用用途模型：基座续写、文本转 SQL、意图分类、评测打分、LoRA 微调适配器
# （-lora 结尾的是别人训练的微调适配器，必须挂到基座上才能用，不是可独立调用的模型）
_SPECIALIZED_RE = re.compile(
    r"[-_]PT\b|xiyansql|compassjudger|embed|rerank|moderation|medical|ocr|fim|intent|[-_]lora\b", re.I
)

# 匿名代号模型：名字看不出是谁家的什么模型，无法判断能力与稳定性，不做推荐
_CODENAME_RE = re.compile(
    r"^(stealth|reflection|scaledown|early-access|prime-intellect|subq|muse-ember|medaibase)\b|"
    r"toolcall|intellect-\d|openai-fast|big-pickle|iceman|hy4-flash|subq-savant|muse-ember|mimo-v\d|EA-\d",
    re.I,
)

# AirForce 接口的 created 是请求时间而非上架时间，这里用模型 ID + 官方发布日期校准
AIRFORCE_RELEASE_OVERRIDES: dict[str, str] = {
    "mistral-large-2512": "2025-12-02",
    "ministral-14b-2512": "2025-12-02",
    "ministral-8b-2512": "2025-12-02",
    "ministral-3b-2512": "2025-12-02",
    "codestral-2508": "2025-07-30",
    "open-mistral-nemo-2407": "2024-07-18",
    "mistral-tiny-2407": "2024-07-18",
    "voxtral-small-2507": "2025-07-15",
}


# ---------------------------------------------------------------- 时间工具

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


def _cutoff_date(now: datetime, days: int) -> str:
    return datetime.fromtimestamp(now.timestamp() - days * 86400, tz=timezone.utc).strftime("%Y-%m-%d")


def _is_recent_date(date_str: str, cutoff_date: str) -> bool:
    return bool(date_str) and date_str >= cutoff_date


def _is_new_ts(ts, cutoff: float) -> bool:
    try:
        value = float(ts or 0)
    except (TypeError, ValueError):
        return False
    return value > 0 and value >= cutoff


# ---------------------------------------------------------------- 模型池

def _empty_pool(source: str, now: datetime) -> dict:
    return {
        "source": source,
        "total": 0,
        "free": 0,
        "new": 0,
        "items": [],
        "fetched_at": now.isoformat(timespec="seconds"),
    }


def is_large_model(model_id: str) -> bool:
    """大参数模型：名字里标了总参数的按 >= 100B 判断，没标参数的按大模型处理。"""
    params = total_params_b(str(model_id or "").split("/")[-1])
    return params is None or params >= LARGE_PARAMS_B


def featured_models(models: list[dict], days: int = FEATURED_DAYS) -> list[dict]:
    """页面只展示最近上架的大参数模型；完整清单仍保留在 ai.json。"""
    cutoff = _cutoff_date(datetime.now(timezone.utc), days)
    rows = [
        model
        for model in models
        if str(model.get("created") or "") >= cutoff and is_large_model(str(model.get("id") or ""))
    ]
    return rows or list(models[:10])


def _finish_pool(result: dict, source: str, total: int, items: list[dict], new_days: int) -> dict:
    # 统一筛选出口：不要的小模型 / 非对话模型在这里一次性剔除，各来源计数因此保持一致
    raw_items = list(items)
    items = [item for item in items if not must_drop(str(item.get("id") or ""))]
    result["total"] = total
    result["raw"] = len(raw_items)
    result["free"] = len(items)
    result["new"] = sum(1 for item in items if item.get("is_new"))
    result["items"] = items
    dropped = len(raw_items) - len(items)
    tail = f"，筛掉 {dropped} 个" if dropped else ""
    log(f"  {source}: 共 {total} 个模型，免费 {result['free']} 个{tail}，近 {new_days} 天新增 {result['new']} 个")
    return result


def fetch_openrouter_free(new_days: int = 7) -> dict:
    """OpenRouter：筛 prompt / completion 都为 0 的文本模型；created 是模型上架时间。"""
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
    return _finish_pool(result, "OpenRouter", len(models), items, new_days)


def _modelscope_id_date(model_id: str) -> str:
    """从模型 ID 末尾的 MMDD 版本日期取上架日，如 DeepSeek-V4.1-Flash-1214 → 12-14。"""
    match = re.search(r"-(\d{2})(\d{2})$", model_id or "")
    if not match:
        return ""
    month, day = int(match.group(1)), int(match.group(2))
    if not (1 <= month <= 12 and 1 <= day <= 31):
        return ""
    now = datetime.now(timezone.utc)
    try:
        value = datetime(now.year, month, day, tzinfo=timezone.utc)
    except ValueError:
        return ""
    if value > now:
        value = value.replace(year=now.year - 1)
    return value.strftime("%Y-%m-%d")


def _modelscope_created(model_id: str) -> str:
    """ModelScope 模型页的真实创建时间（/v1/models 的 created 与模型实际时间不一致）。"""
    url = MODELSCOPE_MODEL_DETAIL.format(model_id=quote(model_id, safe="/"))
    try:
        resp = get(url, timeout=12, retries=1)
        resp.raise_for_status()
        data = (resp.json() or {}).get("Data") or {}
        return _ts_date(data.get("CreatedTime"))
    except Exception:
        return ""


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

    candidates: list[tuple[str, object]] = []
    for model in data:
        model_id = str(model.get("id") or "")
        if not model_id or _NON_TEXT_RE.search(model_id):
            continue
        candidates.append((model_id, model.get("created") or 0))

    # ID 自带 MMDD 版本日期的以 ID 为准（模型页 CreatedTime 可能早于实际发布日）
    id_dates = [_modelscope_id_date(model_id) for model_id, _ in candidates]
    need_web = [pair for pair, date in zip(candidates, id_dates) if not date]
    with futures.ThreadPoolExecutor(max_workers=8) as pool:
        fetched = iter(pool.map(lambda pair: _modelscope_created(pair[0]), need_web))
    web_dates = [date or next(fetched, "") for date in id_dates]
    missing = sum(1 for date in web_dates if not date)
    if missing:
        log(f"  魔搭：{missing} 个模型未取到模型页创建时间，回退接口时间")

    cutoff_date = _cutoff_date(now, new_days)
    items: list[dict] = []
    for (model_id, api_created), web_date in zip(candidates, web_dates):
        created_str = web_date or _ts_date(api_created)
        items.append(
            {
                "id": model_id,
                "name": model_id.split("/")[-1],
                "provider": model_id.split("/")[0],
                "context": 0,
                "modality": "",
                "open_weight": False,
                "reasoning": False,
                "created": created_str,
                "is_new": _is_recent_date(created_str, cutoff_date),
                "url": f"https://modelscope.cn/models/{model_id}",
                "description": "",
            }
        )
    return _finish_pool(result, "魔搭", len(data), items, new_days)


def fetch_vercel_free(new_days: int = 7) -> dict:
    """Vercel AI Gateway：type=language 且 input/output 定价均为 0 的文本模型；released 是上架时间。"""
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
        # created 是网关目录发布时间（全站同一天），released 才是模型上架时间
        released = model.get("released") or 0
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
    skip_ids = {
        "kilo-auto/free",
        "openrouter/free",
        "kilo-auto/efficient",
        "kilo-auto/balanced",
        "kilo-auto/cheap",
    }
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
    """OpenCode Zen：type=chat 且 cost 中所有 price 均为 0 的模型；release_date 是上架时间。"""
    now = datetime.now(timezone.utc)
    result = _empty_pool("OpenCode", now)
    try:
        resp = get(OPENCODE_MODELS, timeout=20, retries=2)
        resp.raise_for_status()
        models = (resp.json() or {}).get("data") or []
    except Exception as exc:
        log(f"  [跳过] OpenCode: {type(exc).__name__} {str(exc)[:80]}")
        return result

    cutoff_date = _cutoff_date(now, new_days)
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
        created_str = release_date if re.fullmatch(r"\d{4}-\d{2}-\d{2}", release_date) else ""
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
                "is_new": _is_recent_date(created_str, cutoff_date),
                "url": "https://opencode.ai/zen",
                "description": truncate(clean_html(model.get("description") or "", 280), 150),
            }
        )
    return _finish_pool(result, "OpenCode", len(models), items, new_days)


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

    cutoff_date = _cutoff_date(now, new_days)
    items: list[dict] = []
    for model in free_models:
        model_id = str(model.get("id") or "")
        if not model_id or model_id.endswith("-latest") or model_id.endswith("-fim-latest") or model_id in dated_bases:
            continue
        # 接口 created 是本次请求时间（每天变化），不能用；按 ID + 官方发布日期确认上架时间
        dated = AIRFORCE_RELEASE_OVERRIDES.get(model_id) or _airforce_date(model_id)
        items.append(
            {
                "id": model_id,
                "name": str(model.get("display_name") or model_id),
                "provider": str(model.get("owned_by") or model_id.split("-")[0]),
                "context": int(model.get("context_length") or 0),
                "modality": "",
                "open_weight": False,
                "reasoning": bool(model.get("supports_reasoning")),
                "created": dated,
                "is_new": _is_recent_date(dated, cutoff_date),
                "url": "https://api.airforce",
                "description": f"Mistral 系免费档 · {model.get('owned_by') or ''}".strip(" ·"),
            }
        )
    return _finish_pool(result, "AirForce", len(models), items, new_days)


def fetch_pollinations_free(new_days: int = 7) -> dict:
    """Pollinations：text 接口的匿名免费档模型（返回 list 而非 dict，无上架时间字段）。"""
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


def total_params_b(model_id: str) -> float | None:
    """从模型 ID / 名字里读总参数量（单位 B）；读不到返回 None。

    只认 B 后缀，A 前缀是激活参数（MoE 的 A3B），不能当总参数用。
    """
    match = _TOTAL_PARAMS_RE.search(str(model_id or ""))
    if not match:
        return None
    try:
        return float(match.group(1))
    except (TypeError, ValueError):
        return None


def must_drop(model_id: str) -> bool:
    """判断这个模型是否不该进推荐清单（小模型 / 非对话 / 匿名代号）。"""
    text = str(model_id or "").strip()
    if not text:
        return True
    leaf = text.split("/")[-1]
    if _NON_TEXT_RE.search(text) or _SPECIALIZED_RE.search(text) or _CODENAME_RE.search(text):
        return True
    params = total_params_b(leaf)
    if params is not None and params < MIN_TOTAL_PARAMS_B:
        return True
    # 名字里带 mini/lite/nano/tiny/small 的小档位模型（MiniMax 是品牌名，豁免）；
    # 但 ID 里写明参数且够大时以参数为准，如 nemotron-3-nano-omni-30b-a3b 实际是 30B
    if params is None and _SMALL_WORD_RE.search(_SMALL_WORD_EXEMPT_RE.sub("", leaf)):
        return True
    return False


def _sort_by_created(rows: list[dict]) -> list[dict]:
    """按上架时间由新到旧；无日期的排最后，同日按上下文、模型名排序。"""
    rows.sort(key=lambda row: str(row.get("id") or ""))
    rows.sort(key=lambda row: (str(row.get("created") or ""), int(row.get("context") or 0)), reverse=True)
    return rows


def merge_models(source_results: list[dict], new_days: int = 7) -> list[dict]:
    """跨来源合并同一模型（按规范化键），合并来源、上下文、上架日期，按上架时间排序。"""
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

    cutoff_date = _cutoff_date(datetime.now(timezone.utc), new_days)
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

        # 上架时间取各来源中最早的准确日期；某个网关晚几天上架时不会把日期推后
        dates = [str(item.get("created") or "") for _, item in entries if item.get("created")]
        created = min(dates) if dates else ""

        record = {
            "id": str(primary.get("id") or ""),
            "name": str(primary.get("name") or primary.get("id") or ""),
            "provider": str(primary.get("provider") or ""),
            "url": str(primary.get("url") or ""),
            "source": primary_source,
            "sources": sources,
            "context": max(int(item.get("context") or 0) for _, item in entries),
            "created": created,
            "is_new": _is_recent_date(created, cutoff_date),
            "open_weight": any(bool(item.get("open_weight")) for _, item in entries),
            "reasoning": any(bool(item.get("reasoning")) for _, item in entries),
            "modality": str(primary.get("modality") or ""),
            "description": description,
        }
        merged.append(record)

    return _sort_by_created(merged)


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
    raw_count = sum(int(result.get("raw") or 0) for result in ordered)
    items = merge_models(ordered, new_days)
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
    }
    log(
        f"模型池：原始 {raw_count} 条 → 合并去重 {len(items)} 个免费模型"
        f"（按上架时间排序，近 {new_days} 天新增 {pool['new']} 个），用时 {time.time() - started:.1f}s"
    )
    return pool, stats


# ---------------------------------------------------------------- 清单 / 汇总 / 对比

def catalog(prev: dict | None = None, pool: dict | None = None) -> dict[str, list[dict]]:
    """当期免费渠道：价格表自动发现 + 国内兜底清单 + 模型池来源平台，按地区分组。

    模型池来源（OpenRouter / 魔搭 / Vercel 等）会实际提供免费模型，必须和
    价格表发现的平台一起列出，否则「模型在哪能用、额度多少」对不上。
    """
    rows = discover_channels(prev)
    existing = {row["name"] for row in rows}

    prev_channels = (prev or {}).get("channels") or {}
    prev_names = {
        str(ch.get("name") or "")
        for ch in (prev_channels.get("国内") or []) + (prev_channels.get("海外") or [])
        if ch.get("name")
    }

    by_source: dict[str, list[dict]] = {}
    for item in (pool or {}).get("items") or []:
        sources = item.get("sources") or ([item.get("source")] if item.get("source") else [])
        for source in sources:
            by_source.setdefault(str(source), []).append(item)

    for source, info in SOURCE_CHANNELS.items():
        name = platform_name(source)
        items = by_source.get(source) or []
        if not items or name in existing:
            continue
        shown = "、".join(str(item.get("id") or "").split("/")[-1] for item in items[:3])
        if len(items) > 3:
            shown += f" 等 {len(items)} 个"
        quota = quota_for(name, info.get("console", ""))
        rows.append(
            {
                "name": name,
                "region": info.get("region", "海外"),
                "group": "长期免费模型",
                "method": quota["kind"],
                "models": shown,
                "quota": quota["quota"],
                "quota_source": quota["quota_source"],
                "quota_checked": quota["quota_checked"],
                "api_base": info.get("api_base", ""),
                "console": info.get("console", ""),
                "note": info.get("note", ""),
                "auto": False,
                "is_new": name not in prev_names,
            }
        )

    groups: dict[str, list[dict]] = {"国内": [], "海外": []}
    for row in rows:
        groups.setdefault(row.get("region") or "海外", []).append(row)
    for values in groups.values():
        values.sort(key=lambda r: str(r.get("name") or ""))
    return groups


def attach_quotas(models: list[dict]) -> list[dict]:
    """给每个模型挂上所在来源平台的免费额度，模型表里直接能看到「能用多少」。"""
    for model in models:
        sources = model.get("sources") or ([model.get("source")] if model.get("source") else [])
        quotas: list[dict] = []
        for source in sources:
            name = platform_name(str(source))
            q = quota_for(name)
            quotas.append(
                {
                    "source": str(source),
                    "platform": name,
                    "kind": q["kind"],
                    "quota": q["quota"],
                    "quota_source": q["quota_source"],
                }
            )
        model["quotas"] = quotas
        model["quota"] = "；".join(f"{q['platform']}：{q['quota']}" for q in quotas)
    return models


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
    """对比上一期：新增（近 7 天上架或新出现）与已下架/转收费。"""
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
                    "created": item.get("created", ""),
                }
            )
    # 按上架时间由新到旧
    order = {model_key(item.get("id", "")): index for index, item in enumerate(current_items)}
    added.sort(key=lambda row: order.get(model_key(row["id"]), 9999))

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
    """把合并后的免费模型按上架时间由新到旧排列，并合并上一期新增标记。"""
    added_keys = {model_key(entry.get("id", "")) for entry in ((diff or {}).get("added") or [])}
    rows: list[dict] = []
    for item in pool.get("items") or []:
        row = dict(item)
        row["is_new"] = bool(item.get("is_new")) or model_key(item.get("id", "")) in added_keys
        rows.append(row)
    return _sort_by_created(rows)


def history_entry(
    date_str: str,
    title: str,
    channels: dict,
    models: list[dict],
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
        }
    ]
    for entry in prev.get("history") or []:
        if not isinstance(entry, dict) or not entry.get("date") or entry["date"] == date_str:
            continue
        rows.append({key: value for key, value in entry.items() if key != "news"})
    rows.sort(key=lambda e: e.get("date", ""), reverse=True)
    return rows[:14]
