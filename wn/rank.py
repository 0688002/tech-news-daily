"""去重、打分、多样性筛选，得到送给大模型的候选池。"""
from __future__ import annotations

import difflib
import math
import re
from collections import Counter
from datetime import datetime

from .common import log
from .sources import FEEDS
from .themes import Theme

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
    "GitHub·AI 工具": 1.12,
    "AI 工具更新": 1.08,
    "雷峰网": 1.00,
    "异次元软件": 1.00,
    "蓝点网": 1.00,
    "爱范儿": 1.00,
    "快科技": 1.00,
    "钛媒体": 0.95,
    "V2EX": 0.95,
    "Reddit r/programming": 0.95,
    "极客公园": 1.00,
    "掘金": 1.00,
    "博客园": 0.95,
    "SegmentFault": 0.95,
    "美团技术团队": 1.10,
}

# 国内源与海外代码源：排序时保证版面不被 GitHub 一家占满
DOMESTIC_SOURCES = {feed.name for feed in FEEDS}
CODE_HOST_SOURCES = {"GitHub Trending", "GitHub·AI 工具", "AI 工具更新"}

# 国内读者关心的锚点词：命中后适度加权，但不替代真实热度
CN_TERMS = (
    "国内", "国产", "中文", "人民币", "鸿蒙", "信创", "昇腾", "麒麟", "统信",
    "欧拉", "龙芯", "飞腾", "鲲鹏", "openEuler", "openGauss", "deepseek",
    "通义", "豆包", "文心", "混元", "智谱", "kimi", "minimax", "qwen",
    "华为", "小米", "阿里", "腾讯", "字节", "百度", "美团", "京东", "拼多多",
)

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


def _hit(word: str, text: str) -> bool:
    """拉丁词按词边界匹配，避免 ai 命中 said、app 命中 apple。"""
    if word.isascii():
        return re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", text) is not None
    return word in text


def _is_domestic(item: dict) -> bool:
    if "domestic" in item:
        return bool(item["domestic"])
    return item.get("source") in DOMESTIC_SOURCES


def _cn_boost(text: str) -> float:
    hits = sum(1 for term in CN_TERMS if term in text)
    return 1.0 + min(hits, 3) * 0.08


def _theme_boost(item: dict, theme: Theme | None) -> float:
    if not theme or theme.key == "general":
        return 1.0
    text = (item["title"] + " " + item.get("summary", "")).lower()
    boost = 1.0
    if item.get("category") in theme.categories:
        boost *= 1.30
    hits = sum(1 for keyword in theme.keywords if keyword.lower() in text)
    if hits:
        boost *= 1.0 + min(hits, 3) * 0.06
    return boost


def _interest_boost(text: str) -> float:
    hits = 0
    for words in INTERESTS.values():
        matched = sum(1 for w in words if _hit(w, text))
        if matched:
            hits += min(matched, 2)
    return 1.0 + min(hits, 5) * 0.07


def score(item: dict, theme: Theme | None = None) -> float:
    weight = SOURCE_WEIGHT.get(item["source"], 1.0)
    heat = 1.0 + 0.60 * math.log1p(max(item.get("hot", 0), 0))
    # GitHub 的 star/今日新增数值远大于 RSS，压一下避免整个候选池被它占满
    if item["source"] in CODE_HOST_SOURCES:
        heat = min(heat, 2.6)
    age = _age_hours(item)
    recency = 0.45 + 0.55 * math.exp(-age / 22.0)
    text = (item["title"] + " " + item.get("summary", "")).lower()
    domestic = 1.12 if _is_domestic(item) else 1.0
    return (
        weight
        * heat
        * recency
        * _interest_boost(text)
        * _cn_boost(text)
        * domestic
        * _theme_boost(item, theme)
    )


def select_candidates(items: list[dict], limit: int, theme: Theme | None = None) -> list[dict]:
    items = dedupe(items)
    log(f"去重后 {len(items)} 条")

    for item in items:
        item["_score"] = score(item, theme)
    items.sort(key=lambda x: x["_score"], reverse=True)

    picked: list[dict] = []
    chosen: set[int] = set()
    by_source: Counter[str] = Counter()
    by_category: Counter[str] = Counter()
    code_host = 0
    non_theme = 0

    # 候选池至少留 2 条国内；30 条的池子至少 10 条国内
    min_domestic = max(2, int(limit * 0.35))
    code_cap = max(2, limit // 10)
    non_theme_cap = max(2, limit // 3) if theme and theme.categories else limit

    # 第一轮：带配额，保证栏目和来源均衡
    for item in items:
        if len(picked) >= limit:
            break
        if by_source[item["source"]] >= 6:
            continue
        if item["source"] in CODE_HOST_SOURCES and code_host >= code_cap:
            continue
        if theme and theme.categories:
            if item["category"] not in theme.categories and non_theme >= non_theme_cap:
                continue
        elif by_category[item["category"]] >= 8:
            continue
        picked.append(item)
        chosen.add(id(item))
        by_source[item["source"]] += 1
        by_category[item["category"]] += 1
        if item["source"] in CODE_HOST_SOURCES:
            code_host += 1
        if theme and theme.categories and item["category"] not in theme.categories:
            non_theme += 1

    # 第二轮：国内条数不够就补国内，别让候选池全是 GitHub
    domestic_count = sum(1 for item in picked if _is_domestic(item))
    if domestic_count < min_domestic:
        for item in items:
            if len(picked) >= limit or domestic_count >= min_domestic:
                break
            if id(item) in chosen or not _is_domestic(item):
                continue
            picked.append(item)
            chosen.add(id(item))
            by_source[item["source"]] += 1
            by_category[item["category"]] += 1
            domestic_count += 1

    # 第三轮：还没填满就按分数补齐
    if len(picked) < limit:
        for item in items:
            if len(picked) >= limit:
                break
            if id(item) in chosen:
                continue
            picked.append(item)
            chosen.add(id(item))
            by_source[item["source"]] += 1
            by_category[item["category"]] += 1

    theme_count = sum(1 for item in picked if theme and item["category"] in theme.categories)
    log(
        "候选分布："
        + "、".join(f"{k} {v}" for k, v in by_category.most_common())
        + f"；国内 {sum(1 for item in picked if _is_domestic(item))} 条"
        + (f"；栏目 {theme.name} {theme_count} 条" if theme and theme.key != "general" else "")
    )
    return picked
