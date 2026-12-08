"""去重、打分、多样性筛选，得到送给大模型的候选池。"""
from __future__ import annotations

import difflib
import math
import re
from collections import Counter
from datetime import datetime

from .common import log

# 读者画像相关的加权词：命中越多，越靠前
INTERESTS: dict[str, tuple[str, ...]] = {
    "java": ("java", "jvm", "spring", "kotlin", "gradle", "maven", "微服务", "后端", "jdk"),
    "ai": ("ai", "llm", "大模型", "agent", "智能体", "openai", "deepseek", "claude", "gpt",
           "模型", "推理", "多模态", "rag", "扩散模型"),
    "diy": ("装机", "u盘", "重装", "系统盘", "驱动", "bios", "固件", "硬盘", "nas", "路由器",
            "维修", "拆机", "散热", "笔记本", "内存", "显卡", "迷你主机", "软路由", "刷机"),
    "software": ("软件", "工具", "开源", "免费", "插件", "app", "windows", "linux", "macos",
                 "命令行", "效率", "浏览器", "docker", "编辑器"),
    "skill": ("mcp", "skill", "agent", "智能体", "工作流", "prompt", "插件", "自动化", "rag"),
    "security": ("漏洞", "安全", "攻击", "勒索", "cve", "泄露", "后门", "钓鱼"),
}

SOURCE_WEIGHT = {
    "量子位": 1.15,
    "InfoQ 中文": 1.15,
    "Solidot": 1.10,
    "少数派": 1.10,
    "GitHub Trending": 1.10,
    "Hacker News": 1.05,
    "开源中国": 1.05,
    "小众软件": 1.05,
    "IT之家": 1.05,
    "阮一峰的网络日志": 1.05,
    "GitHub·AI 工具": 1.05,
    "AI 工具更新": 1.00,
    "雷峰网": 1.00,
    "异次元软件": 1.00,
    "蓝点网": 1.00,
    "爱范儿": 1.00,
    "快科技": 1.00,
    "钛媒体": 0.95,
    "V2EX": 0.95,
    "Reddit r/programming": 0.95,
}

_TITLE_NOISE = re.compile(r"[\s\u3000·\-—–|｜:：,，.。!！?？'\"“”‘’()（）\[\]【】]+")


def _norm_title(title: str) -> str:
    return _TITLE_NOISE.sub("", title.lower())[:60]


def _similar(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b).ratio()


def dedupe(items: list[dict]) -> list[dict]:
    seen_urls: set[str] = set()
    kept: list[dict] = []
    for item in items:
        url = item["url"]
        if url in seen_urls:
            continue
        norm = _norm_title(item["title"])
        if len(norm) < 4:
            continue
        duplicate = False
        for prev in kept:
            if _similar(norm, prev["_norm"]) >= 0.88:
                duplicate = True
                break
        if duplicate:
            continue
        seen_urls.add(url)
        item["_norm"] = norm
        kept.append(item)
    return kept


def _age_hours(item: dict) -> float:
    try:
        published = datetime.fromisoformat(item["published"])
        now = datetime.now(published.tzinfo or None)
        return max(0.0, (now - published).total_seconds() / 3600)
    except Exception:
        return 12.0


def _interest_boost(text: str) -> float:
    hits = 0
    for words in INTERESTS.values():
        matched = sum(1 for w in words if w in text)
        if matched:
            hits += min(matched, 2)
    return 1.0 + min(hits, 5) * 0.07


def score(item: dict) -> float:
    weight = SOURCE_WEIGHT.get(item["source"], 1.0)
    heat = 1.0 + 0.85 * math.log1p(max(item.get("hot", 0), 0))
    age = _age_hours(item)
    recency = 0.45 + 0.55 * math.exp(-age / 22.0)
    text = (item["title"] + " " + item.get("summary", "")).lower()
    return weight * heat * recency * _interest_boost(text)


def select_candidates(items: list[dict], limit: int) -> list[dict]:
    items = dedupe(items)
    log(f"去重后 {len(items)} 条")

    for item in items:
        item["_score"] = score(item)
    items.sort(key=lambda x: x["_score"], reverse=True)

    picked: list[dict] = []
    by_source: Counter[str] = Counter()
    by_category: Counter[str] = Counter()

    # 第一轮：带配额，保证版面均衡
    for item in items:
        if len(picked) >= limit:
            break
        if by_source[item["source"]] >= 6:
            continue
        if by_category[item["category"]] >= 8:
            continue
        picked.append(item)
        by_source[item["source"]] += 1
        by_category[item["category"]] += 1

    # 第二轮：配额没填满就按分数补齐
    if len(picked) < limit:
        chosen = {id(x) for x in picked}
        for item in items:
            if len(picked) >= limit:
                break
            if id(item) in chosen:
                continue
            picked.append(item)

    log("候选分布：" + "、".join(f"{k} {v}" for k, v in by_category.most_common()))
    return picked
