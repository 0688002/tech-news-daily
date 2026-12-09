"""并发抓取所有新闻源，统一成候选条目结构。"""
from __future__ import annotations

import calendar
import concurrent.futures as futures
import math
import os
import re
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin

import feedparser
from bs4 import BeautifulSoup

from . import aiskills
from .common import canonical_url, clean_html, clean_title, get, log, slugify
from .sources import (
    FEEDS,
    GITHUB_TRENDING,
    HN_ITEM,
    HN_TOP,
    REDDIT_JSON,
    REDDIT_RSS,
    Feed,
)


def _utc(ts: float | None = None) -> datetime:
    return datetime.fromtimestamp(ts, tz=timezone.utc) if ts else datetime.now(timezone.utc)


def _struct_to_dt(struct) -> datetime | None:
    try:
        return datetime.fromtimestamp(calendar.timegm(struct), tz=timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def _make(title: str, url: str, source: str, category: str, summary: str,
          hot: float, published: datetime | None, extra: dict | None = None) -> dict | None:
    title = clean_title(title)
    url = canonical_url(url)
    if not title or not url:
        return None
    return {
        "title": title,
        "url": url,
        "source": source,
        "category": category,
        "summary": clean_html(summary, 400),
        "hot": float(hot or 0),
        "published": (published or datetime.now(timezone.utc)).isoformat(),
        "extra": extra or {},
    }


def _recent(published: datetime | None, max_age_hours: float) -> bool:
    if published is None:
        return True
    age = (datetime.now(timezone.utc) - published).total_seconds() / 3600
    return age <= max_age_hours


# ---------------------------------------------------------------- RSS

def _parse_feed(url: str):
    resp = get(url, timeout=20, retries=2)
    resp.raise_for_status()
    return feedparser.parse(resp.content), len(resp.content)


def _discover_feed(url: str) -> list[str]:
    """RSS 地址失效时，从站点首页 <link rel=alternate> 里找新地址。"""
    try:
        resp = get(url, timeout=20, retries=1)
        soup = BeautifulSoup(resp.text, "html.parser")
        found: list[str] = []
        for link in soup.select('link[type="application/rss+xml"],link[type="application/atom+xml"]'):
            href = link.get("href")
            if href:
                absolute = urljoin(url, href)
                if absolute not in found:
                    found.append(absolute)
        return found[:2]
    except Exception:
        return []


def fetch_feed(feed: Feed, max_age_hours: float) -> list[dict]:
    try:
        parsed, size = _parse_feed(feed.url)
    except Exception as exc:  # 单源失败不影响整轮
        log(f"  [跳过] {feed.name}: {type(exc).__name__} {exc}")
        return []

    if not parsed.entries:
        for alt in _discover_feed(feed.url):
            try:
                parsed, size = _parse_feed(alt)
                if parsed.entries:
                    log(f"  [换源] {feed.name} → {alt}")
                    break
            except Exception:
                continue

    entries = parsed.entries or []
    if not entries:
        log(f"  [空源] {feed.name}（{size} 字节，bozo={getattr(parsed, 'bozo', 0)}）")
        return []

    items: list[dict] = []
    for entry in entries[: feed.limit * 2]:
        published = None
        for key in ("published_parsed", "updated_parsed", "created_parsed"):
            published = _struct_to_dt(entry.get(key))
            if published:
                break
        if not _recent(published, max_age_hours):
            continue

        summary = entry.get("summary") or entry.get("description") or ""
        if not summary:
            content = entry.get("content") or []
            if content and isinstance(content, list):
                summary = content[0].get("value", "")

        tags = [t.get("term", "") for t in (entry.get("tags") or []) if t.get("term")]
        item = _make(
            entry.get("title", ""),
            entry.get("link", ""),
            feed.name,
            feed.category,
            summary,
            hot=0,
            published=published,
            extra={"tags": tags[:5]},
        )
        if item:
            item["domestic"] = feed.domestic
            items.append(item)

    log(f"  {feed.name}: {len(items)} 条")
    return items[: feed.limit]


# ---------------------------------------------------------------- GitHub Trending

_STARS_TODAY_RE = re.compile(r"([\d,]+)\s+stars?\s+today", re.I)


def _num(text: str) -> int:
    digits = re.sub(r"[^\d]", "", text or "")
    return int(digits) if digits else 0


def _github_search_fallback(limit: int = 24) -> list[dict]:
    """Trending 页面抓不到时，用官方搜索接口兜底（按近 7 天新建仓库的 star 排序）。"""
    since = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%d")
    url = (
        "https://api.github.com/search/repositories"
        f"?q=created:%3E%3D{since}&sort=stars&order=desc&per_page={limit}"
    )
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        resp = get(url, headers=headers, timeout=30, retries=2)
    except Exception as exc:
        log(f"  [跳过] GitHub 搜索接口: {type(exc).__name__}")
        return []
    if resp.status_code != 200:
        log(f"  [跳过] GitHub 搜索接口 HTTP {resp.status_code}: {resp.text[:120]}")
        return []
    try:
        payload = resp.json()
    except ValueError:
        log("  [跳过] GitHub 搜索接口返回非 JSON")
        return []

    items: list[dict] = []
    for repo in (payload.get("items") or [])[:limit]:
        full_name = repo.get("full_name") or ""
        if "/" not in full_name:
            continue
        stars = int(repo.get("stargazers_count") or 0)
        forks = int(repo.get("forks_count") or 0)
        language = repo.get("language") or ""
        desc = clean_title(repo.get("description") or "")
        item = _make(
            f"{full_name} {desc}".strip(),
            repo.get("html_url") or f"https://github.com/{full_name}",
            "GitHub Trending",
            "开源/编程",
            f"{desc}（{language or '未知语言'}，累计 {stars} star）",
            hot=math.log1p(stars) * 9,
            published=datetime.now(timezone.utc),
            extra={
                "repo": full_name,
                "stars": stars,
                "forks": forks,
                "language": language,
                "today_stars": 0,
                "slug": slugify(full_name),
            },
        )
        if item:
            items.append(item)
    log(f"  GitHub 搜索兜底: {len(items)} 条")
    return items


def fetch_github_trending(max_age_hours: float) -> list[dict]:
    try:
        resp = get(GITHUB_TRENDING, timeout=45, retries=4)
        resp.raise_for_status()
    except Exception as exc:
        log(f"  [提示] GitHub Trending 页面失败（{type(exc).__name__}），改用搜索接口")
        return _github_search_fallback()

    soup = BeautifulSoup(resp.text, "html.parser")
    rows = soup.select("article.Box-row")
    if not rows:
        log("  [提示] Trending 页面结构变化，改用搜索接口")
        return _github_search_fallback()
    items: list[dict] = []
    now = datetime.now(timezone.utc)

    for row in rows[:25]:
        link = row.select_one("h2 a")
        if not link or not link.get("href"):
            continue
        repo = link["href"].strip("/")
        if "/" not in repo:
            continue

        desc_el = row.select_one("p")
        desc = clean_title(desc_el.get_text(" ", strip=True)) if desc_el else ""
        lang_el = row.select_one('[itemprop="programmingLanguage"]')
        language = lang_el.get_text(strip=True) if lang_el else ""

        stars = _num((row.select_one('a[href$="/stargazers"]') or {}).get_text(strip=True)
                     if row.select_one('a[href$="/stargazers"]') else "")
        forks = _num((row.select_one('a[href$="/forks"]') or {}).get_text(strip=True)
                     if row.select_one('a[href$="/forks"]') else "")
        today_el = row.select_one("span.d-inline-block.float-sm-right")
        today = _num(_STARS_TODAY_RE.search(today_el.get_text(" ", strip=True)).group(1)) if (
            today_el and _STARS_TODAY_RE.search(today_el.get_text(" ", strip=True))
        ) else 0

        hot = today * 9 + math.log1p(stars) * 6
        summary = f"{desc}（仓库 {repo}，{language or '未知语言'}，累计 {stars} star，新增 +{today}）"
        item = _make(
            f"{repo} {desc}".strip(),
            f"https://github.com/{repo}",
            "GitHub Trending",
            "开源/编程",
            summary,
            hot=hot,
            published=now,
            extra={
                "repo": repo,
                "stars": stars,
                "forks": forks,
                "language": language,
                "today_stars": today,
                "slug": slugify(repo),
            },
        )
        if item:
            items.append(item)

    log(f"  GitHub Trending: {len(items)} 条")
    return items


# ---------------------------------------------------------------- Hacker News

def fetch_hackernews(max_age_hours: float, limit: int = 45) -> list[dict]:
    try:
        ids = get(HN_TOP, timeout=25, retries=2).json()[:90]
    except Exception as exc:
        log(f"  [跳过] Hacker News: {exc}")
        return []

    def one(story_id: int) -> dict | None:
        try:
            return get(HN_ITEM.format(story_id), timeout=12, retries=1).json()
        except Exception:
            return None

    with futures.ThreadPoolExecutor(max_workers=20) as pool:
        stories = list(pool.map(one, ids))

    items: list[dict] = []
    for story in stories:
        if not story or story.get("type") != "story" or story.get("dead") or story.get("deleted"):
            continue
        if story.get("score", 0) < 15:
            continue
        published = _utc(story.get("time"))
        if not _recent(published, max_age_hours):
            continue
        url = story.get("url") or f"https://news.ycombinator.com/item?id={story.get('id')}"
        item = _make(
            story.get("title", ""),
            url,
            "Hacker News",
            "开源/编程",
            story.get("text", "") or f"Hacker News 热度 {story.get('score')} 分，{story.get('descendants', 0)} 条讨论。",
            hot=story.get("score", 0) * 1.6,
            published=published,
            extra={
                "comments": story.get("descendants", 0),
                "hn_url": f"https://news.ycombinator.com/item?id={story.get('id')}",
                "domain": (story.get("url") or "").split("/")[2] if "://" in (story.get("url") or "") else "news.ycombinator.com",
            },
        )
        if item:
            items.append(item)
        if len(items) >= limit:
            break

    log(f"  Hacker News: {len(items)} 条")
    return items


# ---------------------------------------------------------------- Reddit r/programming

def fetch_reddit(max_age_hours: float) -> list[dict]:
    payload = None
    try:
        resp = get(REDDIT_JSON, timeout=30)
        if resp.status_code == 200:
            payload = resp.json()
    except Exception as exc:
        log(f"  [提示] Reddit JSON 不可用: {type(exc).__name__}")

    items: list[dict] = []
    if payload:
        for child in (payload.get("data", {}).get("children") or [])[:50]:
            data = child.get("data") or {}
            if data.get("stickied") or data.get("over_18"):
                continue
            published = _utc(data.get("created_utc"))
            if not _recent(published, max_age_hours):
                continue
            item = _make(
                data.get("title", ""),
                data.get("url_overridden_by_dest") or data.get("url") or "",
                "Reddit r/programming",
                "开源/编程",
                data.get("selftext", "") or f"r/programming {data.get('ups', 0)} 赞、{data.get('num_comments', 0)} 条评论。",
                hot=float(data.get("ups", 0)) * 1.4,
                published=published,
                extra={
                    "comments": data.get("num_comments", 0),
                    "subreddit": data.get("subreddit", "programming"),
                },
            )
            if item:
                items.append(item)
    else:
        try:
            resp = get(REDDIT_RSS, timeout=30)
            parsed = feedparser.parse(resp.content)
            for entry in (parsed.entries or [])[:30]:
                published = _struct_to_dt(entry.get("published_parsed") or entry.get("updated_parsed"))
                if not _recent(published, max_age_hours):
                    continue
                item = _make(
                    entry.get("title", ""),
                    entry.get("link", ""),
                    "Reddit r/programming",
                    "开源/编程",
                    entry.get("summary", ""),
                    hot=6,
                    published=published,
                    extra={"subreddit": "programming"},
                )
                if item:
                    items.append(item)
        except Exception as exc:
            log(f"  [跳过] Reddit RSS: {type(exc).__name__}")
            return []

    log(f"  Reddit: {len(items)} 条")
    return items[:30]


# ---------------------------------------------------------------- 汇总

def collect(settings) -> tuple[list[dict], dict[str, int]]:
    started = time.time()
    stats: dict[str, int] = {}
    all_items: list[dict] = []

    log("抓取 RSS ...")
    with futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda f: (f.name, fetch_feed(f, settings.max_age_hours)), FEEDS))
    for name, items in results:
        stats[name] = len(items)
        all_items.extend(items)

    log("抓取 GitHub / HN / Reddit ...")
    direct = {
        "GitHub Trending": lambda: fetch_github_trending(settings.max_age_hours),
        "Hacker News": lambda: fetch_hackernews(settings.max_age_hours),
        "Reddit": lambda: fetch_reddit(settings.max_age_hours),
    }
    with futures.ThreadPoolExecutor(max_workers=3) as pool:
        futs = {pool.submit(fn): name for name, fn in direct.items()}
        for fut in futures.as_completed(futs):
            name = futs[fut]
            try:
                items = fut.result()
            except Exception as exc:
                log(f"  [失败] {name}: {type(exc).__name__} {exc}")
                items = []
            stats[name] = len(items)
            all_items.extend(items)

    log("抓取 AI skill / 工具源 ...")
    try:
        skill_items = aiskills.collect(settings)
        stats["AI 工具源"] = len(skill_items)
        all_items.extend(skill_items)
    except Exception as exc:
        log(f"  [失败] AI 工具源: {type(exc).__name__} {exc}")
        stats["AI 工具源"] = 0

    log(f"抓取完成：{len(all_items)} 条原始条目，用时 {time.time() - started:.1f}s")
    return all_items, stats
