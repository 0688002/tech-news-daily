"""发布前的轻量合规检查：AI 标识、广告法极限词、敏感/未证实表述。

这里只做提醒和低风险替换，不替人做最终判断。命中高风险词时会在 JSON
里留下 review_flags，发布前扫一眼即可。
"""
from __future__ import annotations

import json
import re

from .common import log

AIGC_LABEL = "本文由 AI 辅助生成，信息来自公开来源，细节请以原文为准。"
AIGC_SHORT = "AI 辅助生成 · 信息来自公开来源"

# 低风险替换：改掉明显的营销腔和网络访问说法
REPLACEMENTS: tuple[tuple[str, str], ...] = (
    ("科学上网", "网络访问受限"),
    ("翻墙", "网络访问受限"),
    ("梯子", "网络访问受限"),
    ("遥遥领先", "明显领先"),
    ("封神", "表现突出"),
    ("王炸", "重点更新"),
    ("天花板", "上限"),
    ("杀疯了", "竞争激烈"),
    ("赢麻了", "收益明显"),
    ("泼天富贵", "意外收获"),
    ("绝绝子", "很不错"),
    ("yyds", "很强"),
    ("家人们", "大家"),
    ("谁懂啊", ""),
    # 指代本期的说法：读者几天后才点开，也不要在正文里数条数
    ("这几条新闻", ""),
    ("这批新闻", ""),
    ("这批消息", ""),
    ("这几条消息", ""),
    ("这些消息", ""),
    ("这些动态", ""),
    ("本期新闻", ""),
    # 时间标记（正文里一律不出现「今天/今日」）
    ("今日", "近日"),
    ("今天", "近期"),
    ("昨日", "前一日"),
    ("昨天", "前一日"),
)

AD_LAW_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"最好|最强|最佳|最高级|最低价|最优|最先进|最便宜", "绝对化比较"),
    (r"第一品牌|行业第一|全国第一|全球第一|销量第一|排名第一", "绝对化排名"),
    (r"唯一|独家|顶级|国家级|世界级|史无前例|前所未有|绝无仅有", "绝对化用语"),
    (r"100%|百分百|绝对|万能|永久", "绝对化承诺"),
    (r"遥遥领先|封神|王炸|天花板|杀疯了", "夸张营销词"),
)

REVIEW_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"翻墙|科学上网|梯子|VPN", "网络访问表述"),
    (r"台独|港独|藏独|疆独|法轮功|六四", "高风险政治词"),
    (r"裁员潮|倒闭潮|崩盘|暴雷|跑路", "未经证实的负面断言"),
    (r"内幕|小道消息|据说|网传", "未标注来源"),
    (r"荐股|股票|基金|币圈|虚拟货币", "金融相关，需加风险提示"),
    (r"治愈|疗效|抗癌|包治|根治", "医疗功效表述"),
)


def _fields(article: dict):
    for field in ("title", "digest", "intro", "closing", "editor_note", "cover_tag", "cover_text"):
        if article.get(field):
            yield article, field
    for item in article.get("items") or []:
        for field in ("headline", "summary", "insight", "cn_impact", "title_original"):
            if item.get(field):
                yield item, field


def sanitize_article(article: dict) -> list[str]:
    """做低风险替换，返回替换记录。"""
    notes: list[str] = []
    for obj, field in _fields(article):
        text = str(obj[field])
        original = text
        for old, new in REPLACEMENTS:
            if old in text:
                text = text.replace(old, new)
        text = re.sub(r"^[，、；：\s]+", "", text)
        text = re.sub(r"[，、；：]{2,}", "，", text)
        if text != original:
            obj[field] = re.sub(r"\s{2,}", " ", text).strip()
            notes.append(f"{field}：已清理网络/营销腔")
    lines = article.get("cover_lines")
    if isinstance(lines, (list, tuple)):
        cleaned = []
        for line in lines:
            text = str(line)
            for old, new in REPLACEMENTS:
                text = text.replace(old, new)
            cleaned.append(text)
        if list(lines) != cleaned:
            article["cover_lines"] = cleaned
    return notes


def review_article(article: dict) -> list[str]:
    """检查成稿里的广告法、敏感和未证实表述，返回需要人工看一眼的项。"""
    text = json.dumps(article, ensure_ascii=False)
    flags: list[str] = []
    for pattern, label in AD_LAW_PATTERNS:
        hits = re.findall(pattern, text)
        if hits:
            flags.append(f"广告法风险：{label}（{'、'.join(dict.fromkeys(hits))[:40]}）")
    for pattern, label in REVIEW_PATTERNS:
        hits = re.findall(pattern, text)
        if hits:
            flags.append(f"需复核：{label}（{'、'.join(dict.fromkeys(hits))[:40]}）")
    if flags:
        log("  [合规提醒] " + "；".join(flags))
    return flags
