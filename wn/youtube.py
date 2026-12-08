"""YouTube 技术热点：频道 RSS + 搜索页解析 + 可选字幕。

设计原则：
- 不下载、不转载视频，只取标题/简介/字幕文本做摘要，配图用官方缩略图。
- YouTube 在部分网络区域不可达，任何一步失败都静默跳过，不影响其他新闻源。
- 字幕接口对机房 IP 限流严重，失败是常态，只把它当作"锦上添花"。
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import feedparser

from .common import canonical_url, clean_html, clean_title, get, log
from .config import STATE_DIR

UA_YOUTUBE = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Cookie": "CONSENT=YES+cb; SOCS=CAI",
}

# handle 用运行时解析出的 channel_id 缓存，避免写死过期的 UC 号
CHANNELS: tuple[dict, ...] = (
    {"handle": "@Fireship", "name": "Fireship", "category": "开源/编程", "weight": 1.05},
    {"handle": "@ByteByteGo", "name": "ByteByteGo", "category": "开源/编程", "weight": 1.00},
    {"handle": "@LinusTechTips", "name": "Linus Tech Tips", "category": "数码/硬件", "weight": 1.05},
    {"handle": "@Techquickie", "name": "Techquickie", "category": "数码/硬件", "weight": 0.95},
    {"handle": "@mkbhd", "name": "MKBHD", "category": "数码/硬件", "weight": 0.95},
    {"handle": "@Geekerwan", "name": "极客湾", "category": "数码/硬件", "weight": 1.05},
    {"handle": "@硬件茶谈", "name": "硬件茶谈", "category": "系统/装机", "weight": 1.05},
    {"handle": "@AndrejKarpathy", "name": "Andrej Karpathy", "category": "AI", "weight": 1.10},
)

SEARCH_QUERIES: tuple[str, ...] = (
    "AI coding agent news",
    "open source project this week",
    "装机 教程 2026",
    "linux 折腾 教程",
)

_CACHE: Path = STATE_DIR / "youtube_channels.json"
_CH_RE = re.compile(r'"channelId":"(UC[\w-]{22})"')
_VID_RE = re.compile(r"^[\w-]{11}$")


def _load_cache() -> dict[str, str]:
    try:
        return json.loads(_CACHE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_cache(data: dict[str, str]) -> None:
    try:
        _CACHE.parent.mkdir(parents=True, exist_ok=True)
        _CACHE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def resolve_channel_id(handle: str, cache: dict[str, str]) -> str | None:
    if handle in cache:
        return cache[handle]
    url = "https://www.youtube.com/" + quote(handle, safe="@")
    try:
        resp = get(url, headers=UA_YOUTUBE, timeout=25)
        match = _CH_RE.search(resp.text or "")
        if match:
            cache[handle] = match.group(1)
            return match.group(1)
    except Exception as exc:
        log(f"  [跳过] YouTube {handle}: {type(exc).__name__}")
    return None


def _dt(entry) -> datetime | None:
    for key in ("published_parsed", "updated_parsed"):
        struct = entry.get(key)
        if struct:
            try:
                import calendar

                return datetime.fromtimestamp(calendar.timegm(struct), tz=timezone.utc)
            except Exception:
                continue
    return None


def fetch_channel_rss(channel: dict, channel_id: str, max_age_hours: float) -> list[dict]:
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    try:
        resp = get(url, headers=UA_YOUTUBE, timeout=30)
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
    except Exception as exc:
        log(f"  [跳过] YouTube {channel['name']}: {type(exc).__name__}")
        return []

    items = []
    for entry in (parsed.entries or [])[:10]:
        video_id = entry.get("yt_videoid") or ""
        if not _VID_RE.match(video_id):
            link = entry.get("link", "")
            m = re.search(r"[?&]v=([\w-]{11})", link)
            video_id = m.group(1) if m else ""
        if not _VID_RE.match(video_id):
            continue

        published = _dt(entry)
        if published:
            age = (datetime.now(timezone.utc) - published).total_seconds() / 3600
            if age > max_age_hours:
                continue

        thumbs = entry.get("media_thumbnail") or []
        thumb = thumbs[0].get("url") if thumbs else f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"
        desc = entry.get("media_description") or entry.get("summary") or ""
        minutes = ""
        if published:
            minutes = published.astimezone(timezone.utc).strftime("%m-%d")

        title = clean_title(entry.get("title", ""))
        if not title:
            continue

        items.append(
            {
                "title": title,
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "source": f"YouTube·{channel['name']}",
                "category": channel["category"],
                "summary": clean_html(desc, 360),
                "hot": 8,
                "published": (published or datetime.now(timezone.utc)).isoformat(),
                "extra": {
                    "video_id": video_id,
                    "channel": channel["name"],
                    "thumbnail": thumb,
                    "weight": channel["weight"],
                    "date_label": minutes,
                },
            }
        )
    return items


def parse_search_videos(html: str) -> list[dict]:
    """从搜索页 HTML 里提取视频（纯函数，便于测试）。"""
    marker = html.find("ytInitialData")
    if marker < 0:
        return []
    brace = html.find("{", marker)
    if brace < 0:
        return []
    try:
        data, _ = json.JSONDecoder().raw_decode(html[brace:])
    except json.JSONDecodeError:
        return []

    found: list[dict] = []

    def walk(node):
        if isinstance(node, dict):
            if "videoRenderer" in node:
                found.append(node["videoRenderer"])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(data)

    videos = []
    for vr in found:
        vid = vr.get("videoId") or ""
        if not _VID_RE.match(vid):
            continue
        title = ""
        runs = (vr.get("title") or {}).get("runs") or []
        if runs:
            title = "".join(r.get("text", "") for r in runs)
        if not title:
            title = (vr.get("title") or {}).get("simpleText", "")
        owner = ""
        owner_runs = (vr.get("ownerText") or {}).get("runs") or []
        if owner_runs:
            owner = owner_runs[0].get("text", "")
        views_text = (vr.get("viewCountText") or {}).get("simpleText", "")
        published_text = (vr.get("publishedTimeText") or {}).get("simpleText", "")
        length = (vr.get("lengthText") or {}).get("simpleText", "")
        thumb = ""
        thumbs = (vr.get("thumbnail") or {}).get("thumbnails") or []
        if thumbs:
            thumb = thumbs[-1].get("url", "")

        title = clean_title(title)
        if not title:
            continue
        views = int(re.sub(r"[^\d]", "", views_text) or 0)
        videos.append(
            {
                "video_id": vid,
                "title": title,
                "channel": owner,
                "views_text": views_text,
                "views": views,
                "published_text": published_text,
                "duration": length,
                "thumbnail": thumb or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
            }
        )
    return videos


_FRESH_RE = re.compile(r"(\d+)\s*(小时|hours?|天|days?)", re.I)


def _is_fresh(label: str) -> bool:
    if not label:
        return False
    if "刚刚" in label or "分钟" in label or re.search(r"min(ute)?s?\b", label, re.I):
        return True
    m = _FRESH_RE.search(label)
    if not m:
        return False
    count = int(m.group(1))
    unit = m.group(2).lower()
    return count <= 48 if unit.startswith(("小时", "hour")) else count <= 2


def fetch_search(max_age_hours: float) -> list[dict]:
    results: list[dict] = []
    seen: set[str] = set()
    for query in SEARCH_QUERIES:
        url = "https://www.youtube.com/results?search_query=" + quote(query) + "&sp=EgIQAQ%253D%253D"
        try:
            resp = get(url, headers=UA_YOUTUBE, timeout=30)
            videos = parse_search_videos(resp.text or "")
        except Exception as exc:
            log(f"  [跳过] YouTube 搜索「{query}」: {type(exc).__name__}")
            continue

        for video in videos[:12]:
            if video["video_id"] in seen:
                continue
            label = video.get("published_text", "")
            if not _is_fresh(label) and video.get("views", 0) < 50_000:
                continue
            seen.add(video["video_id"])
            results.append(
                {
                    "title": video["title"],
                    "url": f"https://www.youtube.com/watch?v={video['video_id']}",
                    "source": "YouTube 热门",
                    "category": "数码/硬件" if "装" in query else "AI" if "AI" in query else "开源/编程",
                    "summary": f"{video['channel']} 发布的视频，{video.get('views_text', '')}观看，{video.get('published_text', '')}，时长 {video.get('duration', '—')}。",
                    "hot": min(120.0, 10 + video.get("views", 0) / 5000),
                    "published": datetime.now(timezone.utc).isoformat(),
                    "extra": {
                        "video_id": video["video_id"],
                        "channel": video["channel"],
                        "thumbnail": video["thumbnail"],
                        "duration": video.get("duration", ""),
                        "views": video.get("views", 0),
                        "weight": 0.95,
                    },
                }
            )
        if len(results) >= 20:
            break
    return results


def fetch_transcript(video_id: str, limit: int = 1400) -> str:
    """尽力取字幕；接口被墙、被限流、无字幕时返回空串。"""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi  # 延迟导入
    except ImportError:
        return ""
    langs = ["zh-Hans", "zh-CN", "zh", "en"]
    try:
        if hasattr(YouTubeTranscriptApi, "get_transcript"):
            rows = YouTubeTranscriptApi.get_transcript(video_id, languages=langs)
            text = " ".join(r.get("text", "") for r in rows)
        else:
            api = YouTubeTranscriptApi()
            fetched = api.fetch(video_id, languages=langs)
            text = " ".join(
                (getattr(s, "text", "") or (s.get("text", "") if isinstance(s, dict) else ""))
                for s in fetched
            )
        text = re.sub(r"\s+", " ", text).strip()
        return text[:limit]
    except Exception as exc:
        log(f"  [字幕跳过] {video_id}: {type(exc).__name__}")
        return ""


def enrich_transcripts(items: list[dict], limit: int = 4) -> None:
    """只给进入候选池的前几条视频补字幕，控制耗时。"""
    count = 0
    for item in items:
        if count >= limit:
            break
        info = item.get("extra") or {}
        if not info.get("video_id"):
            continue
        text = fetch_transcript(info["video_id"])
        if text:
            item["summary"] = clean_html(text, 700)
            info["has_transcript"] = True
            count += 1
    if count:
        log(f"  YouTube 字幕成功 {count} 条")


def collect(settings, candidates: list[dict] | None = None) -> list[dict]:
    """抓 YouTube；candidates 传入时顺带补字幕。"""
    items: list[dict] = []
    cache = _load_cache()

    for channel in CHANNELS:
        channel_id = resolve_channel_id(channel["handle"], cache)
        if not channel_id:
            continue
        items.extend(fetch_channel_rss(channel, channel_id, settings.max_age_hours))

    _save_cache(cache)
    items.extend(fetch_search(settings.max_age_hours))

    for item in items:
        item["url"] = canonical_url(item["url"])
    log(f"  YouTube: {len(items)} 条")

    if candidates:
        enrich_transcripts([c for c in candidates if (c.get("extra") or {}).get("video_id")],
                           limit=settings.youtube_transcript_limit)
    return items
