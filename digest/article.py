"""Best-effort full-article text extraction for richer summaries.

If a page blocks us or parsing fails, callers fall back to the feed excerpt.
"""
from __future__ import annotations

import logging

import requests
from bs4 import BeautifulSoup

from . import config

log = logging.getLogger(__name__)

# Roughly bound how much text we feed the model (chars, not tokens).
MAX_CHARS = 12000


def fetch_article_text(url: str) -> str:
    """Return cleaned main text of an article, or '' if it can't be fetched."""
    try:
        resp = requests.get(
            url,
            headers={"User-Agent": config.USER_AGENT},
            timeout=config.HTTP_TIMEOUT,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        log.info("article fetch failed for %s: %s", url, exc)
        return ""

    soup = BeautifulSoup(resp.text, "lxml")
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form", "noscript"]):
        tag.decompose()

    # Prefer <article>, then <main>, else whole body.
    container = soup.find("article") or soup.find("main") or soup.body or soup
    text = container.get_text(separator="\n", strip=True)
    # Collapse blank lines.
    lines = [ln for ln in (l.strip() for l in text.splitlines()) if ln]
    cleaned = "\n".join(lines)
    return cleaned[:MAX_CHARS]
