#!/usr/bin/env bash
# Measures a public API (spec 005, step 1). No AI and no token.
# Usage: bash scripts/profile.sh <name> <url>
set -u
unset MSYS_NO_PATHCONV

cd "$(git rev-parse --show-toplevel)" || exit 2
[ $# -eq 2 ] || { echo "usage: bash scripts/profile.sh <name> <url>" >&2; exit 2; }
MSYS_NO_PATHCONV=1 docker compose build -q test || exit 2
mkdir -p planos tests/fixtures/fontes
hostpath() { (cd "$1" && { pwd -W 2>/dev/null || pwd; }); }
MSYS_NO_PATHCONV=1 docker run --rm --user "$(id -u):$(id -g)" \
  -v "$(hostpath planos):/out/planos" -v "$(hostpath tests/fixtures/fontes):/out/fixtures" \
  focus-factory-test python -m factory.profile "$1" "$2" /out </dev/null || exit 1
echo "profile: planos/$1/perfil.json"
echo "sample:  tests/fixtures/fontes/$1/amostra.json (read it before committing: the repo is public)"
