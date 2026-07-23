"""Shared data types."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Post:
    """A single blog post discovered from a source."""

    source: str
    title: str
    link: str
    published: datetime | None = None
    # Short text pulled from the feed/search (used as a summarization fallback).
    excerpt: str = ""
    # Detailed AI summary, filled in later by summarize.py.
    summary: str = ""

    def key(self) -> str:
        """Stable identity for dedup — the canonical post URL."""
        return self.link.strip().rstrip("/")


@dataclass
class SourceResult:
    """Outcome of processing one source in a run."""

    source: str
    posts: list[Post] = field(default_factory=list)
    error: str | None = None
