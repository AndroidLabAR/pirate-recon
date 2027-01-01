"""Catalog of the free social endpoints (provider sft on Monid) and their inputs.

Every call is POST https://api.monid.ai/v1/run with JSON:

    {"provider": "sft", "endpoint": "/free/tiktok/search", "maxCost": 0,
     "input": {"body": {"query": "...", "limit": 20}}}

"verified" lists input names seen in Monid's own pages or official skill examples.
"assumed" lists names inferred by analogy; override any of them with
PIRATE_PARAM_MAP (see README) and inspect raw traffic with DEBUG=1.
"""
from __future__ import annotations

import json
import os

PROVIDER = "sft"
API_URL = "https://api.monid.ai/v1/run"
RUNS_URL = "https://api.monid.ai/v1/runs/"

PLATFORMS = ("tiktok", "reddit", "youtube")

ACTIONS = {
    "search": {
        "tiktok": "/free/tiktok/search",
        "reddit": "/free/reddit/search",
        "youtube": "/free/youtube/search",
    },
    "profile": {
        "tiktok": "/free/tiktok/profile",
        "reddit": "/free/reddit/user",
        "youtube": "/free/youtube/channel",
    },
    "posts": {
        "tiktok": "/free/tiktok/videos",
        "reddit": "/free/reddit/subreddit-posts",
        "youtube": "/free/youtube/channel-videos",
    },
    "post": {
        "tiktok": "/free/tiktok/video",
        "reddit": "/free/reddit/post",
        "youtube": "/free/youtube/video",
    },
    "comments": {
        "tiktok": "/free/tiktok/comments",
        "reddit": "/free/reddit/comments",
        "youtube": "/free/youtube/comments",
    },
    "transcript": {
        "tiktok": "/free/tiktok/transcript",
        "youtube": "/free/youtube/transcript",
    },
}

ENDPOINTS: dict[str, dict] = {
    "/free/tiktok/search": {
        "platform": "tiktok", "action": "search", "category": "search",
        "params": {"query": "query", "limit": "limit", "posted_within": "postedWithin", "sort": "sortBy"},
        "verified": ["query", "limit", "postedWithin", "sortBy"], "assumed": [],
        "max_limit": 20,
        "sorts": {"relevance": "relevance", "likes": "most-liked", "views": "most-liked",
                  "new": "date-posted", "date": "date-posted"},
        "returns": "videos[]: id, url, author{handle}, text, likes, comments, shares, views, durationSeconds, postedAt",
    },
    "/free/tiktok/profile": {
        "platform": "tiktok", "action": "profile", "category": "lookup",
        "params": {"handle": "handle"},
        "verified": ["handle"], "assumed": [],
        "returns": "handle, displayName, bio, followers, following, posts, likes, verified, private, url",
    },
    "/free/tiktok/videos": {
        "platform": "tiktok", "action": "posts", "category": "lookup",
        "params": {"handle": "handle", "limit": "limit", "cursor": "cursor"},
        "verified": ["handle", "limit"], "assumed": ["cursor"],
        "max_limit": 10,
        "returns": "videos[] newest first (pinned first): id, url, author, text, likes, comments, shares, views, postedAt; nextCursor",
    },
    "/free/tiktok/video": {
        "platform": "tiktok", "action": "post", "category": "lookup",
        "params": {"video": "video"},
        "verified": [], "assumed": ["video"],
        "returns": "id, url, author, text, hashtags, likes, comments, shares, views, durationSeconds, postedAt",
    },
    "/free/tiktok/comments": {
        "platform": "tiktok", "action": "comments", "category": "comments",
        "params": {"video": "video", "limit": "limit"},
        "verified": [], "assumed": ["video", "limit"],
        "max_limit": 20,
        "returns": "comments[] top-level (max 20): id, author, text, likes, replies, postedAt",
    },
    "/free/tiktok/transcript": {
        "platform": "tiktok", "action": "transcript", "category": "transcript",
        "params": {"video": "video"},
        "verified": ["video"], "assumed": [],
        "returns": "videoId, text, segments[] (startMs, durationMs, text)",
    },
    "/free/reddit/search": {
        "platform": "reddit", "action": "search", "category": "search",
        "params": {"query": "query", "limit": "limit", "posted_within": "postedWithin", "sort": "sort"},
        "verified": ["query", "limit", "postedWithin"], "assumed": ["sort"],
        "max_limit": 25,
        "sorts": {"relevance": "relevance", "new": "new", "top": "top", "views": "top",
                  "likes": "top", "comments": "comments"},
        "returns": "posts[] (max 25): id, url, title, subreddit, author, text, likes(score), comments, postedAt",
    },
    "/free/reddit/subreddit-posts": {
        "platform": "reddit", "action": "posts", "category": "lookup",
        "params": {"subreddit": "subreddit", "limit": "limit", "sort": "sort", "posted_within": "postedWithin"},
        "verified": [], "assumed": ["subreddit", "limit", "sort", "postedWithin"],
        "max_limit": 25,
        "sorts": {"hot": "hot", "new": "new", "top": "top", "views": "top", "likes": "top"},
        "returns": "posts[] (max 25): id, url, title, subreddit, author, text, likes, comments, postedAt",
    },
    "/free/reddit/post": {
        "platform": "reddit", "action": "post", "category": "lookup",
        "params": {"post": "post"},
        "verified": [], "assumed": ["post"],
        "returns": "id, url, title, subreddit, author, text, likes, upvoteRatio, comments, postedAt",
    },
    "/free/reddit/comments": {
        "platform": "reddit", "action": "comments", "category": "comments",
        "params": {"post": "post", "limit": "limit", "cursor": "cursor"},
        "verified": ["post", "limit"], "assumed": ["cursor"],
        "max_limit": 25,
        "returns": "comments[] thread order (max 25): id, author, text, likes, replies, postedAt, parentId, depth; nextCursor",
    },
    "/free/reddit/user": {
        "platform": "reddit", "action": "profile", "category": "lookup",
        "params": {"handle": "username"},
        "verified": [], "assumed": ["username"],
        "returns": "handle, displayName, bio, postKarma, commentKarma, posts, verified, url, joinedAt",
    },
    "/free/youtube/search": {
        "platform": "youtube", "action": "search", "category": "search",
        "params": {"query": "query", "limit": "limit"},
        "verified": ["query", "limit"], "assumed": [],
        "max_limit": 10,
        "returns": "videos[] (max 10, relevance): id, url, title, channel{id,name,handle}, views, durationSeconds, postedAt",
    },
    "/free/youtube/video": {
        "platform": "youtube", "action": "post", "category": "lookup",
        "params": {"video": "video"},
        "verified": [], "assumed": ["video"],
        "returns": "id, url, title, text, channel{id,name,handle}, views, likes, comments, durationSeconds, postedAt",
    },
    "/free/youtube/transcript": {
        "platform": "youtube", "action": "transcript", "category": "transcript",
        "params": {"video": "video", "language": "language"},
        "verified": ["video"], "assumed": ["language"],
        "returns": "videoId, language, text, segments[] (startMs, durationMs, text)",
    },
    "/free/youtube/comments": {
        "platform": "youtube", "action": "comments", "category": "comments",
        "params": {"video": "video", "limit": "limit"},
        "verified": ["video", "limit"], "assumed": [],
        "max_limit": 20,
        "returns": "comments[] top-level (max 20): id, author, text, likes, replies, postedAt",
    },
    "/free/youtube/channel": {
        "platform": "youtube", "action": "profile", "category": "lookup",
        "params": {"handle": "channel"},
        "verified": ["channel"], "assumed": [],
        "returns": "handle, displayName, bio, followers(subscribers), posts(videos), verified, url, channelId",
    },
    "/free/youtube/channel-videos": {
        "platform": "youtube", "action": "posts", "category": "lookup",
        "params": {"handle": "channel", "limit": "limit"},
        "verified": ["channel", "limit"], "assumed": [],
        "max_limit": 10,
        "returns": "videos[] most recent (max 10): id, url, title, text, views, likes, durationSeconds, postedAt",
    },
}


def endpoint_for(action: str, platform: str) -> str:
    try:
        return ACTIONS[action][platform]
    except KeyError:
        raise KeyError(platform + " has no '" + action + "' endpoint") from None


def param_overrides() -> dict:
    """PIRATE_PARAM_MAP='{"/free/reddit/user": {"handle": "user"}}' renames wire params."""
    raw = os.environ.get("PIRATE_PARAM_MAP", "").strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except ValueError:
        return {}


def build_body(endpoint: str, logical: dict, extra: dict | None = None) -> dict:
    """Translate logical params (query, handle, video, post, ...) to wire names."""
    spec = ENDPOINTS[endpoint]
    names = dict(spec["params"])
    names.update(param_overrides().get(endpoint, {}))
    body: dict = {}
    for key, value in logical.items():
        if value is None or value == "":
            continue
        if key == "limit" and spec.get("max_limit"):
            value = max(1, min(int(value), int(spec["max_limit"])))
        if key == "sort" and spec.get("sorts"):
            value = spec["sorts"].get(str(value), str(value))
        body[names.get(key, key)] = value
    if extra:
        body.update(extra)
    return body


def posted_within(platform: str, days: int | None) -> str | None:
    if not days or days <= 0:
        return None
    if platform == "tiktok":
        if days <= 1:
            return "last-24-hours"
        if days <= 7:
            return "this-week"
        if days <= 31:
            return "this-month"
        if days <= 93:
            return "last-3-months"
        return "last-6-months"
    if platform == "reddit":
        if days <= 7:
            return "this-week"
        if days <= 31:
            return "this-month"
        return "this-year"
    return None
