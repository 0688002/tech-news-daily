"""公共工具：HTTP 会话、文本清洗、URL 规范化、日志。"""
from __future__ import annotations

import html
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import requests

CST = timezone(timedelta(hours=8), name="Asia/Shanghai")

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

_local = threading.local()


def session() -> requests.Session:
    """每个线程一个 Session，避免并发抓取时互相污染。"""
    s = getattr(_local, "session", None)
    if s is None:
        s = requests.Session()
        s.headers.update(
            {
                "User-Agent": UA,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
        )
        _local.session = s
    return s


def get(url: str, **kwargs) -> requests.Response:
    """带重试的 GET：机房网络抖动、单次 5xx 都不影响整轮。"""
    attempts = int(kwargs.pop("retries", 3))
    kwargs.setdefault("timeout", 30)
    kwargs.setdefault("allow_redirects", True)
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            resp = session().get(url, **kwargs)
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < attempts - 1:
                time.sleep(1.5 * (attempt + 1))
                continue
            return resp
        except requests.RequestException as exc:
            last = exc
            if attempt < attempts - 1:
                time.sleep(1.5 * (attempt + 1))
    raise last or RuntimeError(f"GET 失败: {url}")


def log(message: str) -> None:
    print(f"[{datetime.now(CST).strftime('%H:%M:%S')}] {message}", flush=True)


def today_cst() -> str:
    return datetime.now(CST).strftime("%Y-%m-%d")


def weekday_cn(date_str: str) -> str:
    """'2026-12-08' -> '周二'"""
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return ""
    return "周" + "一二三四五六日"[d.weekday()]


_DROP_PARAMS = {
    "spm", "from", "ref", "referrer", "share_token", "source", "s", "sid",
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "hmsr", "hmpl", "hmcu", "hmkw", "hmci", "fbclid", "gclid",
}


def canonical_url(url: str) -> str:
    """去掉跟踪参数，统一 host 大小写，用于去重。"""
    if not url:
        return ""
    try:
        parts = urlsplit(url.strip())
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return ""
    query = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if k.lower() not in _DROP_PARAMS and not k.lower().startswith("utm_")
    ]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(query), ""))


_BLOCK_RE = re.compile(r"<(script|style|iframe)[^>]*>.*?</\1>", re.S | re.I)
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def clean_html(raw: str | None, limit: int = 420) -> str:
    """把 RSS 摘要里的 HTML 变成一行纯文本。"""
    if not raw:
        return ""
    text = _BLOCK_RE.sub(" ", raw)
    text = _TAG_RE.sub(" ", text)
    text = html.unescape(text)
    text = _WS_RE.sub(" ", text).strip()
    return text[:limit]


def clean_title(raw: str | None) -> str:
    text = clean_html(raw, 200)
    return text.strip(" -–—|·")


def slugify(text: str, limit: int = 40) -> str:
    text = re.sub(r"[^0-9a-zA-Z\u4e00-\u9fa5]+", "-", text).strip("-").lower()
    return (text[:limit] or "img").strip("-")


def truncate(text: str, limit: int) -> str:
    text = _WS_RE.sub(" ", (text or "")).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip("，。、；,.; ") + "…"
