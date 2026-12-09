"""成稿事实核对：型号、版本、数字必须能在候选资料里找到依据。

只做确定性检查，不额外调模型：
- 带数字或常见模型前缀的英文 token，逐条回查候选；
- 百分比、star、容量、金额等数字，回查候选里的数字；
- GitHub 条目的 star / 今日新增直接用接口数据覆盖，避免模型写错。

严格模式下，含无依据断言的句子会被删掉；删空了就用候选原文摘要兜底。
"""
from __future__ import annotations

import json
import re

from .common import log, truncate

# 只有带数字或这些模型前缀的 token 才检查，避免把普通英文词当事实
_MODEL_PREFIX = (
    "gpt", "qwen", "deepseek", "claude", "gemini", "llama", "kimi", "glm",
    "minimax", "gemma", "mistral", "flux", "sora", "grok", "phi", "ernie",
    "hunyuan", "doubao", "seed", "step", "baichuan", "internlm", "mamba",
    "midjourney", "stable diffusion", "sdxl",
)
_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[._+\-][A-Za-z0-9]+)*")
_NUMBER_CLAIM_RE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(万|亿|k|K|%|star|stars|Star|GB|TB|MB|美元|元|块|倍|小时|分钟|天)"
)
_SENTENCE_RE = re.compile(r"(?<=[。！？!?；;])")
_SOURCE_NUMBER_RE = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")

_COMMON = {
    "ai", "api", "json", "github", "windows", "linux", "macos", "java", "jvm",
    "docker", "mcp", "agent", "llm", "rag", "cpu", "gpu", "ssd", "nas", "usb",
    "http", "https", "sdk", "ide", "cli", "ui", "ux", "sql", "css", "html",
    "js", "ts", "python", "go", "rust", "kotlin", "spring", "android", "ios",
    "app", "web", "pc", "vps", "cdn", "dns", "ssh", "ftp", "smb", "rdp",
    "nvidia", "amd", "intel", "apple", "microsoft", "google", "meta",
}


def _norm_token(token: str) -> str:
    return re.sub(r"[^a-z0-9]", "", token.lower())


def _model_like(token: str) -> bool:
    low = token.lower()
    if any(ch.isdigit() for ch in token):
        return True
    return any(low.startswith(prefix) for prefix in _MODEL_PREFIX)


def _to_number(value: str, unit: str) -> float:
    number = float(value.replace(",", ""))
    if unit in ("万",):
        return number * 10_000
    if unit in ("亿",):
        return number * 100_000_000
    if unit in ("k", "K"):
        return number * 1_000
    return number


def _source_numbers(text: str) -> set[float]:
    numbers: set[float] = set()
    for raw, unit in _NUMBER_CLAIM_RE.findall(text or ""):
        try:
            numbers.add(_to_number(raw, unit))
        except ValueError:
            continue
    for raw in _SOURCE_NUMBER_RE.findall(text or ""):
        try:
            numbers.add(float(raw.replace(",", "")))
        except ValueError:
            continue
    return numbers


def _fmt_stars(value: int) -> str:
    if value >= 100_000_000:
        return f"{value / 100_000_000:.1f} 亿"
    if value >= 10_000:
        return f"{value / 10_000:.1f} 万"
    return str(value)


def _rewrite_star_claims(text: str, info: dict) -> str:
    stars = info.get("stars")
    if stars:
        try:
            text = re.sub(
                r"\d[\d,.]*\s*(?:万|亿|k|K)?\s*(?:star|stars|Star)",
                f"{_fmt_stars(int(stars))} star",
                text,
            )
        except (TypeError, ValueError):
            pass
    today = info.get("today_stars")
    if today:
        try:
            text = re.sub(r"新增\s*\+?\s*\d[\d,.]*\s*(?:万|k|K)?", f"新增 +{int(today)}", text)
        except (TypeError, ValueError):
            pass
    return text


def _drop_bad_sentences(text: str, bad_tokens: set[str], bad_numbers: set[str]) -> str:
    kept = []
    for sentence in _SENTENCE_RE.split(text):
        if any(token in sentence for token in bad_tokens):
            continue
        compact = re.sub(r"\s+", "", sentence)
        if any(number in compact for number in bad_numbers):
            continue
        kept.append(sentence)
    return "".join(kept).strip()


def _check_text(text: str, source_text: str) -> tuple[list[str], list[str]]:
    bad_tokens: list[str] = []
    source_norm = _norm_token(source_text)
    for token in _TOKEN_RE.findall(text or ""):
        if not _model_like(token):
            continue
        if _norm_token(token) in _COMMON:
            continue
        if _norm_token(token) not in source_norm:
            bad_tokens.append(token)

    bad_numbers: list[str] = []
    source_numbers = _source_numbers(source_text)
    for raw, unit in _NUMBER_CLAIM_RE.findall(text or ""):
        value = _to_number(raw, unit)
        if not source_numbers:
            bad_numbers.append(f"{raw}{unit}")
            continue
        # 允许四舍五入：1.3 万 / 3.3 万 / 49 万 这类写法不该被误判
        tolerance = max(1.0, abs(value) * 0.03)
        if not any(abs(value - number) <= max(tolerance, abs(number) * 0.03) for number in source_numbers):
            bad_numbers.append(f"{raw}{unit}")
    return list(dict.fromkeys(bad_tokens)), list(dict.fromkeys(bad_numbers))


def _source_item(item: dict, candidates: list[dict]) -> dict | None:
    ref = item.get("ref")
    if isinstance(ref, int) and 1 <= ref <= len(candidates):
        return candidates[ref - 1]
    for candidate in candidates:
        if candidate.get("url") == item.get("url"):
            return candidate
    return None


def check_article(article: dict, candidates: list[dict], strict: bool = True) -> list[str]:
    """就地清理无依据断言，返回全部提醒。"""
    warnings: list[str] = []
    for idx, item in enumerate(article.get("items") or [], 1):
        source = _source_item(item, candidates)
        if not source:
            continue
        info = source.get("extra") or {}
        source_text = " ".join(
            [
                str(source.get("title") or ""),
                str(source.get("summary") or ""),
                json.dumps(info, ensure_ascii=False),
            ]
        )

        item_warnings: list[str] = []
        for field in ("headline", "summary", "insight", "cn_impact"):
            text = str(item.get(field) or "")
            if not text:
                continue
            if field == "summary":
                text = _rewrite_star_claims(text, info)
                item[field] = text
            bad_tokens, bad_numbers = _check_text(text, source_text)
            if not bad_tokens and not bad_numbers:
                continue
            detail = "、".join(bad_tokens + bad_numbers)[:60]
            item_warnings.append(f"{field}：{detail}")
            if not strict:
                continue
            if field == "headline":
                item[field] = truncate(source.get("title") or text, 60)
                continue
            cleaned = _drop_bad_sentences(text, set(bad_tokens), set(bad_numbers))
            if not cleaned:
                if field == "summary":
                    cleaned = truncate(source.get("summary") or source.get("title") or "", 220)
                elif field == "insight":
                    cleaned = "细节以原文为准。"
                elif field == "cn_impact":
                    cleaned = "暂无国内信息。"
            item[field] = cleaned

        if item_warnings:
            item["fact_warnings"] = item_warnings
            warnings.extend(f"第 {idx} 条 {w}" for w in item_warnings)
            log(f"  [事实核对] 第 {idx} 条：{'；'.join(item_warnings)}")
    return warnings
