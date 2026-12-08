"""AI skill / 工具推荐源。

两条线：
1. GitHub 搜索：近期仍在推送的 MCP、Agent Skill、AI 工具项目（按 star 排）。
2. Release 更新：一批 AI 工具仓库的最新版本，适合写成"这周可以升级/试试"。

同时过滤掉最近几天已经上过稿的条目，避免天天推荐同一批。
"""
from __future__ import annotations

import concurrent.futures as futures
import calendar
import json
import math
import os
import re
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import feedparser

from .common import clean_html, clean_title, get, log
from .config import OUTPUT_DIR

TOPICS: tuple[tuple[str, str], ...] = (
    ("mcp", "MCP 服务器"),
    ("ai-agents", "Agent 项目"),
    ("agent-skills", "Agent Skill"),
    ("llm-apps", "LLM 应用"),
    ("ai-tools", "AI 工具"),
)

RELEASE_REPOS: tuple[str, ...] = (
    "ollama/ollama",
    "spring-projects/spring-ai",
    "langchain-ai/langchain",
    "n8n-io/n8n",
    "langgenius/dify",
    "open-webui/open-webui",
    "ggml-org/llama.cpp",
    "Aider-AI/aider",
    "browser-use/browser-use",
    "anthropics/skills",
)

SOURCE_SKILL = "GitHub·AI 工具"
SOURCE_RELEASE = "AI 工具更新"


def _recent_urls(days: int = 3, keep: int = 200) -> set[str]:
    """读取最近几天的产出，避免重复推荐。"""
    urls: set[str] = set()
    files = sorted(OUTPUT_DIR.glob("*.json"), reverse=True)[:days]
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for item in data.get("article", {}).get("items", []):
            if item.get("url"):
                urls.add(item["url"])
    return urls


def _search_topic(topic: str, label: str, stars: int = 120, max_age_days: int = 21) -> list[dict]:
    since = (datetime.now(timezone.utc) - timedelta(days=max_age_days)).strftime("%Y-%m-%d")
    query = f"topic:{topic} pushed:>{since} stars:>{stars} archived:false"
    url = (
        "https://api.github.com/search/repositories"
        f"?q={quote(query)}&sort=stars&order=desc&per_page=6"
    )
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        resp = get(url, headers=headers, timeout=30, retries=2)
    except Exception as exc:
        log(f"  [跳过] AI 工具搜索 {topic}: {type(exc).__name__}")
        return []
    if resp.status_code != 200:
        log(f"  [跳过] AI 工具搜索 {topic}: HTTP {resp.status_code}")
        return []
    try:
        payload = resp.json()
    except ValueError:
        return []

    items = []
    for repo in (payload.get("items") or [])[:6]:
        full_name = repo.get("full_name") or ""
        if "/" not in full_name:
            continue
        stars_count = int(repo.get("stargazers_count") or 0)
        desc = clean_title(repo.get("description") or "")
        pushed = repo.get("pushed_at") or ""
        topics = ", ".join((repo.get("topics") or [])[:4])
        items.append(
            {
                "title": f"{full_name}：{desc}" if desc else full_name,
                "url": repo.get("html_url") or f"https://github.com/{full_name}",
                "source": SOURCE_SKILL,
                "category": "AI",
                "summary": (
                    f"{label}。{desc}（{stars_count} star，{repo.get('language') or '未知语言'}，"
                    f"最近推送 {pushed[:10]}，topic: {topics or '—'}）"
                ),
                "hot": math.log1p(stars_count) * 10,
                "published": (repo.get("pushed_at") or datetime.now(timezone.utc).isoformat()),
                "extra": {
                    "repo": full_name,
                    "stars": stars_count,
                    "language": repo.get("language") or "",
                    "today_stars": 0,
                    "kind": label,
                    "topics": (repo.get("topics") or [])[:6],
                },
            }
        )
    return items


def _release(repo: str, max_age_hours: float) -> list[dict]:
    url = f"https://github.com/{repo}/releases.atom"
    try:
        resp = get(url, timeout=35, retries=2)
        if resp.status_code != 200:
            log(f"  [跳过] release {repo}: HTTP {resp.status_code}")
            return []
        parsed = feedparser.parse(resp.content)
    except Exception as exc:
        log(f"  [跳过] release {repo}: {type(exc).__name__}")
        return []

    if not parsed.entries:
        return []

    items = []
    for entry in (parsed.entries or [])[:3]:
        published = None
        for key in ("published_parsed", "updated_parsed"):
            struct = entry.get(key)
            if struct:
                try:
                    published = datetime.fromtimestamp(calendar.timegm(struct), tz=timezone.utc)
                    break
                except Exception:
                    pass
        if published:
            age = (datetime.now(timezone.utc) - published).total_seconds() / 3600
            if age > max_age_hours:
                continue
        title = clean_title(entry.get("title", ""))
        if not title:
            continue
        notes = clean_html(entry.get("summary") or "", 500)
        version = re.sub(r"^.*?\s", "", title)
        items.append(
            {
                "title": f"{repo} 发布 {version}",
                "url": entry.get("link") or f"https://github.com/{repo}/releases",
                "source": SOURCE_RELEASE,
                "category": "AI",
                "summary": notes or f"{repo} 发布新版本 {version}，可用于升级或试玩。",
                "hot": 30,
                "published": (published or datetime.now(timezone.utc)).isoformat(),
                "extra": {
                    "repo": repo,
                    "kind": "Release",
                    "version": version,
                },
            }
        )
    return items


def collect(settings) -> list[dict]:
    used = _recent_urls()
    items: list[dict] = []

    for topic, label in TOPICS:
        items.extend(_search_topic(topic, label, max_age_days=int(settings.max_age_hours // 24) + 14))
        time.sleep(0.6)  # 未带 token 时避免触发 GitHub 搜索的二级限流

    with futures.ThreadPoolExecutor(max_workers=5) as pool:
        for batch in pool.map(lambda r: _release(r, settings.max_age_hours), RELEASE_REPOS):
            items.extend(batch)

    # 同一仓库可能在多个 topic / release 里重复出现，先按 URL 去重
    seen: set[str] = set()
    unique: list[dict] = []
    for item in items:
        if item["url"] in seen:
            continue
        seen.add(item["url"])
        unique.append(item)

    kept = [i for i in unique if i["url"] not in used]
    log(f"  AI skill/工具源：{len(kept)} 条（去重后 {len(unique)} 条，过滤近 3 天已用 {len(unique) - len(kept)} 条）")
    return kept
