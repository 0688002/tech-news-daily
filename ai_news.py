"""入口：免费 AI API 清单 → output/ai.html / ai.md / ai.json。

只列免费渠道、免费模型、免费方式、免费量，不整理新闻、不调用模型。

用法：
    python ai_news.py                 # 生成最新一期
    python ai_news.py --date 2026-12-18
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime

from wn import freeai, freeai_render
from wn.common import log, today_cst
from wn.config import OUTPUT_DIR


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="免费 AI API 清单：免费渠道 / 免费模型 / 免费方式 / 免费量")
    parser.add_argument("--date", default="", help="日期 YYYY-MM-DD，默认今天（东八区）")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:  # Windows 控制台默认 GBK，统一按 UTF-8 输出日志
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    date_str = args.date or today_cst()
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        log(f"日期格式不对：{date_str}，应为 YYYY-MM-DD")
        return 2

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    started = time.time()
    log(f"===== 生成 {date_str} 的免费 AI API 清单 =====")

    # 1. 实时接口：OpenRouter / 魔搭 免费模型池
    pool, stats = freeai.fetch_pools()

    # 2. 人工清单：免费渠道 + 按免费方式归类
    channels = freeai.catalog()
    methods = freeai.methods_index(channels)

    # 3. 与上期对比、历史
    prev = freeai.previous_report()
    generated_at = datetime.now().isoformat(timespec="seconds")
    pool_diff = freeai.diff_pool(prev, pool)
    models = freeai.unified_models(pool, pool_diff)
    dom = pool.get("domestic") or {}
    total_channels = sum(len(v or []) for v in channels.values())
    title = f"免费 AI API 清单：{total_channels} 个渠道、{pool.get('free', 0) + dom.get('count', 0)} 个免费模型"
    digest = (
        f"国内 {len(channels.get('国内') or [])} 家、海外 {len(channels.get('海外') or [])} 家免费 AI API 渠道，"
        f"按免费方式列清免费模型与免费量；实时接口另有 OpenRouter 免费文本模型 {pool.get('free', 0)} 个"
        f"（近 7 天新增 {pool.get('new', 0)} 个）、魔搭免费推理模型 {dom.get('count', 0)} 个"
        f"（近 7 天新增 {dom.get('new', 0)} 个）。"
    )
    history = freeai.history_entry(date_str, title, channels, pool, prev)

    payload = {
        "kind": "freeai",
        "date": date_str,
        "generated_at": generated_at,
        "title": title,
        "digest": digest,
        "channels": channels,
        "methods": methods,
        "models": models,
        "free_models": pool,
        "pool_diff": pool_diff,
        "sources": stats,
        "history": history,
    }

    html_text = freeai_render.build_html(payload, date_str, generated_at)
    md_text = freeai_render.build_markdown(payload, date_str, generated_at)
    json_text = json.dumps(payload, ensure_ascii=False, indent=2)

    for name, text in (("ai.html", html_text), ("ai.md", md_text), ("ai.json", json_text)):
        (OUTPUT_DIR / name).write_text(text, encoding="utf-8")

    log(f"===== 完成，用时 {time.time() - started:.1f}s =====")
    log(f"HTML: {OUTPUT_DIR / 'ai.html'}（{len(html_text.encode('utf-8')) / 1024:.0f} KB）")
    log(f"标题: {title}")
    log(
        f"免费渠道 {total_channels} 家（{len(methods)} 类方式）；"
        f"OpenRouter 免费 {pool.get('free', 0)}（新增 {pool.get('new', 0)}）；"
        f"魔搭 {dom.get('count', 0)}（新增 {dom.get('new', 0)}）"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
