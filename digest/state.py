"""Persistent dedup state: which post URLs we've already emailed."""
from __future__ import annotations

import json
import logging

from . import config

log = logging.getLogger(__name__)


def load_seen() -> set[str]:
    if not config.STATE_FILE.exists():
        return set()
    try:
        data = json.loads(config.STATE_FILE.read_text(encoding="utf-8"))
        return set(data.get("seen", []))
    except (json.JSONDecodeError, OSError) as exc:
        log.warning("could not read state (%s); starting fresh", exc)
        return set()


def save_seen(seen: set[str]) -> None:
    config.STATE_DIR.mkdir(parents=True, exist_ok=True)
    payload = {"seen": sorted(seen)}
    config.STATE_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    log.info("state saved: %d seen URLs", len(seen))
