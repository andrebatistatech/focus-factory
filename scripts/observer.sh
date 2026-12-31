#!/usr/bin/env bash
# Builds factory/runs/index.html (spec 004). It only reads the records; no network, no token.
# Usage: bash scripts/observer.sh [image]   (without an image it builds the test image)
set -u
# Git Bash on Windows: paths are converted for git.exe, and left alone for Docker.
unset MSYS_NO_PATHCONV

cd "$(git rev-parse --show-toplevel)" || exit 2
[ -d factory/runs ] || { echo "error: no factory runs yet" >&2; exit 2; }
image="${1:-}"
if [ -z "$image" ]; then
  MSYS_NO_PATHCONV=1 docker compose build -q test || exit 2
  image=focus-factory-test
fi
# What "accepted" means: the commit of the receipt is in main.
git rev-list main > factory/runs/main.txt 2>/dev/null || rm -f factory/runs/main.txt
runs="$(cd factory/runs && { pwd -W 2>/dev/null || pwd; })"
MSYS_NO_PATHCONV=1 docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$runs:/runs" "$image" python -m observer /runs </dev/null || exit 2
echo "page: $runs/index.html"
