"""入口：免费 AI 模型日报 → output/ai.html / ai.md / ai.json。

只列实时免费模型（多来源合并、按上架时间由新到旧），每个模型直接标注所在平台的免费额度；
不调用任何大模型，数据全部来自公开接口与人工维护的额度表。

用法：
    python ai_news.py                 # 生成最新一期
    python ai_news.py --date 2026-12-18
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
import time
from datetime import datetime

from wn import freeai, freeai_cover, freeai_render
from wn.common import log, today_cst
from wn.config import OUTPUT_DIR


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="免费 AI 模型日报：实时免费模型 + 所在平台免费额度")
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

    # 1. 实时模型接口：多来源合并后的免费模型池
    pool, stats = freeai.fetch_pools()

    # 2. 当期免费渠道：价格表自动发现 + 国内兜底清单 + 模型池来源平台
    prev = freeai.previous_report()
    channels = freeai.catalog(prev, pool)

    # 3. 与上期对比、历史
    generated_at = datetime.now().isoformat(timespec="seconds")
    pool_diff = freeai.diff_pool(prev, pool)
    models = freeai.attach_quotas(freeai.unified_models(pool, pool_diff))
    featured = freeai.featured_models(models)
    total_channels = sum(len(v or []) for v in channels.values())
    model_sources = pool.get("sources") or {}
    active_sources = sum(1 for info in model_sources.values() if (info or {}).get("free"))

    title = f"免费 AI 模型日报：{len(featured)} 个近期大参数模型"
    digest = ""
    history = freeai.history_entry(date_str, title, channels, models, prev)

    payload = {
        "kind": "freeai",
        "date": date_str,
        "generated_at": generated_at,
        "title": title,
        "digest": digest,
        "channels": channels,
        "models": models,
        "featured_models": featured,
        "free_models": pool,
        "pool_diff": pool_diff,
        "sources": stats,
        "history": history,
    }
    # 下一期用来判断「新出现的渠道」，因此单独落一份渠道名单
    payload["auto_channels"] = {
        "国内": [ch.get("name") for ch in channels.get("国内") or []],
        "海外": [ch.get("name") for ch in channels.get("海外") or []],
    }

    # 4. 头图：程序绘制 1200x630 亮色封面，内联进 HTML、作为首图写进 Markdown
    cover_name = "ai-cover.png"
    cover_src = ""
    try:
        cover_path = OUTPUT_DIR / cover_name
        freeai_cover.create_freeai_cover(title, cover_path, date_str)
        cover_src = "data:image/png;base64," + base64.b64encode(cover_path.read_bytes()).decode("ascii")
        log(f"头图: {cover_path.stat().st_size / 1024:.0f} KB")
    except Exception as exc:
        cover_name = ""
        log(f"[提示] 头图生成失败，继续输出: {type(exc).__name__}: {exc}")

    html_text = freeai_render.build_html(payload, date_str, generated_at, cover_src=cover_src)
    md_text = freeai_render.build_markdown(payload, date_str, generated_at, cover_path=cover_name)
    json_text = json.dumps(payload, ensure_ascii=False, indent=2)

    for name, text in (("ai.html", html_text), ("ai.md", md_text), ("ai.json", json_text)):
        (OUTPUT_DIR / name).write_text(text, encoding="utf-8")

    log(f"===== 完成，用时 {time.time() - started:.1f}s =====")
    log(f"HTML: {OUTPUT_DIR / 'ai.html'}（{len(html_text.encode('utf-8')) / 1024:.0f} KB）")
    log(f"标题: {title}")
    log(
        f"近期大参数模型 {len(featured)} 个；全部免费模型 {len(models)} 个（新增 {pool.get('new', 0)}，"
        f"合并来源 {active_sources} 个，渠道 {total_channels} 家）"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
