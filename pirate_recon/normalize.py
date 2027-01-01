"""Flexible parsing of provider responses into one normalized schema."""
from __future__ import annotations

import re

LIST_KEYS = ("videos", "posts", "comments", "results", "items", "data", "hits", "entries", "replies")


def rows(data) -> list[dict]:
    """Find the list of rows in many possible response shapes."""
    if data is None:
        return []
    if isinstance(data, list):
        return [r for r in data if isinstance(r, dict)]
    if not isinstance(data, dict):
        return []
    for k in LIST_KEYS:
        v = data.get(k)
        if isinstance(v, list):
            return [r for r in v if isinstance(r, dict)]
        if isinstance(v, dict):
            inner = rows(v)
            if inner:
                return inner
    # single object that looks like a row
    if any(k in data for k in ("id", "url", "title", "text", "handle", "videoId")):
        return [data]
    return []


def _first(o: dict, *keys):
    for k in keys:
        if "." in k:
            cur = o
            for part in k.split("."):
                cur = cur.get(part) if isinstance(cur, dict) else None
            if cur not in (None, ""):
                return cur
        elif isinstance(o, dict) and o.get(k) not in (None, ""):
            return o.get(k)
    return None


def to_int(v) -> int:
    if v is None or isinstance(v, bool):
        return 0
    if isinstance(v, (int, float)):
        return int(v)
    s = str(v).strip().replace(",", "")
    m = re.match(r"^([\d.]+)\s*([KMB]?)$", s, re.I)
    if not m:
        digits = re.sub(r"[^\d]", "", s)
        return int(digits) if digits else 0
    n = float(m.group(1))
    mult = {"": 1, "K": 1_000, "M": 1_000_000, "B": 1_000_000_000}[m.group(2).upper()]
    return int(n * mult)


def author_of(o: dict) -> str:
    a = _first(o, "author", "channel", "user", "creator")
    if isinstance(a, dict):
        a = _first(a, "handle", "uniqueId", "name", "username", "id")
    if not a:
        a = _first(o, "handle", "username", "authorName", "channelName")
    return str(a or "").lstrip("@")


def link_of(o: dict, platform: str = "") -> str:
    url = _first(o, "url", "permalink", "shareUrl", "link", "webUrl")
    if url:
        url = str(url)
        if url.startswith("/"):
            url = "https://www.reddit.com" + url
        return url
    vid = _first(o, "id", "videoId")
    if not vid:
        return ""
    if platform == "youtube":
        return f"https://www.youtube.com/watch?v={vid}"
    if platform == "tiktok":
        a = author_of(o)
        return f"https://www.tiktok.com/@{a}/video/{vid}" if a else str(vid)
    return str(vid)


def normalize(o: dict, platform: str = "", kind: str = "post") -> dict:
    """One schema for posts, videos, comments and profiles."""
    title = _first(o, "title", "caption", "desc", "description")
    text = _first(o, "text", "body", "selftext", "caption", "content", "description")
    if not title and text:
        title = str(text).splitlines()[0] if str(text) else ""
    return {
        "platform": platform,
        "kind": kind,
        "id": str(_first(o, "id", "videoId", "channelId") or ""),
        "url": link_of(o, platform),
        "author": author_of(o),
        "title": str(title or ""),
        "text": str(text or ""),
        "views": to_int(_first(o, "views", "viewCount", "playCount", "plays", "stats.playCount")),
        "likes": to_int(_first(o, "likes", "likeCount", "diggCount", "ups", "score", "upvotes")),
        "comments": to_int(_first(o, "comments", "commentCount", "num_comments", "numComments")),
        "shares": to_int(_first(o, "shares", "shareCount")),
        "replies": to_int(_first(o, "replies", "replyCount")),
        "followers": to_int(_first(o, "followers", "followerCount", "subscribers", "subscriberCount")),
        "subreddit": str(_first(o, "subreddit", "subreddit_name_prefixed", "subredditName") or "").removeprefix("r/"),
        "posted_at": str(_first(o, "postedAt", "createdAt", "publishedAt", "created_utc", "date") or ""),
        "raw": o,
    }


def normalize_rows(data, platform: str = "", kind: str = "post") -> list[dict]:
    return [normalize(r, platform, kind) for r in rows(data)]


def profile_of(data, platform: str = "") -> dict:
    if isinstance(data, dict):
        for k in ("profile", "user", "channel", "data", "account"):
            v = data.get(k)
            if isinstance(v, dict) and any(x in v for x in ("followers", "handle", "subscribers")):
                data = v
                break
    if not isinstance(data, dict):
        data = {}
    p = normalize(data, platform, "profile")
    p["bio"] = str(_first(data, "bio", "description", "signature") or "")
    p["display_name"] = str(_first(data, "displayName", "name", "title") or "")
    p["posts_count"] = to_int(_first(data, "posts", "videoCount", "videos"))
    p["karma"] = to_int(_first(data, "postKarma")) + to_int(_first(data, "commentKarma"))
    p["verified"] = bool(_first(data, "verified", "isVerified"))
    return p


def transcript_text(data) -> str:
    if data is None:
        return ""
    if isinstance(data, str):
        return data
    if isinstance(data, dict):
        for k in ("text", "transcript", "fullText", "content"):
            v = data.get(k)
            if isinstance(v, str) and v.strip():
                return v.strip()
            if isinstance(v, dict):
                t = transcript_text(v)
                if t:
                    return t
        segs = data.get("segments") or data.get("captions") or data.get("cues")
        if isinstance(segs, list):
            parts = []
            for s in segs:
                if isinstance(s, dict):
                    parts.append(str(s.get("text") or ""))
                elif isinstance(s, str):
                    parts.append(s)
            return " ".join(p.strip() for p in parts if p.strip())
        for k in ("data", "output", "result"):
            if isinstance(data.get(k), (dict, list)):
                t = transcript_text(data[k])
                if t:
                    return t
    if isinstance(data, list):
        return " ".join(str(s.get("text", "")) if isinstance(s, dict) else str(s) for s in data).strip()
    return ""


def next_cursor(data) -> str | None:
    if isinstance(data, dict):
        c = data.get("nextCursor") or data.get("cursor")
        return str(c) if c else None
    return None
