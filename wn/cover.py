"""为每日精选稿生成一张独立的编辑风格封面图。"""
from __future__ import annotations

import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


WIDTH, HEIGHT = 1200, 630
BG = (255, 253, 248)
INK = (24, 27, 31)
PAPER = (255, 253, 248)
ORANGE = (215, 83, 39)
MUTED = (157, 157, 151)
FONT_PATHS = (
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/msyhbd.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJKsc-Regular.otf",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/PingFang.ttc",
)


def _font(size: int):
    """只接受带中文字形的字体；找不到就返回 None，宁可画纯图形也不画方块。"""
    for font_path in FONT_PATHS:
        try:
            return ImageFont.truetype(font_path, size)
        except OSError:
            continue
    return None


_ATOM_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9\.\+\-/]*|\s+|[^\s]", re.S)
_NO_LINE_START = set("，。、；：！？）》」』】…·,.;:!?)]}%")
_NO_LINE_END = set("（《「『【([{")


def _atoms(text: str) -> list[str]:
    """切成"拉丁词整体、中文逐字"的最小单元，标点跟随前一个字。"""
    atoms: list[str] = []
    pending_space = ""
    for tok in _ATOM_RE.findall(text or ""):
        if tok.isspace():
            pending_space = " "
            continue
        if tok[0] in _NO_LINE_START and atoms:
            atoms[-1] += pending_space + tok
            pending_space = ""
            continue
        atoms.append(pending_space + tok)
        pending_space = ""
    return atoms


def _wrap(text: str, font, max_width: int, draw: ImageDraw.ImageDraw) -> list[str]:
    """折行时不让拉丁词与标点断在行首，两行时尽量均分。"""
    atoms = _atoms(text)
    if not atoms:
        return []
    widths = [draw.textlength(a, font=font) for a in atoms]
    if sum(widths) <= max_width:
        return ["".join(atoms).strip()]

    lines: list[list[str]] = []
    cur: list[str] = []
    cur_w = 0.0
    for atom, width in zip(atoms, widths):
        if cur and cur_w + width > max_width:
            lines.append(cur)
            cur, cur_w = [atom], width
        else:
            cur.append(atom)
            cur_w += width
    if cur:
        lines.append(cur)

    # 只分两行时重新找断点，避免第二行剩一两个字。
    if len(lines) == 2:
        best = None
        for k in range(1, len(atoms)):
            left = "".join(atoms[:k]).strip()
            right = "".join(atoms[k:]).strip()
            if not left or not right or left[-1] in _NO_LINE_END:
                continue
            wl = draw.textlength(left, font=font)
            wr = draw.textlength(right, font=font)
            if wl <= max_width and wr <= max_width:
                score = abs(wl - wr)
                if best is None or score < best[0]:
                    best = (score, left, right)
        if best:
            return [best[1], best[2]]

    return ["".join(line).strip() for line in lines]


def _trim_line(text: str, font, max_width: int, draw: ImageDraw.ImageDraw) -> str:
    while text and draw.textlength(text, font=font) > max_width:
        text = text[:-1]
    return text


def create_cover(article: dict, path: Path) -> None:
    """绘制可直接上传的 PNG；内容围绕本期 AI / 工具 / 开源主题。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    title = str(article.get("title") or "技术精选")
    seed = sum((i + 1) * ord(char) for i, char in enumerate(title))

    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)

    # 深色主画布与留白形成编辑部版式，不把文字烘焙进图片。
    draw.rounded_rectangle((30, 30, 1170, 600), radius=24, fill=INK)
    draw.rectangle((30, 30, 48, 600), fill=ORANGE)

    # 桌面屏幕：本地模型节点与目录卡片，贴合技术工具主题。
    draw.rounded_rectangle((574, 96, 1092, 456), radius=18, fill=(34, 38, 43), outline=(76, 80, 82), width=2)
    draw.rounded_rectangle((594, 116, 1072, 436), radius=10, fill=(19, 22, 26))
    draw.rounded_rectangle((762, 456, 910, 475), radius=8, fill=(106, 108, 106))
    draw.polygon([(726, 475), (946, 475), (988, 499), (684, 499)], fill=(78, 81, 80))
    draw.rounded_rectangle((654, 499, 1016, 513), radius=7, fill=(113, 114, 109))

    # 网络图：每期由标题派生稳定节点位置，橙色只标出一个关键节点。
    points = []
    for i in range(19):
        angle = (i * 2.399963 + (seed % 360) / 57.3)
        radius = 35 + ((seed >> (i % 24)) % 105)
        x = 834 + math.cos(angle) * radius * 1.22
        y = 273 + math.sin(angle) * radius * 0.82
        if 615 < x < 1050 and 136 < y < 414:
            points.append((int(x), int(y)))
    for i, (x1, y1) in enumerate(points):
        for x2, y2 in points[i + 1:]:
            if (x1 - x2) ** 2 + (y1 - y2) ** 2 < 100 ** 2:
                draw.line((x1, y1, x2, y2), fill=(69, 79, 82), width=2)
    for i, (x, y) in enumerate(points):
        r = 8 if i == seed % max(1, len(points)) else 4 + (i % 3)
        color = ORANGE if i == seed % max(1, len(points)) else (184, 190, 180)
        draw.ellipse((x-r, y-r, x+r, y+r), fill=color)

    # 目录 / Agent 工作流卡片，避开屏幕中心，作为第二层信息。
    for i, (x, y, w) in enumerate(((630, 152, 88), (956, 352, 96), (658, 362, 108))):
        draw.rounded_rectangle((x, y, x+w, y+42), radius=7, fill=(43, 48, 51), outline=(82, 86, 84), width=1)
        draw.rectangle((x+10, y+12, x+22, y+25), fill=ORANGE if i == 0 else (151, 158, 147))
        draw.rounded_rectangle((x+30, y+12, x+w-10, y+17), radius=2, fill=(174, 176, 167))
        draw.rounded_rectangle((x+30, y+23, x+w-24, y+27), radius=2, fill=(102, 109, 108))

    # 标题与导语写进图片；找不到中文字体时只保留图形，避免出现方块字。
    small_font = _font(18)
    digest_font = _font(16)

    title_font = None
    title_lines: list[str] = []
    for size in (36, 33, 30, 27, 25, 23, 21):
        font = _font(size)
        if not font:
            continue
        wrapped = _wrap(title, font, 430, draw)
        if len(wrapped) <= 2:
            title_font, title_lines = font, wrapped
            break
        title_font = font
    if title_font is None:
        title_font = _font(36)
    if title_font is None:
        title_font = _font(36)
    if title_font and not title_lines:
        title_lines = _wrap(title, title_font, 430, draw)
        if len(title_lines) > 2:
            title_lines = [title_lines[0], _trim_line(title_lines[1] + "…", title_font, 430, draw)]

    if title_font:
        draw.text((96, 90), f"TECH NOTES  /  {len(article.get('items') or [])} STORIES", font=small_font or title_font, fill=ORANGE)
        title_y = 155
        line_height = int(title_font.size * 1.5)
        for line in title_lines:
            draw.text((94, title_y), line, font=title_font, fill=PAPER)
            title_y += line_height

        digest = str(article.get("digest") or article.get("intro") or "")
        digest_lines = _wrap(digest, digest_font or title_font, 425, draw)[:3]
        digest_y = min(330, max(280, title_y + 20))
        for line in digest_lines:
            draw.text((98, digest_y), line, font=digest_font or title_font, fill=(177, 180, 173))
            digest_y += 29
    else:
        title_y = 280

    draw.rounded_rectangle((96, 532, 1104, 533), radius=1, fill=(68, 72, 72))
    draw.ellipse((96, 551, 106, 561), fill=ORANGE)
    if small_font:
        draw.text((118, 545), str(article.get("cover_tag") or "技术精选"), font=small_font, fill=(180, 182, 174))
    draw.rounded_rectangle((1010, 551, 1104, 559), radius=3, fill=(61, 66, 67))

    image.save(path, format="PNG", optimize=True)
