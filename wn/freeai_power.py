"""免费模型的能力强度估算：把不同来源的模型放到同一张榜上排序。

没有统一的公开评测接口（LMArena / Artificial Analysis 等对机房网络未必可达），
所以用「参数规模 + 版本代次 + Pro/Flash 等档位 + 上下文」做启发式打分，
再对已知模型做少量人工校准。分数只用于排序展示，不代表官方评测结论。
"""
from __future__ import annotations

import math
import re

# 人工校准表：按顺序匹配（更具体的模式放前面），命中即返回对应强度分
_OVERRIDES: tuple[tuple[str, float], ...] = (
    ("deepseek-v4-pro-0813", 97),
    ("deepseek-v4-pro", 96),
    ("kimi-k3.1-pro", 95),
    ("qwen3.5-397b", 94),
    ("glm-5.3", 93),
    ("qwen4-35b", 92),
    ("nemotron-3-ultra-550b", 91),
    ("deepseek-v4.1-flash", 90),
    ("deepseek-v4-flash", 85),
    ("minimax-m3", 90),
    ("glm-5.2", 89),
    ("nemotron-3.5-super-vl", 88),
    ("step-5-preview", 87),
    ("qwen3.5-122b", 86),
    ("muse-ember-1.1", 86),
    ("xing4.1-preview", 85),
    ("subq-savant-1.4", 84),
    ("big-pickle", 84),
    ("kimi-k2.7-code", 82),
    ("stealth/glyph-cluster", 82),
    ("intern-s2-preview", 81),
    ("iceman", 80),
    ("hy4-flash", 80),
    ("nemotron-3.5-lightning", 79),
    ("openai-fast", 79),
    ("qwen3.8-27b", 78),
    ("gemma-4-31b", 78),
    ("flint-v1.1", 77),
    ("quiverai/arrow-2.5", 77),
    ("step-3.7-flash", 76),
    ("ernie-4.5-300b", 76),
    ("gemma-4-26b", 76),
    ("intern-s1-mini", 58),
    ("intern-s1", 75),
    ("internvl3_5-241b", 73),
    ("qwen3.5-27b", 73),
    ("reflection/beam-contributor", 74),
    ("mistral-large", 74),
    ("mimo-v2.6-flash", 73),
    ("qwen3.8-flash-next", 72),
    ("scaledown/toolcall", 72),
    ("mistral-code", 64),
    ("codestral", 65),
    ("open-mistral-nemo", 52),
    ("ministral-14b", 58),
    ("ministral-8b", 54),
    ("ministral-3b", 46),
    ("mistral-tiny", 42),
    ("voxtral-small", 52),
    ("xing4.0-29b", 69),
    ("nemotron-3-nano-omni-30b", 69),
    ("step-3.5-flash", 65),
    ("longcat-flash-lite", 66),
    ("minimax-m1-80k", 66),
    ("qwen3.5-35b", 68),
    ("upstage/solar-mini", 62),
    ("ernie-4.5-21b", 60),
)

_TOP_TIER = ("ultra", "opus")
_HIGH_TIER = ("pro", "plus", "max", "large")
_LOW_TIER = ("flash", "lightning", "fast")
_MINI_TIER = ("mini", "lite", "small", "nano", "tiny")
_ALL_TIERS = _TOP_TIER + _HIGH_TIER + _LOW_TIER + _MINI_TIER

_PARAM_RE = re.compile(r"(?<![a-z0-9])(\d+(?:\.\d+)?)\s*b(?![a-z0-9])")
_VERSION_RE = re.compile(r"(?:^|[a-z-])v?(\d+(?:\.\d+)?)(?=-|$)")


def _tokens(name: str) -> list[str]:
    return [token for token in re.split(r"[-_./\s]+", name) if token]


def _estimate_size(name: str, tokens: list[str]) -> tuple[float, bool]:
    """返回 (参数规模估算 B, 是否有真实参数字段)。"""
    params = [float(value) for value in _PARAM_RE.findall(name)]
    if params:
        return max(params), True
    if any(token in _TOP_TIER for token in tokens):
        return 550.0, False
    if any(token in _HIGH_TIER for token in tokens):
        return 300.0, False
    if any(token in _LOW_TIER for token in tokens):
        return 30.0, False
    if any(token in _MINI_TIER for token in tokens):
        return 20.0, False
    return 120.0, False


def _version_bonus(name: str) -> float:
    for match in _VERSION_RE.finditer(name):
        try:
            value = float(match.group(1))
        except ValueError:
            continue
        if 0 < value <= 10:
            return min(value, 10.0) * 0.8
    return 0.0


def model_power(model: dict) -> int:
    """估算模型强度，返回 0-100 的整数（越大越靠前）。"""
    raw = str(model.get("id") or "").lower()
    name = raw.split("/")[-1].lstrip("~")
    name = re.sub(r"(:free|-free)$", "", name)
    if not name:
        return 0

    for pattern, score in _OVERRIDES:
        if pattern in raw:
            return int(round(score))

    tokens = _tokens(name)
    size, has_params = _estimate_size(name, tokens)
    score = 30.0 + 20.0 * math.log10(max(size, 1.0))

    if has_params:
        if any(token in _TOP_TIER for token in tokens):
            score += 4.0
        elif any(token in _HIGH_TIER for token in tokens):
            score += 3.0
        elif any(token in _LOW_TIER for token in tokens):
            score -= 3.0
        elif "mini" in tokens:
            score -= 5.0
        elif "lite" in tokens or "small" in tokens:
            score -= 6.0
        elif "nano" in tokens:
            score -= 7.0
        elif "tiny" in tokens:
            score -= 9.0

    score += _version_bonus(name)

    try:
        context = int(model.get("context") or 0)
    except (TypeError, ValueError):
        context = 0
    if context > 0:
        score += min(3.0, math.log10(max(context, 1000) / 1000) * 0.8)

    if model.get("reasoning"):
        score += 0.5

    return int(round(max(0.0, min(100.0, score))))
