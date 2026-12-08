"""调用任意 OpenAI 兼容接口，精选 5 条并写成公众号稿件。"""
from __future__ import annotations

import json
import re
import time
from collections import Counter
from typing import Any

import requests

from .aiskills import SOURCE_RELEASE, SOURCE_SKILL
from .common import log, truncate, weekday_cn
from .config import Settings
from .sources import CATEGORIES
from . import style as style_guide

SKILL_SOURCES = (SOURCE_SKILL, SOURCE_RELEASE)

SYSTEM_PROMPT = """你是一家科技公众号的主编。读者画像：25-40 岁的技术宅，平时写代码（Java/后端居多）、爱折腾电脑和系统、关注 AI 与开源、会为了一个 U 盘装系统折腾到半夜。

你的工作：从给定候选里挑出当天最有价值的 {top_n} 条，写成一篇中文公众号稿件。宁可少写一条，也不凑数。

硬性规则：
1. 只使用候选资料里的信息。不要编造版本号、数字、公司动作、人物发言；资料里没有的细节就不写。举例只能用候选里出现过的产品名、模型名、版本号，不要自行补充型号（比如不要凭印象写 Qwen4、GPT-6 这类没出现过的名字）。
2. 每条 160-220 字，结构是：发生了什么 → 关键信息 → 对读者意味着什么。短句为主，不用"赋能""闭环""抓手"这类空话。
3. 标题 16-30 字，具体、有信息量，可用数字和对比；不堆感叹号，不夸大。
4. 价值优先：看影响面（多少开发者会受影响）、新鲜度、可操作性（读者今天能不能用上）。营销稿、通稿、纯标题党、重复报道直接跳过。
5. 组合：AI 1-2 条、开源/编程 1-2 条、软件/效率或数码硬件 1-2 条，同主题不重复。
   候选里来源为「GitHub·AI 工具」或「AI 工具更新」的，是 AI skill / MCP / 工具类推荐，优先安排 1 条，并写清它能干什么、适合谁、怎么上手；带 GitHub= 的项目至少保留 1 条。
6. 全文简体中文，英文术语保留原文（如 Agent、LLM、JVM、Docker、MCP）。
7. 每条再写一句 20-35 字的点评，说清值不值得看、适合谁。
8. 语气：懂行的朋友聊天，不端着，不吹不黑。

{brief_rules}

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
items 必须正好 {top_n} 条，ref 必须来自上面的候选编号，且不能重复。"""


def _candidate_block(candidates: list[dict]) -> str:
    lines = []
    for idx, item in enumerate(candidates, 1):
        extra = ""
        info = item.get("extra") or {}
        if item["source"] in SKILL_SOURCES:
            extra = f" | 【AI 工具推荐】类型={info.get('kind') or '工具'}"
        if info.get("repo"):
            extra += f" | GitHub={info['repo']}（{info.get('stars', 0)} stars，{info.get('language') or '未知语言'}"
            if info.get("today_stars"):
                extra += f"，今日+{info['today_stars']}"
            extra += "）"
        elif info.get("comments"):
            extra += f" | 评论={info['comments']}"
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
        "title": f"{date_str} 技术速览：今天值得看的 {settings.top_n} 条",
        "digest": "AI 摘要暂时不可用，这里是按热度、时效与相关度自动挑选的几条技术新闻。",
        "intro": "这一期由规则引擎自动生成：按热度、时效和你的关注方向（Java、AI、开源、装机折腾）打分排序。",
        "cover_tag": "自动速览",
        "items": items,
        "closing": "AI 接口恢复后会自动切回精编模式。今天哪条对你有用？评论区聊聊。",
        "editor_note": "本文由程序自动抓取公开信息并按规则摘录，未经人工精编，细节请以原文为准。",
        "degraded": True,
    }


POLISH_HEAD = """你是中文公众号的文字编辑。任务：给一篇已经写好的技术稿件去掉"AI 味"，让它读起来像真人写的。

硬性要求：
1. 只改表达，不改事实：数字、版本号、公司名、项目名、链接、结论都原样保留。
2. 信息量不能少也不能多：每段长度控制在原文 ±20%。
3. 保留原作者视角和语气，不要改成"小编"腔，不要加感叹号。
4. 导语和摘要必须和正文条目对得上：如果提到正文里没有的新闻，删掉那句或改写成覆盖现有条目的说法。
5. 句子里出现"闭环""赋能""抓手""颗粒度""底层逻辑"这类词，整句重写，别只换词。
6. 按下面这份《去 AI 味》规范逐条检查并改写。
"""

POLISH_TAIL = """只输出 JSON：{"title":"","digest":"","intro":"","closing":"","items":[{"i":1,"headline":"","summary":"","insight":""}]}
只给需要改写的字段，没改的省略；items 里的 i 是条目序号（从 1 开始）。不要输出任何解释文字。"""


def _polish_prompt(skill: str) -> str:
    # 不用 str.format，避免 SKILL.md 里出现花括号时报错
    return POLISH_HEAD + "\n" + skill.strip() + "\n\n" + POLISH_TAIL


def _swap(original: str, new, limit: int) -> str:
    """长度明显异常就保留原文，避免模型把段落改短/改膨胀。"""
    if not isinstance(new, str) or not new.strip():
        return original
    candidate = truncate(new.strip(), limit)
    if 0.5 * len(original) <= len(candidate) <= 2.0 * len(original) + 30:
        return candidate
    return original


def _polish(settings: Settings, article: dict) -> dict:
    skill = style_guide.load_skill()
    if not skill:
        return article
    payload = {
        "title": article.get("title", ""),
        "digest": article.get("digest", ""),
        "intro": article.get("intro", ""),
        "closing": article.get("closing", ""),
        "items": [
            {
                "i": idx,
                "headline": item.get("headline", ""),
                "summary": item.get("summary", ""),
                "insight": item.get("insight", ""),
            }
            for idx, item in enumerate(article.get("items", []), 1)
        ],
    }
    messages = [
        {"role": "system", "content": _polish_prompt(skill)},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
    ]

    log("  去 AI 味润色 ...")
    for attempt in (1, 2):
        try:
            raw = _extract_json(_post(settings, messages, use_json_mode=True))
        except Exception as exc:
            log(f"  [润色失败] {type(exc).__name__}: {exc}")
            continue

        article["title"] = _swap(article.get("title", ""), raw.get("title"), 60)
        article["digest"] = _swap(article.get("digest", ""), raw.get("digest"), 140)
        article["intro"] = _swap(article.get("intro", ""), raw.get("intro"), 400)
        article["closing"] = _swap(article.get("closing", ""), raw.get("closing"), 300)

        edits = {}
        for entry in raw.get("items") or []:
            try:
                edits[int(entry.get("i"))] = entry
            except (TypeError, ValueError):
                continue
        for idx, item in enumerate(article.get("items", []), 1):
            entry = edits.get(idx)
            if not entry:
                continue
            item["headline"] = _swap(item.get("headline", ""), entry.get("headline"), 60)
            item["summary"] = _swap(item.get("summary", ""), entry.get("summary"), 600)
            item["insight"] = _swap(item.get("insight", ""), entry.get("insight"), 120)
        log("  润色完成")
        return article
    return article


ONE_WRITE_SYSTEM = """你是科技公众号的编辑。下面是一条候选资料，请按指定角度写一条正文。

读者：写代码、爱折腾电脑、想提高效率的技术宅。

写作角度：{angle}

规则：
1. 只用手上的资料。数字、版本、star、价格、功能都以资料为准，资料里没写的不补。
2. 正文 160-220 字，讲清：是什么 → 解决什么问题 → 怎么用上/该看什么 → 适合谁。短句，别堆形容词。
3. 标题 ≤28 字，中文，带具体信息，别只写英文名。
4. 点评 20-35 字，说清值不值得看、适合谁，别用"值得关注""不容错过"这种空话。
5. 不写"革命性""颠覆""神器"，不用感叹号。
6. 不要提资料里没有的产品名、型号、版本号。

{brief_rules}

只输出 JSON：{{"headline":"","category":"","summary":"","insight":"","tags":["",""]}}"""


def _write_one(settings: Settings, candidate: dict, angle: str) -> dict:
    info = candidate.get("extra") or {}
    detail = (
        f"标题={candidate['title']}\n"
        f"来源={candidate.get('source')}\n"
        f"分类={candidate.get('category')}\n"
        f"资料={candidate.get('summary', '')}\n"
        f"star={info.get('stars', 0)}，语言={info.get('language') or '未知'}，"
        f"推送={candidate.get('published', '')[:10]}\n"
        f"链接={candidate['url']}"
    )
    messages = [
        {
            "role": "system",
            "content": ONE_WRITE_SYSTEM.format(angle=angle, brief_rules=style_guide.BRIEF_RULES),
        },
        {"role": "user", "content": detail},
    ]
    try:
        raw = _extract_json(_post(settings, messages, use_json_mode=True))
        entry = _clean_item(raw, candidate, 0)
        if not entry["insight"]:
            entry["insight"] = "这条可以点开原文看细节。"
        if len(entry["summary"]) >= 100:
            return entry
        log("  [补位] 生成内容过短，改用资料摘录")
    except Exception as exc:
        log(f"  [补位失败] {type(exc).__name__}: {exc}")

    return _clean_item(
        {
            "headline": candidate["title"],
            "category": candidate["category"],
            "summary": truncate(candidate.get("summary") or candidate["title"], 500),
            "insight": "原文摘要自动摘录，点开链接确认细节。",
            "tags": [candidate.get("source") or ""],
        },
        candidate,
        0,
    )


BANNED_WORDS = (
    "赋能", "抓手", "闭环", "颗粒度", "底层逻辑", "顶层设计", "护城河", "降维打击",
    "未来已来", "让我们一起", "共勉", "不难发现", "众所周知", "值得一提",
)


def _report_banned(article: dict) -> None:
    text = json.dumps(article, ensure_ascii=False)
    hits = [w for w in BANNED_WORDS if w in text]
    if hits:
        log(f"  [提示] 定稿里还有 AI 味词：{'、'.join(hits)}")


def _ensure_skill_slot(settings: Settings, article: dict, candidates: list[dict]) -> dict:
    """保证每天至少有一条 AI 工具 / skill 推荐：模型没选就替掉价值最低的一条。"""
    items = article.get("items") or []
    if any(item.get("source") in SKILL_SOURCES for item in items):
        return article

    used = {item.get("url") for item in items}
    pool = sorted(
        (c for c in candidates if c.get("source") in SKILL_SOURCES and c["url"] not in used),
        key=lambda c: c.get("_score") or 0,
        reverse=True,
    )
    if not pool:
        return article

    scores = {c["url"]: c.get("_score") or 0 for c in candidates}
    slot = min(range(len(items)), key=lambda i: scores.get(items[i].get("url"), 0))
    pick = pool[0]
    log(f"  [补位] 模型没选 AI 工具，用 {pick['title'][:32]} 替换第 {slot + 1} 条")
    items[slot] = _write_one(settings, pick, "AI 工具推荐（MCP / Agent Skill / 框架），说清能干什么、怎么接入、适合谁")
    return article


BALANCE_CATEGORIES = ("软件/效率", "数码/硬件", "系统/装机")


def _balance(settings: Settings, article: dict, candidates: list[dict]) -> dict:
    """5 条很容易被 AI 和 GitHub 项目吃满，缺软件/数码/装机时补一条。"""
    items = article.get("items") or []
    if len(items) < 4:
        return article

    counts = Counter(item.get("category") for item in items)
    if any(counts.get(c) for c in BALANCE_CATEGORIES):
        return article

    used = {item.get("url") for item in items}
    options = sorted(
        (
            c
            for c in candidates
            if c.get("category") in BALANCE_CATEGORIES
            and c["url"] not in used
            and c.get("source") not in SKILL_SOURCES
        ),
        key=lambda c: c.get("_score") or 0,
        reverse=True,
    )
    if not options:
        return article

    scores = {c["url"]: c.get("_score") or 0 for c in candidates}
    slot = None
    for idx, item in enumerate(items):
        if item.get("source") in SKILL_SOURCES:
            continue
        if counts[item.get("category")] < 2:  # 不换掉该类目唯一一条
            continue
        if slot is None or scores.get(item.get("url"), 0) < scores.get(items[slot]["url"], 0):
            slot = idx
    if slot is None:
        return article

    pick = options[0]
    log(f"  [平衡] 缺{pick['category']}内容，用 {pick['title'][:30]} 替换第 {slot + 1} 条")
    items[slot] = _write_one(settings, pick, f"{pick['category']}方向，说清解决什么问题、怎么用上、适合谁")
    article["items"] = items
    return article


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
        top_n=settings.top_n,
    )
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT.format(top_n=settings.top_n, brief_rules=style_guide.BRIEF_RULES),
        },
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
            article = _ensure_skill_slot(settings, article, candidates)
            article = _balance(settings, article, candidates)
            if settings.deai_pass and style_guide.has_skill():
                article = _polish(settings, article)
            _report_banned(article)
            return article
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            log(f"  [失败] {last_error}")
            if attempt < 3:
                time.sleep(4 * attempt)

    log(f"  [降级] 模型连续失败（{last_error}），改用规则兜底稿")
    return fallback_article(candidates, settings, date_str)
