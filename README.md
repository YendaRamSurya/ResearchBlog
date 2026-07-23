# Research Blog Digest

A daily job that checks eight research/engineering blogs, summarizes any **new**
posts with **OpenAI `gpt-5.5`** — tailored to a data scientist working in
**computer vision / imaging with a time-series background** — and emails the digest
to your Gmail. Runs as a persistent daily loop inside **tmux**.

## Blogs covered

| Blog | How it's fetched |
|---|---|
| Google Research, Amazon Science, Microsoft Research, Netflix Tech, OpenAI, Databricks | RSS |
| Meta AI, Uber Engineering | OpenAI **web search** (their sites block scrapers) |

## Setup

```bash
bash scripts/bootstrap.sh      # installs git + uv, syncs deps from uv.lock
```

Secrets live in `.secrets/` (git-ignored — never committed):

- `.secrets/openai.pem` — your OpenAI API key (single line).
- `.secrets/email.env` — Gmail SMTP credentials:
  ```
  EMAIL_ADDRESS=you@gmail.com
  EMAIL_PASSWORD=<16-char Gmail App Password>
  EMAIL_SMTP_HOST=smtp.gmail.com
  EMAIL_SMTP_PORT=587
  EMAIL_HOME_ADDRESS=you@gmail.com   # recipient
  ```

## Usage

```bash
uv run digest --test-email        # verify SMTP: sends a hello email
uv run digest --dry-run           # print the digest, don't send or save state
uv run digest --dry-run --limit 1 # same, at most 1 post per blog (fast/cheap)
uv run digest                     # real run: emails new posts, records them
uv run digest --loop              # run now, then daily at RUN_HOUR forever
```

Only **new** posts are emailed. Seen post URLs are tracked in `state/seen.json`,
so re-running won't repeat anything. Logs go to `logs/digest.log`.

## Scheduling (tmux daily loop)

```bash
bash scripts/start_tmux.sh        # launch `uv run digest --loop` detached
tmux attach -t digest             # watch it
tmux kill-session -t digest       # stop it
```

The loop runs a digest immediately, then once per day at `RUN_HOUR` (default 08:00
local). It survives SSH disconnects.

To relaunch automatically after an instance reboot, add a crontab line:

```
@reboot /home/ubuntu/projects/research_blog/scripts/start_tmux.sh
```

## Configuration

Everything tunable is in [`digest/config.py`](digest/config.py): the source list,
the reader `PERSONA`, model ids (`SUMMARY_MODEL`, `WEBSEARCH_MODEL`), `RUN_HOUR`,
`LOOKBACK_DAYS`, `MAX_POSTS_PER_SOURCE`, and `SEND_WHEN_EMPTY`. Several can also be
overridden via environment variables of the same name.

## Security note

`.secrets/` is git-ignored and must stay that way. If the Gmail App Password or
OpenAI key is ever exposed (e.g. pasted into a chat/log), rotate it:

- Gmail App Password: <https://myaccount.google.com/apppasswords>
- OpenAI key: <https://platform.openai.com/api-keys>

## Layout

```
digest/          package (config, secrets, feeds, article, websearch,
                 summarize, state, render, mailer, scheduler, main)
scripts/         bootstrap.sh, start_tmux.sh
state/, logs/    runtime data (git-ignored)
```
