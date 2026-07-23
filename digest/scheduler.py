"""Daily loop scheduler for `--loop` (run under tmux).

Runs one digest cycle, then sleeps until the next RUN_HOUR and repeats. Designed
to sit inside a detached tmux session so it survives SSH disconnects.
"""
from __future__ import annotations

import logging
import signal
import time
from datetime import datetime, timedelta

from . import config

log = logging.getLogger(__name__)

_stop = False


def _handle_signal(signum, _frame):
    global _stop
    _stop = True
    log.info("received signal %s; will stop after current cycle", signum)


def _seconds_until_next_run(now: datetime) -> float:
    target = now.replace(hour=config.RUN_HOUR, minute=0, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return (target - now).total_seconds()


def run_loop(cycle) -> None:
    """Run `cycle()` now, then once per day at RUN_HOUR until interrupted."""
    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)

    log.info("scheduler started; daily run hour = %02d:00 local", config.RUN_HOUR)
    while not _stop:
        try:
            cycle()
        except Exception:  # noqa: BLE001 - a bad cycle must not kill the loop
            log.exception("digest cycle failed; will retry next scheduled run")

        if _stop:
            break

        sleep_s = _seconds_until_next_run(datetime.now())
        wake = datetime.now() + timedelta(seconds=sleep_s)
        log.info("sleeping %.0fs; next run at %s", sleep_s, wake.strftime("%Y-%m-%d %H:%M"))
        # Sleep in short chunks so signals interrupt promptly.
        end = time.monotonic() + sleep_s
        while not _stop and time.monotonic() < end:
            time.sleep(min(30.0, end - time.monotonic()))

    log.info("scheduler stopped")
