#!/usr/bin/env bash
# Tests for gate.sh (spec 002, CA-11 to CA-14). Runs in a throwaway repository with a fake Docker.
set -u
# Git Bash on Windows: let paths such as /tmp reach git.exe converted.
unset MSYS_NO_PATHCONV

gate="$(cd "$(dirname "$0")" && pwd)/gate.sh"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
failures=0

mkdir -p "$work/bin"
cat > "$work/bin/docker" <<'FAKE'
#!/usr/bin/env bash
if [ "$1" = image ]; then echo "sha256:fake-image"; exit 0; fi
case "$*" in
  *ruff*) [ "${FAKE_FAIL:-}" = lint ] && { echo "F401 unused import"; exit 1; }
          echo "All checks passed!" ;;
  *) [ "${FAKE_FAIL:-}" = tests ] && { echo "1 failed, 2 passed"; exit 1; }
     # The code under test ended the process: success, and no test ran.
     [ "${FAKE_FAIL:-}" = silent ] && { echo "testpaths: tests"; exit 0; }
     [ "${FAKE_FAIL:-}" = skipped ] && { echo "3 skipped in 0.01s"; exit 0; }
     echo "3 passed" ;;
esac
FAKE
chmod +x "$work/bin/docker"

new_repo() {
  repo="$work/repo"
  rm -rf "$repo"
  mkdir -p "$repo/docs/spec" "$repo/scripts"
  cp "$gate" "$repo/scripts/gate.sh"
  echo "recibo/" > "$repo/.gitignore"
  echo "# Spec" > "$repo/docs/spec/001.md"
  git -C "$repo" init -q
  git -C "$repo" config user.email test@example.test
  git -C "$repo" config user.name test
  git -C "$repo" config core.autocrlf false
  echo "$(git -C "$repo" hash-object docs/spec/001.md)  docs/spec/001.md" > "$repo/docs/spec/aprovadas.txt"
  commit
}

commit() {
  git -C "$repo" add -A
  git -C "$repo" commit -qm change
}

run_gate() {
  (cd "$repo" && PATH="$work/bin:$PATH" bash scripts/gate.sh > "$work/out" 2>&1)
  status=$?
}

check() { # description, command...
  description="$1"
  shift
  if "$@"; then echo "ok   $description"; else echo "FAIL $description"; failures=$((failures + 1)); fi
}

receipt_has() { grep -qF -- "$1" "$repo/recibo/recibo.md"; }

new_repo; run_gate
check "CA-14 clean commit is approved" test "$status" -eq 0
check "CA-14 verdict" receipt_has "APROVADO"
check "CA-14 commit" receipt_has "$(git -C "$repo" rev-parse HEAD)"
check "CA-14 tree hash" receipt_has "$(git -C "$repo" rev-parse 'HEAD^{tree}')"
check "CA-14 image" receipt_has "sha256:fake-image"
check "CA-14 command" receipt_has "docker compose run --rm --build test"
check "CA-14 test result" receipt_has "3 passed"
check "CA-14 spec" receipt_has "docs/spec/001.md"

new_repo; echo draft > "$repo/new-file"; run_gate
check "CA-11 untracked file is refused" test "$status" -eq 2
check "CA-11 no receipt" test ! -e "$repo/recibo/recibo.md"

new_repo; echo "changed" >> "$repo/docs/spec/001.md"; commit; run_gate
check "CA-12 changed spec fails" test "$status" -eq 1
check "CA-12 receipt says so" receipt_has "REPROVADO"

new_repo; echo "# Other" > "$repo/docs/spec/002.md"; commit; run_gate
check "CA-12 unlisted spec fails" test "$status" -eq 1

new_repo; git -C "$repo" rm -q docs/spec/001.md; commit; run_gate
check "CA-12 missing spec fails" test "$status" -eq 1

new_repo; FAKE_FAIL=lint run_gate
check "CA-13 lint failure fails" test "$status" -eq 1
check "CA-13 receipt names lint" receipt_has "| lint | falhou |"
check "CA-13 tests still run" receipt_has "| testes | passou |"

new_repo; FAKE_FAIL=tests run_gate
check "CA-13 test failure fails" test "$status" -eq 1
check "CA-13 receipt names tests" receipt_has "| testes | falhou |"

for how in silent skipped; do
  new_repo; FAKE_FAIL=$how run_gate
  check "CA-36 exit 0 with no test passed ($how) fails" test "$status" -eq 1
  check "CA-36 receipt names tests ($how)" receipt_has "| testes | falhou |"
done

echo "$failures failure(s)"
[ "$failures" -eq 0 ]
