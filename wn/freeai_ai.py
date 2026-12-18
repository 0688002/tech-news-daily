"""免费 AI API 日报的写作：调模型把相关消息编成简报，接口不可用时走规则兜底。"""
from __future__ import annotations

import json
import re
import time

from . import ai as ai_writer
from .common import log, truncate
from .compliance import REPLACEMENTS, review_article
from .config import Settings

REGIONS = ("国内", "海外")

SYSTEM_PROMPT = """你是「免费 AI API 日报」的编辑。读者是想白嫖免费额度、免费模型来做开发、写 Agent、跑副业的技术人。

你的工作：从给定候选消息里挑出真正有用的 {top_n} 条，写成一份中文简报，说清楚哪里能免费调 AI API、限制是什么、适合谁。

硬性规则：
1. 只使用候选资料里的信息。不要编造额度数字、价格、限速、模型名、公司动作；候选没写具体额度就写「以官网为准」，别自己补数字。
2. 每条 90-150 字，讲清四件事：哪个平台/模型 → 免费的是什么（免费模型 / 免费额度 / 体验金）→ 限制（限速、需要信用卡、区域）→ 怎么开始用。
3. 标题 14-26 字，具体、克制，不用「震惊」「重磅」「炸了」这类词。
4. region 只能是「国内」或「海外」，以候选里标注的地区为准；海外服务不要把网络访问写成理所当然。
5. 不要写日期、星期，不要用「今日」「今天」「昨天」「本周」这类时间标记。
6. tips 写 3-5 条真正能用上的上手或避坑提示（例如限速、数据是否用于训练、备用 provider），每条不超过 45 字，不要空话。
7. 全文简体中文，产品名、模型名保留原文。
8. 候选里没有相关新闻时，highlights 可以少于 {top_n} 条，宁可少写不凑数。

只输出一个 JSON 对象，不要 Markdown 代码块，不要任何解释文字。"""

USER_TEMPLATE = """候选消息（编号仅用于回填链接，正文里不要出现编号）：
{candidates}

近 7 天 OpenRouter 新增免费模型：{new_models}
人工维护清单里已有的平台（别把老平台当新消息写）：{catalog_names}

请输出如下 JSON：
{{
  "title": "日报标题，≤26字，不带日期",
  "digest": "摘要，≤110字",
  "intro": "导语 60-100 字，点出当前免费额度的整体情况，不写时间标记",
  "highlights": [
    {{
      "ref": 1,
      "headline": "条目标题，≤26字",
      "summary": "90-150字，讲清平台、免费内容、限制、怎么用",
      "why": "20-35字，值不值得薅、适合谁",
      "region": "国内或海外",
      "tags": ["标签1", "标签2"]
    }}
  ],
  "tips": ["上手/避坑提示 1", "提示 2", "提示 3"],
  "closing": "结尾 40-70 字"
}}

highlights 最多 {top_n} 条，ref 必须来自上面的候选编号且不能重复。"""


def _candidate_block(candidates: list[dict]) -> str:
    lines = []
    for idx, item in enumerate(candidates, 1):
        lines.append(
            f"[{idx}] 地区={item['region']} | 来源={item['source']} | 标题={item['title']} | "
            f"摘要={truncate(item.get('summary', ''), 220)} | 链接={item['url']}"
        )
    return "\n".join(lines)


def _pool_line(pool: dict) -> str:
    parts = []
    new_items = [item for item in pool.get("items", []) if item.get("is_new")][:6]
    if new_items:
        parts.append(
            "OpenRouter 新增："
            + "；".join(
                f"{item['name']}（{item['id']}，上下文 {item['context']:,}，{item['created']}）"
                for item in new_items
            )
        )
    dom = pool.get("domestic") or {}
    dom_new = [item for item in (dom.get("items") or []) if item.get("is_new")][:6]
    if dom_new:
        parts.append(
            "魔搭免费推理新增："
            + "；".join(f"{item['id']}（{item['created']}）" for item in dom_new)
        )
    if dom.get("count"):
        parts.append(f"魔搭免费推理当前可用 {dom['count']} 个模型")
    return "；".join(parts) or "无"


def _clean_highlight(raw: dict, source_item: dict, idx: int) -> dict:
    region = raw.get("region") if raw.get("region") in REGIONS else source_item["region"]
    return {
        "ref": idx,
        "headline": truncate(raw.get("headline") or source_item["title"], 60),
        "summary": truncate(raw.get("summary") or source_item.get("summary", ""), 360),
        "why": truncate(raw.get("why") or "", 90),
        "region": region,
        "source": source_item["source"],
        "url": source_item["url"],
        "tags": [truncate(str(t), 12) for t in (raw.get("tags") or []) if str(t).strip()][:3],
        "title_original": source_item["title"],
    }


def _fallback_highlight(source_item: dict, idx: int) -> dict:
    return {
        "ref": idx,
        "headline": truncate(source_item["title"], 56),
        "summary": truncate(
            source_item.get("summary") or "原文未提供摘要，点开来源查看免费额度和限制。",
            240,
        ),
        "why": "与免费 AI API 相关，具体额度以官网为准。",
        "region": source_item["region"],
        "source": source_item["source"],
        "url": source_item["url"],
        "tags": [source_item["source"]],
        "title_original": source_item["title"],
    }


def fallback_report(candidates: list[dict], pool: dict, catalog: dict[str, list[dict]], top_n: int) -> dict:
    """没有模型时：只做摘录 + 固定避坑提示，不编造。"""
    picked = candidates[:top_n]
    highlights = [_fallback_highlight(item, idx) for idx, item in enumerate(picked, 1)]
    new_count = pool.get("new", 0)
    dom_count = (pool.get("domestic") or {}).get("count", 0)
    title = f"免费 AI API 日报：{len(highlights)} 条相关消息"
    return {
        "title": title,
        "digest": (
            f"汇总近期与免费 AI API 相关的消息 {len(highlights)} 条，"
            f"另附 OpenRouter 免费模型池 {pool.get('free', 0)} 个（近 7 天新增 {new_count} 个）、"
            f"魔搭国内免费推理 API 可用模型 {dom_count} 个，以及国内外免费额度清单。"
        ),
        "intro": "这一期由规则引擎从公开信息里挑出与免费 AI API 相关的消息，不调用模型；额度、限速与条款请以各平台官网为准。",
        "highlights": highlights,
        "tips": [
            "免费层通常按 RPM/RPD 限速，批量调用要加退避重试和本地缓存。",
            "免费额度常伴随「数据可能用于改进服务」，敏感内容别走免费通道。",
            "国内平台大多要手机号和实名，海外平台多数需要信用卡验证。",
            "模型随时可能从免费转收费，关键链路留一个备用 provider。",
        ],
        "closing": "免费额度会变，清单只是索引，动手前先看官网控制台。",
        "degraded": True,
    }


def _normalize(raw: dict, candidates: list[dict], top_n: int) -> dict:
    highlights: list[dict] = []
    used: set[int] = set()
    for entry in raw.get("highlights") or []:
        if not isinstance(entry, dict):
            continue
        try:
            ref = int(entry.get("ref"))
        except (TypeError, ValueError):
            continue
        if not 1 <= ref <= len(candidates) or ref in used:
            continue
        used.add(ref)
        highlights.append(_clean_highlight(entry, candidates[ref - 1], ref))
        if len(highlights) >= top_n:
            break

    if not highlights:
        return {}

    tips = [
        truncate(str(tip).strip(), 60)
        for tip in (raw.get("tips") or [])
        if isinstance(tip, str) and tip.strip()
    ][:5]

    return {
        "title": truncate(raw.get("title") or "免费 AI API 日报", 60),
        "digest": truncate(raw.get("digest") or "", 140),
        "intro": truncate(raw.get("intro") or "", 300),
        "highlights": highlights,
        "tips": tips,
        "closing": truncate(raw.get("closing") or "额度以官网为准，薅之前先看清限速和条款。", 200),
    }


def _sanitize(report: dict) -> None:
    """低风险替换 + 去时间标记，和主刊保持一致口径。"""
    fields = ("title", "digest", "intro", "closing")
    targets: list[tuple[dict, str]] = [(report, f) for f in fields if report.get(f)]
    for item in report.get("highlights") or []:
        for field in ("headline", "summary", "why", "title_original"):
            if item.get(field):
                targets.append((item, field))
    for idx, tip in enumerate(report.get("tips") or []):
        fixed = str(tip)
        for old, new in REPLACEMENTS:
            fixed = fixed.replace(old, new)
        report["tips"][idx] = fixed

    for obj, field in targets:
        text = str(obj[field])
        for old, new in REPLACEMENTS:
            text = text.replace(old, new)
        text, _ = ai_writer._scrub_text(text)
        text = re.sub(r"\s{2,}", " ", text).strip()
        obj[field] = text


def compose(
    settings: Settings,
    candidates: list[dict],
    pool: dict,
    catalog: dict[str, list[dict]],
    top_n: int = 6,
) -> dict:
    """调模型写日报；没配 Key、mock 或接口连续失败时退回规则稿。"""
    if not candidates:
        report = fallback_report([], pool, catalog, top_n)
        report["review_flags"] = []
        return report

    if settings.mock or not settings.ai_ready:
        reason = "mock 模式" if settings.mock else f"缺少 {', '.join(settings.missing_ai_fields)}"
        log(f"  [降级] {reason}，使用规则兜底稿")
        report = fallback_report(candidates, pool, catalog, top_n)
        report["review_flags"] = review_article(report)
        return report

    catalog_names = "、".join(
        tier["name"] for group in catalog.values() for tier in group
    )
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT.format(top_n=top_n),
        },
        {
            "role": "user",
            "content": USER_TEMPLATE.format(
                candidates=_candidate_block(candidates),
                new_models=_pool_line(pool),
                catalog_names=catalog_names or "无",
                top_n=top_n,
            ),
        },
    ]

    last_error = ""
    for attempt in range(1, 3):
        use_json_mode = attempt == 1
        try:
            log(f"  调用模型 {settings.ai_model}（第 {attempt} 次，json_mode={use_json_mode}）")
            content = ai_writer._post(settings, messages, use_json_mode)
            raw = ai_writer._extract_json(content)
            report = _normalize(raw, candidates, top_n)
            if not report.get("highlights"):
                raise ValueError("模型没有给出有效条目")
            log(f"  模型返回正常：{report['title']}")
            _sanitize(report)
            report["degraded"] = False
            report["review_flags"] = review_article(report)
            return report
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            log(f"  [失败] {last_error}")
            if attempt < 2:
                time.sleep(3)

    log(f"  [降级] 模型连续失败（{last_error}），改用规则兜底稿")
    report = fallback_report(candidates, pool, catalog, top_n)
    report["review_flags"] = review_article(report)
    return report
