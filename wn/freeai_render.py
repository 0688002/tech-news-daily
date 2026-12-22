"""免费 AI API 清单的渲染：单页 HTML（全内联样式）、Markdown。

两块内容：免费渠道、实时免费模型（多来源合并、按上架时间由新到旧）。
沿用主刊的设计基调（白纸、细线、极浅底色），强调色用青色。
"""
from __future__ import annotations

import html
from datetime import datetime, timedelta, timezone

from .freeai import FEATURED_DAYS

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


def _badge(text: str, color: str = ACCENT, bg: str = ACCENT_SOFT) -> str:
    return (
        f'<span style="display:inline-block;padding:2px 8px;font-size:11px;font-weight:600;'
        f'line-height:1.7;letter-spacing:0.4px;color:{color};background:{bg};border-radius:4px;">'
        f"{esc(text)}</span>"
    )


def _new_badge() -> str:
    return (
        f'<span style="display:inline-block;margin-left:8px;padding:1px 7px;font-size:10px;font-weight:600;'
        f'color:{GREEN};background:{GREEN_SOFT};border-radius:4px;vertical-align:1px;">新增</span>'
    )


def _date_badge(created: str) -> str:
    text = f"上架 {created}" if created else "上架 —"
    return (
        f'<span style="display:inline-block;padding:1px 6px;font-family:{MONO};font-size:11px;font-weight:600;'
        f'line-height:1.7;color:{ACCENT};background:{ACCENT_SOFT};border-radius:4px;vertical-align:1px;">{esc(text)}</span>'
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
    models = payload.get("models") or []
    active_sources = sum(1 for info in (pool.get("sources") or {}).values() if (info or {}).get("free"))
    tiles = [
        (
            "免费渠道",
            str(sum(len(v or []) for v in channels.values())),
            f"国内 {len(channels.get('国内') or [])} · 海外 {len(channels.get('海外') or [])}",
        ),
        (
            "免费模型",
            str(len(models)),
            f"合并自 {active_sources} 个实时接口",
        ),
        (
            "模型来源",
            str(active_sources),
            "聚合网关 / 社区代理 / 官方 API",
        ),
        (
            "近 7 天新增",
            str(pool.get("new", 0)),
            "按上架时间由新到旧",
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
        f'<table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;margin:10px 0 0;border-collapse:separate;border-spacing:6px 0;">'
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
            new_badge = _new_badge() if ch.get("is_new") else ""
            # 自动发现的渠道没有固定 api_base，只有控制台入口，此时不显示空路径
            api_bit = (
                f'API <span style="font-family:{MONO};">{esc(ch["api_base"])}</span>　·　'
                if ch.get("api_base")
                else ""
            )
            quota_src = ch.get("quota_source") or ""
            quota_src_bit = (
                f'　·　额度来源 <a href="{esc(quota_src)}" style="color:{FAINT};text-decoration:none;border-bottom:1px solid {HAIR};">官方说明</a>'
                f'（{esc(ch.get("quota_checked") or "")} 核对）'
                if quota_src
                else ""
            )
            rows.append(
                f'<div style="padding:11px 0;border-top:1px solid {HAIR};">'
                f'<p style="margin:0;font-size:14px;line-height:1.8;color:{INK};">'
                f'<span style="font-weight:700;">{esc(ch.get("name", ""))}</span>'
                f'<span style="display:inline-block;margin-left:8px;">{_badge(ch.get("method", ""))}</span>'
                f"{new_badge}</p>"
                f'<p style="margin:3px 0 0;font-size:12px;line-height:1.85;color:{BODY};">'
                f'<span style="color:{MUTED};">免费模型</span>　{esc(ch.get("models", ""))}</p>'
                f'<p style="margin:1px 0 0;font-size:12px;line-height:1.85;color:{INK};">'
                f'<span style="color:{MUTED};">免费额度</span>　{esc(ch.get("quota", ""))}</p>'
                f'<p style="margin:2px 0 0;font-size:11px;line-height:1.8;color:{FAINT};">'
                f'{api_bit}'
                f'入口 <a href="{esc(ch.get("console", ""))}" style="color:{MUTED};text-decoration:none;border-bottom:1px solid {HAIR};">{esc(ch.get("console", ""))}</a>'
                f"{quota_src_bit}{note}</p></div>"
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
  {_section_head("免费渠道", "免费方式 · 免费模型 · 免费额度")}
  {''.join(blocks)}
</section>"""


def _model_quota_html(model: dict) -> str:
    """模型所在平台的免费额度：一行说清在哪用、能用多少。"""
    quotas = model.get("quotas") or []
    if not quotas:
        return ""
    bits = []
    for quota in quotas:
        source = quota.get("quota_source") or ""
        label = esc(quota.get("platform", ""))
        if source:
            label = (
                f'<a href="{esc(source)}" style="color:{ACCENT};text-decoration:none;'
                f'border-bottom:1px solid {ACCENT_SOFT};">{label}</a>'
            )
        bits.append(f'{label}　{esc(quota.get("quota", ""))}')
    return (
        f'<p style="margin:2px 0 0;font-size:12px;line-height:1.8;color:{LEAD};">'
        f'<span style="color:{MUTED};">免费额度</span>　' + "　｜　".join(bits) + "</p>"
    )


def _pool_html(pool: dict, diff: dict, models: list[dict], total_count: int = 0) -> str:
    if not models:
        return ""
    total = total_count or len(models)

    rows = []
    for model in models[:MAX_MODEL_ROWS]:
        badge = _new_badge() if model.get("is_new") else ""
        meta = _model_meta(model)
        rows.append(
            f'<div style="padding:9px 0;border-top:1px solid {HAIR};">'
            f'<div>{_date_badge(str(model.get("created") or ""))}'
            f'<a href="{esc(model.get("url", ""))}" style="margin-left:8px;font-size:13px;font-weight:600;line-height:1.7;color:{INK};text-decoration:none;font-family:{MONO};">{esc(model.get("id", ""))}</a>{badge}</div>'
            f'<p style="margin:3px 0 0;font-size:12px;line-height:1.8;color:{MUTED};">{esc(meta)}</p>'
            f"{_model_quota_html(model)}"
            f"</div>"
        )
    if len(models) > MAX_MODEL_ROWS:
        rows.append(
            f'<p style="margin:8px 0 0;font-size:12px;line-height:1.8;color:{FAINT};">'
            f"其余 {len(models) - MAX_MODEL_ROWS} 个见 ai.json。</p>"
        )
    else:
        rows.append(
            f'<p style="margin:8px 0 0;font-size:12px;line-height:1.8;color:{FAINT};">'
            f"完整 {total} 个免费模型见 ai.json。</p>"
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
  {_section_head("近期大参数模型", f"最近 {FEATURED_DAYS} 天 · {len(models)} 个 · 每个模型标注所在平台免费额度")}
  {diff_line}
  <div style="margin:8px 0 0;">{''.join(rows)}</div>
</section>"""


def build_html(payload: dict, date_str: str, generated_at: str, cover_src: str = "") -> str:
    title = payload.get("title") or "免费 AI API 清单"
    channels = payload.get("channels") or {}
    pool = payload.get("free_models") or {}
    models = payload.get("models") or []
    featured = payload.get("featured_models") or models

    total_channels = sum(len(v or []) for v in channels.values())
    meta = (
        f"{date_str}　·　免费渠道 {total_channels} 家　·　"
        f"免费模型 {len(models)} 个　·　以官网为准"
    )
    cover_html = (
        f'<div style="padding:0 10px 14px;"><img src="{esc(cover_src)}" alt="{esc(title)}" '
        f'style="display:block;width:100%;height:auto;border-radius:14px;border:1px solid {HAIR};"></div>'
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
<!-- 免费 AI API 清单：全内联样式，可直接复制粘贴 -->
<div id="freeai-report" style="max-width:720px;margin:0 auto;padding:0 0 8px;background:{PAPER};font-family:{FONT};color:{BODY};-webkit-font-smoothing:antialiased;">
  {cover_html}
  <div style="padding:8px 18px 14px;">
    <p style="margin:0 0 10px;font-size:11px;font-weight:700;letter-spacing:3px;color:{ACCENT};">FREE AI API LIST</p>
    <h1 style="margin:0;font-size:25px;line-height:1.45;font-weight:700;letter-spacing:-0.3px;color:{INK};">{esc(title)}</h1>
    <p style="margin:10px 0 0;font-size:12px;line-height:1.8;color:{FAINT};font-family:{MONO};letter-spacing:0.2px;">{esc(meta)}</p>
    {_stats_html(payload)}
  </div>

  <div style="padding:0 10px;">
    {_channels_html(channels)}
    {_pool_html(pool, payload.get("pool_diff") or {}, featured, total_count=len(models))}
  </div>
</div>
</body>
</html>
"""


# ---------------------------------------------------------------- Markdown

def _md_cell(text: str) -> str:
    return str(text or "").replace("|", "／").replace("\n", " ").strip()


def build_markdown(payload: dict, date_str: str, generated_at: str, cover_path: str = "") -> str:
    title = payload.get("title") or "免费 AI API 清单"
    channels = payload.get("channels") or {}
    models = payload.get("models") or []
    featured = payload.get("featured_models") or models
    total_channels = sum(len(v or []) for v in channels.values())

    lines: list[str] = []
    if cover_path:
        lines.extend([f"![{title}]({cover_path})", ""])
    lines.extend([f"# {title}", ""])
    lines.append(
        f"`{date_str}`　·　免费渠道 {total_channels} 家　·　"
        f"免费模型 {len(models)} 个　·　以官网为准"
    )
    lines.append("")

    for region in ("国内", "海外"):
        rows_data = channels.get(region) or []
        if not rows_data:
            continue
        lines.extend(
            [
                f"## 免费渠道 · {region}（{len(rows_data)} 家）",
                "",
                "| 平台 | 免费方式 | 免费模型 | 免费额度 | API / 入口 |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for ch in rows_data:
            note = f"（{ch['note']}）" if ch.get("note") else ""
            name = _md_cell(ch.get("name"))
            if ch.get("is_new"):
                name += " `新增`"
            api = f"`{_md_cell(ch.get('api_base'))}` · " if ch.get("api_base") else ""
            lines.append(
                f"| {name} | {_md_cell(ch.get('method'))} | {_md_cell(ch.get('models'))} | "
                f"{_md_cell(ch.get('quota'))} | {api}"
                f"[控制台]({ch.get('console', '')}){note} |"
            )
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
    return "\n".join(lines).rstrip() + "\n"
