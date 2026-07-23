"""Generate detailed, persona-tailored summaries with gpt-5.5."""
from __future__ import annotations

import logging

from . import article, config
from .models import Post
from .openai_client import get_client

log = logging.getLogger(__name__)

_SYSTEM = (
    "You are a sharp technical analyst writing a personalized research digest.\n\n"
    f"{config.PERSONA}\n\n"
    "For the given blog post, write a detailed summary (roughly 120-180 words) that:\n"
    "1. Explains what the post is about and its key technical contribution.\n"
    "2. Explicitly connects it to the reader's interests (computer vision / imaging "
    "and/or time-series) when relevant.\n"
    "3. Ends with a short 'Why it matters to you' takeaway.\n"
    "Be concrete and specific. If the source text is thin, summarize what is available "
    "without inventing details. Output plain prose (no markdown headers)."
)


def _user_content(post: Post) -> str:
    body = article.fetch_article_text(post.link) if post.link else ""
    if not body:
        body = post.excerpt or "(no article text available)"
    return (
        f"Blog: {post.source}\n"
        f"Title: {post.title}\n"
        f"URL: {post.link}\n\n"
        f"Source text:\n{body}"
    )


def summarize_post(post: Post) -> str:
    """Return a detailed summary string for one post (never raises; logs on error)."""
    try:
        client = get_client()
        resp = client.responses.create(
            model=config.SUMMARY_MODEL,
            instructions=_SYSTEM,
            input=_user_content(post),
        )
        return (resp.output_text or "").strip()
    except Exception as exc:  # noqa: BLE001 - summarization must never abort the run
        log.warning("summarization failed for %s: %s", post.link, exc)
        return post.excerpt or "(summary unavailable)"
