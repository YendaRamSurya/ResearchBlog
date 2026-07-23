"""Discover recent posts for bot-blocked blogs (Meta AI, Uber) via OpenAI web search.

These sites reject scrapers, so instead of fetching them directly we ask the
Responses API (with the built-in web_search tool) to list their newest posts.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from . import config
from .config import Source
from .models import Post
from .openai_client import get_client

log = logging.getLogger(__name__)

_PROMPT = """Use web search to find blog posts published in the last {days} days on \
{name} ({url}).

Return ONLY a JSON array (no prose, no markdown fences). Each element:
{{"title": str, "url": str, "date": "YYYY-MM-DD" or null, "gist": str}}

- "url" must be the canonical direct link to the post.
- "gist" is 1-2 sentences on what the post is about.
- If you find nothing recent, return [].
- Do not invent posts; only include ones you actually found via search."""


def _parse_date(value) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        return None


def _extract_json_array(text: str) -> list[dict]:
    text = text.strip()
    # Tolerate accidental markdown fences.
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("[") : text.rfind("]") + 1]
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1:
        return []
    try:
        data = json.loads(text[start : end + 1])
        return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        log.warning("web_search returned unparseable JSON")
        return []


def fetch_via_websearch(source: Source) -> list[Post]:
    """Return recent posts for a bot-blocked source using the web_search tool."""
    client = get_client()
    prompt = _PROMPT.format(days=config.LOOKBACK_DAYS, name=source.name, url=source.url)
    resp = client.responses.create(
        model=config.WEBSEARCH_MODEL,
        tools=[{"type": "web_search"}],
        input=prompt,
    )
    items = _extract_json_array(resp.output_text or "")
    posts: list[Post] = []
    for item in items:
        link = (item.get("url") or "").strip()
        title = (item.get("title") or "").strip()
        if not link or not title:
            continue
        posts.append(
            Post(
                source=source.name,
                title=title,
                link=link,
                published=_parse_date(item.get("date")),
                excerpt=(item.get("gist") or "").strip(),
            )
        )
    log.info("web_search %s: %d posts", source.name, len(posts))
    return posts
