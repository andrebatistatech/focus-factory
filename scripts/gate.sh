#!/usr/bin/env bash
# Gate of spec 002: check the committed version and write a receipt for it.
# Usage: bash scripts/gate.sh    (needs only git and Docker)
# Exit:  0 approved, 1 rejected, 2 could not run.
set -u

cd "$(git rev-parse --show-toplevel)" || exit 2

receipt=recibo/recibo.md
approved=docs/spec/aprovadas.txt
rm -f "$receipt"

if [ -n "$(git status --porcelain)" ]; then
  echo "error: there are uncommitted changes; a receipt is only valid for a commit" >&2
  git status --short >&2
  exit 2
fi

verdict=APROVADO
rows=""
details=""

record() { # name, command shown, status, output
  local result=passou
  if [ "$3" -ne 0 ]; then
    result=falhou
    verdict=REPROVADO
    details+=$'\n'"### $1"$'\n\n```\n'"$(printf '%s\n' "$4" | tail -n 30)"$'\n```\n'
  fi
  local summary
  summary="$(printf '%s\n' "$4" | grep -v '^[[:space:]]*$' | tail -n 1 | tr '|' '/')"
  rows+="| $1 | $result | \`$2\` | $summary |"$'\n'
  echo "$1: $result"
  [ "$3" -eq 0 ] || printf '%s\n' "$4" | tail -n 30
}

run() { # name, command...
  local name="$1" output status
  shift
  output="$("$@" 2>&1 < /dev/null)"
  status=$?
  # CA-36: the code under test can end the process with success before any test runs.
  if [ "$name" = testes ] && [ "$status" -eq 0 ] && ! tests_passed "$output"; then
    status=1
    output+=$'\n'"no test passed: the last line is not the summary of pytest"
  fi
  record "$name" "$*" "$status" "$output"
}

tests_passed() { # output of pytest
  printf '%s\n' "$1" | grep -v '^[[:space:]]*$' | tail -n 1 | grep -Eq '(^|[ =])[1-9][0-9]* passed'
}

check_specs() {
  local problems=0 file hash path
  for file in docs/spec/*.md; do
    hash="$(git hash-object "$file")"
    if ! grep -qxF "$hash  $file" "$approved"; then
      echo "$file is not the approved version"
      problems=1
    fi
  done
  while read -r hash path; do
    if [ -n "$path" ] && [ ! -f "$path" ]; then
      echo "$path is approved but missing"
      problems=1
    fi
  done < "$approved"
  [ "$problems" -eq 0 ] && echo "all specs match the approved versions"
  return "$problems"
}

run specs check_specs
run lint docker compose run --rm --build test ruff check --no-cache src tests factory observer
run testes docker compose run --rm --build test
image="$(docker image inspect --format '{{.Id}}' focus-factory-test 2>/dev/null || echo desconhecida)"

mkdir -p recibo
{
  echo "# Recibo: $verdict"
  echo
  echo "- commit: \`$(git rev-parse HEAD)\`"
  echo "- tree: \`$(git rev-parse 'HEAD^{tree}')\`"
  echo "- imagem dos testes: \`$image\`"
  echo
  echo "| Checagem | Resultado | Comando | Última linha |"
  echo "|---|---|---|---|"
  printf '%s' "$rows"
  echo
  echo "## Specs seguidas"
  echo
  for file in docs/spec/*.md; do
    echo "- \`$file\` \`$(git hash-object "$file")\`"
  done
  printf '%s' "$details"
  echo
  echo "Vale somente para o commit acima. Gerado por \`scripts/gate.sh\`."
} > "$receipt"

echo "$verdict: $receipt"
[ "$verdict" = APROVADO ]
