#!/bin/sh
# Plain git hook, no framework needed. Install from the repo root:
#   cp <path-to>/git-pre-commit.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
# Blocks a commit that raises any ratchet count. Uses python3, falling back to python.
cd "$(git rev-parse --show-toplevel)" || exit 1
[ -f .guardrails.json ] || exit 0
PY=$(command -v python3 || command -v python) || { echo "guardrails: python not found" >&2; exit 1; }
exec "$PY" .guardrails/scripts/violation_ratchet.py --config .guardrails.json
