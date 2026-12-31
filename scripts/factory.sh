#!/usr/bin/env bash
# The agent factory of spec 003. This script only runs Docker and git; what happens next is
# decided by factory/machine.py. It never pushes.
# Usage: CLAUDE_CODE_OAUTH_TOKEN=... bash scripts/factory.sh factory/tasks/<name>.md
# Exit:  0 gate approved, 1 the factory stopped or the gate rejected, 2 could not run.
set -u
# Git Bash on Windows: paths are converted for git.exe, and left alone for Docker (see dock).
unset MSYS_NO_PATHCONV

die() { echo "error: $*" >&2; exit 2; }
dock() { MSYS_NO_PATHCONV=1 docker "$@"; }
# The path as Docker understands it (C:/... on Windows).
hostpath() { (cd "$1" && { pwd -W 2>/dev/null || pwd; }); }

cd "$(git rev-parse --show-toplevel)" || die "not a git repository"
task="${1:-}"
[ -f "$task" ] || die "usage: bash scripts/factory.sh factory/tasks/<name>.md"
[ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] ||
  die "CLAUDE_CODE_OAUTH_TOKEN is not set; create one with: claude setup-token"
export CLAUDE_CODE_OAUTH_TOKEN
[ "$(git branch --show-current)" = main ] || die "run from the main branch"
[ -z "$(git status --porcelain)" ] || die "there are uncommitted changes"
git ls-files --error-unmatch "$task" >/dev/null 2>&1 || die "$task is not committed"

id="$(basename "$task" .md)-$(date +%Y%m%d-%H%M%S)"
run="factory/runs/$id"
branch="factory/$id"
mkdir -p "$run"
git clone -q --no-hardlinks . "$run/clone" || die "could not clone"
git -C "$run/clone" checkout -q -b "$branch"
git -C "$run/clone" config user.name "$(git config user.name || echo focus-factory)"
git -C "$run/clone" config user.email "$(git config user.email || echo factory@localhost)"
base="$(git -C "$run/clone" rev-parse HEAD)"

echo "building images"
dock compose build -q test || die "could not build the test image"
# The orchestrator and the checks use main's image; the gate later rebuilds focus-factory-test.
dock tag focus-factory-test focus-factory-orchestrator
agent_image="${FACTORY_AGENT_IMAGE:-}"
if [ -z "$agent_image" ]; then
  agent_image=focus-factory-agent
  dock build -q -t "$agent_image" - < factory/agent.Dockerfile || die "could not build the agent image"
fi

user="$(id -u):$(id -g)"
runs="$(hostpath factory/runs)"
here="$runs/$id"
trap 'dock rm -f "ff-$id" >/dev/null 2>&1' EXIT

# The trusted side: no network. It gets the token only to look for it in what agents wrote.
py() {
  dock run --rm --network none --user "$user" -e CLAUDE_CODE_OAUTH_TOKEN \
    -v "$runs:/runs" focus-factory-orchestrator python -m factory /runs "$id" "$@" </dev/null
}

# Code written by agents runs here: no network, no token, read-only.
checked_run() {
  MSYS_NO_PATHCONV=1 timeout 600 docker run --rm --name "ff-$id" --network none \
    -v "$here/clone/src:/app/src:ro" -v "$here/clone/tests:/app/tests:ro" \
    focus-factory-orchestrator "$@" </dev/null
}

agent() { # role model budget mode
  local tools="Read,Glob,Grep,Edit,Write" mount="$here/sandbox:/work"
  if [ "$4" = ro ]; then
    tools="Read,Glob,Grep"
    mount="$mount:ro"
  fi
  echo "$1: calling $2 (up to US\$ $3)"
  MSYS_NO_PATHCONV=1 timeout 900 docker run --rm -i --name "ff-$id" --user "$user" \
    -e CLAUDE_CODE_OAUTH_TOKEN -e HOME=/tmp/home -v "$mount" -w /work "$agent_image" \
    claude -p --restricted --strict-mcp-config --disable-slash-commands \
    --tools "$tools" --permission-mode acceptEdits --permission-prompts none \
    --no-session-persistence --model "$2" --max-budget-usd "$3" --output-format json \
    < "$run/prompt.txt" > "$run/out.json" 2> "$run/agent.log"
  local rc=$?
  dock rm -f "ff-$id" >/dev/null 2>&1
  py agent-done "$rc"
}

py start "$task" || die "the task was refused"

# The page of spec 004. It only reads; if it fails, the run goes on.
observe() {
  bash scripts/observer.sh focus-factory-orchestrator >/dev/null 2>&1 </dev/null ||
    echo "warning: the observer failed; the run goes on" >&2
}
echo "watch:    factory/runs/index.html"

while :; do
  action="$(py next)" || die "the orchestrator failed"
  observe
  read -r kind rest <<< "$action"
  case "$kind" in
    agent)
      read -r role model budget mode <<< "$rest"
      agent "$role" "$model" "$budget" "$mode" || die "the orchestrator failed"
      ;;
    check)
      echo "checking: lint and $rest"
      checked_run ruff check --no-cache src tests > "$run/lint.txt" 2>&1
      lint=$?
      read -r -a paths <<< "$rest"
      checked_run pytest -q "${paths[@]}" > "$run/test.txt" 2>&1
      py checked "$lint" "$?" || die "the orchestrator failed"
      ;;
    commit)
      git -C "$run/clone" add -A
      git -C "$run/clone" diff --cached --quiet ||
        git -C "$run/clone" -c core.hooksPath=/dev/null commit -q -m "$rest" ||
        die "could not commit"
      git -C "$run/clone" diff "$base" HEAD > "$run/diff.patch"
      py committed || die "the orchestrator failed"
      ;;
    gate)
      echo "running the gate"
      (cd "$run/clone" && COMPOSE_PROJECT_NAME=focus-factory-gate bash scripts/gate.sh) \
        > "$run/gate.txt" 2>&1 </dev/null
      py gated "$?" || die "the orchestrator failed"
      ;;
    end) break ;;
    *) die "unknown action: $action" ;;
  esac
done

git fetch -q "$run/clone" "$branch:$branch" || die "could not bring the branch back"

read -r outcome reason <<< "$rest"
echo
echo "result:   $outcome - $reason"
echo "branch:   $branch (not pushed)"
for file in clone/recibo/recibo.md criticas.md; do
  [ ! -f "$run/$file" ] || echo "read:     $run/$file"
done
[ ! -f "factory/runs/$id.jsonl" ] || echo "log:      factory/runs/$id.jsonl"
[ "$outcome" = ok ]
