"""免费 AI API 日报的渲染：单页 HTML（全内联样式）、Markdown。

沿用主刊的设计基调（白纸、细线、极浅底色），只把强调色换成青色，和公众号正文区分开。
"""
from __future__ import annotations

import html

from .common import truncate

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


def esc(text: str | None) -> str:
    return html.escape(str(text or ""), quote=True)


def _ctx(n) -> str:
    try:
        value = int(n or 0)
    except (TypeError, ValueError):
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


# ---------------------------------------------------------------- HTML

def _highlight_card(item: dict, idx: int) -> str:
    region = item.get("region") or "海外"
    region_badge = _badge(region, ACCENT if region == "国内" else "#5b6470", ACCENT_SOFT if region == "国内" else SOFT)
    tags = [t for t in (item.get("tags") or []) if t][:3]
    tag_html = ""
    if tags:
        chips = "".join(
            f'<span style="display:inline-block;margin:0 6px 0 0;padding:2px 9px;font-size:11px;'
            f'line-height:1.7;color:{MUTED};background:{SOFT};border:1px solid {HAIR};border-radius:999px;">'
            f"{esc(tag)}</span>"
            for tag in tags
        )
        tag_html = f'<p style="margin:12px 0 0;line-height:1.9;">{chips}</p>'

    why = (item.get("why") or "").strip()
    why_html = ""
    if why:
        why_html = (
            f'<div style="margin:14px 0 0;padding:11px 14px;background:{SOFT};border:1px solid {HAIR};border-radius:10px;">'
            f'<p style="margin:0;font-size:13px;line-height:1.85;color:{LEAD};">'
            f'<span style="display:inline-block;margin-right:8px;padding:1px 7px;font-size:11px;font-weight:600;'
            f'letter-spacing:0.4px;color:{ACCENT};background:{ACCENT_SOFT};border-radius:4px;vertical-align:2px;">值不值得薅</span>'
            f"{esc(why)}</p></div>"
        )

    url = item.get("url") or ""
    source_line = esc(item.get("source") or "")
    if url.startswith("http"):
        source_line = (
            f'<a href="{esc(url)}" style="color:{MUTED};text-decoration:none;border-bottom:1px solid {HAIR};">'
            f"{source_line}</a>"
        )

    return f"""
<section style="margin:14px 0 0;padding:18px 16px 16px;background:{PAPER};border:1px solid {HAIR};border-radius:14px;">
  <p style="margin:0 0 10px;line-height:1.4;">
    <span style="display:inline-block;font-family:{MONO};font-size:13px;font-weight:700;letter-spacing:0.5px;color:{ACCENT};">{idx:02d}</span>
    <span style="display:inline-block;margin-left:10px;vertical-align:1px;">{region_badge}</span>
  </p>
  <h2 style="margin:0;font-size:19px;line-height:1.5;font-weight:700;letter-spacing:-0.1px;color:{INK};">{esc(item.get('headline', ''))}</h2>
  <p style="margin:12px 0 0;font-size:15px;line-height:1.9;color:{BODY};text-align:justify;">{esc(item.get('summary', ''))}</p>
  {why_html}
  {tag_html}
  <p style="margin:12px 0 0;font-size:12px;line-height:1.8;color:{FAINT};">来源　{source_line}</p>
</section>"""


def _pool_html(pool: dict, diff: dict) -> str:
    items = pool.get("items") or []
    domestic = pool.get("domestic") or {}
    dom_items = domestic.get("items") or []
    if not items and not dom_items:
        return ""
    new_ids = {entry.get("id") for entry in (diff.get("added") or [])}
    dom_diff = diff.get("domestic") or {}
    dom_new_ids = {entry.get("id") for entry in (dom_diff.get("added") or [])}

    rows = []
    for item in items:
        is_new = bool(item.get("is_new")) or item.get("id") in new_ids
        badge = (
            f'<span style="display:inline-block;margin-left:8px;padding:1px 7px;font-size:10px;font-weight:600;'
            f'color:{GREEN};background:{GREEN_SOFT};border-radius:4px;vertical-align:1px;">新增</span>'
            if is_new
            else ""
        )
        tags = []
        if item.get("open_weight"):
            tags.append("开源权重")
        if item.get("modality") and item.get("modality") != "text->text":
            tags.append(str(item["modality"]))
        meta = " · ".join(
            part
            for part in (
                f"上下文 {_ctx(item.get('context'))}",
                f"上架 {item.get('created', '')}" if item.get("created") else "",
                " · ".join(tags),
            )
            if part
        )
        rows.append(
            f'<div style="padding:9px 0;border-top:1px solid {HAIR};">'
            f'<a href="{esc(item.get("url", ""))}" style="font-size:13px;font-weight:600;line-height:1.7;color:{INK};text-decoration:none;font-family:{MONO};">{esc(item.get("id", ""))}</a>{badge}'
            f'<p style="margin:2px 0 0;font-size:12px;line-height:1.8;color:{MUTED};">{esc(meta)}</p>'
            f"</div>"
        )

    dom_chips = []
    for item in dom_items:
        is_new = bool(item.get("is_new")) or item.get("id") in dom_new_ids
        border = f"1px solid {GREEN}" if is_new else f"1px solid {HAIR}"
        tail = (
            f' <span style="font-family:{FONT};font-size:10px;font-weight:700;color:{GREEN};">NEW</span>'
            if is_new
            else ""
        )
        dom_chips.append(
            f'<a href="{esc(item.get("url", ""))}" style="display:inline-block;margin:0 6px 7px 0;padding:3px 9px;'
            f'font-size:11px;line-height:1.7;font-family:{MONO};color:{INK};background:{SOFT};border:{border};'
            f'border-radius:6px;text-decoration:none;">{esc(item.get("id", ""))}{tail}</a>'
        )

    dom_block = ""
    if dom_items:
        dom_block = (
            f'<p style="margin:18px 0 4px;font-size:12px;font-weight:700;line-height:1.8;color:{LEAD};">'
            f'魔搭 ModelScope · 国内免费推理 API 可用模型（{domestic.get("count", len(dom_items))} 个，近 7 天新增 {domestic.get("new", 0)} 个）</p>'
            f'<p style="margin:0 0 4px;font-size:12px;line-height:1.8;color:{MUTED};">'
            f'<span style="font-family:{MONO};">{esc(domestic.get("endpoint", ""))}</span>　·　实名注册后即可调用，绿色边框为近期新增</p>'
            f'<div style="margin:8px 0 0;line-height:2;">{"".join(dom_chips)}</div>'
        )

    diff_bits = []
    if diff.get("removed"):
        names = "、".join(str(entry.get("name") or entry.get("id")) for entry in diff["removed"][:6])
        diff_bits.append(f"OpenRouter 相比上期下架/转收费 {len(diff['removed'])} 个：{names}")
    if dom_diff.get("removed"):
        names = "、".join(str(entry.get("name") or entry.get("id")) for entry in dom_diff["removed"][:6])
        diff_bits.append(f"魔搭移除 {len(dom_diff['removed'])} 个：{names}")
    diff_line = ""
    if diff_bits:
        diff_line = (
            f'<p style="margin:10px 0 0;padding:9px 12px;font-size:12px;line-height:1.8;color:{LEAD};'
            f'background:{SOFT};border:1px solid {HAIR};border-radius:8px;">{esc("；".join(diff_bits))}</p>'
        )

    return f"""
<section style="margin:26px 0 0;padding:18px 16px 12px;background:{PAPER};border:1px solid {HAIR};border-radius:14px;">
  <p style="margin:0 0 4px;font-size:11px;font-weight:600;letter-spacing:2px;color:{MUTED};">
    <span style="display:inline-block;width:5px;height:5px;margin-right:8px;background:{ACCENT};vertical-align:3px;"></span>
    免费模型池 · 实时接口
  </p>
  <p style="margin:0 0 8px;font-size:12px;line-height:1.8;color:{MUTED};">
    OpenRouter 共 {pool.get('total', 0)} 个模型中筛出 {pool.get('free', 0)} 个输入输出都免费的文本模型，近 7 天新增 {pool.get('new', 0)} 个。
  </p>
  {diff_line}
  <div style="margin:8px 0 0;">{''.join(rows)}</div>
  {dom_block}
</section>"""


def _catalog_html(catalog: dict[str, list[dict]]) -> str:
    blocks = []
    for region in ("国内", "海外"):
        tiers = catalog.get(region) or []
        if not tiers:
            continue
        rows = []
        for tier in tiers:
            note = f"<br><span style=\"color:{FAINT};\">{esc(tier['note'])}</span>" if tier.get("note") else ""
            rows.append(
                f'<div style="padding:10px 0;border-top:1px solid {HAIR};">'
                f'<p style="margin:0;font-size:13px;line-height:1.8;color:{INK};">'
                f'<span style="font-weight:700;">{esc(tier.get("name", ""))}</span>'
                f'<span style="display:inline-block;margin-left:8px;">{_badge(tier.get("kind", ""))}</span></p>'
                f'<p style="margin:3px 0 0;font-size:12px;line-height:1.8;color:{MUTED};">'
                f'{esc(tier.get("models", ""))}　·　{esc(tier.get("quota", ""))}</p>'
                f'<p style="margin:2px 0 0;font-size:12px;line-height:1.8;color:{FAINT};">'
                f'入口 <a href="{esc(tier.get("console", ""))}" style="color:{MUTED};text-decoration:none;border-bottom:1px solid {HAIR};">{esc(tier.get("console", ""))}</a>'
                f'　·　API <span style="font-family:{MONO};">{esc(tier.get("api_base", ""))}</span>{note}</p>'
                f"</div>"
            )
        blocks.append(
            f'<p style="margin:16px 0 0;font-size:12px;font-weight:700;letter-spacing:1px;color:{LEAD};">{esc(region)}</p>'
            + "".join(rows)
        )
    if not blocks:
        return ""
    return f"""
<section style="margin:26px 0 0;padding:18px 16px 12px;background:{PAPER};border:1px solid {HAIR};border-radius:14px;">
  <p style="margin:0 0 4px;font-size:11px;font-weight:600;letter-spacing:2px;color:{MUTED};">
    <span style="display:inline-block;width:5px;height:5px;margin-right:8px;background:{ACCENT};vertical-align:3px;"></span>
    免费额度清单 · 人工维护
  </p>
  <p style="margin:0;font-size:12px;line-height:1.8;color:{MUTED};">按平台整理的长期免费模型 / 新用户额度 / 体验金，额度与限速以官网控制台为准。</p>
  {''.join(blocks)}
</section>"""


def build_html(report: dict, date_str: str, generated_at: str, stats: dict | None = None) -> str:
    title = report.get("title") or "免费 AI API 日报"
    highlights = report.get("highlights") or []
    tips = [t for t in (report.get("tips") or []) if str(t).strip()]

    toc_rows = "".join(
        f'<p style="margin:{"0" if idx == 1 else "5px"} 0 0;font-size:13px;line-height:1.8;color:{LEAD};">'
        f'<span style="display:inline-block;width:24px;font-family:{MONO};font-size:12px;font-weight:700;color:{ACCENT};">{idx:02d}</span>'
        f"{esc(item.get('headline', ''))}</p>"
        for idx, item in enumerate(highlights, 1)
    )
    toc_html = ""
    if toc_rows:
        toc_html = f"""
<section style="margin:16px 0 0;padding:15px 14px;background:{SOFT};border:1px solid {HAIR};border-radius:12px;">
  <p style="margin:0 0 8px;font-size:11px;font-weight:600;letter-spacing:2px;color:{MUTED};">速览</p>
  {toc_rows}
</section>"""

    cards = "".join(_highlight_card(item, idx) for idx, item in enumerate(highlights, 1))

    tips_html = ""
    if tips:
        rows = "".join(
            f'<p style="margin:{"0" if idx == 1 else "8px"} 0 0;font-size:13px;line-height:1.85;color:{LEAD};">'
            f'<span style="display:inline-block;margin-right:8px;font-family:{MONO};font-size:12px;font-weight:700;color:{ACCENT};">{idx:02d}</span>'
            f"{esc(tip)}</p>"
            for idx, tip in enumerate(tips, 1)
        )
        tips_html = f"""
<section style="margin:26px 0 0;padding:16px 16px 15px;background:{PAPER};border:1px solid {HAIR};border-radius:14px;">
  <p style="margin:0 0 8px;font-size:11px;font-weight:600;letter-spacing:2px;color:{MUTED};">
    <span style="display:inline-block;width:5px;height:5px;margin-right:8px;background:{ACCENT};vertical-align:3px;"></span>
    上手提示
  </p>
  {rows}
</section>"""

    closing = report.get("closing") or ""
    closing_html = ""
    if closing:
        closing_html = (
            f'<p style="margin:18px 2px 0;font-size:14px;line-height:1.9;color:{LEAD};">{esc(closing)}</p>'
        )

    intro = report.get("intro") or ""
    intro_html = (
        f'<p style="margin:14px 0 0;font-size:15px;line-height:1.95;color:{LEAD};text-align:justify;">{esc(intro)}</p>'
        if intro
        else ""
    )

    degraded = report.get("degraded")
    mode_note = "规则摘录稿（模型接口暂不可用）" if degraded else "AI 辅助整理"

    pool_html = _pool_html(report.get("free_models") or {}, report.get("pool_diff") or {})
    catalog_html = _catalog_html(report.get("catalog") or {})

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta name="description" content="{esc(report.get('digest') or '')}">
<title>{esc(title)} · {esc(date_str)}</title>
</head>
<body style="margin:0;padding:0;background:{PAGE_BG};">
<!-- 免费 AI API 日报：全内联样式，可直接复制粘贴 -->
<div id="freeai-report" style="max-width:720px;margin:0 auto;padding:0 0 8px;background:{PAPER};font-family:{FONT};color:{BODY};-webkit-font-smoothing:antialiased;">
  <div style="padding:26px 18px 18px;">
    <p style="margin:0 0 10px;font-size:11px;font-weight:700;letter-spacing:3px;color:{ACCENT};">FREE AI API DAILY</p>
    <h1 style="margin:0;font-size:26px;line-height:1.45;font-weight:700;letter-spacing:-0.3px;color:{INK};">{esc(title)}</h1>
    <p style="margin:10px 0 0;font-size:12px;line-height:1.8;color:{FAINT};font-family:{MONO};letter-spacing:0.2px;">{esc(date_str)}　·　{mode_note}　·　{len(highlights)} 条消息</p>
    {intro_html}
    {toc_html}
  </div>

  <section style="padding:0 10px;">
    {cards}
  </section>

  <div style="padding:0 10px;">
    {pool_html}
    {catalog_html}
    {tips_html}
    {closing_html}
  </div>

  <div style="padding:20px 18px 26px;">
    <p style="margin:0;font-size:11px;line-height:1.9;color:{FAINT};">
      本期由程序自动抓取公开信息（RSS、Hacker News、OpenRouter 模型接口）并整理，{mode_note}；免费额度、限速与条款随时调整，请以各平台官网控制台为准。生成时间 {esc(generated_at)}。
    </p>
  </div>
</div>
</body>
</html>
"""


# ---------------------------------------------------------------- Markdown

def _md_cell(text: str) -> str:
    return str(text or "").replace("|", "／").replace("\n", " ").strip()


def build_markdown(report: dict, date_str: str, generated_at: str) -> str:
    title = report.get("title") or "免费 AI API 日报"
    highlights = report.get("highlights") or []
    lines: list[str] = [f"# {title}", ""]

    meta = f"`{date_str}`　·　免费 AI API 日报　·　{len(highlights)} 条消息"
    lines.extend([meta, ""])

    if report.get("intro"):
        lines.extend([report["intro"], ""])

    if highlights:
        lines.extend(["## 速览", ""])
        for idx, item in enumerate(highlights, 1):
            lines.append(f"{idx:02d}　{item.get('region', '')}｜{item.get('headline', '')}")
        lines.append("")

    for idx, item in enumerate(highlights, 1):
        lines.extend([f"## {idx:02d}　{item.get('headline', '')}", ""])
        bits = [f"`{item.get('region', '')}`"]
        if item.get("source"):
            bits.append(str(item["source"]))
        url = str(item.get("url") or "")
        if url.startswith("http"):
            bits.append(f"[查看来源]({url})")
        lines.extend(["　·　".join(bits), ""])
        if item.get("summary"):
            lines.extend([item["summary"], ""])
        if item.get("why"):
            lines.extend([f"> **值不值得薅**　{item['why']}", ""])
        tags = [t for t in (item.get("tags") or []) if t]
        if tags:
            lines.extend([" ".join(f"`#{t}`" for t in tags), ""])

    pool = report.get("free_models") or {}
    pool_items = pool.get("items") or []
    domestic = pool.get("domestic") or {}
    dom_items = domestic.get("items") or []
    if pool_items or dom_items:
        lines.extend(["## 免费模型池（实时接口）", ""])
    if pool_items:
        lines.append(
            f"### OpenRouter · 海外免费模型池\n\n"
            f"共 {pool.get('total', 0)} 个模型中筛出 {pool.get('free', 0)} 个输入输出都免费的文本模型，"
            f"近 7 天新增 {pool.get('new', 0)} 个。"
        )
        lines.append("")
        diff = report.get("pool_diff") or {}
        if diff.get("removed"):
            removed = "、".join(str(e.get("name") or e.get("id")) for e in diff["removed"][:8])
            lines.extend([f"> 相比上期下架/转收费 {len(diff['removed'])} 个：{removed}", ""])
        lines.extend(["| 模型 ID | 上下文 | 上架 | 备注 |", "| --- | --- | --- | --- |"])
        for item in pool_items:
            notes = []
            if item.get("is_new"):
                notes.append("新增")
            if item.get("open_weight"):
                notes.append("开源权重")
            if item.get("modality") and item.get("modality") != "text->text":
                notes.append(str(item["modality"]))
            lines.append(
                f"| [{_md_cell(item.get('id'))}]({item.get('url', '')}) | {_ctx(item.get('context'))} | "
                f"{_md_cell(item.get('created'))} | {'、'.join(notes) or '—'} |"
            )
        lines.append("")
    if dom_items:
        dom_diff = (report.get("pool_diff") or {}).get("domestic") or {}
        lines.append(
            f"### 魔搭 ModelScope · 国内免费推理 API\n\n"
            f"`{domestic.get('endpoint', '')}`　实名注册后即可调用；共 {domestic.get('count', len(dom_items))} 个可用模型，"
            f"近 7 天新增 {domestic.get('new', 0)} 个。"
        )
        lines.append("")
        if dom_diff.get("removed"):
            removed = "、".join(str(e.get("name") or e.get("id")) for e in dom_diff["removed"][:8])
            lines.extend([f"> 相比上期移除 {len(dom_diff['removed'])} 个：{removed}", ""])
        lines.extend(["| 模型 | 上架 | 备注 |", "| --- | --- | --- |"])
        for item in dom_items:
            lines.append(
                f"| [{_md_cell(item.get('id'))}]({item.get('url', '')}) | {_md_cell(item.get('created'))} | "
                f"{'新增' if item.get('is_new') else '—'} |"
            )
        lines.append("")

    catalog = report.get("catalog") or {}
    if catalog:
        lines.extend(["## 免费额度清单（人工维护）", "", "额度与限速以官网控制台为准。", ""])
        for region in ("国内", "海外"):
            tiers = catalog.get(region) or []
            if not tiers:
                continue
            lines.extend([f"### {region}", "", "| 平台 | 类型 | 免费内容 | 额度 / 限制 | 入口 |", "| --- | --- | --- | --- | --- |"])
            for tier in tiers:
                lines.append(
                    f"| {_md_cell(tier.get('name'))} | {_md_cell(tier.get('kind'))} | {_md_cell(tier.get('models'))} | "
                    f"{_md_cell(tier.get('quota'))} | [{_md_cell(tier.get('name'))}]({tier.get('console', '')}) |"
                )
            lines.append("")

    tips = [t for t in (report.get("tips") or []) if str(t).strip()]
    if tips:
        lines.extend(["## 上手提示", ""])
        lines.extend([f"- {tip}" for tip in tips])
        lines.append("")

    if report.get("closing"):
        lines.extend([report["closing"], ""])

    mode_note = "规则摘录稿（模型接口暂不可用）" if report.get("degraded") else "AI 辅助整理"
    lines.append(
        f"*本期由程序自动抓取公开信息（RSS、Hacker News、OpenRouter 模型接口）并整理，{mode_note}；"
        f"免费额度、限速与条款随时调整，请以各平台官网控制台为准。生成时间 {generated_at}。*"
    )
    return "\n".join(lines).rstrip() + "\n"
