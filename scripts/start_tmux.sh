#!/usr/bin/env bash
# Launch the daily digest loop inside a detached tmux session named "digest".
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SESSION="digest"
UV="$HOME/.local/bin/uv"
command -v uv >/dev/null 2>&1 && UV="$(command -v uv)"

if tmux has-session -t "$SESSION" 2>/dev/null; then
  echo "tmux session '$SESSION' already running. Attach with: tmux attach -t $SESSION"
  exit 0
fi

tmux new-session -d -s "$SESSION" "cd '$REPO' && '$UV' run digest --loop"
echo "Started tmux session '$SESSION'."
echo "  attach: tmux attach -t $SESSION"
echo "  stop:   tmux kill-session -t $SESSION"
echo "  logs:   tail -f '$REPO/logs/digest.log'"
