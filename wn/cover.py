"""为每日精选稿生成封面：优先 AI 出图，失败时用 Pillow 程序绘制。

版式参考中文科技视频封面：亮色/彩色整幅底图，超粗大字标题横跨画面上方，
按词/短语换行，同一个词只用一种颜色；栏目做成左上角小色块，底部只放账号名。
硬性规则：禁止黑色背景，禁止出现「N 条精选」这类条数文案，也不做左右各半
的硬分割版式。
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

# 标题配色：fill 是字色，halo 是宽描边色，两者必须高对比。
# 亮底用深色字 + 浅色描边；暗底用亮色字 + 深色描边。按标题哈希随机取一套。
TEXT_STYLES_LIGHT = (
    {"fill": (31, 41, 51), "halo": (255, 255, 255)},      # 墨黑 + 白
    {"fill": (29, 78, 216), "halo": (255, 255, 255)},     # 蓝 + 白
    {"fill": (185, 28, 28), "halo": (255, 248, 225)},     # 红 + 奶油白
    {"fill": (109, 40, 217), "halo": (255, 255, 255)},    # 紫 + 白
    {"fill": (4, 120, 87), "halo": (255, 255, 255)},      # 墨绿 + 白
    {"fill": (190, 24, 93), "halo": (255, 255, 255)},     # 玫红 + 白
    {"fill": (15, 23, 42), "halo": (255, 236, 179)},      # 藏青 + 暖黄
)

TEXT_STYLES_DARK = (
    {"fill": (255, 255, 255), "halo": (12, 16, 24)},      # 白 + 近黑
    {"fill": (255, 210, 74), "halo": (33, 24, 12)},       # 亮黄 + 深棕黑
    {"fill": (94, 234, 212), "halo": (8, 32, 30)},        # 薄荷 + 深墨绿
    {"fill": (147, 197, 253), "halo": (12, 24, 42)},      # 浅蓝 + 深藏青
    {"fill": (253, 186, 116), "halo": (40, 22, 8)},       # 杏橙 + 深棕
    {"fill": (249, 168, 212), "halo": (40, 12, 28)},      # 浅粉 + 深酒红
)


def _mix(c1, c2, t: float):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def _deep(color, factor: float = 0.55):
    return tuple(max(0, min(255, int(c * factor))) for c in color)


def _brighten(color: tuple[int, int, int], factor: float = 1.2, add: int = 18) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(c * factor) + add)) for c in color)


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


_CJK_PUNCT_RE = re.compile(r"[，。！？；：、（）()【】\[\]「」『』“”‘’\"'·|/\\]+")
_CLAUSE_RE = re.compile(r"[，。！？；：、（(【\[「『|·]+")
_SPLIT_RE = re.compile(r"\s+")


def _seed(article: dict) -> int:
    title = str(article.get("title") or "")
    return sum((i + 1) * ord(char) for i, char in enumerate(title))


def _clean_text(text: str) -> str:
    """去掉中文标点和省略号，但保留 2.5、Claude-4 这类词内部的 . 和 -。"""
    text = str(text or "")
    text = re.sub(r"…+|\.{2,}", " ", text)
    text = _CJK_PUNCT_RE.sub(" ", text)
    text = re.sub(r"(?<![A-Za-z0-9])[.\-]+(?![A-Za-z0-9])", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _clean_hook(text: str, limit: int = 18) -> str:
    text = _clean_text(text)
    if len(text) <= limit:
        return text
    cut = text[:limit]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut.strip()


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


def _merge_split_word(lines: list[str]) -> list[str]:
    """只合并明显被切断的词：首行以 - . _ 结尾，或次行以 . 开头。"""
    if len(lines) != 2:
        return lines
    left, right = lines
    broken_tail = re.search(r"[-._]$", left) is not None
    broken_head = right.startswith((".", "-", "_"))
    if (broken_tail and re.match(r"[A-Za-z0-9]", right)) or (broken_head and re.search(r"[A-Za-z0-9]$", left)):
        return [f"{left}{right}"]
    return lines


def _title_lines(article: dict) -> list[str]:
    """标题按整词/短语分行，最多两行；绝不把同一个词拆到两行。"""
    raw = article.get("cover_lines")
    lines: list[str] = []
    if isinstance(raw, (list, tuple)):
        for part in raw:
            text = _clean_hook(part, 18)
            if text and "…" not in str(part):
                lines.append(text)
            if len(lines) == 2:
                break

    if not lines:
        hook = _hook(article)
        parts = [p.strip() for p in _SPLIT_RE.split(hook) if p.strip()]
        if len(parts) >= 2:
            mid = (len(parts) + 1) // 2
            lines = [" ".join(parts[:mid]).strip(), " ".join(parts[mid:]).strip()]
        elif parts:
            lines = [parts[0]]
        else:
            lines = [hook]

    lines = _merge_split_word([line for line in lines if line])
    return lines[:2] or ["技术精选"]


def _fit_size(lines: list[str], draw, max_width: int, max_height: int):
    """整行放得下就行，不再在字中间折行。"""
    for size in range(132, 47, -4):
        font = _font(size, bold=True)
        if not font:
            continue
        line_h = int(size * 1.16)
        if line_h * len(lines) > max_height:
            continue
        if max(draw.textlength(line, font=font) for line in lines) <= max_width:
            return font, line_h
    font = _font(48, bold=True)
    if not font:
        return None, 0
    return font, int(48 * 1.16)


def _text_style(image: Image.Image, seed: int):
    """按「文字所在区域」的亮度选一组高对比配色：亮底深字浅边，暗底亮字深边。"""
    sample = image.convert("L").crop((0, 0, int(WIDTH * 0.62), HEIGHT)).resize((1, 1))
    styles = TEXT_STYLES_LIGHT if sample.getpixel((0, 0)) >= 148 else TEXT_STYLES_DARK
    choice = random.Random(seed).choice(styles)
    return choice["fill"], choice["halo"]


def _shadowed_text(draw, xy, text: str, font, fill, halo) -> None:
    """同一行同一种颜色，外加宽描边 + 投影，压在任何底图上都读得清。"""
    x, y = xy
    stroke = max(7, min(14, font.size // 12))
    draw.text((x + 5, y + 7), text, font=font, fill=(6, 9, 14, 80),
              stroke_width=stroke, stroke_fill=(6, 9, 14, 80))
    draw.text((x, y), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=halo)


def _draw_text_block(image: Image.Image, article: dict, accent, brand: str) -> None:
    """左上栏目色块 + 右上账号胶囊（两者对称）+ 粗体大标题。"""
    draw = ImageDraw.Draw(image)
    text_fill, halo = _text_style(image, _seed(article))
    x = 64
    theme = str(article.get("theme") or "技术精选")
    top = 52
    pill_h = 44

    kicker_font = _font(28, bold=True)
    if kicker_font:
        bbox = draw.textbbox((0, 0), theme, font=kicker_font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        draw.rounded_rectangle(
            (x, top, x + text_w + 40, top + pill_h), radius=pill_h // 2, fill=(*accent, 255)
        )
        draw.text(
            (x + 20 - bbox[0], top + (pill_h - text_h) / 2 - bbox[1]),
            theme, font=kicker_font, fill=(255, 255, 255),
        )

    lines = _title_lines(article)
    font, line_h = _fit_size(lines, draw, 660, 280)
    if font:
        block_h = line_h * len(lines)
        y = 116 + max(0, (280 - block_h) // 2)
        for line in lines:
            # 每行一个完整短语，整行只用一种颜色
            _shadowed_text(draw, (x, y), line, font, text_fill, halo)
            y += line_h

    brand_font = _font(28, bold=True)
    if brand_font:
        label = brand or BRAND
        bbox = draw.textbbox((0, 0), label, font=brand_font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        pad = 20
        pill_w = text_w + pad * 2
        right = WIDTH - x
        left = right - pill_w
        draw.rounded_rectangle(
            (left, top, right, top + pill_h), radius=pill_h // 2,
            fill=(255, 255, 255, 240), outline=(*accent, 190), width=2,
        )
        draw.text(
            (left + pad - bbox[0], top + (pill_h - text_h) / 2 - bbox[1]),
            label, font=brand_font, fill=INK,
        )


def _poster_bg(pal, seed: int) -> Image.Image:
    """程序兜底底图：亮色渐变 + 大色块/圆环，绝不用黑底。"""
    accent = pal["accent"]
    top = _mix(pal["bg"], (255, 255, 255), 0.28)
    bottom = _mix(_mix(accent, (255, 255, 255), 0.62), (255, 255, 255), 0.12)

    image = Image.new("RGB", (WIDTH, HEIGHT), top)
    draw = ImageDraw.Draw(image)
    for y in range(HEIGHT):
        draw.line((0, y, WIDTH, y), fill=_mix(top, bottom, y / (HEIGHT - 1)))

    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    hi = accent
    deep = _deep(accent, 0.62)
    rng = random.Random(seed)

    for k in range(4):
        x0 = int(WIDTH * 0.50 + k * 92)
        od.polygon([(x0, 0), (x0 + 62, 0), (x0 - 300, HEIGHT), (x0 - 362, HEIGHT)],
                   fill=(*hi, 16))

    cx, cy = int(WIDTH * 0.76), int(HEIGHT * 0.55)
    od.ellipse((cx - 190, cy - 190, cx + 190, cy + 190), fill=(*hi, 20))
    for i, radius in enumerate((338, 256, 174, 92)):
        od.ellipse(
            (cx - radius, cy - radius, cx + radius, cy + radius),
            outline=(*hi, 78 if i % 2 == 0 else 32),
            width=11 if i % 2 == 0 else 3,
        )
    for _ in range(26):
        angle = rng.random() * math.tau
        radius = 330 * (0.2 + rng.random() * 0.85)
        px = int(cx + math.cos(angle) * radius)
        py = int(cy + math.sin(angle) * radius * 0.9)
        dot = 3 + rng.randrange(5)
        od.ellipse((px - dot, py - dot, px + dot, py + dot), fill=(*deep, 110))
    return Image.alpha_composite(image.convert("RGBA"), overlay)


def _avoid_dark(image: Image.Image) -> Image.Image:
    """兜底保证不是黑底：整体太暗就叠一层白色提亮。"""
    lum = image.convert("L").resize((1, 1)).getpixel((0, 0))
    if lum >= 118:
        return image
    overlay = Image.new("RGBA", image.size, (255, 255, 255, 0))
    overlay.putalpha(min(96, int((118 - lum) * 1.1)))
    return Image.alpha_composite(image.convert("RGBA"), overlay)


def create_cover(article: dict, path: Path, brand: str = "") -> None:
    """程序绘制：亮色科技底图 + 粗体大标题，和 AI 封面同一套文字版式。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    seed = _seed(article)
    pal = PALETTES[seed % len(PALETTES)]

    image = _poster_bg(pal, seed)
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
        "Show one clear, concrete, recognizable hero subject that literally matches the topic "
        "(real devices, software interfaces, hardware, robots, cables, server racks, chips, cameras), "
        "not generic abstract shapes. "
        "Bright, high-key, colorful lighting with clean vivid saturated colors and crisp details; "
        "cinematic 3D render or editorial photo-illustration. "
        "Composition: one big hero subject fully inside the right 40% of the frame, "
        "with clear empty space around it; the left 55% must stay clean and uncluttered "
        "(soft gradient and simple abstract shapes only) so a large headline can sit there "
        "without covering the subject. "
        "Absolutely no black or very dark background, no heavy shadows. "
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
    """调用图像接口出底图，再压上大字；失败时抛异常由调用方回退。"""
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
    image = ImageEnhance.Contrast(image).enhance(1.02)
    image = ImageEnhance.Brightness(image).enhance(1.04)
    image = _avoid_dark(image)
    _draw_text_block(image, article, pal["accent"], settings.account_name or BRAND)

    path.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(path, format="PNG", optimize=True)