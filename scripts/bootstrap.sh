#!/usr/bin/env bash
# One-time environment bootstrap: git + uv + Python deps.
# Safe to re-run (idempotent).
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO"

echo "==> Ensuring git is installed"
if ! command -v git >/dev/null 2>&1; then
  if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update -qq && sudo apt-get install -y -qq git
  else
    echo "ERROR: git missing and apt-get unavailable. Install git manually." >&2
    exit 1
  fi
fi
git --version

echo "==> Ensuring uv is installed"
if ! command -v uv >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/uv" ]; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
export PATH="$HOME/.local/bin:$PATH"
uv --version

echo "==> Syncing Python environment from uv.lock"
uv sync

echo "==> Checking secrets"
[ -f .secrets/openai.pem ] || echo "WARNING: .secrets/openai.pem missing"
[ -f .secrets/email.env ] || echo "WARNING: .secrets/email.env missing"

echo "==> Done. Try:  uv run digest --test-email"
