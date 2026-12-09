"""为每日精选稿生成封面：优先 AI 出图，失败时用 Pillow 程序绘制。

版式参考中文科技视频封面：整幅高饱和底图 + 左侧深色压暗，白色超粗大字
压在暗部上（两行时第二行用亮黄），上方栏目做成色块小标签，底部一条白色
圆角胶囊写账号名，主体留在右侧，信息只保留栏目、标题和账号名。
"""
from __future__ import annotations

import base64
import io
import math
import random
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

WIDTH, HEIGHT = 1200, 630
BRAND = "柠萌博客"

FONT_PATHS = (
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJKsc-Regular.otf",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/PingFang.ttc",
)

BOLD_FONT_PATHS = (
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/msyhbd.ttf",
    "C:/Windows/Fonts/simhei.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJKsc-Bold.otf",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    "/System/Library/Fonts/PingFang.ttc",
)

# 六套浅色配色：底纸、强调色、辅助线，正文一律深墨色。
PALETTES = (
    {"bg": (251, 247, 239), "panel": (255, 253, 248), "soft": (240, 232, 218), "ink": (31, 41, 51), "muted": (122, 115, 104), "accent": (213, 84, 30), "line": (226, 216, 200)},
    {"bg": (241, 247, 241), "panel": (252, 255, 252), "soft": (223, 238, 228), "ink": (22, 48, 43), "muted": (102, 122, 112), "accent": (15, 138, 106), "line": (210, 228, 216)},
    {"bg": (242, 246, 252), "panel": (252, 254, 255), "soft": (226, 236, 249), "ink": (23, 36, 58), "muted": (104, 116, 136), "accent": (47, 107, 216), "line": (214, 226, 244)},
    {"bg": (246, 243, 251), "panel": (254, 252, 255), "soft": (234, 228, 245), "ink": (36, 28, 58), "muted": (116, 108, 136), "accent": (107, 79, 200), "line": (224, 216, 240)},
    {"bg": (250, 246, 236), "panel": (255, 252, 245), "soft": (241, 232, 210), "ink": (58, 46, 31), "muted": (128, 114, 92), "accent": (183, 121, 31), "line": (230, 218, 194)},
    {"bg": (252, 244, 241), "panel": (255, 251, 249), "soft": (246, 227, 223), "ink": (58, 32, 32), "muted": (132, 106, 102), "accent": (193, 79, 92), "line": (236, 216, 212)},
)

INK = (31, 41, 51)

SCRIM = (8, 12, 20)
HIGHLIGHT = (255, 198, 64)


def _mix(c1, c2, t: float):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def _deep(color, factor: float = 0.32):
    return tuple(max(0, min(255, int(c * factor))) for c in color)


def _font(size: int, bold: bool = False):
    """只接受带中文字形的字体；找不到就返回 None，宁可画纯图形也不画方块。"""
    paths = BOLD_FONT_PATHS if bold else FONT_PATHS
    for font_path in paths:
        try:
            return ImageFont.truetype(font_path, size)
        except OSError:
            continue
    if bold:
        return _font(size, bold=False)
    return None


def _brighten(color: tuple[int, int, int], factor: float = 1.2, add: int = 18) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(c * factor) + add)) for c in color)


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


_PUNCT_RE = re.compile(r"[，。！？；：、,.!?;:（）()【】\[\]「」『』“”‘’\"'·|/\\]+")
_CLAUSE_RE = re.compile(r"[，。！？；：、,.!?;:（(【\[「『|·]+")


def _clean_hook(text: str, limit: int = 14) -> str:
    text = re.sub(r"\s+", " ", _PUNCT_RE.sub(" ", str(text or ""))).strip()
    return text[:limit].strip()


def _hook(article: dict) -> str:
    """封面大字：优先模型给的 cover_text，其次 cover_tag，最后从标题里取一个短分句。"""
    for key in ("cover_text", "cover_tag"):
        text = _clean_hook(article.get(key))
        if text:
            return text
    title = str(article.get("title") or "技术精选")
    parts = [part.strip() for part in _CLAUSE_RE.split(title) if part.strip()]
    candidates = [part for part in parts if 4 <= len(part) <= 12]
    if candidates:
        return max(candidates, key=len)
    return _clean_hook(min(parts, key=len) if parts else title, 16)


def _big_layout(text: str, draw, max_width: int, max_height: int):
    """在 150→80 号之间找能放下两行的最大字号，让封面字足够大。"""
    for size in range(150, 79, -6):
        font = _font(size, bold=True)
        if not font:
            continue
        wrapped = _wrap(text, font, max_width, draw)
        if not wrapped or len(wrapped) > 2:
            continue
        line_h = int(size * 1.14)
        if line_h * len(wrapped) <= max_height:
            return font, wrapped, line_h

    font = _font(80, bold=True)
    if not font:
        return None, [], 0
    wrapped = _wrap(text, font, max_width, draw)
    if len(wrapped) > 2:
        wrapped = [wrapped[0], _trim_line("".join(wrapped[1:]) + "…", font, max_width, draw)]
    return font, wrapped, int(80 * 1.14)


def _shadowed_text(draw, xy, text: str, font, fill) -> None:
    """白色大字 + 深色描边 + 右下投影，保证压在任何底图上都读得清。"""
    x, y = xy
    draw.text((x + 6, y + 8), text, font=font, fill=(6, 9, 14, 150),
              stroke_width=8, stroke_fill=(6, 9, 14, 150))
    draw.text((x, y), text, font=font, fill=fill, stroke_width=8,
              stroke_fill=(14, 18, 26, 235))


def _draw_text_block(image: Image.Image, article: dict, accent, brand: str) -> None:
    """白字大字压在左侧暗部：栏目色块、两行标题、底部署名胶囊。"""
    draw = ImageDraw.Draw(image)
    x = 72
    theme = str(article.get("theme") or "技术精选")
    hook = _hook(article)

    kicker_font = _font(28, bold=True)
    if kicker_font:
        text_w = draw.textlength(theme, font=kicker_font)
        top = 58
        draw.rounded_rectangle(
            (x, top, x + text_w + 40, top + 44), radius=22, fill=(*accent, 255)
        )
        draw.text((x + 20, top + 8), theme, font=kicker_font, fill=(255, 255, 255))

    font, lines, line_h = _big_layout(hook, draw, 700, 300)
    if font and lines:
        block_h = line_h * len(lines)
        y = 132 + max(0, (310 - block_h) // 2)
        for i, line in enumerate(lines):
            fill = HIGHLIGHT if (len(lines) > 1 and i == len(lines) - 1) else (255, 255, 255)
            _shadowed_text(draw, (x, y), line, font, fill)
            y += line_h
        bar_y = y + 16
        draw.rounded_rectangle((x, bar_y, x + 132, bar_y + 14), radius=7, fill=(*HIGHLIGHT, 255))
        draw.rounded_rectangle((x + 146, bar_y + 4, x + 210, bar_y + 10), radius=3,
                               fill=(255, 255, 255, 150))

    foot_font = _font(23, bold=True)
    if foot_font:
        count = len(article.get("items") or [])
        label = f"{brand or BRAND} · {count} 条精选" if count else (brand or BRAND)
        text_w = draw.textlength(label, font=foot_font)
        ph = 50
        py = HEIGHT - 104
        draw.rounded_rectangle((x, py, x + text_w + 72, py + ph), radius=ph // 2,
                               fill=(255, 255, 255, 238))
        dot_y = py + ph // 2
        draw.ellipse((x + 22, dot_y - 7, x + 36, dot_y + 7), fill=(*accent, 255))
        draw.text((x + 48, py + 10), label, font=foot_font, fill=INK)


def _scrim(image: Image.Image) -> Image.Image:
    """左侧铺一层深色渐变，右侧保持底图主体可见，白字才不糊。"""
    w, h = image.size
    mask = Image.new("L", (256, 1))
    for x in range(256):
        t = x / 255
        if t < 0.32:
            alpha = 208
        elif t < 0.74:
            alpha = int(208 * ((0.74 - t) / 0.42) ** 1.15)
        else:
            alpha = 0
        mask.putpixel((x, 0), max(0, min(255, alpha)))
    mask = mask.resize((w, h), Image.BILINEAR)
    dark = Image.new("RGBA", image.size, (*SCRIM, 255))
    dark.putalpha(mask)
    return Image.alpha_composite(image, dark)


def _poster_bg(pal, seed: int) -> Image.Image:
    """程序兜底底图：深色渐变 + 右侧高亮圆环与斜切光带，像科技类封面。"""
    accent = pal["accent"]
    dark = _deep(accent, 0.30)
    top = _mix(dark, SCRIM, 0.35)
    bottom = _mix(dark, SCRIM, 0.72)

    image = Image.new("RGB", (WIDTH, HEIGHT), dark)
    draw = ImageDraw.Draw(image)
    for y in range(HEIGHT):
        draw.line((0, y, WIDTH, y), fill=_mix(top, bottom, y / (HEIGHT - 1)))

    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    hi = _brighten(accent, 1.45, 55)
    rng = random.Random(seed)

    cx, cy = int(WIDTH * 0.74), int(HEIGHT * 0.52)
    od.ellipse((cx - 320, cy - 320, cx + 320, cy + 320), fill=(*hi, 24))
    for i, radius in enumerate((360, 268, 176, 96)):
        od.ellipse(
            (cx - radius, cy - radius, cx + radius, cy + radius),
            outline=(*hi, 92 if i % 2 == 0 else 38),
            width=9 if i % 2 == 0 else 2,
        )
    for k in range(5):
        x0 = int(WIDTH * 0.52 + k * 74)
        od.polygon([(x0, 0), (x0 + 54, 0), (x0 - 250, HEIGHT), (x0 - 304, HEIGHT)],
                   fill=(*hi, 14))
    for _ in range(28):
        angle = rng.random() * math.tau
        radius = 320 * (0.2 + rng.random() * 0.85)
        px = int(cx + math.cos(angle) * radius)
        py = int(cy + math.sin(angle) * radius * 0.9)
        dot = 3 + rng.randrange(5)
        od.ellipse((px - dot, py - dot, px + dot, py + dot), fill=(*hi, 120))
    return Image.alpha_composite(image.convert("RGBA"), overlay)


def create_cover(article: dict, path: Path, brand: str = "") -> None:
    """程序绘制：深色科技底图 + 白字大标题，和 AI 封面同一套文字版式。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    seed = _seed(article)
    pal = PALETTES[seed % len(PALETTES)]

    image = _poster_bg(pal, seed)
    image = _scrim(image)
    _draw_text_block(image, article, pal["accent"], brand or BRAND)

    image.convert("RGB").save(path, format="PNG", optimize=True)


def _build_prompt(article: dict) -> str:
    hook = _hook(article)
    stories = [
        str(item.get("headline") or "").strip()
        for item in (article.get("items") or [])[:2]
        if item.get("headline")
    ]
    topic = "；".join(part for part in [hook, *stories] if part)
    return (
        "High-impact YouTube thumbnail background for a Chinese technology news video. "
        f"Topic: {topic}. "
        "Show one clear, concrete, recognizable subject that literally matches the topic "
        "(real devices, software interfaces, hardware, robots, cables, server racks, chips, cameras), "
        "not generic abstract shapes. "
        "Dramatic thumbnail lighting, high contrast, saturated vivid colors, crisp details, "
        "cinematic 3D render or editorial photo-illustration. "
        "Composition: one big hero subject on the right half, slightly overlapping the center; "
        "the left 45% is darker, simple negative space so white text can be overlaid later. "
        "Absolutely no text, no words, no letters, no typography, no captions, no labels, "
        "no watermark, no logo, no people faces, no celebrities, no politicians, "
        "no maps, no flags, no political symbols."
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
    """调用图像接口出底图，再铺纸面压一句大字；失败时抛异常由调用方回退。"""
    import requests

    api_key = settings.image_api_key or settings.ai_api_key
    url = settings.image_base_url.rstrip("/") + "/images/generations"
    prompt = _build_prompt(article)
    base = {"model": settings.image_model, "prompt": prompt, "n": 1}
    payloads = (
        {**base, "size": "1792x1024", "response_format": "b64_json"},
        {**base, "size": "1536x1024", "response_format": "b64_json"},
        {**base, "size": "1024x1024", "response_format": "b64_json"},
        {**base, "size": "1792x1024"},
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
    image = _fit_cover(raw)
    image = ImageEnhance.Color(image).enhance(1.06)
    image = ImageEnhance.Contrast(image).enhance(1.03)
    image = ImageEnhance.Brightness(image).enhance(1.02)
    image = _scrim(image.convert("RGBA"))
    _draw_text_block(image, article, pal["accent"], settings.account_name or BRAND)

    path.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(path, format="PNG", optimize=True)
