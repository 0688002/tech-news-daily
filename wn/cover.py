"""为每日精选稿生成封面：优先 AI 出图，失败时用 Pillow 程序绘制。

版式：白色纸面打底，右上角 / 右下角用极淡的品牌色光带和细线做层次，
左上角放栏目色块（字号放大），超粗大字标题压在左侧并留白，底部留白。
硬性规则：不用黑底，不出现条数文案，不放日期和小横线，标题不拆词、不越界，
封面图片上不出现账号名。
"""
from __future__ import annotations

import base64
import io
import math
import random
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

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

# 白色主题：纸面一律接近纯白，只用 accent 做很浅的染色。
PALETTES = (
    {"bg": (255, 255, 255), "panel": (255, 255, 255), "soft": (250, 246, 241), "ink": (24, 28, 36), "muted": (128, 132, 140), "accent": (213, 84, 30), "line": (238, 234, 228)},
    {"bg": (255, 255, 255), "panel": (255, 255, 255), "soft": (244, 250, 247), "ink": (18, 32, 30), "muted": (110, 126, 122), "accent": (15, 138, 106), "line": (228, 238, 234)},
    {"bg": (255, 255, 255), "panel": (255, 255, 255), "soft": (244, 248, 254), "ink": (20, 28, 44), "muted": (112, 122, 138), "accent": (37, 99, 205), "line": (228, 234, 244)},
    {"bg": (255, 255, 255), "panel": (255, 255, 255), "soft": (248, 245, 253), "ink": (30, 26, 44), "muted": (120, 114, 134), "accent": (107, 79, 200), "line": (234, 230, 242)},
    {"bg": (255, 255, 255), "panel": (255, 255, 255), "soft": (253, 249, 242), "ink": (42, 36, 26), "muted": (130, 120, 104), "accent": (183, 121, 31), "line": (240, 234, 222)},
    {"bg": (255, 255, 255), "panel": (255, 255, 255), "soft": (253, 247, 245), "ink": (44, 30, 30), "muted": (134, 112, 108), "accent": (193, 79, 92), "line": (242, 232, 230)},
)

INK = (24, 28, 36)

# 白底标题配色：深色字 + 纯白描边，两者必须高对比。
TEXT_STYLES_LIGHT = (
    {"fill": (24, 28, 36), "halo": (255, 255, 255)},       # 墨黑 + 白
    {"fill": (29, 78, 216), "halo": (255, 255, 255)},      # 蓝 + 白
    {"fill": (185, 28, 28), "halo": (255, 255, 255)},      # 红 + 白
    {"fill": (109, 40, 217), "halo": (255, 255, 255)},     # 紫 + 白
    {"fill": (4, 120, 87), "halo": (255, 255, 255)},       # 墨绿 + 白
    {"fill": (190, 24, 93), "halo": (255, 255, 255)},      # 玫红 + 白
    {"fill": (15, 23, 42), "halo": (255, 255, 255)},       # 藏青 + 白
)


def _mix(c1, c2, t: float):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def _deep(color, factor: float = 0.55):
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
    for size in range(124, 43, -4):
        font = _font(size, bold=True)
        if not font:
            continue
        line_h = int(size * 1.14)
        if line_h * len(lines) > max_height:
            continue
        if max(draw.textlength(line, font=font) for line in lines) <= max_width:
            return font, line_h
    font = _font(44, bold=True)
    if not font:
        return None, 0
    return font, int(44 * 1.14)


def _text_style(seed: int):
    """白底统一走深色字 + 浅描边。"""
    style = random.Random(seed).choice(TEXT_STYLES_LIGHT)
    return style["fill"], style["halo"]


def _soft_panel(image: Image.Image, box, alpha: int = 168, radius: int = 34, blur: int = 26) -> Image.Image:
    """标题后面垫一层柔和的白色雾，压在任何底图上都读得清，又不显得像色块。

    只模糊 alpha 通道：直接模糊 RGBA 会把透明区的黑色 RGB 渗到边缘，
    白色雾会变出一圈发灰的脏边。
    """
    mask = Image.new("L", image.size, 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle(box, radius=radius, fill=alpha)
    mask = mask.filter(ImageFilter.GaussianBlur(blur))
    overlay = Image.new("RGBA", image.size, (255, 255, 255, 0))
    overlay.putalpha(mask)
    return Image.alpha_composite(image.convert("RGBA"), overlay)


def _shadowed_text(draw, xy, text: str, font, fill, halo) -> None:
    """同一行同一种颜色，只留一圈宽描边；深色投影会和深色字粘连，去掉避免脏边。"""
    x, y = xy
    stroke = max(6, min(12, font.size // 13))
    draw.text((x, y), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=halo)


def _pill(draw, xy, label, font, accent, filled: bool, pad: int = 26, height: int = 60):
    x, y = xy
    bbox = draw.textbbox((0, 0), label, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    width = text_w + pad * 2
    if filled:
        draw.rounded_rectangle((x, y, x + width, y + height), radius=height // 2, fill=(*accent, 255))
        color = (255, 255, 255)
    else:
        draw.rounded_rectangle((x, y, x + width, y + height), radius=height // 2,
                               fill=(255, 255, 255, 236), outline=(*accent, 210), width=2)
        color = INK
    draw.text((x + pad - bbox[0], y + (height - text_h) / 2 - bbox[1]), label, font=font, fill=color)


_ASCII_RE = re.compile(r"[A-Za-z][A-Za-z0-9+.\-]{1,}")
_STOP_EN = {
    "the", "and", "for", "with", "from", "that", "this", "into", "over",
    "after", "before", "more", "most", "new", "via", "vs", "of", "in", "on",
    "to", "an", "is", "are", "was", "be", "by", "at", "as",
}


def _digest_keywords(article: dict, limit: int = 4) -> list[str]:
    """从摘要里挑关键词：优先摘要中出现过的标签，再补英文术语，去重且不撞标题。"""
    digest = str(article.get("digest") or article.get("intro") or "")
    title = " ".join(
        [
            str(article.get("title") or ""),
            str(article.get("cover_text") or ""),
            " ".join(str(x) for x in (article.get("cover_lines") or [])),
        ]
    ).lower()
    words: list[str] = []

    def add(value) -> None:
        text = str(value or "").strip().strip("#").strip()
        if not (2 <= len(text) <= 10):
            return
        low = text.lower()
        if low in title:
            return
        if low in (w.lower() for w in words):
            return
        if not re.search(r"[A-Za-z\u4e00-\u9fff]", text):
            return
        words.append(text)

    # 同一标签组里已有中文词命中摘要，就不要再上它的英文缩写（如 希捷 与 HDD）
    redundant_ascii = set()
    for item in article.get("items") or []:
        tags = [str(t or "").strip() for t in (item.get("tags") or [])]
        if any(t and t in digest and not t.isascii() for t in tags):
            redundant_ascii.update(t.lower() for t in tags if t.isascii())

    # 摘要里出现过的标签（摘要不带空格，只能按包含判断）
    for item in article.get("items") or []:
        for tag in item.get("tags") or []:
            t = str(tag or "").strip()
            if t and t in digest and t.lower() not in redundant_ascii:
                add(t)

    # 摘要里的英文术语 / 产品名
    for token in _ASCII_RE.findall(digest):
        if token.lower() in _STOP_EN or token.lower() in redundant_ascii:
            continue
        add(token)

    # 还不够就退回其余标签
    for item in article.get("items") or []:
        for tag in item.get("tags") or []:
            t = str(tag or "").strip()
            if t.lower() not in redundant_ascii:
                add(t)

    return words[:limit]


def _keyword_row(draw, x, y, words, font, accent, ink, halo) -> None:
    """标题下面一行大字关键词，字号与标题一致；放不下就自动截断。"""
    gap = max(16, int(font.size * 0.24))
    dot_r = max(4, font.size // 11)
    first = True
    for word in words:
        text_w = draw.textlength(word, font=font)
        need = text_w + (0 if first else gap)
        if x + need > WIDTH - 56:
            break
        if not first:
            cy = int(y + font.size * 0.62)
            cx = x + gap // 2
            draw.ellipse((cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r), fill=accent)
            x += gap
        _shadowed_text(draw, (x, y), word, font, ink, halo)
        x += text_w
        first = False


def _draw_text_block(image: Image.Image, article: dict, accent, brand: str, panel: bool = True) -> Image.Image:
    """左上栏目色块 + 白雾标题 + 底部关键词；不放账号名。"""
    draw = ImageDraw.Draw(image)
    text_fill, halo = _text_style(_seed(article))
    x = 64
    theme = str(article.get("theme") or "技术精选")
    top = 32
    pill_h = 96

    kicker_font = _font(60, bold=True)
    if kicker_font:
        _pill(draw, (x, top), theme, kicker_font, accent, filled=True, pad=36, height=pill_h)

    lines = _title_lines(article)
    font, line_h = _fit_size(lines, draw, 700, 330)
    if font:
        width = max(draw.textlength(line, font=font) for line in lines)
        block_h = line_h * len(lines)
        y = 160 + max(0, (330 - block_h) // 2)
        if panel:
            image = _soft_panel(
                image,
                (x - 54, y - 44, x + width + 60, y + block_h + 54),
                alpha=205,
                radius=46,
                blur=42,
            )
            draw = ImageDraw.Draw(image)
        for line in lines:
            # 每行一个完整短语，整行只用一种颜色
            _shadowed_text(draw, (x, y), line, font, text_fill, halo)
            y += line_h

    words = _digest_keywords(article, 5)
    if words and font:
        row_y = min(y + 18, HEIGHT - font.size - 28)
        _keyword_row(draw, x, row_y, words, font, accent, INK, (255, 255, 255))

    return image


def _poster_bg(pal, seed: int) -> Image.Image:
    """程序兜底底图：白色纸面 + 极淡品牌色光带 / 细圆环，绝不用黑底。"""
    accent = pal["accent"]
    top = (255, 255, 255)
    bottom = _mix(accent, (255, 255, 255), 0.88)

    image = Image.new("RGB", (WIDTH, HEIGHT), top)
    draw = ImageDraw.Draw(image)
    for y in range(HEIGHT):
        draw.line((0, y, WIDTH, y), fill=_mix(top, bottom, (y / (HEIGHT - 1)) ** 1.35))

    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    hi = accent
    deep = _deep(accent, 0.62)
    rng = random.Random(seed)

    # 左侧保白：大椭圆白雾，让标题区永远干净
    od.ellipse((-220, -160, 860, 820), fill=(255, 255, 255, 132))

    # 右侧极淡斜向色带
    for k in range(3):
        x0 = int(WIDTH * 0.60 + k * 110)
        od.polygon([(x0, 0), (x0 + 34, 0), (x0 - 320, HEIGHT), (x0 - 354, HEIGHT)],
                   fill=(*hi, 6))

    cx, cy = int(WIDTH * 0.80), int(HEIGHT * 0.56)
    od.ellipse((cx - 210, cy - 210, cx + 210, cy + 210), fill=(*hi, 9))
    for i, radius in enumerate((340, 262, 184, 106)):
        od.ellipse(
            (cx - radius, cy - radius, cx + radius, cy + radius),
            outline=(*hi, 30 if i % 2 == 0 else 14),
            width=2,
        )
    for _ in range(24):
        angle = rng.random() * math.tau
        radius = 340 * (0.18 + rng.random() * 0.85)
        px = int(cx + math.cos(angle) * radius)
        py = int(cy + math.sin(angle) * radius * 0.9)
        dot = 2 + rng.randrange(3)
        od.ellipse((px - dot, py - dot, px + dot, py + dot), fill=(*deep, 52))
    return Image.alpha_composite(image.convert("RGBA"), overlay)


def _avoid_dark(image: Image.Image) -> Image.Image:
    """兜底保证不是黑底：整体太暗就叠一层白色提亮。"""
    lum = image.convert("L").resize((1, 1)).getpixel((0, 0))
    if lum >= 128:
        return image
    overlay = Image.new("RGBA", image.size, (255, 255, 255, 0))
    overlay.putalpha(min(120, int((128 - lum) * 1.25)))
    return Image.alpha_composite(image.convert("RGBA"), overlay)


def _white_wash(image: Image.Image, alpha: int = 30) -> Image.Image:
    """统一到白色主题：AI 底图也压一层很薄的白色，保留主体但整体更干净。"""
    overlay = Image.new("RGBA", image.size, (255, 255, 255, alpha))
    return Image.alpha_composite(image.convert("RGBA"), overlay)


def create_cover(article: dict, path: Path, brand: str = "") -> None:
    """程序绘制：白色纸面 + 粗体大标题，和 AI 封面同一套文字版式。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    seed = _seed(article)
    pal = PALETTES[seed % len(PALETTES)]

    image = _poster_bg(pal, seed)
    image = _draw_text_block(image, article, pal["accent"], brand or BRAND, panel=False)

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
        "High-key editorial cover art for a Chinese technology news video, white theme. "
        f"Topic: {topic}. "
        "Show one clear, concrete, recognizable hero subject that literally matches the topic "
        "(real devices, software interfaces, hardware, robots, cables, server racks, chips, cameras), "
        "not generic abstract shapes. "
        "Background: clean white or very light airy background with soft pastel color accents, "
        "bright natural lighting, crisp details, fresh and premium product-photography look. "
        "Composition: one big hero subject inside the right half of the frame, leaning toward the "
        "right and slightly toward the lower center so it connects with the empty space; "
        "keep clean soft white space on the left third (a soft white glow and thin light abstract "
        "lines) so a large headline can sit there without covering the subject. "
        "Do not split the frame into a hard left-text / right-image composition. "
        "Absolutely no black or very dark background, no heavy shadows, no muddy colors. "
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
    image = ImageEnhance.Color(image).enhance(1.04)
    image = ImageEnhance.Contrast(image).enhance(1.02)
    image = ImageEnhance.Brightness(image).enhance(1.05)
    image = _avoid_dark(image)
    image = _white_wash(image, alpha=28)
    image = _draw_text_block(image, article, pal["accent"], settings.account_name or BRAND)

    path.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(path, format="PNG", optimize=True)
