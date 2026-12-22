"""免费 AI 模型日报的渲染：单页 HTML（全内联样式）、Markdown。

只保留「模型 + 所在平台免费额度」：每个模型卡片直接写清来源平台、上下文、能力和能免费用多少。
沿用主刊的设计基调（白纸、细线、极浅底色），强调色用青色。
"""
from __future__ import annotations

import html
from datetime import datetime, timedelta, timezone

from .freeai import FEATURED_DAYS

PAGE_BG = "#f1f3f6"
PAPER = "#ffffff"
INK = "#0f1218"
BODY = "#3b414a"
LEAD = "#565d68"
MUTED = "#8b929c"
FAINT = "#b0b6bf"
HAIR = "#e9ebef"
SOFT = "#fafbfc"
ACCENT = "#0b7285"
ACCENT_DEEP = "#085464"
ACCENT_SOFT = "#e6f4f7"
GREEN = "#2b8a3e"
GREEN_SOFT = "#ebfbee"

FONT = (
    "-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB',"
    "'Microsoft YaHei','Helvetica Neue',Arial,sans-serif"
)
MONO = "'SF Mono',Menlo,Consolas,'Courier New',monospace"
CST = timezone(timedelta(hours=8))

MAX_MODEL_ROWS = 60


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


def _pill(text: str, color: str = ACCENT, bg: str = ACCENT_SOFT) -> str:
    return (
        f'<span style="display:inline-block;padding:2px 8px;font-size:11px;font-weight:600;'
        f'line-height:1.7;letter-spacing:0.3px;color:{color};background:{bg};border-radius:999px;">'
        f"{esc(text)}</span>"
    )


def _new_badge() -> str:
    return (
        f'<span style="display:inline-block;margin-left:8px;padding:1px 8px;font-size:10px;font-weight:700;'
        f'color:{GREEN};background:{GREEN_SOFT};border-radius:999px;vertical-align:1px;">新增</span>'
    )


def _date_badge(created: str) -> str:
    text = f"上架 {created}" if created else "上架 —"
    return (
        f'<span style="display:inline-block;padding:1px 7px;font-family:{MONO};font-size:11px;font-weight:600;'
        f'line-height:1.8;color:{ACCENT_DEEP};background:{ACCENT_SOFT};border-radius:5px;vertical-align:1px;">{esc(text)}</span>'
    )


def _names(entries: list[dict], limit: int = 6) -> str:
    return "、".join(str(entry.get("name") or entry.get("id")) for entry in entries[:limit])


# ---------------------------------------------------------------- HTML 区块

def _stats_html(payload: dict) -> str:
    pool = payload.get("free_models") or {}
    models = payload.get("models") or []
    featured = payload.get("featured_models") or []
    active_sources = sum(1 for info in (pool.get("sources") or {}).values() if (info or {}).get("free"))
    tiles = [
        (
            "近期推荐",
            str(len(featured)),
            f"最近 {FEATURED_DAYS} 天 · 大参数模型",
        ),
        (
            "全部免费模型",
            str(len(models)),
            "多来源合并去重",
        ),
        (
            "实时来源",
            str(active_sources),
            "聚合网关 / 社区 / 官方 API",
        ),
    ]
    cells = "".join(
        f'<td style="width:33.33%;padding:11px 12px 10px;background:{SOFT};border:1px solid {HAIR};border-radius:12px;vertical-align:top;">'
        f'<p style="margin:0;font-size:11px;line-height:1.7;color:{MUTED};">{esc(label)}</p>'
        f'<p style="margin:2px 0 0;font-family:{MONO};font-size:22px;font-weight:700;line-height:1.3;color:{INK};">{esc(value)}</p>'
        f'<p style="margin:2px 0 0;font-size:11px;line-height:1.7;color:{FAINT};">{esc(sub)}</p>'
        f"</td>"
        for label, value, sub in tiles
    )
    return (
        f'<table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;margin:12px 0 0;border-collapse:separate;border-spacing:8px 0;">'
        f"<tr>{cells}</tr></table>"
    )


def _model_chips(model: dict) -> str:
    """模型标签行：来源平台 / 上下文 / 能力。"""
    chips: list[str] = []
    sources = model.get("sources") or ([model.get("source")] if model.get("source") else [])
    for source in sources:
        chips.append(_pill(str(source), ACCENT_DEEP, ACCENT_SOFT))
    if model.get("context"):
        chips.append(_pill(f"上下文 {_ctx(model['context'])}", LEAD, "#f1f3f6"))
    if model.get("open_weight"):
        chips.append(_pill("开源权重", LEAD, "#f1f3f6"))
    if model.get("reasoning"):
        chips.append(_pill("推理", LEAD, "#f1f3f6"))
    if model.get("modality") and model.get("modality") != "text->text":
        chips.append(_pill(str(model["modality"]), LEAD, "#f1f3f6"))
    return "".join(chips)


def _quota_block(model: dict) -> str:
    """每个来源平台一条额度说明，直接回答「在哪用、能用多少」。"""
    quotas = model.get("quotas") or []
    if not quotas:
        return ""
    rows: list[str] = []
    for quota in quotas:
        source = quota.get("quota_source") or ""
        platform = esc(quota.get("platform", ""))
        if source:
            platform_html = (
                f'<a href="{esc(source)}" style="color:{ACCENT_DEEP};font-weight:600;text-decoration:none;'
                f'border-bottom:1px solid {ACCENT_SOFT};">{platform}</a>'
            )
        else:
            platform_html = f'<span style="color:{ACCENT_DEEP};font-weight:600;">{platform}</span>'
        rows.append(
            f'<p style="margin:4px 0 0;font-size:12px;line-height:1.8;color:{LEAD};">'
            f'<span style="display:inline-block;min-width:118px;vertical-align:top;">{platform_html}</span>'
            f'<span style="color:{BODY};">{esc(quota.get("quota", ""))}</span></p>'
        )
    return (
        f'<div style="margin:10px 0 0;padding:8px 12px;background:{SOFT};border:1px solid {HAIR};border-radius:8px;">'
        f'<p style="margin:0;font-size:11px;font-weight:700;letter-spacing:1px;color:{MUTED};">免费额度</p>'
        + "".join(rows)
        + "</div>"
    )


def _model_card(model: dict) -> str:
    badge = _new_badge() if model.get("is_new") else ""
    created = str(model.get("created") or "")
    return (
        f'<div style="margin:10px 0 0;padding:14px 14px 13px;background:{PAPER};border:1px solid {HAIR};border-radius:14px;">'
        f'<div>{_date_badge(created)}'
        f'<a href="{esc(model.get("url", ""))}" style="margin-left:8px;font-size:14px;font-weight:700;line-height:1.8;color:{INK};text-decoration:none;font-family:{MONO};word-break:break-all;">{esc(model.get("id", ""))}</a>{badge}</div>'
        f'<div style="margin:6px 0 0;">{_model_chips(model)}</div>'
        f"{_quota_block(model)}"
        f"</div>"
    )


def _pool_html(pool: dict, diff: dict, models: list[dict], total_count: int = 0) -> str:
    if not models:
        return ""
    total = total_count or len(models)
    cards = "".join(_model_card(model) for model in models[:MAX_MODEL_ROWS])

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
<section style="margin:0 0 4px;">
  <div style="margin:0 0 2px;">
    <p style="margin:0;font-size:12px;font-weight:700;letter-spacing:1.5px;color:{INK};">近期大参数模型</p>
    <p style="margin:3px 0 0;font-size:11px;line-height:1.7;color:{FAINT};">最近 {FEATURED_DAYS} 天 · {len(models)} 个 · 完整 {total} 个免费模型见 ai.json</p>
  </div>
  {diff_line}
  {cards}
</section>"""


def build_html(payload: dict, date_str: str, generated_at: str, cover_src: str = "") -> str:
    title = payload.get("title") or "免费 AI 模型日报"
    pool = payload.get("free_models") or {}
    models = payload.get("models") or []
    featured = payload.get("featured_models") or models

    meta = f"{date_str}　·　全部 {len(models)} 个免费模型　·　额度以官网为准"
    cover_html = (
        f'<div style="padding:0 10px 12px;"><img src="{esc(cover_src)}" alt="{esc(title)}" '
        f'style="display:block;width:100%;height:auto;border-radius:16px;border:1px solid {HAIR};"></div>'
        if cover_src
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta name="description" content="{esc(title)}">
<title>{esc(title)} · {esc(date_str)}</title>
</head>
<body style="margin:0;padding:0;background:{PAGE_BG};">
<!-- 免费 AI 模型日报：全内联样式，可直接复制粘贴 -->
<div id="freeai-report" style="max-width:720px;margin:0 auto;padding:0 0 18px;background:{PAPER};font-family:{FONT};color:{BODY};-webkit-font-smoothing:antialiased;">
  {cover_html}
  <div style="padding:6px 20px 4px;">
    <p style="margin:0 0 8px;font-size:11px;font-weight:700;letter-spacing:3px;color:{ACCENT};">FREE AI MODELS</p>
    <h1 style="margin:0;font-size:24px;line-height:1.45;font-weight:700;letter-spacing:-0.3px;color:{INK};">{esc(title)}</h1>
    <p style="margin:8px 0 0;font-size:12px;line-height:1.8;color:{FAINT};font-family:{MONO};letter-spacing:0.2px;">{esc(meta)}</p>
    {_stats_html(payload)}
  </div>
  <div style="padding:18px 14px 0;">
    {_pool_html(pool, payload.get("pool_diff") or {}, featured, total_count=len(models))}
  </div>
  <div style="padding:14px 20px 0;">
    <p style="margin:0;font-size:11px;line-height:1.8;color:{FAINT};">额度、限速与条款以各平台官网控制台为准 · 生成于 {esc(generated_at)}</p>
  </div>
</div>
</body>
</html>
"""


# ---------------------------------------------------------------- Markdown

def _md_cell(text: str) -> str:
    return str(text or "").replace("|", "／").replace("\n", " ").strip()


def build_markdown(payload: dict, date_str: str, generated_at: str, cover_path: str = "") -> str:
    title = payload.get("title") or "免费 AI 模型日报"
    models = payload.get("models") or []
    featured = payload.get("featured_models") or models

    lines: list[str] = []
    if cover_path:
        lines.extend([f"![{title}]({cover_path})", ""])
    lines.extend([f"# {title}", ""])
    lines.append(f"`{date_str}`　·　全部 {len(models)} 个免费模型　·　额度以官网为准")
    lines.append("")

    if featured:
        diff = payload.get("pool_diff") or {}
        lines.extend(
            [
                f"## 近期大参数模型（最近 {FEATURED_DAYS} 天 · {len(featured)} 个）",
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
                "| 模型 | 上架 | 来源 | 上下文 | 免费额度 | 备注 |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for model in featured[:MAX_MODEL_ROWS]:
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
            quota_text = "；".join(
                f"{_md_cell(q.get('platform'))}：{_md_cell(q.get('quota'))}"
                for q in (model.get("quotas") or [])
            )
            lines.append(
                f"| [{_md_cell(model.get('id'))}]({model.get('url', '')}) | {_md_cell(model.get('created')) or '—'} | "
                f"{_md_cell(' / '.join(str(s) for s in sources))} | "
                f"{_ctx(model.get('context'))} | {quota_text or '—'} | {'、'.join(notes) or '—'} |"
            )
        lines.extend(["", f"完整 {len(models)} 个免费模型见 ai.json。"])
        lines.append("")
    lines.extend([f"额度、限速与条款以各平台官网控制台为准 · 生成于 {generated_at}", ""])
    return "\n".join(lines).rstrip() + "\n"
