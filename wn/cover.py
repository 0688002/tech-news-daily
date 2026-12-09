"""为每日精选稿生成封面：优先 AI 出图，失败时用 Pillow 程序绘制。

版式参考视频封面：一张相关的整幅底图 + 一句大字标题（最多两行），
其余信息只保留栏目、条数和账号名，不再往封面上塞摘要和标签。
封面统一走浅色：左侧铺一层半透明纸面压住配图，深色字直接写上去，
在微信的信息流里更干净，也比整块暗底更耐看。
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

PAPER = (251, 247, 239)
INK = (31, 41, 51)
MUTED = (122, 115, 104)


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


def _draw_text_block(image: Image.Image, article: dict, accent, brand: str) -> None:
    """深色字压在浅色纸面上：栏目、超大标题、账号名，只留这三样。"""
    draw = ImageDraw.Draw(image)
    x = 64
    theme = str(article.get("theme") or "技术精选")
    hook = _hook(article)

    kicker_font = _font(26, bold=True)
    if kicker_font:
        draw.rectangle((x, 92, x + 8, 122), fill=accent)
        draw.text((x + 22, 89), theme, font=kicker_font, fill=MUTED)

    font, lines, line_h = _big_layout(hook, draw, 520, 300)
    if font and lines:
        block_h = line_h * len(lines)
        y = 190 + max(0, (300 - block_h) // 2)
        for line in lines:
            draw.text((x, y), line, font=font, fill=INK)
            y += line_h
        bar_y = y + 16
        draw.rounded_rectangle((x, bar_y, x + 96, bar_y + 11), radius=6, fill=accent)

    foot_font = _font(21, bold=True)
    if foot_font:
        draw.text((x, HEIGHT - 60), brand or BRAND, font=foot_font, fill=MUTED)


def _paper_panel(image: Image.Image) -> Image.Image:
    """把左半边铺成半透明纸面，深色字直接落上去；右侧保留配图做主体。"""
    w, h = image.size
    mask = Image.new("L", (256, 1))
    for x in range(256):
        t = x / 255
        if t < 0.44:
            alpha = 248
        elif t < 0.74:
            alpha = int(248 * ((0.74 - t) / 0.30) ** 1.3)
        else:
            alpha = 0
        mask.putpixel((x, 0), max(0, min(255, alpha)))
    mask = mask.resize((w, h), Image.BILINEAR)
    paper = Image.new("RGBA", image.size, (*PAPER, 255))
    paper.putalpha(mask)
    return Image.alpha_composite(image, paper)


def _light_deco(image: Image.Image, pal, seed: int) -> None:
    """程序兜底封面右侧的浅色装饰：淡色圆环 + 细网格 + 斜切色块。"""
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    accent = pal["accent"]
    soft = pal["soft"]
    line = pal["line"]
    rng = random.Random(seed)

    for gx in range(700, WIDTH, 56):
        draw.line((gx, 0, gx, HEIGHT), fill=(*line, 90), width=1)
    for gy in range(30, HEIGHT, 56):
        draw.line((660, gy, WIDTH, gy), fill=(*line, 70), width=1)

    draw.polygon([(1150, 0), (1200, 0), (1040, HEIGHT), (980, HEIGHT)], fill=(*soft, 160))

    cx, cy = 940, 320
    for i, radius in enumerate((250, 196, 142, 88)):
        color = accent if i % 2 == 0 else line
        draw.ellipse(
            (cx - radius, cy - radius, cx + radius, cy + radius),
            outline=(*color, 110 if i % 2 == 0 else 150),
            width=10 if i % 2 == 0 else 2,
        )

    for _ in range(16):
        angle = rng.random() * 6.28318
        radius = 250 * (0.25 + rng.random() * 0.85)
        px = int(cx + math.cos(angle) * radius)
        py = int(cy + math.sin(angle) * radius * 0.9)
        dot = 4 + rng.randrange(6)
        draw.ellipse((px - dot, py - dot, px + dot, py + dot), fill=(*accent, 110))
    image.alpha_composite(overlay)


def create_cover(article: dict, path: Path, brand: str = "") -> None:
    """程序绘制：浅色纸面 + 大字号标题，和 AI 封面同一套文字版式。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    seed = _seed(article)
    pal = PALETTES[seed % len(PALETTES)]

    image = Image.new("RGBA", (WIDTH, HEIGHT), (*pal["bg"], 255))
    _light_deco(image, pal, seed)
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
        "Bright, high-key lighting with soft natural light, clean vivid colors, crisp details, "
        "3D render or editorial photo-illustration on a light background. "
        "Composition: the main subject stays on the right half; the left 50% is a clean, bright, "
        "low-detail area so dark text can be overlaid later. "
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
    image = ImageEnhance.Brightness(image).enhance(1.04)
    image = _paper_panel(image.convert("RGBA"))
    _draw_text_block(image, article, pal["accent"], settings.account_name or BRAND)

    path.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(path, format="PNG", optimize=True)
