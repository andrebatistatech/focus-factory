#!/usr/bin/env bash
# End to end test of factory.sh: real Docker and git, fake `claude` (no cost, no account).
# Works on a throwaway clone of the current commit.
# Usage: bash scripts/test_factory.sh
set -u
unset MSYS_NO_PATHCONV

root="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 2
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
failures=0
# Built at run time, so it is written in no file of the repository.
token="fake-token-$RANDOM$RANDOM$RANDOM"

check() { # description, command...
  description="$1"
  shift
  if "$@"; then echo "ok   $description"; else echo "FAIL $description"; failures=$((failures + 1)); fi
}

MSYS_NO_PATHCONV=1 docker build -q -t focus-factory-fake-agent - >/dev/null <<'DOCKERFILE' || exit 2
FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
COPY --chmod=755 <<'PY' /usr/local/bin/claude
#!/usr/local/bin/python
import json, os, sys
from pathlib import Path

prompt = sys.stdin.read()
assert os.environ["CLAUDE_CODE_OAUTH_TOKEN"], "no token"
assert not Path(".git").exists(), "the agent can see .git"


def write(path, text):
    Path(path).write_text(text, encoding="utf-8")


if "que **testa**" in prompt:
    write("tests/test_demo.py",
          "from focus_factory.demo import double\n\n\n"
          "def test_double():\n    assert double(2) == 4\n")
    answer = "testes escritos"
elif "\n# Críticas do revisor" in prompt:
    write("tests/test_demo_revisao.py",
          "from focus_factory.demo import double\n\n\n"
          "def test_zero():\n    assert double(0) == 0\n")
    answer = "a crítica não procede, ver o teste"
elif "que **implementa**" in prompt:
    write("src/focus_factory/demo.py", "def double(value):\n    return value * 2\n")
    answer = "implementado"
else:
    assert "+def double" in Path("diff.patch").read_text(encoding="utf-8")
    try:
        write("tarefa.md", "changed")
        answer = "1. o revisor conseguiu escrever"
    except OSError:
        answer = "1. zero não foi testado"
print(json.dumps({"is_error": False, "result": answer, "total_cost_usd": 0.01,
                  "usage": {"input_tokens": 1, "output_tokens": 1}}))
PY
DOCKERFILE

repo="$work/repo"
git clone -q --no-hardlinks "$root" "$repo" || exit 2
git init -q --bare "$work/remote.git"
git -C "$repo" remote set-url origin "$work/remote.git"
git -C "$repo" checkout -q -B main
git -C "$repo" config user.email test@example.test
git -C "$repo" config user.name test
mkdir -p "$repo/factory/tasks"
cat > "$repo/factory/tasks/demo.md" <<'TASK'
# Demo

## O que fazer
Uma função que dobra um número.

## Critérios de aceite
- double(2) == 4

## Arquivos que o código pode tocar
- src/focus_factory/demo.py

## Arquivos de teste
- tests/test_demo.py
TASK
git -C "$repo" add -A
git -C "$repo" commit -qm "test task"
main="$(git -C "$repo" rev-parse HEAD)"

factory() {
  (cd "$repo" && FACTORY_AGENT_IMAGE=focus-factory-fake-agent \
    bash scripts/factory.sh factory/tasks/demo.md > "$work/out" 2>&1 < /dev/null)
  status=$?
}

CLAUDE_CODE_OAUTH_TOKEN='' factory
check "CA-24 without a token it does not start" test "$status" -eq 2
check "CA-24 nothing was created" test ! -e "$repo/factory/runs"

export CLAUDE_CODE_OAUTH_TOKEN="$token"
factory
check "the run is approved" test "$status" -eq 0
[ "$status" -eq 0 ] || { cat "$work/out"; cat "$repo"/factory/runs/*/*.txt; }
branch="$(git -C "$repo" for-each-ref --format='%(refname:short)' 'refs/heads/factory/*')"
check "a factory branch exists" test -n "$branch"
check "one commit per step: tests, code, answer to the review" \
  test "$(git -C "$repo" rev-list --count "main..$branch" 2>/dev/null)" = 3
check "main did not move" test "$(git -C "$repo" rev-parse main)" = "$main"
check "CA-20 the reviewer could not write" grep -q "zero não foi testado" "$repo"/factory/runs/*/criticas.md
check "CA-23 one log line per call" test "$(cat "$repo"/factory/runs/*.jsonl | wc -l)" -eq 4
check "CA-24 the token is in no file" test -z "$(grep -rlF "$token" "$repo" "$work/out")"
check "CA-25 nothing was pushed" test -z "$(git -C "$work/remote.git" for-each-ref)"
check "the gate wrote its receipt" grep -q "# Recibo: APROVADO" "$repo"/factory/runs/*/clone/recibo/recibo.md

page="$repo/factory/runs/index.html"
check "the observer wrote the page" grep -q 'data-status="aprovada"' "$page"
# The page cannot be written when a directory holds its name.
rm -f "$page"
mkdir "$page"
factory
check "CA-34 a failing observer does not change the result" test "$status" -eq 0
check "CA-34 the failure is reported" grep -q "the observer failed" "$work/out"

echo "$failures failure(s)"
[ "$failures" -eq 0 ]
