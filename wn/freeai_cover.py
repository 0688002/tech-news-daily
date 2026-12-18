"""免费 AI API 清单的头图：1200x630 亮色封面，Pillow 程序绘制（不调用任何模型）。

版式：左上是青色栏目色块，右上是「柠萌博客」胶囊，两者上下左右对称；
超粗大字标题压在左上并带宽白描边，右侧是 API 卡片与令牌、模型图案，
文字与主体自然融合；底部留白。标题主色按标题哈希从预设高对比配色里取。
"""
from __future__ import annotations

import glob
import random
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

WIDTH, HEIGHT = 1200, 630

FONT_PATHS = (
    "C:/Windows/Fonts/msyh.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJKsc-Regular.otf",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/arphic/uming.ttc",
)
BOLD_FONT_PATHS = (
    "C:/Windows/Fonts/msyhbd.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJKsc-Bold.otf",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "C:/Windows/Fonts/simhei.ttf",
)
LATIN_BOLD_PATHS = (
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
)

INK = (15, 18, 24)
MUTED = (86, 93, 104)
TEAL = (11, 114, 133)
TEAL_DEEP = (8, 84, 100)
MINT = (22, 163, 138)
MINT_DEEP = (10, 110, 92)
BLUE = (37, 99, 235)
WHITE = (255, 255, 255)

# 标题主色：字色与描边必须高对比，按标题哈希随机
TEXT_STYLES = (
    {"fill": INK, "halo": WHITE},                   # 墨黑 + 白
    {"fill": (29, 78, 216), "halo": WHITE},         # 蓝 + 白
    {"fill": (4, 110, 96), "halo": WHITE},          # 墨绿 + 白
    {"fill": (109, 40, 217), "halo": WHITE},        # 紫 + 白
    {"fill": (190, 24, 93), "halo": WHITE},         # 玫红 + 白
    {"fill": (185, 28, 28), "halo": WHITE},         # 红 + 白
    {"fill": (15, 23, 42), "halo": WHITE},          # 藏青 + 白
)

# 标题词块 -> 固定高亮色：同一个词永远同色，且只用同一组高对比色
_HIGHLIGHT = {"免费": MINT_DEEP, "AI": TEAL, "API": TEAL, "清单": TEAL}
# 已知中文词：切行时优先整词保留，不把「模型」「渠道」「免费」拆到两行
_ZH_WORDS = (
    "免费模型", "模型", "渠道", "接口", "清单", "免费", "开源", "推理", "多模态",
    "上下文", "实时", "聚合", "限速", "额度", "列表", "更新", "新增", "上架",
)
_QUANTITY = ("个", "款", "家", "条")


def _font(size: int, bold: bool = True, latin: bool = False):
    paths = list(LATIN_BOLD_PATHS if latin else (BOLD_FONT_PATHS if bold else FONT_PATHS))
    # Linux 上字体路径因发行版而异：补一批常见目录下的 CJK 字体
    if not latin:
        paths.extend(sorted(glob.glob("/usr/share/fonts/**/NotoSansCJK*.tt[co]", recursive=True)))
        paths.extend(sorted(glob.glob("/usr/share/fonts/**/Noto*CJK*.otf", recursive=True)))
        paths.extend(sorted(glob.glob("/usr/share/fonts/**/wqy-*.tt[co]", recursive=True)))
        paths.extend(sorted(glob.glob("/usr/share/fonts/**/*CJK*.tt[co]", recursive=True)))
        paths.extend(sorted(glob.glob("/usr/share/fonts/**/*CJK*.otf", recursive=True)))
    for font_path in paths:
        try:
            return ImageFont.truetype(font_path, size)
        except OSError:
            continue
    if latin:
        for font_path in ("C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
            try:
                return ImageFont.truetype(font_path, size)
            except OSError:
                continue
    return ImageFont.load_default(size)


def _seed(text: str) -> int:
    return sum((i + 1) * ord(char) for i, char in enumerate(text))


def _mix(c1, c2, t: float):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def _text_style(seed: int) -> dict:
    return random.Random(seed).choice(TEXT_STYLES)


def _background() -> Image.Image:
    """亮色底：薄荷白 → 淡青 → 淡蓝，绝不用黑底；左边整体更亮，衬托文字。"""
    top = (248, 255, 253)
    bottom = (226, 244, 249)
    image = Image.new("RGB", (WIDTH, HEIGHT), top)
    draw = ImageDraw.Draw(image)
    for y in range(HEIGHT):
        t = (y / (HEIGHT - 1)) ** 1.15
        draw.line((0, y, WIDTH, y), fill=_mix(top, bottom, t))

    # 右侧大色块：薄荷圆（右上）与淡蓝圆（右下）
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.ellipse((800, -300, 1460, 360), fill=(164, 228, 208, 150))
    od.ellipse((900, 380, 1520, 1000), fill=(168, 196, 248, 120))
    # 右侧几道极淡斜向色带
    for k in range(3):
        x0 = int(WIDTH * 0.66 + k * 120)
        od.polygon(
            [(x0, 0), (x0 + 26, 0), (x0 - 300, HEIGHT), (x0 - 326, HEIGHT)],
            fill=(*TEAL, 16),
        )
    # 点阵
    rng = random.Random(7)
    for _ in range(90):
        px = rng.randint(690, WIDTH - 20)
        py = rng.randint(20, HEIGHT - 20)
        r = rng.choice((2, 2, 3))
        od.ellipse((px - r, py - r, px + r, py + r), fill=(*TEAL, 40))
    return Image.alpha_composite(image.convert("RGBA"), overlay)


def _pill(draw, xy, label, font, accent, filled: bool, pad: int = 26, height: int = 54) -> None:
    x, y = xy
    bbox = draw.textbbox((0, 0), label, font=font)
    text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    width = text_w + pad * 2
    if filled:
        draw.rounded_rectangle((x, y, x + width, y + height), radius=height // 2, fill=accent)
        color = WHITE
    else:
        draw.rounded_rectangle(
            (x, y, x + width, y + height), radius=height // 2,
            fill=(255, 255, 255, 242), outline=(*accent, 200), width=2,
        )
        color = INK
    draw.text((x + pad - bbox[0], y + (height - text_h) / 2 - bbox[1]), label, font=font, fill=color)


def _wire_icon(draw, x, y, color, scale=1.0) -> None:
    s = scale
    r = 5 * s
    pts = [(x + 10 * s, y + 2 * s), (x + 2 * s, y + 22 * s), (x + 18 * s, y + 22 * s)]
    for px, py in pts:
        draw.line((x + 10 * s, y + 2 * s, px, py), fill=color, width=max(2, int(2 * s)))
    for px, py in pts:
        draw.ellipse((px - r, py - r, px + r, py + r), fill=color)


def _bot_icon(draw, x, y, color, scale=1.0) -> None:
    s = scale
    w = max(2, int(2 * s))
    draw.rounded_rectangle((x, y + 3 * s, x + 22 * s, y + 19 * s), radius=4 * s, outline=color, width=w)
    draw.line((x + 11 * s, y, x + 11 * s, y + 3 * s), fill=color, width=w)
    draw.ellipse((x + 9 * s, y - 3 * s, x + 13 * s, y + 1 * s), fill=color)
    draw.ellipse((x + 6 * s, y + 8 * s, x + 9 * s, y + 11 * s), fill=color)
    draw.ellipse((x + 13 * s, y + 8 * s, x + 16 * s, y + 11 * s), fill=color)


def _circle_badge(cx: int, cy: int, radius: int, color, kind: str) -> Image.Image:
    size = radius * 2 + 30
    badge = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(badge)
    c = size // 2
    d.ellipse((c - radius + 2, c - radius + 7, c + radius + 2, c + radius + 7), fill=(8, 60, 80, 40))
    d.ellipse((c - radius, c - radius, c + radius, c + radius), fill=WHITE, outline=(*color, 255), width=5)
    if kind == "key":
        d.ellipse((c - 17, c - 11, c + 1, c + 7), outline=color, width=5)
        d.line((c + 1, c + 3, c + 21, c + 23), fill=color, width=5)
        d.line((c + 13, c + 15, c + 21, c + 8), fill=color, width=5)
    else:
        _bot_icon(d, c - 13, c - 13, color, 1.15)
    return badge


def _draw_api_card(base: Image.Image) -> Image.Image:
    """右侧 API 卡片：主卡片带标题栏和三条模型信息，后面叠一层小票。"""
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))

    card_x, card_y, card_w, card_h = 664, 248, 468, 292
    shadow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle(
        (card_x + 6, card_y + 20, card_x + card_w + 6, card_y + card_h + 20),
        radius=26, fill=(8, 60, 80, 78),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(24))
    overlay = Image.alpha_composite(overlay, shadow)
    od = ImageDraw.Draw(overlay)

    # 背后小票：往上露出一个斜沿（不压到主卡片里的第一行）
    back_x, back_y, back_w = card_x + 64, card_y - 58, card_w - 100
    od.rounded_rectangle(
        (back_x, back_y, back_x + back_w, back_y + 104), radius=20,
        fill=(255, 255, 255, 218), outline=(*TEAL, 70), width=2,
    )
    od.text((back_x + 28, back_y + 18), "OpenAI 兼容", font=_font(22, bold=True), fill=TEAL_DEEP)
    for i in range(3):
        cx = back_x + back_w - 38 - i * 26
        od.ellipse((cx - 6, back_y + 28, cx + 6, back_y + 40), fill=(*MINT, 180))

    # 主卡片
    od.rounded_rectangle(
        (card_x, card_y, card_x + card_w, card_y + card_h), radius=26,
        fill=(255, 255, 255, 253), outline=(*TEAL, 46), width=2,
    )
    for i, color in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        cx = card_x + 30 + i * 24
        od.ellipse((cx - 7, card_y + 24, cx + 7, card_y + 38), fill=color)
    od.text((card_x + 116, card_y + 20), "api / v1 / models", font=_font(20, bold=False, latin=True), fill=MUTED)
    od.line((card_x, card_y + 58, card_x + card_w, card_y + 58), fill=(*TEAL, 36), width=2)

    rows = (
        ("免费模型", "$0", TEAL),
        ("上下文", "128K", BLUE),
        ("上架时间", "2026", MINT_DEEP),
    )
    text_font = _font(24, bold=True)
    for i, (label, value, color) in enumerate(rows):
        ry = card_y + 82 + i * 64
        od.rounded_rectangle(
            (card_x + 26, ry, card_x + 70, ry + 44), radius=12,
            fill=(*_mix(color, WHITE, 0.82), 255),
        )
        if i == 0:
            _wire_icon(od, card_x + 37, ry + 9, color, 0.9)
        elif i == 1:
            od.rounded_rectangle((card_x + 40, ry + 11, card_x + 56, ry + 33), radius=3, outline=color, width=2)
            od.line((card_x + 45, ry + 17, card_x + 51, ry + 17), fill=color, width=2)
            od.line((card_x + 45, ry + 23, card_x + 53, ry + 23), fill=color, width=2)
        else:
            od.ellipse((card_x + 40, ry + 11, card_x + 56, ry + 27), outline=color, width=2)
            od.line((card_x + 44, ry + 19, card_x + 48, ry + 23, card_x + 53, ry + 15), fill=color, width=2)
        od.text((card_x + 88, ry + 7), label, font=text_font, fill=INK)
        same = od.textlength(label, font=text_font)
        od.line((card_x + 88 + same + 14, ry + 30, card_x + card_w - 96, ry + 30), fill=(*color, 60), width=2)
        vw = od.textlength(value, font=text_font)
        od.text((card_x + card_w - 26 - vw, ry + 7), value, font=text_font, fill=color)
        if i < len(rows) - 1:
            od.line((card_x + 26, ry + 56, card_x + card_w - 26, ry + 56), fill=(*TEAL, 22), width=1)

    # 飘浮圆片：令牌（右上）、模型（左下）
    for (cx, cy, radius, color, kind) in (
        (card_x + card_w - 36, card_y - 10, 46, TEAL, "key"),
        (card_x + 42, card_y + card_h - 32, 42, MINT_DEEP, "bot"),
    ):
        badge = _circle_badge(cx, cy, radius, color, kind)
        overlay.alpha_composite(badge, (cx - badge.width // 2, cy - badge.height // 2))

    return Image.alpha_composite(base, overlay)


def _title_lines(title: str, max_lines: int = 3) -> list[list[str]]:
    """把标题切成不可拆的词块，再按宽度预算分成不超过 3 行；同一词块绝不跨行。

    规则：
    - 英文词 / 数字（连同后面的量词「个 / 家 / 款」）整体成块；
    - 中文按已知词整词成块，长串按双字块切；「免费」「清单」「模型」「渠道」等不会被切开；
    - 标点（：，、）只作分块边界，不出现在标题里。
    """
    text = (title or "").strip()
    if not text:
        return [["免费", "AI", "API", "清单"]]

    # 1) 切成初始语块：标点 / 空格是天然边界
    chunks = [chunk.strip() for chunk in re.split(r"[：，,。；;|｜、\s]+", text) if chunk.strip()]

    units: list[str] = []
    for chunk in chunks:
        # 整个语块就是一个中文已知词（如「免费模型」「清单」「个渠道」的「渠道」）时整体保留
        if chunk in _ZH_WORDS:
            units.append(chunk)
            continue
        for token in re.findall(r"[A-Za-z][A-Za-z0-9+.\-]*|\d+(?:\.\d+)?|[\u4e00-\u9fff]+", chunk):
            if re.fullmatch(r"[\u4e00-\u9fff]+", token):
                # 量词 + 已知词（「个渠道」「款模型」）整块保留
                if len(token) <= 4 or (len(token) == 5 and token[0] in _QUANTITY and token[1:] in _ZH_WORDS):
                    units.append(token)
                    continue
                rest = token
                while rest:
                    # 优先匹配已知词（长的优先）
                    hit = max((w for w in _ZH_WORDS if rest.startswith(w)), key=len, default="")
                    if hit:
                        units.append(hit)
                        rest = rest[len(hit):]
                    else:
                        units.append(rest[:2])
                        rest = rest[2:]
            else:
                # 英文 / 数字：后面紧跟的量词并进来，不分开
                units.append(token)

    # 2) 把单独的量词并进前面的数字块（「71」+「个」→「71 个」）
    merged: list[str] = []
    for unit in units:
        if merged and unit[0] in _QUANTITY and re.fullmatch(r"\d+", merged[-1]):
            merged[-1] = f"{merged[-1]} {unit}"
        else:
            merged.append(unit)

    # 2b) 数字 + 后面的短中文块（「18」「个渠道」「71 个」「免费模型」）合成一个短语块，
    #     避免「个渠道」这种量词块被单独甩到下一行
    glued: list[str] = []
    for i, unit in enumerate(merged):
        if glued and re.fullmatch(r"\d+", glued[-1]) and (
            unit[:1] in _QUANTITY or (len(unit) <= 4 and unit in _ZH_WORDS)
        ):
            glued[-1] = f"{glued[-1]} {unit}"
        else:
            glued.append(unit)
    merged = glued
    # 3) 按估算宽度分成不超过 max_lines 行；每个词块只能整体换行
    #    动态字号：在 104~124px 里挑能塞进 3 行且最接近 3 行的字号（行数越少越平衡）
    def _weight(word: str) -> float:
        return sum(0.62 if ord(ch) < 128 else 1.0 for ch in word)

    def _budget_for(ratio: float = 1.16) -> float:
        total = sum(_weight(w) for w in merged) + 0.35 * max(0, len(merged) - 1)
        return max(4.0, total / max_lines * ratio)

    # 先试能否 2 行放下（宽字号），放不下再走 3 行；避免出现「清单」单独一行的头重脚轻
    def _wrap(budget: float) -> list[list[str]]:
        out: list[list[str]] = []
        current: list[str] = []
        width = 0.0
        for unit in merged:
            w = _weight(unit)
            if current and width + w > budget and len(out) < max_lines - 1:
                out.append(current)
                current, width = [], 0.0
            current.append(unit)
            width += w
        if current:
            out.append(current)
        return out

    lines = _wrap(_budget_for(1.16))
    # 如果第一行只剩一个短词（如「清单」），把预算收紧一点让 3 行更均匀
    if len(lines) > 1 and sum(len(w) for w in lines[0]) <= 4:
        lines = _wrap(_budget_for(1.0))

    # 4) 若换行处把一个双字词从中间切开（前一行尾字 + 后一行首字恰好组成词），把前一行最后一块挪到下行
    for i in range(len(lines) - 1):
        left = lines[i][-1] if lines[i] else ""
        right = lines[i + 1][0] if lines[i + 1] else ""
        joined = left + right
        if any(w in joined for w in _ZH_WORDS) and left not in _ZH_WORDS and right not in _ZH_WORDS:
            if len(lines[i]) > 1 and sum(len(x) for x in lines[i + 1]) < sum(len(x) for x in lines[i]):
                lines[i + 1].insert(0, lines[i].pop())
    return lines if lines else [["免费", "AI", "API", "清单"]]


def _draw_title(image: Image.Image, title: str, style: dict) -> Image.Image:
    draw = ImageDraw.Draw(image)
    lines = _title_lines(title)
    halo = style["halo"]
    gap = 10
    size = 116
    max_width = 550

    # 统一字号：最长行不超过 580px（右边留到卡片阴影，不压字），总高度不超过 380px
    while size > 64:
        font = _font(size, bold=True)
        gap = max(10, int(size * 0.1))
        widest = 0
        for line in lines:
            widest = max(
                widest,
                sum(draw.textlength(word, font=font) for word in line) + gap * (len(line) - 1),
            )
        if widest <= max_width and size * len(lines) * 1.12 <= 380:
            break
        size -= 4
    font = _font(size, bold=True)
    line_h = int(size * 1.12)
    stroke = max(8, size // 11)

    # 垂直位置：在标题区里居中
    x = 62
    block_h = line_h * len(lines)
    y = 176 + max(0, (372 - block_h) // 2)

    # 第一遍：所有词块先画宽白描边（连成一体，不会被相邻字盖住）
    cy = y
    for line in lines:
        cx = x
        for word in line:
            draw.text((cx, cy), word, font=font, fill=halo, stroke_width=stroke, stroke_fill=halo)
            cx += draw.textlength(word, font=font) + gap
        cy += line_h
    # 第二遍：按词块填色（高亮词固定色，其余主色），每块同色
    cy = y
    for line in lines:
        cx = x
        for word in line:
            fill = _HIGHLIGHT.get(word, style["fill"])
            draw.text((cx, cy), word, font=font, fill=fill, stroke_width=stroke, stroke_fill=halo)
            cx += draw.textlength(word, font=font) + gap
        cy += line_h
    return image


def create_freeai_cover(title: str, path: Path, date_str: str = "") -> None:
    """生成免费 AI API 清单头图（1200x630 PNG）。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    style = _text_style(_seed(title))

    image = _background()
    image = _draw_api_card(image)
    image = _draw_title(image, title, style)

    draw = ImageDraw.Draw(image)
    _pill(draw, (62, 36), "免费 AI 清单", _font(30, bold=True), TEAL, filled=True, pad=26, height=54)
    brand = "柠萌博客"
    brand_font = _font(28, bold=True)
    pill_w = int(draw.textlength(brand, font=brand_font)) + 56
    _pill(draw, (WIDTH - 62 - pill_w, 36), brand, brand_font, TEAL, filled=False, pad=28, height=54)

    if date_str:
        draw.text((66, HEIGHT - 44), date_str, font=_font(20, bold=False, latin=True), fill=(110, 124, 134))

    image.convert("RGB").save(path, format="PNG", optimize=True)
