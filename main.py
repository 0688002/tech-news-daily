"""入口：抓取 → 排序 → AI 精编 → 配图 → 渲染公众号 HTML。

用法：
    python main.py                 # 生成今天的稿子
    python main.py --mock          # 不调模型，只验证抓取与排版
    python main.py --date 2026-12-08 --no-images
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from wn import ai, fetch, images, rank, render, youtube
from wn.common import log, today_cst
from wn.config import IMAGE_DIR, OUTPUT_DIR, load_settings
from wn.cover import create_ai_cover, create_cover
from wn.themes import THEME_KEYS, theme_by_key, theme_for


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="每日技术新闻 → 微信公众号文章")
    parser.add_argument("--date", default="", help="出稿日期 YYYY-MM-DD，默认今天（东八区）")
    parser.add_argument("--mock", action="store_true", help="不调用 AI，用规则兜底稿")
    parser.add_argument("--no-images", action="store_true", help="跳过配图下载")
    parser.add_argument("--no-youtube", action="store_true", help="跳过 YouTube")
    parser.add_argument("--no-deai", action="store_true", help="跳过去 AI 味润色")
    parser.add_argument(
        "--theme",
        default="auto",
        choices=THEME_KEYS,
        help="栏目：auto 按星期（周一 AI / 周三开源 / 周五装机），也可强制指定",
    )
    parser.add_argument("--top", type=int, default=0, help="文章条数，默认 5")
    parser.add_argument("--pool", type=int, default=0, help="候选池大小，默认 30")
    parser.add_argument("--quiet", action="store_true", help="减少日志")
    return parser.parse_args()


def build_index() -> None:
    entries = []
    for path in sorted(OUTPUT_DIR.glob("*.json"), reverse=True):
        if path.stem == "new":
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if data.get("kind") != "article":
            continue
        entries.append(
            {
                "date": data.get("date", path.stem),
                "theme": data.get("theme") or data.get("article", {}).get("theme", ""),
                "title": data.get("article", {}).get("title", path.stem),
                "digest": data.get("article", {}).get("digest", ""),
                "file": f"{data.get('date', path.stem)}.html",
            }
        )
    if entries:
        (OUTPUT_DIR / "index.html").write_text(render.build_index(entries), encoding="utf-8")


def main() -> int:
    args = parse_args()
    try:  # Windows 控制台默认 GBK，统一按 UTF-8 输出日志
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    settings = load_settings()
    settings.date = args.date or today_cst()
    settings.mock = settings.mock or args.mock
    if args.top:
        settings.top_n = args.top
    if args.pool:
        settings.candidate_pool = args.pool
    if args.no_images:
        settings.images_enabled = False
        settings.embed_images = False
    if args.no_deai:
        settings.deai_pass = False

    try:
        datetime.strptime(settings.date, "%Y-%m-%d")
    except ValueError:
        log(f"日期格式不对：{settings.date}，应为 YYYY-MM-DD")
        return 2

    theme_key = args.theme if args.theme != "auto" else (settings.theme_key or "auto")
    theme = theme_by_key(theme_key) or theme_for(settings.date)
    log(f"栏目：{theme.name}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    started = time.time()
    log(f"===== 开始生成 {settings.date} 的稿件 =====")
    if not settings.ai_ready and not settings.mock:
        log(f"[警告] AI 配置不完整（缺少 {', '.join(settings.missing_ai_fields)}），将输出规则兜底稿")

    # 1. 抓取
    items, stats = fetch.collect(settings)
    if settings.youtube_enabled and not args.no_youtube:
        log("抓取 YouTube ...")
        try:
            yt_items = youtube.collect(settings)
            stats["YouTube"] = len(yt_items)
            items.extend(yt_items[: settings.youtube_max_items])
        except Exception as exc:
            log(f"  [跳过] YouTube 整源失败: {type(exc).__name__} {exc}")

    if not items:
        log("所有新闻源都失败了，本次不产出稿件")
        return 1

    # 2. 排序 + 字幕增强 + 再排序
    pool = rank.select_candidates(items, settings.candidate_pool * 2, theme=theme)
    if settings.youtube_enabled and settings.youtube_transcript:
        youtube.enrich_transcripts(
            [c for c in pool if (c.get("extra") or {}).get("video_id")],
            limit=settings.youtube_transcript_limit,
        )
    candidates = rank.select_candidates(pool, settings.candidate_pool, theme=theme)
    log(f"候选池 {len(candidates)} 条")

    # 3. AI 写作
    log("AI 精编 ...")
    article = ai.write_article(settings, candidates, settings.date, theme=theme)
    article["date"] = settings.date
    article["theme"] = article.get("theme") or theme.name
    article["theme_key"] = article.get("theme_key") or theme.key

    # 4. 配图
    if settings.images_enabled:
        log("下载配图 ...")
        images.attach_images(article, settings.date, settings)

    # 5. 产出
    html_path = OUTPUT_DIR / f"{settings.date}.html"
    md_path = OUTPUT_DIR / f"{settings.date}.md"
    json_path = OUTPUT_DIR / f"{settings.date}.json"
    cover_name = f"{settings.date}-cover.png"
    cover_html_src = ""
    cover_path = OUTPUT_DIR / cover_name
    made = False
    if settings.image_ready:
        try:
            create_ai_cover(article, cover_path, settings)
            made = True
            log(f"封面图: AI 生成 {settings.image_model}（{cover_path.stat().st_size / 1024:.0f} KB）")
        except Exception as exc:
            log(f"[提示] AI 封面失败，回退程序封面: {type(exc).__name__}: {exc}")
    try:
        if not made:
            create_cover(article, cover_path, settings.account_name)
            made = True
            log(f"封面图: 程序生成（{cover_path.stat().st_size / 1024:.0f} KB）")
        (OUTPUT_DIR / "new-cover.png").write_bytes(cover_path.read_bytes())
        cover_html_src = "data:image/png;base64," + base64.b64encode(
            cover_path.read_bytes()
        ).decode("ascii")
    except Exception as exc:
        cover_name = ""
        cover_html_src = ""
        log(f"[提示] 封面图生成失败，继续输出文章: {type(exc).__name__}: {exc}")

    html_text = render.build_html(article, settings.date, settings, cover_src=cover_html_src)
    md_text = render.build_markdown(article, settings.date, cover_path=cover_name)
    new_md_text = render.build_markdown(article, settings.date, cover_path="new-cover.png" if cover_name else "")

    # 侧车 JSON 不存 base64，避免归档膨胀
    slim = {
        "kind": "article",
        "date": settings.date,
        "theme": article.get("theme"),
        "theme_key": article.get("theme_key"),
        "cover": cover_name,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "degraded": bool(article.get("degraded")),
        "aigc": bool(article.get("aigc", True)),
        "review_flags": article.get("review_flags") or [],
        "sources": stats,
        "article": {
            **article,
            "items": [
                {k: v for k, v in item.items() if k not in ("image_b64", "image_mime")}
                for item in article.get("items", [])
            ],
        },
    }
    json_text = json.dumps(slim, ensure_ascii=False, indent=2)

    for path, text in ((html_path, html_text), (md_path, md_text), (json_path, json_text)):
        path.write_text(text, encoding="utf-8")
    # 最新一期再落一份 new.*，每次生成都覆盖
    for suffix, text in ((".html", html_text), (".md", new_md_text), (".json", json_text)):
        (OUTPUT_DIR / f"new{suffix}").write_text(text, encoding="utf-8")
    build_index()

    size_kb = html_path.stat().st_size / 1024
    log(f"===== 完成，用时 {time.time() - started:.1f}s =====")
    log(f"HTML: {html_path}（{size_kb:.0f} KB）")
    log(f"标题: {article.get('title')}")
    log(f"条目: {len(article.get('items', []))} 条")
    if article.get("degraded"):
        log("[注意] 本次是规则兜底稿，不是 AI 精编")
    return 0


if __name__ == "__main__":
    sys.exit(main())
