"""Fetch and parse RSS/Atom feeds into normalized Post objects."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from time import mktime

import feedparser
import requests

from . import config
from .config import Source
from .models import Post

log = logging.getLogger(__name__)


def _fetch_bytes(url: str) -> bytes:
    """Fetch a feed with a browser User-Agent (some hosts 403 the default UA)."""
    resp = requests.get(
        url,
        headers={"User-Agent": config.USER_AGENT, "Accept": "application/rss+xml, application/xml, text/xml, */*"},
        timeout=config.HTTP_TIMEOUT,
    )
    resp.raise_for_status()
    return resp.content


def _entry_datetime(entry) -> datetime | None:
    for attr in ("published_parsed", "updated_parsed"):
        struct = getattr(entry, attr, None)
        if struct:
            return datetime.fromtimestamp(mktime(struct), tz=timezone.utc)
    return None


def _entry_excerpt(entry) -> str:
    # Prefer summary; fall back to first content block. feedparser strips most,
    # but content can be HTML — article.py / summarizer handle that downstream.
    text = getattr(entry, "summary", "") or ""
    if not text and getattr(entry, "content", None):
        text = entry.content[0].get("value", "")
    return text.strip()


def fetch_rss(source: Source) -> list[Post]:
    """Return all entries from an RSS/Atom source (unfiltered by date/seen)."""
    raw = _fetch_bytes(source.url)
    parsed = feedparser.parse(raw)
    posts: list[Post] = []
    for entry in parsed.entries:
        link = getattr(entry, "link", "") or ""
        title = (getattr(entry, "title", "") or "").strip()
        if not link or not title:
            continue
        if source.link_must_contain and source.link_must_contain not in link:
            continue
        posts.append(
            Post(
                source=source.name,
                title=title,
                link=link,
                published=_entry_datetime(entry),
                excerpt=_entry_excerpt(entry),
            )
        )
    log.info("RSS %s: %d entries", source.name, len(posts))
    return posts
