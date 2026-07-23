"""CLI entry point: fetch -> dedup -> summarize -> render -> email -> save state."""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime, timedelta, timezone

from . import config, feeds, render, scheduler, state, websearch
from .config import Source
from .mailer import send_email
from .models import Post, SourceResult
from .secrets import load_email_config

log = logging.getLogger("digest")


def _setup_logging() -> None:
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(config.LOG_FILE, encoding="utf-8"),
        ],
    )


def _is_recent(post: Post, cutoff: datetime) -> bool:
    # Keep undated posts (web-search results); rely on dedup to avoid repeats.
    return post.published is None or post.published >= cutoff


def _fetch_source(source: Source) -> list[Post]:
    if source.strategy == "rss":
        return feeds.fetch_rss(source)
    if source.strategy == "websearch":
        return websearch.fetch_via_websearch(source)
    raise ValueError(f"unknown strategy {source.strategy!r} for {source.name}")


def collect(seen: set[str], limit: int | None) -> tuple[list[SourceResult], list[SourceResult]]:
    """Return (results_with_new_posts, failures). Summarizes each new post."""
    from . import summarize  # local import: avoids OpenAI client init for --test-email

    cutoff = datetime.now(timezone.utc) - timedelta(days=config.LOOKBACK_DAYS)
    per_source_cap = limit if limit is not None else (config.MAX_POSTS_PER_SOURCE or None)

    results: list[SourceResult] = []
    failures: list[SourceResult] = []

    for source in config.SOURCES:
        try:
            posts = _fetch_source(source)
        except Exception as exc:  # noqa: BLE001 - one bad source never aborts the run
            log.warning("source %s failed: %s", source.name, exc)
            failures.append(SourceResult(source=source.name, error=str(exc)))
            continue

        # New = not seen before AND recent enough.
        new = [p for p in posts if p.key() not in seen and _is_recent(p, cutoff)]
        # Newest first when we have dates.
        new.sort(key=lambda p: p.published or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
        if per_source_cap:
            new = new[:per_source_cap]

        for post in new:
            log.info("summarizing [%s] %s", source.name, post.title)
            post.summary = summarize.summarize_post(post)

        results.append(SourceResult(source=source.name, posts=new))

    return results, failures


def run_once(dry_run: bool = False, limit: int | None = None) -> int:
    """Execute one digest cycle. Returns the number of new posts."""
    email_cfg = load_email_config()
    seen = state.load_seen()

    results, failures = collect(seen, limit)
    total = sum(len(r.posts) for r in results)
    date_str = datetime.now().strftime("%Y-%m-%d")

    subject = render.build_subject(total, date_str)
    html = render.render_html(results, failures, config.SUMMARY_MODEL)
    text = render.render_text(results, failures)

    if dry_run:
        log.info("DRY RUN — %d new posts; email NOT sent, state NOT updated", total)
        print("\n" + "=" * 70)
        print("SUBJECT:", subject)
        print("=" * 70)
        print(text)
        return total

    if total == 0 and not config.SEND_WHEN_EMPTY:
        log.info("no new posts; skipping email (SEND_WHEN_EMPTY=false)")
        return 0

    send_email(email_cfg, subject, html, text)

    # Only mark seen after a successful send.
    for result in results:
        for post in result.posts:
            seen.add(post.key())
    state.save_seen(seen)
    return total


def send_test_email() -> None:
    cfg = load_email_config()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    send_email(
        cfg,
        subject="Research Blog Digest — test email",
        html_body=f"<p>✅ SMTP is working. Sent at {now}.</p>",
        text_body=f"SMTP is working. Sent at {now}.",
    )
    print(f"Test email sent to {cfg.recipient}.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="digest", description="Daily research-blog digest.")
    parser.add_argument("--dry-run", action="store_true", help="Print the digest instead of emailing; don't update state.")
    parser.add_argument("--test-email", action="store_true", help="Send a hello email to verify SMTP, then exit.")
    parser.add_argument("--limit", type=int, default=None, help="Cap new posts summarized per source.")
    parser.add_argument("--loop", action="store_true", help="Run forever: digest now, then daily at RUN_HOUR.")
    args = parser.parse_args(argv)

    _setup_logging()

    if args.test_email:
        send_test_email()
        return 0

    if args.loop:
        scheduler.run_loop(lambda: run_once(dry_run=False, limit=args.limit))
        return 0

    run_once(dry_run=args.dry_run, limit=args.limit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
