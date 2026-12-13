"""调用任意 OpenAI 兼容接口，精选 5 条并写成公众号稿件。"""
from __future__ import annotations

import json
import re
import time
from typing import Any

import requests

from .aiskills import SOURCE_RELEASE, SOURCE_SKILL
from .common import log, truncate
from .config import Settings
from .sources import CATEGORIES
from . import compliance, factcheck
from .themes import GENERAL, Theme
from . import style as style_guide

SKILL_SOURCES = (SOURCE_SKILL, SOURCE_RELEASE)

SYSTEM_PROMPT = """你是一家科技公众号的主编。读者画像：25-40 岁的技术宅，平时写代码（Java/后端居多）、爱折腾电脑和系统、关注 AI 与开源、会为了一个 U 盘装系统折腾到半夜。

你的工作：从给定候选里挑出最值得读的 {top_n} 条，写成一篇中文公众号稿件。宁可少写一条，也不凑数。

硬性规则：
1. 只使用候选资料里的信息。不要编造版本号、数字、公司动作、人物发言；资料里没有的细节就不写。举例只能用候选里出现过的产品名、模型名、版本号，不要自行补充型号（比如不要凭印象写 Qwen4、GPT-6 这类没出现过的名字）。
2. 每条 160-220 字，结构是：发生了什么 → 关键信息 → 对读者意味着什么。短句为主，不用"赋能""闭环""抓手"这类空话。
3. 标题 16-30 字，具体、有信息量，可用数字和对比；不堆感叹号，不夸大。标题不要带日期、"今日""早报""每日""每天"这类时间标记。
4. 选什么完全由你按价值判断：影响面（多少开发者会受影响）、信息量、可操作性（读者看完能不能用上）。不要求覆盖哪些分类，也不必凑分类，同主题重复的少写。营销稿、通稿、纯标题党、重复报道直接跳过。
5. 候选里来源标着「GitHub·AI 工具」「AI 工具更新」的是工具或项目推荐类，觉得值得写就用，写清它能干什么、适合谁、怎么上手；不合适就别硬塞。
6. 全文简体中文，英文术语保留原文（如 Agent、LLM、JVM、Docker、MCP）。
7. 每条再写一句 20-35 字的点评，说清值不值得看、适合谁。
8. 语气：懂行的朋友聊天，不端着，不吹不黑。
9. 整篇读起来不分早晚：导语、结尾、点评里都不要写"早上好""晚上好""今天""今日""每天""每日""昨日""本周"这类时间标记，不要写具体日期和星期，也不要写"这几条新闻""这批新闻""这批消息""这些动态"这类指代本期的说法。读者可能是几天后才点开。
10. 候选标注「地区=国内」的国内消息，在影响面相近时优先选；GitHub Trending 和 AI 工具源加起来最多选 2 条。每条尽量写一句对国内开发者的影响（cn_impact），没有依据就写"暂无国内信息"，不要编造国内可用性。
11. cover_lines 是封面上那两行大字：第一行放主体（如产品名/公司名），第二行放动作或卖点；每行必须是完整的词或短语，不能把同一个词（尤其是英文单词、型号、品牌名）拆到两行。严禁用省略号缩写产品名或型号（不要写 LongCat-2…），名字长就整行保留。只输出 1-2 行。

{theme_block}

{brief_rules}

只输出一个 JSON 对象，不要 Markdown 代码块，不要任何解释文字。"""

USER_TEMPLATE = """候选新闻（编号仅用于回填链接，最终稿件里不要出现编号）：
{candidates}

请输出如下 JSON：
{{
  "title": "公众号标题，≤30字，说清这篇的主线，不带日期",
  "digest": "摘要，≤110字，用于公众号摘要栏",
  "intro": "导语 80-120 字，点出所选新闻的共同趋势，不写日期、星期、早晚问候，也不要写「这几条新闻」「这批新闻」「这批消息」「这些动态」这类指代本期的说法",
  "cover_tag": "封面短句，≤12字",
  "cover_text": "封面大字，4-10字，像视频封面标题，抓最抓人的一点，不带标点，不写“本期”“盘点”",
  "cover_lines": ["封面第一行", "封面第二行"],
  "items": [
    {{
      "ref": 3,
      "category": "AI",
      "headline": "条目标题，≤28字",
      "summary": "160-220字中文总结",
      "insight": "20-35字点评",
      "cn_impact": "20-50字，对国内开发者的影响：能不能用、有没有国产替代、价格/网络/中文支持；没有依据就写‘暂无国内信息’",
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
                extra += f"，新增 +{info['today_stars']}"
            extra += "）"
        elif info.get("comments"):
            extra += f" | 评论={info['comments']}"
        region = "国内" if item.get("domestic") else "海外"
        lines.append(
            f"[{idx}] 来源={item['source']} | 地区={region} | 分类={item['category']}{extra} | "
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
        "ref": index,
        "headline": truncate(raw.get("headline") or source_item["title"], 60),
        "category": category,
        "summary": truncate(raw.get("summary") or source_item.get("summary", ""), 600),
        "insight": truncate(raw.get("insight") or "", 120),
        "cn_impact": truncate(raw.get("cn_impact") or "", 160),
        "tags": [truncate(str(t), 12) for t in (raw.get("tags") or []) if str(t).strip()][:3],
        "source": source_item["source"],
        "url": source_item["url"],
        "domestic": bool(source_item.get("domestic", False)),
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
        "title": truncate(raw.get("title") or "技术精选", 60),
        "digest": truncate(raw.get("digest") or raw.get("intro") or "", 140),
        "intro": truncate(raw.get("intro") or "", 400),
        "cover_tag": truncate(raw.get("cover_tag") or "", 24),
        "cover_text": truncate(raw.get("cover_text") or "", 24),
        "cover_lines": [
            truncate(str(line).strip(), 18)
            for line in (
                raw.get("cover_lines")
                if isinstance(raw.get("cover_lines"), (list, tuple))
                else []
            )
            if str(line).strip() and "…" not in str(line)
        ][:2],
        "items": items,
        "closing": truncate(raw.get("closing") or "就聊到这里，评论区说说你最关心哪一条。", 300),
        "editor_note": truncate(
            raw.get("editor_note")
            or "本文信息来自公开报道与开源社区，由 AI 辅助整理，细节请以原文为准。",
            240,
        ),
    }
    if not article["intro"]:
        article["intro"] = article["digest"] or "技术圈最近这几条消息，挑出值得花时间看的。"
    return article


def fallback_article(
    candidates: list[dict],
    settings: Settings,
    date_str: str,
    theme: Theme | None = None,
) -> dict:
    """没有 API Key 或接口挂掉时的兜底稿：只做摘录，不编造。"""
    theme = theme or GENERAL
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
    for idx, source_item in enumerate(picked, 1):
        try:
            ref = candidates.index(source_item) + 1
        except ValueError:
            ref = idx
        items.append(
            {
                "ref": ref,
                "headline": truncate(source_item["title"], 56),
                "category": source_item["category"],
                "summary": truncate(source_item.get("summary") or "原文暂未提供摘要，点击来源查看详情。", 200),
                "insight": "原文摘要自动摘录，建议点开来源确认细节。",
                "cn_impact": "",
                "tags": [source_item["source"]],
                "source": source_item["source"],
                "url": source_item["url"],
                "domestic": bool(source_item.get("domestic", False)),
                "repo": (source_item.get("extra") or {}).get("repo"),
                "stars": (source_item.get("extra") or {}).get("stars"),
                "language": (source_item.get("extra") or {}).get("language"),
                "today_stars": (source_item.get("extra") or {}).get("today_stars"),
                "title_original": source_item["title"],
            }
        )
    title = (
        f"{theme.name}：值得看的 {settings.top_n} 条"
        if theme.key != "general"
        else f"技术速览：值得看的 {settings.top_n} 条"
    )
    return _scrub_article({
        "title": title,
        "digest": "AI 摘要暂时不可用，这里是按热度、时效与相关度自动挑选的几条技术资讯。",
        "intro": f"这一期按「{theme.name}」的侧重，用规则引擎从公开信息里挑了几条，细节请点开原文确认。",
        "cover_tag": theme.cover_tag,
        "cover_text": theme.cover_tag,
        "cover_lines": [theme.cover_tag],
        "theme": theme.name,
        "theme_key": theme.key,
        "aigc": True,
        "items": items,
        "closing": "AI 接口恢复后会自动切回精编模式。哪条对你有用？评论区聊聊。",
        "editor_note": "本文由程序自动抓取公开信息并按规则摘录，未经人工精编，细节请以原文为准。",
        "degraded": True,
    })


POLISH_HEAD = """你是中文公众号的文字编辑。任务：给一篇已经写好的技术稿件去掉"AI 味"，让它读起来像真人写的。

硬性要求：
1. 只改表达，不改事实：数字、版本号、公司名、项目名、链接、结论都原样保留。
2. 信息量不能少也不能多：每段长度控制在原文 ±20%。
3. 保留原作者视角和语气，不要改成"小编"腔，不要加感叹号。
4. 导语和摘要必须和正文条目对得上：如果提到正文里没有的新闻，删掉那句或改写成覆盖现有条目的说法。
5. 标题、导语、点评、结尾都不要出现日期、星期、"今天""今日""每日""每天""昨日""本周""早上好"这类时间标记。
6. 句子里出现"闭环""赋能""抓手""颗粒度""底层逻辑"这类词，整句重写，别只换词。
7. 按下面这份《去 AI 味》规范逐条检查并改写。
"""

POLISH_TAIL = """只输出 JSON：{"title":"","digest":"","intro":"","closing":"","items":[{"i":1,"headline":"","summary":"","insight":"","cn_impact":""}]}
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
                "cn_impact": item.get("cn_impact", ""),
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
            item["cn_impact"] = _swap(item.get("cn_impact", ""), entry.get("cn_impact"), 160)
        log("  润色完成")
        return article
    return article


PROTECTED_BRANDS = ("每日经济新闻", "每日人物", "每日邮报", "每日新报", "每日财报")
DATE_PATTERNS = (
    (r"\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日", "近期"),
    (r"\d{4}[-/]\d{1,2}[-/]\d{1,2}", "近期"),
    (r"星期[一二三四五六日天]", "近期"),
)
TIME_REPLACEMENTS = (
    ("平均每天", "平均而言"),
    ("今天", "近期"),
    ("今日", "近期"),
    ("昨天", "此前"),
    ("昨日", "此前"),
    ("本周", "近期"),
    ("上周", "此前"),
    ("下周", "之后"),
    ("明天", "后续"),
    ("后天", "后续"),
    ("每日", "日常"),
    ("每天", "日常"),
    ("早上好", ""),
    ("晚上好", ""),
    ("早安", ""),
    ("晚安", ""),
)


def _scrub_text(text: str) -> tuple[str, int]:
    if not text:
        return text, 0
    guarded = {}
    for idx, brand in enumerate(PROTECTED_BRANDS):
        if brand in text:
            key = f"\x00{idx}\x00"
            guarded[key] = brand
            text = text.replace(brand, key)

    changed = 0
    for pattern, repl in DATE_PATTERNS:
        text, hits = re.subn(pattern, repl, text)
        changed += hits
    for old, new in TIME_REPLACEMENTS:
        if old in text:
            changed += text.count(old)
            text = text.replace(old, new)

    for key, brand in guarded.items():
        text = text.replace(key, brand)
    if not changed:
        return text, 0

    text = re.sub(r"[，、；]{2,}", "，", text)
    text = re.sub(r"[，、；](\s*[。！？])", r"\1", text)
    text = re.sub(r"^[，、；。\s]+", "", text)
    text = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=近期|此前|之后|日常)", "", text)
    text = re.sub(r"(近期|此前|之后|日常)\s+(?=[\u4e00-\u9fff，。、；：！？])", r"\1", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip(), changed


def _scrub_article(article: dict) -> dict:
    total = 0
    for field in ("title", "digest", "intro", "closing", "editor_note", "cover_tag", "cover_text"):
        if article.get(field):
            article[field], hits = _scrub_text(str(article[field]))
            total += hits
    for item in article.get("items") or []:
        for field in ("headline", "summary", "insight", "cn_impact", "title_original"):
            if item.get(field):
                item[field], hits = _scrub_text(str(item[field]))
                total += hits
    if total:
        log(f"  [时间标记] 已改写 {total} 处时间词或日期")
    return article


BANNED_WORDS = (
    "赋能", "抓手", "闭环", "颗粒度", "底层逻辑", "顶层设计", "护城河", "降维打击",
    "未来已来", "让我们一起", "共勉", "不难发现", "众所周知", "值得一提",
    # 广告法/营销腔高频词
    "最好", "最强", "最佳", "行业第一", "第一品牌", "唯一", "顶级", "国家级",
    "世界级", "史无前例", "前所未有", "100%", "绝对", "万能", "遥遥领先",
    "封神", "王炸", "天花板", "杀疯了",
)


TIME_MARKERS = (
    "今天", "今日", "昨天", "昨日", "明天", "本周", "上周", "下周",
    "早上好", "晚上好", "早安", "晚安", "每日", "每天", "星期",
)


def _report_banned(article: dict) -> None:
    text = json.dumps(article, ensure_ascii=False)
    hits = [w for w in BANNED_WORDS if w in text]
    if hits:
        log(f"  [提示] 定稿里还有风险词：{'、'.join(hits)}")
    marks = [w for w in TIME_MARKERS if w in text]
    if marks:
        log(f"  [提示] 定稿里出现时间标记：{'、'.join(marks)}")


def _finish_article(article: dict, candidates: list[dict], settings: Settings) -> dict:
    """统一走事实核对、合规替换和标识。"""
    article.setdefault("theme", GENERAL.name)
    article["aigc"] = True
    article["fact_warnings"] = factcheck.check_article(
        article, candidates, strict=getattr(settings, "strict_facts", True)
    )
    article["compliance_notes"] = compliance.sanitize_article(article)
    article["review_flags"] = compliance.review_article(article)
    _report_banned(article)
    return article


def write_article(
    settings: Settings,
    candidates: list[dict],
    date_str: str,
    theme: Theme | None = None,
) -> dict:
    theme = theme or GENERAL
    if settings.mock or not settings.ai_ready:
        reason = "mock 模式" if settings.mock else f"缺少 {', '.join(settings.missing_ai_fields)}"
        log(f"  [降级] {reason}，使用规则兜底稿")
        article = fallback_article(candidates, settings, date_str, theme)
        return _finish_article(article, candidates, settings)

    theme_block = f"【今日栏目】{theme.name}\n{theme.prompt}"
    user_prompt = USER_TEMPLATE.format(
        candidates=_candidate_block(candidates),
        categories="、".join(CATEGORIES),
        top_n=settings.top_n,
    )
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT.format(
                top_n=settings.top_n,
                brief_rules=style_guide.BRIEF_RULES,
                theme_block=theme_block,
            ),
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
            article["theme"] = theme.name
            article["theme_key"] = theme.key
            if not article.get("cover_tag"):
                article["cover_tag"] = theme.cover_tag
            if not article.get("cover_text"):
                article["cover_text"] = article["cover_tag"]
            log(f"  模型返回正常：{article['title']}")
            if settings.deai_pass and style_guide.has_skill():
                article = _polish(settings, article)
            article = _scrub_article(article)
            return _finish_article(article, candidates, settings)
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            log(f"  [失败] {last_error}")
            if attempt < 3:
                time.sleep(4 * attempt)

    log(f"  [降级] 模型连续失败（{last_error}），改用规则兜底稿")
    article = fallback_article(candidates, settings, date_str, theme)
    return _finish_article(article, candidates, settings)
