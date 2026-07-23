"""Static configuration: blog sources, reader persona, models, and run settings.

Everything a user might reasonably want to tweak lives here so the rest of the
package can stay generic.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# --- Paths -----------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
SECRETS_DIR = ROOT / ".secrets"
STATE_DIR = ROOT / "state"
LOGS_DIR = ROOT / "logs"
STATE_FILE = STATE_DIR / "seen.json"
LOG_FILE = LOGS_DIR / "digest.log"


# --- Sources ---------------------------------------------------------------
@dataclass(frozen=True)
class Source:
    name: str
    strategy: str  # "rss" or "websearch"
    url: str
    # For rss: only keep entries whose link contains this substring (optional).
    link_must_contain: str | None = None


SOURCES: list[Source] = [
    Source("Google Research", "rss", "https://research.google/blog/rss/"),
    Source("Amazon Science", "rss", "https://www.amazon.science/index.rss"),
    Source("Microsoft Research", "rss", "https://www.microsoft.com/en-us/research/feed/"),
    Source("Netflix Tech Blog", "rss", "https://netflixtechblog.com/feed"),
    Source("OpenAI", "rss", "https://openai.com/news/rss.xml"),
    Source("Databricks", "rss", "https://www.databricks.com/feed", link_must_contain="/blog/"),
    # These two actively block bots and expose no usable RSS -> use OpenAI web search.
    Source("Meta AI", "websearch", "https://ai.meta.com/blog/"),
    Source("Uber Engineering", "websearch", "https://www.uber.com/blog/engineering/"),
]


# --- Reader persona (drives the tone/relevance of every summary) -----------
PERSONA = (
    "The reader is a data scientist with ~3 years of professional experience in "
    "time-series modeling who is actively growing into computer vision and image "
    "understanding. Tailor every summary to this person: surface why a post matters "
    "for CV/imaging or time-series work, call out concrete techniques, datasets, "
    "architectures, benchmarks, or tooling they could actually use, and keep a "
    "practical, no-hype tone."
)


# --- Models ----------------------------------------------------------------
SUMMARY_MODEL = os.environ.get("SUMMARY_MODEL", "gpt-5.5")
WEBSEARCH_MODEL = os.environ.get("WEBSEARCH_MODEL", "gpt-5.5")


# --- Run settings ----------------------------------------------------------
# Look-back window for "new" posts (safety net for the first run / missed days).
LOOKBACK_DAYS = int(os.environ.get("LOOKBACK_DAYS", "3"))
# Cap posts summarized per source per run (protects token budget). 0 = unlimited.
MAX_POSTS_PER_SOURCE = int(os.environ.get("MAX_POSTS_PER_SOURCE", "5"))
# Hour of day (local, 24h) at which the --loop scheduler fires each day.
RUN_HOUR = int(os.environ.get("RUN_HOUR", "8"))
# Send an email even when there are no new posts?
SEND_WHEN_EMPTY = os.environ.get("SEND_WHEN_EMPTY", "false").lower() == "true"

# HTTP fetching
HTTP_TIMEOUT = int(os.environ.get("HTTP_TIMEOUT", "20"))
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0 Safari/537.36"
)
