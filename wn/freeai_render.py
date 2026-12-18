"""免费 AI API 清单的渲染：单页 HTML（全内联样式）、Markdown。

三块内容：免费渠道、实时免费模型（多来源合并、强度估算排序）、最新免费 / 新模型动态；
新闻由规则筛选，不调用模型。沿用主刊的设计基调（白纸、细线、极浅底色），强调色用青色。
"""
from __future__ import annotations

import html
from datetime import datetime, timedelta, timezone

PAGE_BG = "#f3f4f6"
PAPER = "#ffffff"
INK = "#0f1218"
BODY = "#3b414a"
LEAD = "#565d68"
MUTED = "#8b929c"
FAINT = "#b0b6bf"
HAIR = "#e9ebef"
SOFT = "#fafbfc"
ACCENT = "#0b7285"
ACCENT_SOFT = "#e6f4f7"
GREEN = "#2b8a3e"
GREEN_SOFT = "#ebfbee"
AMBER = "#b45309"
AMBER_SOFT = "#fff4e6"

FONT = (
    "-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB',"
    "'Microsoft YaHei','Helvetica Neue',Arial,sans-serif"
)
MONO = "'SF Mono',Menlo,Consolas,'Courier New',monospace"
CST = timezone(timedelta(hours=8))

MAX_MODEL_ROWS = 100
MAX_NEWS_ROWS = 24

TAG_STYLES = {
    "免费": (GREEN, GREEN_SOFT),
    "新模型": (ACCENT, ACCENT_SOFT),
    "调价": (AMBER, AMBER_SOFT),
    "动态": (MUTED, "#f1f3f5"),
}


def esc(text: str | None) -> str:
    return html.escape(str(text or ""), quote=True)


def _ctx(n) -> str:
    try:
        value = int(n or 0)
    except (TypeError, ValueError):
        return "—"
    if value <= 0:
        return "—"
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M".replace(".0M", "M")
    if value >= 1000:
        return f"{value // 1000}K"
    return str(value)


def _time_cn(iso: str) -> str:
    try:
        dt = datetime.fromisoformat(str(iso))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(CST).strftime("%m-%d %H:%M")
    except (TypeError, ValueError):
        return str(iso or "")[:16].replace("T", " ")


def _badge(text: str, color: str = ACCENT, bg: str = ACCENT_SOFT) -> str:
    return (
        f'<span style="display:inline-block;padding:2px 8px;font-size:11px;font-weight:600;'
        f'line-height:1.7;letter-spacing:0.4px;color:{color};background:{bg};border-radius:4px;">'
        f"{esc(text)}</span>"
    )


def _tag_badge(tag: str) -> str:
    color, bg = TAG_STYLES.get(tag, TAG_STYLES["动态"])
    return (
        f'<span style="display:inline-block;margin-right:6px;padding:1px 7px;font-size:10px;font-weight:700;'
        f'line-height:1.7;color:{color};background:{bg};border-radius:4px;vertical-align:1px;">{esc(tag)}</span>'
    )


def _new_badge() -> str:
    return (
        f'<span style="display:inline-block;margin-left:8px;padding:1px 7px;font-size:10px;font-weight:600;'
        f'color:{GREEN};background:{GREEN_SOFT};border-radius:4px;vertical-align:1px;">新增</span>'
    )


def _power_badge(power) -> str:
    try:
        value = int(power or 0)
    except (TypeError, ValueError):
        value = 0
    return (
        f'<span style="display:inline-block;padding:1px 6px;font-family:{MONO};font-size:11px;font-weight:700;'
        f'line-height:1.7;color:{ACCENT};background:{ACCENT_SOFT};border-radius:4px;vertical-align:1px;">强度 {value}</span>'
    )


def _section_head(title: str, sub: str = "") -> str:
    sub_html = (
        f'<span style="margin-left:8px;font-size:11px;font-weight:400;letter-spacing:0;color:{FAINT};">{esc(sub)}</span>'
        if sub
        else ""
    )
    return (
        f'<p style="margin:0 0 10px;font-size:11px;font-weight:600;letter-spacing:2px;color:{MUTED};">'
        f'<span style="display:inline-block;width:5px;height:5px;margin-right:8px;background:{ACCENT};vertical-align:3px;"></span>'
        f"{esc(title)}{sub_html}</p>"
    )


def _source_counts(pool: dict) -> list[tuple[str, int]]:
    rows: list[tuple[str, int]] = []
    for name, info in (pool.get("sources") or {}).items():
        free = int((info or {}).get("free") or 0)
        if free:
            rows.append((name, free))
    return rows


def _model_meta(model: dict) -> str:
    parts: list[str] = []
    sources = model.get("sources") or ([model.get("source")] if model.get("source") else [])
    if sources:
        parts.append("来源 " + " / ".join(str(s) for s in sources))
    if model.get("context"):
        parts.append(f"上下文 {_ctx(model['context'])}")
    if model.get("created"):
        parts.append(f"上架 {model['created']}")
    tags = []
    if model.get("open_weight"):
        tags.append("开源权重")
    if model.get("reasoning"):
        tags.append("推理")
    if model.get("modality") and model.get("modality") != "text->text":
        tags.append(str(model["modality"]))
    if tags:
        parts.append(" · ".join(tags))
    return " · ".join(parts)


def _names(entries: list[dict], limit: int = 6) -> str:
    return "、".join(str(entry.get("name") or entry.get("id")) for entry in entries[:limit])


# ---------------------------------------------------------------- HTML 区块

def _stats_html(payload: dict) -> str:
    channels = payload.get("channels") or {}
    pool = payload.get("free_models") or {}
    news = payload.get("news") or {}
    models = payload.get("models") or []
    active_sources = sum(1 for info in (pool.get("sources") or {}).values() if (info or {}).get("free"))
    news_sources = len(news.get("sources") or {})
    tiles = [
        (
            "免费渠道",
            str(sum(len(v or []) for v in channels.values())),
            f"国内 {len(channels.get('国内') or [])} · 海外 {len(channels.get('海外') or [])}",
        ),
        (
            "免费模型",
            str(len(models)),
            f"合并自 {active_sources} 个实时接口 · 近 7 天新增 {pool.get('new', 0)}",
        ),
        (
            "模型来源",
            str(active_sources),
            "聚合网关 / 社区代理 / 官方 API",
        ),
        (
            "最新动态",
            str(news.get("count", 0)),
            f"近 {news.get('window_hours', 72)} 小时 · {news_sources} 个消息源有命中",
        ),
    ]
    cells = "".join(
        f'<td style="width:25%;padding:10px 10px 9px;background:{SOFT};border:1px solid {HAIR};border-radius:10px;vertical-align:top;">'
        f'<p style="margin:0;font-size:11px;line-height:1.7;color:{MUTED};">{esc(label)}</p>'
        f'<p style="margin:2px 0 0;font-family:{MONO};font-size:20px;font-weight:700;line-height:1.3;color:{INK};">{esc(value)}</p>'
        f'<p style="margin:2px 0 0;font-size:11px;line-height:1.7;color:{FAINT};">{esc(sub)}</p>'
        f"</td>"
        for label, value, sub in tiles
    )
    return (
        f'<table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;margin:16px 0 0;border-collapse:separate;border-spacing:6px 0;">'
        f"<tr>{cells}</tr></table>"
    )


def _channels_html(channels: dict[str, list[dict]]) -> str:
    blocks: list[str] = []
    for region in ("国内", "海外"):
        rows_data = channels.get(region) or []
        if not rows_data:
            continue
        rows = []
        for ch in rows_data:
            note = (
                f'　·　<span style="color:{FAINT};">{esc(ch["note"])}</span>'
                if ch.get("note")
                else ""
            )
            rows.append(
                f'<div style="padding:11px 0;border-top:1px solid {HAIR};">'
                f'<p style="margin:0;font-size:14px;line-height:1.8;color:{INK};">'
                f'<span style="font-weight:700;">{esc(ch.get("name", ""))}</span>'
                f'<span style="display:inline-block;margin-left:8px;">{_badge(ch.get("method", ""))}</span></p>'
                f'<p style="margin:3px 0 0;font-size:12px;line-height:1.85;color:{BODY};">'
                f'<span style="color:{MUTED};">免费模型</span>　{esc(ch.get("models", ""))}</p>'
                f'<p style="margin:1px 0 0;font-size:12px;line-height:1.85;color:{BODY};">'
                f'<span style="color:{MUTED};">免费量</span>　{esc(ch.get("quota", ""))}</p>'
                f'<p style="margin:2px 0 0;font-size:11px;line-height:1.8;color:{FAINT};">'
                f'API <span style="font-family:{MONO};">{esc(ch.get("api_base", ""))}</span>　·　'
                f'入口 <a href="{esc(ch.get("console", ""))}" style="color:{MUTED};text-decoration:none;border-bottom:1px solid {HAIR};">{esc(ch.get("console", ""))}</a>'
                f"{note}</p></div>"
            )
        blocks.append(
            f'<p style="margin:16px 0 2px;font-size:12px;font-weight:700;letter-spacing:1px;color:{LEAD};">'
            f'{esc(region)}<span style="margin-left:6px;font-weight:400;color:{FAINT};">{len(rows_data)} 家</span></p>'
            + "".join(rows)
        )
    if not blocks:
        return ""
    return f"""
<section style="margin:22px 0 0;padding:18px 16px 12px;background:{PAPER};border:1px solid {HAIR};border-radius:14px;">
  {_section_head("免费渠道", "免费方式 · 免费模型 · 免费量")}
  <p style="margin:0;font-size:12px;line-height:1.8;color:{MUTED};">按平台列出免费方式、免费模型与免费量；额度、限速与条款以官网控制台为准。</p>
  {''.join(blocks)}
</section>"""


def _pool_html(pool: dict, diff: dict, models: list[dict]) -> str:
    if not models:
        return ""
    active_sources = sum(1 for info in (pool.get("sources") or {}).values() if (info or {}).get("free"))
    source_bits = _source_counts(pool)

    rows = []
    for model in models[:MAX_MODEL_ROWS]:
        badge = _new_badge() if model.get("is_new") else ""
        meta = _model_meta(model)
        rows.append(
            f'<div style="padding:9px 0;border-top:1px solid {HAIR};">'
            f'<div>{_power_badge(model.get("power"))}'
            f'<a href="{esc(model.get("url", ""))}" style="margin-left:8px;font-size:13px;font-weight:600;line-height:1.7;color:{INK};text-decoration:none;font-family:{MONO};">{esc(model.get("id", ""))}</a>{badge}</div>'
            f'<p style="margin:3px 0 0;font-size:12px;line-height:1.8;color:{MUTED};">{esc(meta)}</p>'
            f"</div>"
        )
    if len(models) > MAX_MODEL_ROWS:
        rows.append(
            f'<p style="margin:8px 0 0;font-size:12px;line-height:1.8;color:{FAINT};">'
            f"其余 {len(models) - MAX_MODEL_ROWS} 个见 ai.json / ai.md。</p>"
        )

    diff_bits = []
    if diff.get("added"):
        diff_bits.append(f"相比上期新增 {len(diff['added'])} 个：{_names(diff['added'])}")
    if diff.get("removed"):
        diff_bits.append(f"下架 / 转收费 {len(diff['removed'])} 个：{_names(diff['removed'])}")
    diff_line = ""
    if diff_bits:
        diff_line = (
            f'<p style="margin:10px 0 0;padding:9px 12px;font-size:12px;line-height:1.8;color:{LEAD};'
            f'background:{SOFT};border:1px solid {HAIR};border-radius:8px;">{esc("；".join(diff_bits))}</p>'
        )

    return f"""
<section style="margin:22px 0 0;padding:18px 16px 12px;background:{PAPER};border:1px solid {HAIR};border-radius:14px;">
  {_section_head("免费模型", "实时接口 · 多来源合并 · 强度估算排序")}
  <p style="margin:0 0 4px;font-size:12px;line-height:1.8;color:{MUTED};">从 {active_sources} 个公开模型接口共 {pool.get('total', 0)} 个模型中筛出 {pool.get('raw', 0)} 条免费记录，按模型名去重合并为 {len(models)} 个免费文本模型，按强度估算分由高到低排列（近 7 天新增 {pool.get('new', 0)} 个）。</p>
  <p style="margin:6px 0 0;font-size:11px;line-height:1.8;color:{FAINT};">各来源免费模型：{esc("　·　".join(f"{name} {count}" for name, count in source_bits))}</p>
  <p style="margin:4px 0 0;font-size:11px;line-height:1.8;color:{FAINT};">接口：OpenRouter / 魔搭 / Vercel AI Gateway / Kilo Code / OpenCode Zen / AirForce / Pollinations（公开模型列表，无需 Key；调用时以各平台控制台规则为准）</p>
  <p style="margin:4px 0 0;font-size:11px;line-height:1.8;color:{FAINT};">强度分为参数规模、版本代次、Pro/Flash 等档位与上下文的启发式估算，仅用于排序，不代表官方评测结论。</p>
  {diff_line}
  <div style="margin:8px 0 0;">{''.join(rows)}</div>
</section>"""


def _news_html(news: dict) -> str:
    items = news.get("items") or []
    if not items:
        return ""
    rows = []
    for item in items[:MAX_NEWS_ROWS]:
        summary = str(item.get("summary") or "").strip()
        if summary:
            summary = summary[:140] + ("…" if len(summary) > 140 else "")
        summary_html = (
            f'<p style="margin:2px 0 0;font-size:12px;line-height:1.75;color:{BODY};">{esc(summary)}</p>'
            if summary
            else ""
        )
        meta_parts = [str(item.get("source") or "")]
        if item.get("published"):
            meta_parts.append(_time_cn(item.get("published", "")))
        if item.get("region"):
            meta_parts.append(str(item["region"]))
        rows.append(
            f'<div style="padding:10px 0;border-top:1px solid {HAIR};">'
            f'<p style="margin:0;font-size:13px;line-height:1.75;">{_tag_badge(str(item.get("tag") or "动态"))}'
            f'<a href="{esc(item.get("url", ""))}" style="font-weight:600;color:{INK};text-decoration:none;">{esc(item.get("title", ""))}</a></p>'
            f'<p style="margin:3px 0 0;font-size:11px;line-height:1.7;color:{FAINT};">{esc(" · ".join(part for part in meta_parts if part))}</p>'
            f"{summary_html}</div>"
        )
    if len(items) > MAX_NEWS_ROWS:
        rows.append(
            f'<p style="margin:8px 0 0;font-size:12px;line-height:1.8;color:{FAINT};">'
            f"其余 {len(items) - MAX_NEWS_ROWS} 条见 ai.json / ai.md。</p>"
        )
    return f"""
<section style="margin:22px 0 0;padding:18px 16px 12px;background:{PAPER};border:1px solid {HAIR};border-radius:14px;">
  {_section_head("最新动态", f"近 {news.get('window_hours', 72)} 小时 · RSS / HN / Google News · 规则筛选")}
  <p style="margin:0;font-size:12px;line-height:1.8;color:{MUTED};">由模型厂商官方博客、科技媒体、Hacker News、Google News 与 OpenRouter 公告自动筛出免费额度、新模型、调价相关消息，按发布时间倒序；不调用模型，点击标题直达原文。</p>
  <div style="margin:8px 0 0;">{''.join(rows)}</div>
</section>"""


def build_html(payload: dict, date_str: str, generated_at: str) -> str:
    title = payload.get("title") or "免费 AI API 清单"
    channels = payload.get("channels") or {}
    pool = payload.get("free_models") or {}
    news = payload.get("news") or {}
    models = payload.get("models") or []

    total_channels = sum(len(v or []) for v in channels.values())
    meta = (
        f"{date_str}　·　免费渠道 {total_channels} 家　·　"
        f"免费模型 {len(models)} 个　·　最新动态 {news.get('count', 0)} 条　·　以官网为准"
    )
    digest = payload.get("digest") or ""
    digest_html = (
        f'<p style="margin:12px 0 0;font-size:14px;line-height:1.9;color:{LEAD};text-align:justify;">{esc(digest)}</p>'
        if digest
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta name="description" content="{esc(digest)}">
<title>{esc(title)} · {esc(date_str)}</title>
</head>
<body style="margin:0;padding:0;background:{PAGE_BG};">
<!-- 免费 AI API 清单：全内联样式，可直接复制粘贴 -->
<div id="freeai-report" style="max-width:720px;margin:0 auto;padding:0 0 8px;background:{PAPER};font-family:{FONT};color:{BODY};-webkit-font-smoothing:antialiased;">
  <div style="padding:26px 18px 14px;">
    <p style="margin:0 0 10px;font-size:11px;font-weight:700;letter-spacing:3px;color:{ACCENT};">FREE AI API LIST</p>
    <h1 style="margin:0;font-size:25px;line-height:1.45;font-weight:700;letter-spacing:-0.3px;color:{INK};">{esc(title)}</h1>
    <p style="margin:10px 0 0;font-size:12px;line-height:1.8;color:{FAINT};font-family:{MONO};letter-spacing:0.2px;">{esc(meta)}</p>
    {digest_html}
    {_stats_html(payload)}
  </div>

  <div style="padding:0 10px;">
    {_channels_html(channels)}
    {_pool_html(pool, payload.get("pool_diff") or {}, models)}
    {_news_html(news)}
  </div>

  <div style="padding:20px 18px 26px;">
    <p style="margin:0;font-size:11px;line-height:1.9;color:{FAINT};">
      本期由程序抓取 OpenRouter、魔搭、Vercel AI Gateway、Kilo Code、OpenCode Zen、AirForce、Pollinations 公开接口与 RSS / Hacker News / Google News / OpenRouter 公告，并合并人工维护的免费渠道清单生成，不调用任何大模型；免费额度、限速与条款随时调整，请以各平台官网控制台为准。生成时间 {esc(generated_at)}。
    </p>
  </div>
</div>
</body>
</html>
"""


# ---------------------------------------------------------------- Markdown

def _md_cell(text: str) -> str:
    return str(text or "").replace("|", "／").replace("\n", " ").strip()


def build_markdown(payload: dict, date_str: str, generated_at: str) -> str:
    title = payload.get("title") or "免费 AI API 清单"
    channels = payload.get("channels") or {}
    pool = payload.get("free_models") or {}
    news = payload.get("news") or {}
    models = payload.get("models") or []
    total_channels = sum(len(v or []) for v in channels.values())
    active_sources = sum(1 for info in (pool.get("sources") or {}).values() if (info or {}).get("free"))
    source_bits = _source_counts(pool)
    news_items = news.get("items") or []
    news_sources = len(news.get("sources") or {})

    lines: list[str] = [f"# {title}", ""]
    lines.append(
        f"`{date_str}`　·　免费渠道 {total_channels} 家　·　"
        f"免费模型 {len(models)} 个　·　最新动态 {news.get('count', 0)} 条　·　以官网为准"
    )
    lines.append("")
    if payload.get("digest"):
        lines.extend([payload["digest"], ""])

    lines.extend(
        [
            f"- 免费渠道：{total_channels} 家（国内 {len(channels.get('国内') or [])} · 海外 {len(channels.get('海外') or [])}）",
            f"- 免费模型：{len(models)} 个（合并自 {active_sources} 个实时接口，近 7 天新增 {pool.get('new', 0)}）",
            f"- 最新动态：{news.get('count', 0)} 条（近 {news.get('window_hours', 72)} 小时，{news_sources} 个消息源有命中）",
            "",
        ]
    )

    for region in ("国内", "海外"):
        rows_data = channels.get(region) or []
        if not rows_data:
            continue
        lines.extend(
            [
                f"## 免费渠道 · {region}（{len(rows_data)} 家）",
                "",
                "| 平台 | 免费方式 | 免费模型 | 免费量 | API / 入口 |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for ch in rows_data:
            note = f"（{ch['note']}）" if ch.get("note") else ""
            lines.append(
                f"| {_md_cell(ch.get('name'))} | {_md_cell(ch.get('method'))} | {_md_cell(ch.get('models'))} | "
                f"{_md_cell(ch.get('quota'))} | `{_md_cell(ch.get('api_base'))}` · "
                f"[控制台]({ch.get('console', '')}){note} |"
            )
        lines.append("")

    if models:
        diff = payload.get("pool_diff") or {}
        lines.extend(
            [
                "## 免费模型（实时接口 · 按强度估算排序）",
                "",
                f"从 {active_sources} 个公开模型接口共 {pool.get('total', 0)} 个模型中筛出 {pool.get('raw', 0)} 条免费记录，"
                f"按模型名去重合并为 {len(models)} 个免费文本模型，按强度估算分由高到低排列（近 7 天新增 {pool.get('new', 0)} 个）。",
                "",
                "- 接口：`https://openrouter.ai/api/v1`、`https://api-inference.modelscope.cn/v1`、"
                "`https://ai-gateway.vercel.sh/v1`、`https://api.kilocode.ai/api/openrouter/v1`、"
                "`https://opencode.ai/zen/v1`、`https://api.airforce/v1`、`https://text.pollinations.ai/openai`",
                "- 各来源免费模型：" + " / ".join(f"{name} {count}" for name, count in source_bits),
                "- 强度分：参数规模 + 版本代次 + Pro/Flash 等档位 + 上下文的启发式估算，仅用于排序，不代表官方评测结论。",
                "",
            ]
        )
        diff_bits = []
        if diff.get("added"):
            diff_bits.append(f"相比上期新增 {len(diff['added'])} 个：{_names(diff['added'], 8)}")
        if diff.get("removed"):
            diff_bits.append(f"下架 / 转收费 {len(diff['removed'])} 个：{_names(diff['removed'], 8)}")
        if diff_bits:
            lines.extend(["> " + "；".join(diff_bits), ""])

        lines.extend(
            [
                "| 模型 | 强度 | 来源 | 上下文 | 上架 | 备注 |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for model in models:
            notes = []
            if model.get("is_new"):
                notes.append("新增")
            if model.get("open_weight"):
                notes.append("开源权重")
            if model.get("reasoning"):
                notes.append("推理")
            if model.get("modality") and model.get("modality") != "text->text":
                notes.append(str(model["modality"]))
            sources = model.get("sources") or ([model.get("source")] if model.get("source") else [])
            lines.append(
                f"| [{_md_cell(model.get('id'))}]({model.get('url', '')}) | {model.get('power', 0)} | "
                f"{_md_cell(' / '.join(str(s) for s in sources))} | "
                f"{_ctx(model.get('context'))} | {_md_cell(model.get('created'))} | {'、'.join(notes) or '—'} |"
            )
        lines.append("")

    if news_items:
        lines.extend(
            [
                f"## 最新动态（近 {news.get('window_hours', 72)} 小时 · {news.get('count', 0)} 条）",
                "",
                "由模型厂商官方博客、科技媒体、Hacker News、Google News 与 OpenRouter 公告按免费 / 新模型 / 调价关键词自动筛出，"
                "按发布时间倒序；不调用模型。",
                "",
            ]
        )
        for item in news_items:
            meta_parts = [str(item.get("source") or "")]
            if item.get("published"):
                meta_parts.append(_time_cn(item.get("published", "")))
            if item.get("region"):
                meta_parts.append(str(item["region"]))
            lines.append(
                f"- **[{_md_cell(item.get('tag') or '动态')}]** [{_md_cell(item.get('title'))}]({item.get('url', '')})"
                f" — {' · '.join(part for part in meta_parts if part)}"
            )
            summary = str(item.get("summary") or "").strip()
            if summary:
                summary = summary[:140] + ("…" if len(summary) > 140 else "")
                lines.append(f"  > {summary}")
        lines.append("")

    lines.append(
        f"*本期由程序抓取 OpenRouter、魔搭、Vercel AI Gateway、Kilo Code、OpenCode Zen、AirForce、Pollinations "
        f"公开接口与 RSS / Hacker News / Google News / OpenRouter 公告，并合并人工维护的免费渠道清单生成，不调用任何大模型；"
        f"免费额度、限速与条款随时调整，请以各平台官网控制台为准。生成时间 {generated_at}。*"
    )
    return "\n".join(lines).rstrip() + "\n"
