"""渲染输出：公众号 HTML（全内联样式）、Markdown、往期归档页。

设计基调：白纸、细线、单一强调色。层级靠字号 / 字重 / 留白 / 极浅底色区分，
不用大色块和重阴影，保证粘贴进公众号编辑器后仍然干净。
"""
from __future__ import annotations

import html
import re
from datetime import datetime

from .common import truncate
from .sources import CATEGORY_COLORS

# ---------- 设计变量 ----------
PAGE_BG = "#f3f4f6"       # 页面底色（公众号会丢掉，仅本地预览用）
PAPER = "#ffffff"          # 正文纸面
INK = "#0f1218"            # 标题墨色
BODY = "#3b414a"           # 正文
LEAD = "#565d68"           # 导语
MUTED = "#8b929c"          # 次要信息
FAINT = "#b0b6bf"          # 脚注
HAIR = "#e9ebef"           # 极细分割线
SOFT = "#fafbfc"           # 浅底
ACCENT = "#d9480f"         # 强调色（唯一彩色）
ACCENT_SOFT = "#fff3ec"    # 强调色浅底
TEAL = "#0f766e"           # 国内影响标签

FONT = (
    "-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB',"
    "'Microsoft YaHei','Helvetica Neue',Arial,sans-serif"
)
MONO = "'SF Mono',Menlo,Consolas,'Courier New',monospace"
SERIF = "Georgia,'Songti SC','SimSun',serif"


def esc(text: str | None) -> str:
    return html.escape(str(text or ""), quote=True)


def _cat_color(category: str) -> str:
    """分类色只当小圆点用，压低饱和度以免破坏白色版面。"""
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


def _reading_minutes(article: dict) -> int:
    chunks = [article.get("intro", ""), article.get("digest", ""), article.get("closing", "")]
    for item in article.get("items", []):
        chunks.extend(
            [
                item.get("headline", ""),
                item.get("summary", ""),
                item.get("insight", ""),
                item.get("cn_impact", ""),
            ]
        )
    chars = sum(len(re.sub(r"\s+", "", str(c))) for c in chunks if c)
    return max(1, round(chars / 420))


def _date_dots(date_str: str) -> str:
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").strftime("%Y.%m.%d")
    except (TypeError, ValueError):
        return str(date_str or "")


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
        f'<p style="margin:9px 0 0;font-size:11px;line-height:1.6;color:{FAINT};'
        f'letter-spacing:0.3px;">{caption}</p>'
        if caption
        else ""
    )
    return (
        f'<p style="margin:16px 0 0;"><img src="{esc(src)}" '
        f'style="width:100%;max-width:100%;display:block;border-radius:12px;'
        f'border:1px solid {HAIR};" alt=""></p>'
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
            bits.append(f"今日 +{info['today_stars']}")
        if item.get("language"):
            bits.append(str(item["language"]))
    elif info.get("video_id"):
        if info.get("channel"):
            bits.append(str(info["channel"]))
        if info.get("duration"):
            bits.append(str(info["duration"]))
        if info.get("views"):
            bits.append(f"{int(info['views']):,} 次观看")
    return "　·　".join(b for b in bits if b)


def _note_row(label: str, text: str, color: str, last: bool = False) -> str:
    border = "" if last else f"border-bottom:1px solid {HAIR};"
    return (
        f'<p style="margin:0;padding:0 0 {0 if last else 12}px;{border}'
        f'{"padding-top:12px;" if not last else ""}font-size:14px;line-height:1.85;color:{LEAD};">'
        f'<span style="display:inline-block;margin-right:9px;padding:2px 7px;font-size:11px;'
        f'font-weight:600;letter-spacing:0.5px;color:{color};background:{ACCENT_SOFT if color == ACCENT else "#eef7f5"};'
        f'border-radius:4px;vertical-align:2px;">{label}</span>{esc(text)}</p>'
    )


def _item_block(item: dict, idx: int) -> str:
    color = _cat_color(item.get("category", ""))
    number = f"{idx:02d}"
    meta = _meta_line(item)
    tags = [t for t in (item.get("tags") or []) if t][:3]

    insight = (item.get("insight") or "").strip()
    cn_impact = (item.get("cn_impact") or "").strip()
    notes = []
    if insight:
        notes.append(_note_row("点评", insight, ACCENT, last=not cn_impact))
    if cn_impact:
        notes.append(_note_row("国内", cn_impact, TEAL, last=True))
    notes_html = ""
    if notes:
        notes_html = (
            f'<div style="margin:18px 0 0;padding:14px 16px;background:{SOFT};'
            f'border:1px solid {HAIR};border-radius:10px;">{"".join(notes)}</div>'
        )

    meta_html = ""
    if meta:
        meta_html = (
            f'<p style="margin:14px 0 0;font-size:12px;line-height:1.7;color:{MUTED};'
            f'font-family:{MONO};letter-spacing:0.2px;">{esc(meta)}</p>'
        )

    tag_html = ""
    if tags:
        chips = "".join(
            f'<span style="display:inline-block;margin:0 6px 0 0;padding:3px 10px;'
            f'font-size:11px;line-height:1.7;color:{MUTED};background:{SOFT};'
            f'border:1px solid {HAIR};border-radius:999px;">{esc(t)}</span>'
            for t in tags
        )
        tag_html = f'<p style="margin:14px 0 0;line-height:1.9;">{chips}</p>'

    url = str(item.get("url") or "").strip()
    link_html = ""
    if url.startswith("http"):
        link_html = (
            f'　·　<a href="{esc(url)}" style="color:{ACCENT};text-decoration:none;'
            f'font-weight:600;">阅读原文</a>'
        )

    return f"""
<section style="margin:16px 0 0;padding:20px 16px 18px;background:{PAPER};border:1px solid {HAIR};border-radius:14px;">
  <p style="margin:0 0 15px;line-height:1;">
    <span style="display:inline-block;font-family:{MONO};font-size:13px;font-weight:700;letter-spacing:0.5px;color:{ACCENT};">{number}</span>
    <span style="display:inline-block;width:16px;height:1px;margin:0 10px;background:{HAIR};vertical-align:4px;"></span>
    <span style="display:inline-block;width:5px;height:5px;border-radius:50%;background:{color};vertical-align:3px;"></span>
    <span style="display:inline-block;margin-left:7px;font-size:13px;font-weight:600;letter-spacing:0.4px;color:{MUTED};">{esc(item.get('category', ''))}</span>
  </p>
  <h2 style="margin:0;font-size:21px;line-height:1.5;font-weight:700;letter-spacing:-0.1px;color:{INK};">{esc(item.get('headline', ''))}</h2>
  {_image_tag(item)}
  {meta_html}
  <p style="margin:16px 0 0;font-size:16px;line-height:1.95;color:{BODY};text-align:justify;">{esc(item.get('summary', ''))}</p>
  {notes_html}
  {tag_html}
  <p style="margin:18px 0 0;padding-top:12px;border-top:1px solid {HAIR};font-size:12px;line-height:1.8;color:{FAINT};">
    来源　{esc(item.get('source', ''))}{link_html}
  </p>
</section>"""


def _toc(article: dict) -> str:
    digest = (article.get("digest") or "").strip()
    if not digest:
        return ""
    return f"""
<section style="margin:16px 0 0;padding:16px 14px 15px;background:{SOFT};border:1px solid {HAIR};border-radius:12px;">
  <p style="margin:0 0 9px;font-size:11px;font-weight:600;letter-spacing:2px;color:{MUTED};">
    <span style="display:inline-block;width:5px;height:5px;margin-right:8px;background:{ACCENT};vertical-align:3px;"></span>本期速览
  </p>
  <p style="margin:0;font-size:14px;line-height:1.9;color:{LEAD};text-align:justify;">{esc(digest)}</p>
</section>"""


def build_html(article: dict, date_str: str, settings, cover_src: str = "") -> str:
    title = article.get("title", "技术精选")
    theme = article.get("theme") or ""
    items = article.get("items", [])
    minutes = _reading_minutes(article)

    cover_html = ""
    if cover_src:
        cover_html = (
            f'<p style="margin:0;"><img src="{esc(cover_src)}" '
            f'style="display:block;width:100%;height:auto;" alt="{esc(title)}封面"></p>'
        )

    title_html = ""
    if not cover_html:
        title_html = (
            f'<h1 style="margin:0 0 18px;font-size:27px;line-height:1.45;'
            f'font-weight:700;letter-spacing:-0.3px;color:{INK};">{esc(title)}</h1>'
        )

    eyebrow_bits = []
    if theme and theme != "技术精选":
        eyebrow_bits.append(
            f'<span style="display:inline-block;color:{ACCENT};font-weight:600;">{esc(theme)}</span>'
        )
    eyebrow_bits.append(
        f'<span style="font-family:{MONO};letter-spacing:0.3px;">{_date_dots(date_str)}</span>'
    )
    eyebrow = (
        f'<p style="margin:0 0 14px;font-size:11px;line-height:1.6;letter-spacing:1.4px;'
        f'color:{MUTED};">{"&nbsp;&nbsp;/&nbsp;&nbsp;".join(eyebrow_bits)}</p>'
    )

    intro = article.get("intro") or article.get("digest") or ""
    intro_html = ""
    if intro:
        intro_html = (
            f'<p style="margin:14px 0 0;font-size:16px;line-height:2;color:{LEAD};'
            f'text-align:justify;">{esc(intro)}</p>'
        )

    meta_html = (
        f'<p style="margin:18px 0 0;padding-top:14px;border-top:1px solid {HAIR};'
        f'font-size:12px;line-height:1.7;letter-spacing:0.4px;color:{FAINT};">'
        f'本期 {len(items)} 条　·　约 {minutes} 分钟读完</p>'
    )

    items_html = "\n".join(_item_block(item, idx) for idx, item in enumerate(items, 1))

    closing = article.get("closing") or ""
    closing_html = ""
    if closing:
        closing_html = f"""
    <div style="margin:0 0 20px;padding:0 2px;">
      <p style="margin:0 0 12px;font-size:11px;font-weight:600;letter-spacing:3px;color:{FAINT};">写 在 最 后</p>
      <p style="margin:0;font-size:15px;line-height:2;color:{LEAD};">{esc(closing)}</p>
    </div>"""

    editor_note = article.get("editor_note") or ""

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
<div id="wx-article" style="max-width:677px;margin:0 auto;padding:2px;background:{PAPER};font-family:{FONT};color:{BODY};-webkit-font-smoothing:antialiased;">
  {cover_html}
  <section style="padding:18px 14px 0;">
    {eyebrow}
    {title_html}
    {intro_html}
    {meta_html}
  </section>
  {_toc(article)}

  <section style="padding:0;">
    {items_html}
  </section>

  <section style="padding:28px 14px 26px;">
    <div style="height:1px;background:{HAIR};margin:0 0 26px;"></div>
    {closing_html}
    <p style="margin:0;padding-top:16px;border-top:1px solid {HAIR};font-size:11px;line-height:1.9;color:{FAINT};">
      {esc(editor_note)}
    </p>
  </section>

  <div style="height:22px;"></div>
</div>
</body>
</html>
"""


def build_markdown(article: dict, date_str: str, cover_path: str = "") -> str:
    title = article.get("title", "技术精选")
    theme = article.get("theme") or ""
    items = article.get("items", [])
    minutes = _reading_minutes(article)
    lines: list[str] = []

    if cover_path:
        lines.extend([f"![{title}封面]({cover_path})", ""])

    lines.extend([f"# {title}", ""])

    meta = [_date_dots(date_str), f"{len(items)} 条", f"约 {minutes} 分钟"]
    if theme and theme != "技术精选":
        meta.insert(0, f"**{theme}**")
    lines.extend([" · ".join(meta), "", "---", ""])

    if article.get("intro"):
        lines.extend([article["intro"], ""])

    digest = article.get("digest") or ""
    if digest:
        lines.extend(["## 本期速览", "", digest, ""])

    lines.extend(["---", ""])

    for idx, item in enumerate(items, 1):
        lines.append(f"## {idx:02d}　{item.get('headline', '')}")
        lines.append("")

        meta_bits = []
        if item.get("category"):
            meta_bits.append(f"`{item['category']}`")
        if item.get("source"):
            meta_bits.append(item["source"])
        url = str(item.get("url") or "")
        if url.startswith("http"):
            meta_bits.append(f"[原文 ↗]({url})")
        if meta_bits:
            lines.extend(["　·　".join(meta_bits), ""])

        if item.get("summary"):
            lines.extend([item["summary"], ""])

        notes = []
        if item.get("insight"):
            notes.append(f"**点评**　{item['insight']}")
        if item.get("cn_impact"):
            notes.append(f"**国内影响**　{item['cn_impact']}")
        if notes:
            lines.append("> " + "\n>\n> ".join(notes))
            lines.append("")

        tags = [t for t in (item.get("tags") or []) if t]
        if tags:
            lines.extend([" ".join(f"`#{t}`" for t in tags), ""])

        lines.extend(["---", ""])

    if not article.get("closing"):
        while lines and lines[-1] in ("", "---"):
            lines.pop()

    if article.get("closing"):
        lines.extend(["## 写在最后", "", article["closing"], ""])

    if article.get("editor_note"):
        lines.extend(["---", "", f"*{article['editor_note']}*", ""])

    return "\n".join(lines).rstrip() + "\n"


def build_index(entries: list[dict]) -> str:
    rows = []
    for entry in entries:
        theme = entry.get("theme") or ""
        theme_html = (
            f'<span style="display:inline-block;margin-left:10px;padding:2px 8px;'
            f'font-size:10px;font-weight:600;letter-spacing:0.5px;color:{ACCENT};'
            f'background:{ACCENT_SOFT};border-radius:999px;">{esc(theme)}</span>'
            if theme and theme != "技术精选"
            else ""
        )
        rows.append(
            f"""<a href="{esc(entry['file'])}" style="display:block;text-decoration:none;padding:18px 14px;border-bottom:1px solid {HAIR};">
  <p style="margin:0 0 8px;font-size:12px;line-height:1.6;color:{FAINT};font-family:{MONO};letter-spacing:0.4px;">{esc(entry['date'])}{theme_html}</p>
  <p style="margin:0 0 7px;font-size:17px;font-weight:700;line-height:1.55;letter-spacing:-0.1px;color:{INK};">{esc(entry['title'])}</p>
  <p style="margin:0;font-size:13px;line-height:1.8;color:{MUTED};">{esc(truncate(entry.get('digest', ''), 78))}</p>
</a>"""
        )
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>柠萌博客 · 往期归档</title></head>
<body style="margin:0;padding:0;background:{PAPER};font-family:{FONT};">
<div style="max-width:677px;margin:0 auto;padding:2px;background:{PAPER};font-family:{FONT};">
  <div style="padding:44px 14px 30px;">
  <p style="margin:0 0 10px;font-size:11px;font-weight:600;letter-spacing:3px;color:{ACCENT};">ARCHIVE</p>
  <h1 style="margin:0 0 8px;font-size:26px;font-weight:700;letter-spacing:-0.3px;color:{INK};">柠萌博客 · 往期归档</h1>
  <p style="margin:0;font-size:13px;line-height:1.8;color:{MUTED};">挑出最值得看的技术新闻，每天一期。</p>
  </div>
  {''.join(rows)}
  <p style="margin:26px 0 0;padding:0 14px;font-size:11px;letter-spacing:0.5px;color:{FAINT};text-align:center;">共 {len(entries)} 期</p>
</div></body></html>"""
