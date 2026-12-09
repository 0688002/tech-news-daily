"""渲染微信公众号可直接粘贴的 HTML（全内联样式）。"""
from __future__ import annotations

import html
from datetime import datetime

from .common import truncate
from .sources import CATEGORY_COLORS

PAGE_BG = "#f0eee9"
PAPER = "#fffdf8"
INK = "#16181d"
BODY = "#3d3d3d"
MUTED = "#8b8479"
ACCENT = "#d9541e"
HAIR = "#e9e4da"

FONT = (
    "-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB',"
    "'Microsoft YaHei','Helvetica Neue',Arial,sans-serif"
)
MONO = "'SF Mono',Menlo,Consolas,'Courier New',monospace"


def esc(text: str | None) -> str:
    return html.escape(str(text or ""), quote=True)


def _cat_color(category: str) -> str:
    return CATEGORY_COLORS.get(category, "#5b6470")


def _stars(n) -> str:
    try:
        value = int(n)
    except (TypeError, ValueError):
        return ""
    if value >= 100_000_000:
        return f"{value / 100_000_000:.1f} 亿"
    if value >= 10_000:
        return f"{value / 10_000:.1f} 万"
    return str(value)


def _image_tag(item: dict) -> str:
    src = ""
    if item.get("image_b64"):
        src = f"data:{item.get('image_mime', 'image/png')};base64,{item['image_b64']}"
    elif item.get("image_path"):
        src = item["image_path"]
    if not src:
        return ""
    caption = ""
    if item.get("repo"):
        caption = f"GitHub · {esc(item['repo'])}"
    elif (item.get("extra") or {}).get("video_id"):
        caption = "截图来自 YouTube 官方缩略图"
    caption_html = (
        f"<p style=\"margin:8px 0 0;font-size:11px;color:{MUTED};letter-spacing:0.5px;\">{caption}</p>"
        if caption
        else ""
    )
    return (
        f"<p style=\"margin:0 0 {0 if caption_html else 16}px;\"><img src=\"{esc(src)}\" "
        f"style=\"width:100%;max-width:100%;display:block;border-radius:3px;\" alt=\"\"></p>"
        f"{caption_html}"
    )


def _meta_line(item: dict) -> str:
    info = item.get("extra") or {}
    bits = []
    if item.get("repo"):
        stars = _stars(item.get("stars"))
        if stars:
            bits.append(f"★ {stars}")
        if info.get("today_stars"):
            bits.append(f"新增 +{info['today_stars']}")
        if item.get("language"):
            bits.append(str(item["language"]))
    elif info.get("video_id"):
        if info.get("channel"):
            bits.append(str(info["channel"]))
        if info.get("duration"):
            bits.append(str(info["duration"]))
        if info.get("views"):
            bits.append(f"{int(info['views']):,} 次观看")
    return " · ".join(b for b in bits if b)


def _item_block(item: dict, idx: int) -> str:
    color = _cat_color(item.get("category", ""))
    number = f"{idx:02d}"
    meta = _meta_line(item)
    tags = [t for t in (item.get("tags") or []) if t][:3]
    tag_html = ""
    if tags:
        chips = "".join(
            f"<span style=\"display:inline-block;margin:0 6px 6px 0;padding:4px 9px;"
            f"font-size:11px;color:{MUTED};background:#f5f2ec;border-radius:3px;\">{esc(t)}</span>"
            for t in tags
        )
        tag_html = f"<p style=\"margin:0 0 6px;line-height:1.9;\">{chips}</p>"

    meta_html = ""
    if meta:
        meta_html = (
            f"<p style=\"margin:0 0 7px;font-size:12px;color:{MUTED};font-family:{MONO};"
            f"letter-spacing:0.2px;\">{esc(meta)}</p>"
        )

    insight = item.get("insight") or ""
    insight_html = ""
    if insight:
        insight_html = (
            f"<div style=\"margin:0 0 16px;padding:12px 14px;background:#f7f3ea;"
            f"border-left:3px solid {ACCENT};border-radius:0 4px 4px 0;\">"
            f"<p style=\"margin:0;font-size:14px;line-height:1.8;color:#5c554c;\">"
            f"<span style=\"color:{ACCENT};font-weight:600;margin-right:7px;\">点评</span>{esc(insight)}</p></div>"
        )

    cn_impact = item.get("cn_impact") or ""
    cn_html = ""
    if cn_impact:
        cn_html = (
            f"<p style=\"margin:0 0 14px;padding:10px 12px;background:#f2f6fb;"
            f"border-radius:4px;font-size:14px;line-height:1.8;color:#3f4a5a;\">"
            f"<span style=\"color:#1d4ed8;font-weight:600;margin-right:7px;\">国内</span>"
            f"{esc(cn_impact)}</p>"
        )

    return f"""
<section style="margin:24px 18px 0;padding:22px 20px 20px;background:{PAPER};border:1px solid {HAIR};border-radius:10px;">
  <p style="margin:0 0 12px;line-height:1;">
    <span style="display:inline-block;min-width:28px;padding:5px 7px;text-align:center;font-family:{MONO};font-size:12px;font-weight:600;color:{PAPER};background:{INK};border-radius:3px;">{number}</span>
    <span style="display:inline-block;margin-left:9px;font-size:12px;color:{color};font-weight:600;">{esc(item.get('category', ''))}</span>
  </p>
  <h2 style="margin:0 0 14px;font-size:21px;line-height:1.45;font-weight:650;color:{INK};">{esc(item.get('headline', ''))}</h2>
  {_image_tag(item)}
  {meta_html}
  <p style="margin:0 0 14px;font-size:16px;line-height:1.9;color:{BODY};text-align:justify;">{esc(item.get('summary', ''))}</p>
  {insight_html}
  {cn_html}
  {tag_html}
  <p style="margin:0;padding-top:10px;border-top:1px solid {HAIR};font-size:12px;color:#938d84;line-height:1.8;">
    来源：{esc(item.get('source', ''))}
  </p>
</section>"""


def _toc(article: dict) -> str:
    rows = []
    for idx, item in enumerate(article.get("items", []), 1):
        headline = truncate(item.get("headline", ""), 26)
        rows.append(
            f"<tr>"
            f"<td style=\"width:34px;padding:0 0 10px;vertical-align:top;font-family:{MONO};font-size:12px;color:{ACCENT};\">{idx:02d}</td>"
            f"<td style=\"padding:0 0 10px;font-size:14px;line-height:1.65;color:#4b463d;\">{esc(headline)}</td>"
            f"</tr>"
        )
    if not rows:
        return ""
    return f"""
<section style="margin:24px 18px 0;padding:20px 20px 10px;background:#f4f1eb;border-radius:10px;">
  <p style="margin:0 0 14px;font-size:13px;color:{MUTED};font-weight:600;">本期速览</p>
  <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="width:100%;border-collapse:collapse;"><tbody>{''.join(rows)}</tbody></table>
</section>"""


def build_html(article: dict, date_str: str, settings, cover_src: str = "") -> str:
    title = article.get("title", "技术精选")
    cover_html = ""
    if cover_src:
        cover_html = (
            f'<p style="margin:0;"><img src="{esc(cover_src)}" '
            f'style="display:block;width:100%;height:auto;" alt="技术精选封面"></p>'
        )
    intro = article.get("intro") or article.get("digest") or ""
    title_html = ""
    if not cover_html:
        title_html = (
            f'<h1 style="margin:0 0 18px;font-size:26px;line-height:1.5;'
            f'font-weight:700;color:{INK};letter-spacing:0.3px;">{esc(title)}</h1>'
        )
    theme = article.get("theme") or ""
    theme_html = ""
    if theme and theme != "技术精选":
        theme_html = (
            f'<p style="margin:0 0 10px;font-size:12px;letter-spacing:2px;'
            f'color:{ACCENT};font-weight:600;">{esc(theme)}</p>'
        )
    aigc_html = (
        f'<p style="margin:12px 0 0;font-size:12px;line-height:1.8;color:#a39c93;">'
        f'{esc(article.get("ai_label") or "AI 辅助生成 · 信息来自公开来源")}</p>'
    )
    items_html = "\n".join(_item_block(item, idx) for idx, item in enumerate(article.get("items", []), 1))

    closing = article.get("closing") or ""
    closing_html = ""
    if closing:
        closing_html = f"""
  <div style="margin:0 0 18px;padding:18px 18px 16px;border:1px solid {HAIR};">
    <p style="margin:0 0 10px;font-size:11px;letter-spacing:3px;color:{MUTED};font-weight:600;">写 在 最 后</p>
    <p style="margin:0;font-size:15px;line-height:1.9;color:#4b463d;">{esc(closing)}</p>
  </div>"""

    digest_html = ""
    if article.get("digest"):
        digest_html = (
            f"<p style=\"margin:16px 0 0;padding:0;font-size:13px;line-height:1.8;"
            f"color:#938d84;\">摘要：{esc(article['digest'])}</p>"
        )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>{esc(title)}</title>
</head>
<body style="margin:0;padding:0;background:{PAGE_BG};">
<!-- 微信公众号正文：全选复制下面这一整块，粘贴到公众号编辑器即可 -->
<div id="wx-article" style="max-width:677px;margin:0 auto;background:{PAPER};font-family:{FONT};color:{BODY};-webkit-font-smoothing:antialiased;">
  {cover_html}
  <section style="padding:28px 26px 0;">
    {theme_html}
    {title_html}
    <p style="margin:0;font-size:16px;line-height:1.9;color:#4b463d;text-align:justify;">{esc(intro)}</p>
    {digest_html}
    {aigc_html}
  </section>
  {_toc(article)}

  {items_html}

  <section style="padding:34px 26px 40px;">
    <div style="height:1px;background:{HAIR};margin:0 0 24px;"></div>
    {closing_html}
    <p style="margin:0;font-size:12px;line-height:1.9;color:#b3aca3;">
      {esc(article.get('editor_note') or '')}
    </p>
  </section>

  <div style="height:18px;"></div>
</div>
</body>
</html>
"""


def build_markdown(article: dict, date_str: str, cover_path: str = "") -> str:
    lines = []
    if cover_path:
        lines.extend([f"![技术精选封面]({cover_path})", ""])
    theme = article.get("theme") or ""
    lines.extend([f"# {article.get('title', '技术精选')}", ""])
    if theme and theme != "技术精选":
        lines.extend([f"> 栏目：{theme}", ""])
    lines.extend([
        f"> {article.get('digest', '')}",
        "",
        f"> {article.get('ai_label') or 'AI 辅助生成 · 信息来自公开来源'}",
        "",
        "---",
        "",
        article.get("intro", ""),
        "",
        "## 本期速览",
        "",
    ])
    for idx, item in enumerate(article.get("items", []), 1):
        lines.append(f"{idx:02d}　{item.get('headline', '')}")
    lines.extend(["", "---", ""])
    for idx, item in enumerate(article.get("items", []), 1):
        lines.append(f"## {idx:02d}　{item.get('headline', '')}")
        lines.append("")
        lines.append(f"`{item.get('category', '')}`　·　{item.get('source', '')}")
        lines.append("")
        lines.append(item.get("summary", ""))
        if item.get("insight"):
            lines.extend(["", f"> **点评**　{item['insight']}"])
        if item.get("cn_impact"):
            lines.extend(["", f"> **国内**　{item['cn_impact']}"])
        lines.extend(["", f"原文：[查看来源]({item.get('url', '')})", "", "---", ""])
    if article.get("closing"):
        lines.extend(["## 写在最后", "", article["closing"], ""])
    return "\n".join(lines)


def build_index(entries: list[dict]) -> str:
    rows = []
    for entry in entries:
        rows.append(
            f"""<a href="{esc(entry['file'])}" style="display:block;text-decoration:none;padding:18px 20px;margin:0 0 12px;background:#fffdf8;border:1px solid #e9e4da;">
  <p style="margin:0 0 6px;font-size:12px;color:#8b8479;font-family:Menlo,Consolas,monospace;">{esc(entry['date'])}{(' · ' + esc(entry['theme'])) if entry.get('theme') else ''}</p>
  <p style="margin:0 0 6px;font-size:17px;font-weight:700;color:#16181d;line-height:1.5;">{esc(entry['title'])}</p>
  <p style="margin:0;font-size:13px;color:#6b6253;line-height:1.7;">{esc(truncate(entry.get('digest', ''), 70))}</p>
</a>"""
        )
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>柠萌博客 · 往期归档</title></head>
<body style="margin:0;padding:32px 16px;background:#f0eee9;font-family:{FONT};">
<div style="max-width:677px;margin:0 auto;">
  <h1 style="margin:0 0 6px;font-size:24px;color:#16181d;">柠萌博客 · 往期归档</h1>
  <p style="margin:0 0 24px;font-size:13px;color:#8b8479;">挑出最值得看的技术新闻</p>
  {''.join(rows)}
</div></body></html>"""
