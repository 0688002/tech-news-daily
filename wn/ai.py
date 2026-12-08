"""调用任意 OpenAI 兼容接口，挑选 10 条并写成公众号稿件。"""
from __future__ import annotations

import json
import re
import time
from typing import Any

import requests

from .common import log, truncate, weekday_cn
from .config import Settings
from .sources import CATEGORIES

SYSTEM_PROMPT = """你是一家科技公众号的主编。读者画像：25-40 岁的技术宅，平时写代码（Java/后端居多）、爱折腾电脑和系统、关注 AI 与开源、会为了一个 U 盘装系统折腾到半夜。

你的工作：从给定候选新闻里挑出 10 条，写成一篇中文公众号稿件。

硬性规则：
1. 只使用候选资料里的信息。不要编造版本号、数字、公司动作、人物发言；资料里没有的细节就不写。
2. 每条 130-200 字，结构是：发生了什么 → 关键信息 → 对读者意味着什么。短句为主，不用"赋能""闭环""抓手"这类空话。
3. 标题 16-30 字，具体、有信息量，可用数字和对比；不堆感叹号，不夸大。
4. 组合要均衡，同主题不重复，建议配比：AI 2-3 条、开源/编程 2-3 条、软件/效率 2 条、数码/硬件或系统/装机 1-2 条、其余 1 条。优先新鲜、信息量大、与读者日常强相关的条目。
   候选里带 GitHub= 的项目至少选 1 条（读者喜欢看开源项目，文章也需要一张项目卡片图）。
5. 全文简体中文，英文术语保留原文（如 Agent、LLM、JVM、Docker）。
6. 每条再写一句 20-35 字的点评，说清值不值得看、适合谁。
7. 语气：懂行的朋友聊天，不端着，不吹不黑。

只输出一个 JSON 对象，不要 Markdown 代码块，不要任何解释文字。"""

USER_TEMPLATE = """日期：{date}（{weekday}）

候选新闻（编号仅用于回填链接，最终稿件里不要出现编号）：
{candidates}

请输出如下 JSON：
{{
  "title": "公众号标题，≤30字，当天主线",
  "digest": "摘要，≤110字，用于公众号摘要栏",
  "intro": "导语 80-120 字，点出今天最值得注意的趋势",
  "cover_tag": "封面短句，≤12字",
  "items": [
    {{
      "ref": 3,
      "category": "AI",
      "headline": "条目标题，≤28字",
      "summary": "130-200字中文总结",
      "insight": "20-35字点评",
      "tags": ["标签1", "标签2"]
    }}
  ],
  "closing": "结尾 60-100 字，给一句总结 + 一个互动问题",
  "editor_note": "编辑部说明，例如：本文信息来自公开报道与开源社区，由 AI 辅助整理，细节以原文为准。"
}}

category 只能取这 8 个值之一：{categories}
items 必须正好 10 条，ref 必须来自上面的候选编号，且不能重复。"""


def _candidate_block(candidates: list[dict]) -> str:
    lines = []
    for idx, item in enumerate(candidates, 1):
        extra = ""
        info = item.get("extra") or {}
        if info.get("repo"):
            extra = f" | GitHub={info['repo']}（{info.get('stars', 0)} stars，{info.get('language') or '未知语言'}，今日+{info.get('today_stars', 0)}）"
        elif info.get("comments"):
            extra = f" | 评论={info['comments']}"
        lines.append(
            f"[{idx}] 来源={item['source']} | 分类={item['category']}{extra} | "
            f"标题={item['title']} | 摘要={truncate(item.get('summary', ''), 240)} | 链接={item['url']}"
        )
    return "\n".join(lines)


def _post(settings: Settings, messages: list[dict], use_json_mode: bool) -> str:
    url = settings.ai_base_url.rstrip("/") + "/chat/completions"
    payload: dict[str, Any] = {
        "model": settings.ai_model,
        "messages": messages,
        "temperature": settings.ai_temperature,
        "max_tokens": settings.ai_max_tokens,
        "stream": False,
    }
    if use_json_mode:
        payload["response_format"] = {"type": "json_object"}

    resp = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {settings.ai_api_key}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=settings.ai_timeout,
    )
    if resp.status_code >= 400:
        raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:400]}")
    data = resp.json()
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError(f"响应里没有 choices: {str(data)[:300]}")
    content = (choices[0].get("message") or {}).get("content") or ""
    if not content.strip():
        raise RuntimeError("模型返回空内容")
    return content


def _extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I | re.M).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("找不到 JSON 对象")
    return json.loads(text[start : end + 1])


def _clean_item(raw: dict, source_item: dict, index: int) -> dict:
    category = raw.get("category") if raw.get("category") in CATEGORIES else source_item["category"]
    info = source_item.get("extra") or {}
    return {
        "headline": truncate(raw.get("headline") or source_item["title"], 60),
        "category": category,
        "summary": truncate(raw.get("summary") or source_item.get("summary", ""), 600),
        "insight": truncate(raw.get("insight") or "", 120),
        "tags": [truncate(str(t), 12) for t in (raw.get("tags") or []) if str(t).strip()][:3],
        "source": source_item["source"],
        "url": source_item["url"],
        "repo": info.get("repo"),
        "stars": info.get("stars"),
        "language": info.get("language"),
        "today_stars": info.get("today_stars"),
        "title_original": source_item["title"],
    }


def _normalize(raw: dict, candidates: list[dict], settings: Settings) -> dict:
    items: list[dict] = []
    used: set[int] = set()
    used_urls: set[str] = set()

    for entry in raw.get("items") or []:
        if not isinstance(entry, dict):
            continue
        try:
            ref = int(entry.get("ref"))
        except (TypeError, ValueError):
            continue
        if not 1 <= ref <= len(candidates) or ref in used:
            continue
        source_item = candidates[ref - 1]
        if source_item["url"] in used_urls:
            continue
        used.add(ref)
        used_urls.add(source_item["url"])
        items.append(_clean_item(entry, source_item, ref))
        if len(items) >= settings.top_n:
            break

    # 模型给少了就按分数补齐，绝不交白卷
    if len(items) < settings.top_n:
        for idx, source_item in enumerate(candidates, 1):
            if len(items) >= settings.top_n:
                break
            if idx in used or source_item["url"] in used_urls:
                continue
            used.add(idx)
            used_urls.add(source_item["url"])
            items.append(_clean_item({}, source_item, idx))
        log(f"  [提示] 模型条目不足，已从候选补齐到 {len(items)} 条")

    article = {
        "title": truncate(raw.get("title") or "今日技术精选", 60),
        "digest": truncate(raw.get("digest") or raw.get("intro") or "", 140),
        "intro": truncate(raw.get("intro") or "", 400),
        "cover_tag": truncate(raw.get("cover_tag") or "技术早八", 24),
        "items": items,
        "closing": truncate(raw.get("closing") or "今天就聊到这里，评论区说说你最关心哪一条。", 300),
        "editor_note": truncate(
            raw.get("editor_note")
            or "本文信息来自公开报道与开源社区，由 AI 辅助整理，细节请以原文为准。",
            240,
        ),
    }
    if not article["intro"]:
        article["intro"] = article["digest"] or "今天的技术圈依旧热闹，挑出十条值得花时间的新闻。"
    return article


def fallback_article(candidates: list[dict], settings: Settings, date_str: str) -> dict:
    """没有 API Key 或接口挂掉时的兜底稿：只做摘录，不编造。"""
    # 按分类轮转，避免某一源（比如 HN）霸屏
    groups: dict[str, list[dict]] = {}
    for item in candidates:
        groups.setdefault(item["category"], []).append(item)
    order = sorted(groups, key=lambda k: -(groups[k][0].get("_score") or 0))
    picked: list[dict] = []
    while len(picked) < settings.top_n and any(groups.values()):
        for category in order:
            if groups[category] and len(picked) < settings.top_n:
                picked.append(groups[category].pop(0))

    items = []
    for source_item in picked:
        items.append(
            {
                "headline": truncate(source_item["title"], 56),
                "category": source_item["category"],
                "summary": truncate(source_item.get("summary") or "原文暂未提供摘要，点击来源查看详情。", 200),
                "insight": "原文摘要自动摘录，建议点开来源确认细节。",
                "tags": [source_item["source"]],
                "source": source_item["source"],
                "url": source_item["url"],
                "repo": (source_item.get("extra") or {}).get("repo"),
                "stars": (source_item.get("extra") or {}).get("stars"),
                "language": (source_item.get("extra") or {}).get("language"),
                "today_stars": (source_item.get("extra") or {}).get("today_stars"),
                "title_original": source_item["title"],
            }
        )
    return {
        "title": f"{date_str} 技术速览：今天值得看的 10 条",
        "digest": "AI 摘要暂时不可用，这里是按热度与相关度自动挑选的十条技术新闻。",
        "intro": "这一期由规则引擎自动生成：按热度、时效和你的关注方向（Java、AI、开源、装机折腾）打分排序。",
        "cover_tag": "自动速览",
        "items": items,
        "closing": "AI 接口恢复后会自动切回精编模式。今天哪条对你有用？评论区聊聊。",
        "editor_note": "本文由程序自动抓取公开信息并按规则摘录，未经人工精编，细节请以原文为准。",
        "degraded": True,
    }


def write_article(settings: Settings, candidates: list[dict], date_str: str) -> dict:
    if settings.mock or not settings.ai_ready:
        reason = "mock 模式" if settings.mock else f"缺少 {', '.join(settings.missing_ai_fields)}"
        log(f"  [降级] {reason}，使用规则兜底稿")
        return fallback_article(candidates, settings, date_str)

    user_prompt = USER_TEMPLATE.format(
        date=date_str,
        weekday=weekday_cn(date_str),
        candidates=_candidate_block(candidates),
        categories="、".join(CATEGORIES),
    )
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    last_error = ""
    for attempt in range(1, 4):
        use_json_mode = attempt < 3  # 前两次要求 JSON 模式，第三次退回普通模式
        try:
            log(f"  调用模型 {settings.ai_model}（第 {attempt} 次，json_mode={use_json_mode}）")
            content = _post(settings, messages, use_json_mode)
            raw = _extract_json(content)
            article = _normalize(raw, candidates, settings)
            if len(article["items"]) < settings.top_n:
                raise ValueError("条目数量不足")
            log(f"  模型返回正常：{article['title']}")
            return article
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            log(f"  [失败] {last_error}")
            if attempt < 3:
                time.sleep(4 * attempt)

    log(f"  [降级] 模型连续失败（{last_error}），改用规则兜底稿")
    return fallback_article(candidates, settings, date_str)
