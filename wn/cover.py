"""为每日精选稿生成封面：优先 AI 出图，失败时用 Pillow 程序绘制。"""
from __future__ import annotations

import base64
import io
import math
import random
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1200, 630
FONT_PATHS = (
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJKsc-Regular.otf",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/PingFang.ttc",
)

# 都是浅色底，文字用深墨色；每期按标题哈希挑一套，同一标题稳定。
PALETTES = (
    {"bg": (251, 247, 239), "panel": (255, 253, 248), "soft": (240, 232, 218), "ink": (31, 41, 51), "muted": (122, 115, 104), "accent": (213, 84, 30), "line": (226, 216, 200)},
    {"bg": (241, 247, 241), "panel": (252, 255, 252), "soft": (223, 238, 228), "ink": (22, 48, 43), "muted": (102, 122, 112), "accent": (15, 138, 106), "line": (210, 228, 216)},
    {"bg": (242, 246, 252), "panel": (252, 254, 255), "soft": (226, 236, 249), "ink": (23, 36, 58), "muted": (104, 116, 136), "accent": (47, 107, 216), "line": (214, 226, 244)},
    {"bg": (246, 243, 251), "panel": (254, 252, 255), "soft": (234, 228, 245), "ink": (36, 28, 58), "muted": (116, 108, 136), "accent": (107, 79, 200), "line": (224, 216, 240)},
    {"bg": (250, 246, 236), "panel": (255, 252, 245), "soft": (241, 232, 210), "ink": (58, 46, 31), "muted": (128, 114, 92), "accent": (183, 121, 31), "line": (230, 218, 194)},
    {"bg": (252, 244, 241), "panel": (255, 251, 249), "soft": (246, 227, 223), "ink": (58, 32, 32), "muted": (132, 106, 102), "accent": (193, 79, 92), "line": (236, 216, 212)},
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


def _seed(article: dict) -> int:
    title = str(article.get("title") or "")
    return sum((i + 1) * ord(char) for i, char in enumerate(title))


def _title_layout(title: str, draw, max_width: int, sizes=(34, 31, 28, 26, 24, 22)):
    """在可用字号里找放得下两行的最大字号，实在放不下就截断。"""
    font = None
    lines: list[str] = []
    for size in sizes:
        candidate = _font(size)
        if not candidate:
            continue
        wrapped = _wrap(title, candidate, max_width, draw)
        font = candidate
        if len(wrapped) <= 2:
            lines = wrapped
            break
    if font is None:
        return None, []
    if not lines:
        lines = _wrap(title, font, max_width, draw)
        if len(lines) > 2:
            lines = [lines[0], _trim_line(lines[1] + "…", font, max_width, draw)]
    return font, lines


def _footer(draw, xy, pal) -> None:
    font = _font(15)
    if not font:
        return
    draw.ellipse((xy[0], xy[1] + 4, xy[0] + 8, xy[1] + 12), fill=pal["accent"])
    draw.text((xy[0] + 18, xy[1]), "技术精选", font=font, fill=pal["muted"])


def _text_block(article, draw, pal, x, y, width):
    """标签/标题/摘要/标签，返回整体底部 y。"""
    title = str(article.get("title") or "技术精选")
    label_font = _font(17)
    if label_font:
        draw.text((x, y), f"TECH NOTES  /  {len(article.get('items') or [])} STORIES", font=label_font, fill=pal["accent"])
        y += 46

    font, lines = _title_layout(title, draw, width)
    if font:
        line_h = int(font.size * 1.45)
        for line in lines:
            draw.text((x, y), line, font=font, fill=pal["ink"], anchor="la")
            y += line_h
        y += 12

    digest = str(article.get("digest") or article.get("intro") or "")
    digest_font = _font(16)
    if digest and digest_font:
        for line in _wrap(digest, digest_font, width, draw)[:3]:
            draw.text((x, y), line, font=digest_font, fill=pal["muted"])
            y += 29
        y += 8

    tag = str(article.get("cover_tag") or "技术精选")
    tag_font = _font(15)
    if tag_font:
        y += 10
        tw = draw.textlength(tag, font=tag_font)
        draw.rounded_rectangle((x, y - 6, x + tw + 30, y + 26), radius=16, fill=pal["soft"])
        draw.ellipse((x + 11, y + 4, x + 19, y + 12), fill=pal["accent"])
        draw.text((x + 26, y), tag, font=tag_font, fill=pal["muted"])
        y += 40
    return y


def _deco_screen(draw, pal, seed, x0, y0, x1, y1):
    w = x1 - x0
    draw.rounded_rectangle((x0, y0, x1, y1), radius=20, fill=pal["panel"], outline=pal["line"], width=2)
    inset = 18
    draw.rounded_rectangle((x0 + inset, y0 + inset, x1 - inset, y1 - inset - 26), radius=12, fill=pal["soft"])
    stand_y = y1 - 30
    draw.rounded_rectangle((x0 + w * 0.42, stand_y, x0 + w * 0.58, stand_y + 10), radius=5, fill=pal["line"])
    draw.polygon(
        [(x0 + w * 0.34, y1), (x0 + w * 0.66, y1), (x0 + w * 0.74, y1 + 14), (x0 + w * 0.26, y1 + 14)],
        fill=pal["line"],
    )


def _deco_nodes(draw, pal, seed, cx, cy, spread, count=17):
    rng = random.Random(seed)
    points = []
    for _ in range(count):
        angle = rng.random() * math.tau
        radius = spread * (0.25 + rng.random() * 0.75)
        points.append((int(cx + math.cos(angle) * radius * 1.25), int(cy + math.sin(angle) * radius * 0.8)))
    for i, (x1, y1) in enumerate(points):
        for x2, y2 in points[i + 1:]:
            if (x1 - x2) ** 2 + (y1 - y2) ** 2 < (spread * 0.55) ** 2:
                draw.line((x1, y1, x2, y2), fill=pal["line"], width=2)
    hot = rng.randrange(len(points))
    for i, (x, y) in enumerate(points):
        r = 8 if i == hot else 3 + rng.randrange(3)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=pal["accent"] if i == hot else pal["muted"])


def _deco_cards(draw, pal, seed, x0, y0, cols=2, rows=3, cell_w=196, cell_h=128, gap=18):
    rng = random.Random(seed)
    fills = [pal["panel"], pal["soft"], pal["panel"], pal["soft"], pal["panel"], pal["soft"]]
    rng.shuffle(fills)
    for i in range(cols * rows):
        cx = x0 + (i % cols) * (cell_w + gap)
        cy = y0 + (i // cols) * (cell_h + gap)
        draw.rounded_rectangle((cx, cy, cx + cell_w, cy + cell_h), radius=16, fill=fills[i % len(fills)], outline=pal["line"], width=1)
        draw.rounded_rectangle((cx + 18, cy + 22, cx + 18 + cell_w * 0.28, cy + 34), radius=6, fill=pal["accent"] if i % 4 == 0 else pal["line"])
        draw.rounded_rectangle((cx + 18, cy + 50, cx + cell_w - 22, cy + 60), radius=5, fill=pal["line"])
        draw.rounded_rectangle((cx + 18, cy + 72, cx + cell_w * 0.62, cy + 82), radius=5, fill=pal["line"])
        draw.rounded_rectangle((cx + 18, cy + 94, cx + cell_w * 0.44, cy + 102), radius=4, fill=pal["soft"])


def _deco_halo(draw, pal, seed, cx, cy, spread):
    rng = random.Random(seed)
    for i in range(5):
        r = int(spread * (0.35 + i * 0.19))
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=pal["line"] if i % 2 else pal["soft"], width=3 if i % 2 else 14)
    for _ in range(11):
        angle = rng.random() * math.tau
        r = spread * (0.2 + rng.random() * 0.85)
        x, y = int(cx + math.cos(angle) * r), int(cy + math.sin(angle) * r * 0.9)
        rad = 4 + rng.randrange(5)
        draw.ellipse((x - rad, y - rad, x + rad, y + rad), fill=pal["accent"] if rng.random() < 0.18 else pal["muted"])


def create_cover(article: dict, path: Path) -> None:
    """程序绘制：六套浅色配色 × 三种版式，按标题哈希稳定选取。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    seed = _seed(article)
    rng = random.Random(seed)
    pal = PALETTES[seed % len(PALETTES)]
    variant = (seed // 7) % 3

    image = Image.new("RGB", (WIDTH, HEIGHT), pal["bg"])
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 10, HEIGHT), fill=pal["accent"])

    if variant == 0:
        _deco_screen(draw, pal, seed, 620, 118, 1132, 470)
        _deco_nodes(draw, pal, seed, 876, 294, 150)
        _text_block(article, draw, pal, 68, 84, 470)
        draw.line((68, 566, 1132, 566), fill=pal["line"], width=1)
        _footer(draw, (68, 580), pal)
    elif variant == 1:
        _deco_halo(draw, pal, seed, 934, 315, 178)
        _text_block(article, draw, pal, 68, 92, 500)
        draw.line((68, 566, 1132, 566), fill=pal["line"], width=1)
        _footer(draw, (68, 580), pal)
    else:
        _deco_cards(draw, pal, seed, 660, 96)
        _text_block(article, draw, pal, 68, 84, 486)
        draw.line((68, 566, 616, 566), fill=pal["line"], width=1)
        _footer(draw, (68, 580), pal)

    image.save(path, format="PNG", optimize=True)


def _build_prompt(article: dict) -> str:
    title = str(article.get("title") or "").strip()
    digest = str(article.get("digest") or article.get("intro") or "").strip()
    theme = "；".join(part for part in (title, digest) if part)
    return (
        "Wide horizontal editorial illustration for a daily technology newsletter. "
        f"Theme: {theme} "
        "Flat vector style, geometric abstract composition, soft light background, "
        "fresh pastel color palette, clean simple shapes, generous negative space on the left side, "
        "absolutely no text, no words, no letters, no typography, no captions, no labels, "
        "no watermark, no logo, no people faces."
    )


def _extract_image(payload: dict) -> bytes | None:
    data = payload.get("data")
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        return None
    for entry in data:
        if not isinstance(entry, dict):
            continue
        b64 = entry.get("b64_json")
        if b64:
            return base64.b64decode(b64)
        url = entry.get("url")
        if url:
            import requests

            resp = requests.get(url, timeout=90)
            resp.raise_for_status()
            return resp.content
    return None


def _fit_cover(raw: bytes) -> Image.Image:
    src = Image.open(io.BytesIO(raw)).convert("RGB")
    ratio = WIDTH / HEIGHT
    w, h = src.size
    if w / h > ratio:
        new_w = int(h * ratio)
        left = (w - new_w) // 2
        src = src.crop((left, 0, left + new_w, h))
    else:
        new_h = int(w / ratio)
        top = (h - new_h) // 2
        src = src.crop((0, top, w, top + new_h))
    return src.resize((WIDTH, HEIGHT), Image.LANCZOS)


def create_ai_cover(article: dict, path: Path, settings) -> None:
    """调用图像接口出底图，再把标题等压到左侧留白上；失败时抛异常由调用方回退。"""
    import requests

    api_key = settings.image_api_key or settings.ai_api_key
    url = settings.image_base_url.rstrip("/") + "/images/generations"
    prompt = _build_prompt(article)
    base = {"model": settings.image_model, "prompt": prompt, "n": 1}
    payloads = (
        {**base, "size": "1536x1024", "response_format": "b64_json"},
        {**base, "size": "1024x1024", "response_format": "b64_json"},
        {**base, "size": "1536x1024"},
        {**base, "size": "1024x1024"},
        dict(base),
    )
    raw = None
    last = "未发起请求"
    for body in payloads:
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=body,
            timeout=settings.image_timeout,
        )
        if resp.status_code >= 400:
            last = f"HTTP {resp.status_code}: {resp.text[:180]}"
            continue
        raw = _extract_image(resp.json())
        if raw:
            break
        last = "返回中没有图片数据"
    if not raw:
        raise RuntimeError(last)

    seed = _seed(article)
    pal = PALETTES[seed % len(PALETTES)]
    image = _fit_cover(raw).convert("RGBA")
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    odraw.rounded_rectangle((44, 44, 640, 586), radius=26, fill=(*pal["panel"], 244))
    odraw.rectangle((44, 44, 56, 586), fill=(*pal["accent"], 255))
    image = Image.alpha_composite(image, overlay)
    draw = ImageDraw.Draw(image)
    _text_block(article, draw, pal, 86, 80, 506)

    path.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(path, format="PNG", optimize=True)
