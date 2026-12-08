"""配图：GitHub 项目 OG 卡片 / YouTube 官方缩略图，下载到本地并可内联为 base64。"""
from __future__ import annotations

import base64
import hashlib
from pathlib import Path

from .common import get, log, slugify
from .config import IMAGE_DIR, Settings


def _guess_ext(data: bytes) -> tuple[str, str] | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png", "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg", "image/jpeg"
    if data.startswith(b"GIF8"):
        return "gif", "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp", "image/webp"
    return None


def _download(urls: list[str], referer: str = "") -> tuple[bytes, str, str] | None:
    headers = {}
    if referer:
        headers["Referer"] = referer
    for url in urls:
        try:
            resp = get(url, headers=headers, timeout=30)
            if resp.status_code != 200 or not resp.content:
                continue
            guessed = _guess_ext(resp.content)
            if not guessed:
                continue
            return resp.content, guessed[0], guessed[1]
        except Exception:
            continue
    return None


def _candidates(item: dict) -> tuple[list[str], str]:
    info = item.get("extra") or {}
    repo = item.get("repo") or info.get("repo")
    if repo:
        digest = hashlib.sha1(repo.encode("utf-8")).hexdigest()
        return [f"https://opengraph.githubassets.com/{digest}/{repo}"], f"https://github.com/{repo}"

    video_id = info.get("video_id")
    if video_id:
        return (
            [
                f"https://i.ytimg.com/vi/{video_id}/maxresdefault.jpg",
                f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
            ],
            f"https://www.youtube.com/watch?v={video_id}",
        )
    thumb = info.get("thumbnail")
    if thumb and str(thumb).startswith("http"):
        return [thumb], item.get("url", "")
    return [], ""


def attach_images(article: dict, date_str: str, settings: Settings) -> int:
    """给每条新闻挂上配图；返回成功数量。"""
    out_dir = IMAGE_DIR / date_str
    out_dir.mkdir(parents=True, exist_ok=True)
    ok = 0

    for idx, item in enumerate(article.get("items", []), 1):
        urls, referer = _candidates(item)
        if not urls:
            continue
        got = _download(urls, referer)
        if not got:
            log(f"  [配图跳过] 第 {idx} 条")
            continue
        data, ext, mime = got

        if len(data) > settings.image_max_bytes:
            log(f"  [配图过大] 第 {idx} 条 {len(data)//1024}KB，跳过")
            continue

        label = item.get("repo") or (item.get("extra") or {}).get("video_id") or item.get("headline", "")
        name = f"{idx:02d}-{slugify(str(label), 36)}.{ext}"
        path = out_dir / name
        try:
            path.write_bytes(data)
        except OSError as exc:
            log(f"  [配图写入失败] {path.name}: {exc}")
            continue

        item["image_path"] = f"../images/{date_str}/{name}"
        item["image_mime"] = mime
        if settings.embed_images:
            item["image_b64"] = base64.b64encode(data).decode("ascii")
        ok += 1

    log(f"配图完成：{ok}/{len(article.get('items', []))} 条")
    return ok
