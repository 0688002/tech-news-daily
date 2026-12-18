"""免费 AI API 清单的渲染：单页 HTML（全内联样式）、Markdown。

只列四样东西：免费渠道、免费模型、免费方式、免费量；不写新闻、不调用模型。
沿用主刊的设计基调（白纸、细线、极浅底色），强调色用青色。
"""
from __future__ import annotations

import html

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

MAX_OPENROUTER_ROWS = 40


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


# ---------------------------------------------------------------- HTML 区块

def _stats_html(payload: dict) -> str:
    channels = payload.get("channels") or {}
    pool = payload.get("free_models") or {}
    dom = pool.get("domestic") or {}
    methods = payload.get("methods") or []
    tiles = [
        ("免费渠道", str(sum(len(v or []) for v in channels.values())), f"国内 {len(channels.get('国内') or [])} · 海外 {len(channels.get('海外') or [])}"),
        ("免费方式", str(len(methods)), "按获取方式分类"),
        ("OpenRouter 免费模型", str(pool.get("free", 0)), f"近 7 天新增 {pool.get('new', 0)}"),
        ("魔搭免费推理模型", str(dom.get("count", 0)), f"近 7 天新增 {dom.get('new', 0)}"),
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
    for item in items[:MAX_OPENROUTER_ROWS]:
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
    if len(items) > MAX_OPENROUTER_ROWS:
        rows.append(
            f'<p style="margin:8px 0 0;font-size:12px;line-height:1.8;color:{FAINT};">'
            f"其余 {len(items) - MAX_OPENROUTER_ROWS} 个见 ai.json / ai.md。</p>"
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
            f'魔搭 ModelScope · 国内免费推理 API（{domestic.get("count", len(dom_items))} 个，近 7 天新增 {domestic.get("new", 0)} 个）</p>'
            f'<p style="margin:0 0 4px;font-size:12px;line-height:1.8;color:{MUTED};">'
            f'<span style="font-family:{MONO};">{esc(domestic.get("endpoint", ""))}</span>　·　实名注册后即可调用，绿色边框为近期新增</p>'
            f'<div style="margin:8px 0 0;line-height:2;">{"".join(dom_chips)}</div>'
        )

    diff_bits = []
    if diff.get("added"):
        names = "、".join(str(entry.get("name") or entry.get("id")) for entry in diff["added"][:6])
        diff_bits.append(f"OpenRouter 相比上期新增 {len(diff['added'])} 个：{names}")
    if diff.get("removed"):
        names = "、".join(str(entry.get("name") or entry.get("id")) for entry in diff["removed"][:6])
        diff_bits.append(f"OpenRouter 下架/转收费 {len(diff['removed'])} 个：{names}")
    if dom_diff.get("added") and dom_items:
        names = "、".join(str(entry.get("name") or entry.get("id")) for entry in dom_diff["added"][:6])
        diff_bits.append(f"魔搭新增 {len(dom_diff['added'])} 个：{names}")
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
<section style="margin:22px 0 0;padding:18px 16px 12px;background:{PAPER};border:1px solid {HAIR};border-radius:14px;">
  {_section_head("免费模型", "实时接口 · 输入输出均免费")}
  <p style="margin:0 0 4px;font-size:12px;line-height:1.8;color:{MUTED};">OpenRouter 共 {pool.get('total', 0)} 个模型中筛出 {pool.get('free', 0)} 个输入输出都免费的文本模型，近 7 天新增 {pool.get('new', 0)} 个。</p>
  {diff_line}
  <div style="margin:8px 0 0;">{''.join(rows)}</div>
  {dom_block}
</section>"""


def _methods_html(methods: list[dict]) -> str:
    if not methods:
        return ""
    rows = []
    for entry in methods:
        items = entry.get("items") or []
        by_region: dict[str, list[str]] = {"国内": [], "海外": []}
        for item in items:
            by_region.setdefault(item.get("region") or "其他", []).append(item.get("name", ""))
        lines = []
        for region in ("国内", "海外"):
            names = [n for n in by_region.get(region) or [] if n]
            if names:
                lines.append(
                    f'<p style="margin:3px 0 0;font-size:12px;line-height:1.85;color:{BODY};">'
                    f'<span style="display:inline-block;min-width:34px;color:{MUTED};">{esc(region)}</span>'
                    f'{"、".join(esc(n) for n in names)}</p>'
                )
        count = entry.get("count", len(items))
        rows.append(
            f'<div style="padding:10px 0;border-top:1px solid {HAIR};">'
            f'<p style="margin:0;font-size:13px;line-height:1.8;color:{INK};">'
            f'<span style="font-weight:700;">{esc(entry.get("group", ""))}</span>'
            f'<span style="display:inline-block;margin-left:8px;">{_badge(f"{count} 家")}</span></p>'
            f'{"".join(lines)}</div>'
        )
    return f"""
<section style="margin:22px 0 0;padding:18px 16px 12px;background:{PAPER};border:1px solid {HAIR};border-radius:14px;">
  {_section_head("免费方式速查", "按获取方式归类")}
  {''.join(rows)}
</section>"""


def build_html(payload: dict, date_str: str, generated_at: str) -> str:
    title = payload.get("title") or "免费 AI API 清单"
    channels = payload.get("channels") or {}
    pool = payload.get("free_models") or {}
    dom = pool.get("domestic") or {}
    methods = payload.get("methods") or []

    total_channels = sum(len(v or []) for v in channels.values())
    meta = (
        f"{date_str}　·　免费渠道 {total_channels} 家　·　"
        f"免费模型 {pool.get('free', 0) + dom.get('count', 0)} 个　·　以官网为准"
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
    {_pool_html(pool, payload.get("pool_diff") or {})}
    {_methods_html(methods)}
  </div>

  <div style="padding:20px 18px 26px;">
    <p style="margin:0;font-size:11px;line-height:1.9;color:{FAINT};">
      本期由程序抓取 OpenRouter / 魔搭公开接口，并合并人工维护的免费渠道清单生成；免费额度、限速与条款随时调整，请以各平台官网控制台为准。生成时间 {esc(generated_at)}。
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
    dom = pool.get("domestic") or {}
    methods = payload.get("methods") or []
    total_channels = sum(len(v or []) for v in channels.values())

    lines: list[str] = [f"# {title}", ""]
    lines.append(
        f"`{date_str}`　·　免费渠道 {total_channels} 家　·　"
        f"免费模型 {pool.get('free', 0) + dom.get('count', 0)} 个　·　以官网为准"
    )
    lines.append("")
    if payload.get("digest"):
        lines.extend([payload["digest"], ""])

    lines.extend(
        [
            f"- 免费渠道：{total_channels} 家（国内 {len(channels.get('国内') or [])} · 海外 {len(channels.get('海外') or [])}）",
            f"- 免费方式：{len(methods)} 类",
            f"- OpenRouter 免费模型：{pool.get('free', 0)} 个（近 7 天新增 {pool.get('new', 0)}）",
            f"- 魔搭免费推理模型：{dom.get('count', 0)} 个（近 7 天新增 {dom.get('new', 0)}）",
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

    pool_items = pool.get("items") or []
    dom_items = dom.get("items") or []
    if pool_items or dom_items:
        lines.extend(["## 免费模型（实时接口）", ""])
    diff = payload.get("pool_diff") or {}
    if pool_items:
        lines.append(
            f"### OpenRouter · 免费文本模型（{pool.get('free', 0)} 个，近 7 天新增 {pool.get('new', 0)} 个）"
        )
        lines.append("")
        lines.append(
            f"共 {pool.get('total', 0)} 个模型中筛出 {pool.get('free', 0)} 个输入输出都免费的文本模型。"
        )
        lines.append("")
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
        dom_diff = (diff.get("domestic") or {})
        lines.extend(
            [
                f"### 魔搭 ModelScope · 国内免费推理 API（{dom.get('count', len(dom_items))} 个，近 7 天新增 {dom.get('new', 0)} 个）",
                "",
                f"`{dom.get('endpoint', '')}`　实名注册后即可调用。",
                "",
            ]
        )
        if dom_diff.get("removed"):
            removed = "、".join(str(e.get("name") or e.get("id")) for e in dom_diff["removed"][:8])
            lines.extend([f"> 相比上期移除 {len(dom_diff['removed'])} 个：{removed}", ""])
        dom_added = [item for item in dom_items if item.get("is_new")]
        if dom_added:
            lines.append(
                "新增："
                + "、".join(f"[{_md_cell(item['id'])}]({item['url']})" for item in dom_added)
            )
            lines.append("")
        lines.append(
            "全部："
            + "、".join(
                f"{'**' if item.get('is_new') else ''}[{_md_cell(item['id'])}]({item['url']}){'**' if item.get('is_new') else ''}"
                for item in dom_items
            )
        )
        lines.append("")

    if methods:
        lines.extend(["## 免费方式速查", ""])
        for entry in methods:
            items = entry.get("items") or []
            by_region: dict[str, list[str]] = {"国内": [], "海外": []}
            for item in items:
                by_region.setdefault(item.get("region") or "其他", []).append(item.get("name", ""))
            parts = []
            for region in ("国内", "海外"):
                names = [n for n in by_region.get(region) or [] if n]
                if names:
                    parts.append(f"{region}：{'、'.join(names)}")
            lines.append(f"- **{entry.get('group', '')}**（{entry.get('count', len(items))} 家）：{'；'.join(parts)}")
        lines.append("")

    lines.append(
        f"*本期由程序抓取 OpenRouter / 魔搭公开接口，并合并人工维护的免费渠道清单生成；"
        f"免费额度、限速与条款随时调整，请以各平台官网控制台为准。生成时间 {generated_at}。*"
    )
    return "\n".join(lines).rstrip() + "\n"
