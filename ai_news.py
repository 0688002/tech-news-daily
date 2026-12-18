"""入口：免费 AI API 日报 → output/ai.html / ai.md / ai.json。

用法：
    python ai_news.py                 # 生成最新一期
    python ai_news.py --mock          # 不调模型，只验证抓取与排版
    python ai_news.py --date 2026-12-18 --top 6
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime

from wn import freeai, freeai_ai, freeai_render
from wn.common import log, today_cst
from wn.config import OUTPUT_DIR, load_settings

DEFAULT_TOP = 7
DEFAULT_POOL = 18


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="免费 AI API 日报：国内外免费额度 / 免费模型消息")
    parser.add_argument("--date", default="", help="日期 YYYY-MM-DD，默认今天（东八区）")
    parser.add_argument("--mock", action="store_true", help="不调用 AI，用规则摘录稿")
    parser.add_argument("--top", type=int, default=0, help=f"消息条数，默认 {DEFAULT_TOP}")
    parser.add_argument("--pool", type=int, default=0, help=f"送给模型的候选条数，默认 {DEFAULT_POOL}")
    parser.add_argument("--quiet", action="store_true", help="减少日志")
    return parser.parse_args()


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
    try:
        datetime.strptime(settings.date, "%Y-%m-%d")
    except ValueError:
        log(f"日期格式不对：{settings.date}，应为 YYYY-MM-DD")
        return 2

    top_n = args.top or DEFAULT_TOP
    pool_limit = args.pool or max(DEFAULT_POOL, top_n * 3)
    try:
        env_age = float(os.environ.get("FREEAUTO_MAX_AGE_HOURS") or 0)
    except ValueError:
        env_age = 0.0
    settings.max_age_hours = env_age or max(settings.max_age_hours, 72.0)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    started = time.time()
    log(f"===== 生成 {settings.date} 的免费 AI API 日报 =====")
    if not settings.ai_ready and not settings.mock:
        log(f"[警告] AI 配置不完整（缺少 {', '.join(settings.missing_ai_fields)}），将输出规则摘录稿")

    # 1. 抓取：相关消息 + OpenRouter 免费模型池
    raw_items, pool, stats = freeai.collect(settings)
    candidates = freeai.rank(raw_items, pool_limit)
    log(f"候选 {len(candidates)} 条")

    # 2. 写作
    catalog = freeai.catalog()
    log("整理日报 ...")
    report = freeai_ai.compose(settings, candidates, pool, catalog, top_n)

    # 3. 汇总：模型池、与上期对比、历史
    prev = freeai.previous_report()
    generated_at = datetime.now().isoformat(timespec="seconds")
    report["free_models"] = pool
    report["pool_diff"] = freeai.diff_pool(prev, pool)
    report["catalog"] = catalog
    history = freeai.history_entry(settings.date, report, prev)

    payload = {
        "kind": "freeai",
        "date": settings.date,
        "generated_at": generated_at,
        "degraded": bool(report.get("degraded")),
        "aigc": True,
        "title": report.get("title", ""),
        "digest": report.get("digest", ""),
        "intro": report.get("intro", ""),
        "highlights": report.get("highlights", []),
        "tips": report.get("tips", []),
        "closing": report.get("closing", ""),
        "free_models": pool,
        "pool_diff": report["pool_diff"],
        "catalog": catalog,
        "sources": stats,
        "review_flags": report.get("review_flags") or [],
        "history": history,
    }

    html_text = freeai_render.build_html(payload, settings.date, generated_at, stats)
    md_text = freeai_render.build_markdown(payload, settings.date, generated_at)
    json_text = json.dumps(payload, ensure_ascii=False, indent=2)

    for name, text in (("ai.html", html_text), ("ai.md", md_text), ("ai.json", json_text)):
        (OUTPUT_DIR / name).write_text(text, encoding="utf-8")

    log(f"===== 完成，用时 {time.time() - started:.1f}s =====")
    log(f"HTML: {OUTPUT_DIR / 'ai.html'}（{len(html_text.encode('utf-8')) / 1024:.0f} KB）")
    log(f"标题: {payload['title']}")
    log(f"消息: {len(payload['highlights'])} 条；免费模型: {pool.get('free', 0)} 个（新增 {pool.get('new', 0)}）")
    if payload.get("degraded"):
        log("[注意] 本次是规则摘录稿，不是 AI 精编")
    return 0


if __name__ == "__main__":
    sys.exit(main())
