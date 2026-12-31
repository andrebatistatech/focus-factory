"""Who does what next (spec 003, section 4). No AI here: the same events give the same steps.

`scripts/factory.sh` asks for the next action, runs Docker or git, and reports what happened.
Everything lives in the run directory:

    clone/    the branch being built; only this code ever reaches the repository
    sandbox/  the copy an agent sees; only allowed files come back from it
    state.json, prompt.txt, out.json, lint.txt, test.txt, diff.patch, criticas.md

Actions:  agent <role> <model> <budget> <ro|rw> | check <paths> | commit <message>
          gate | end <ok|fail> <reason>
"""

import json
import os
import re
import shutil
import time
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from factory.task import Task, parse_task

SMALL_MODEL = "claude-haiku-5-5"
BIG_MODEL = "claude-sonnet-5-6"
MAX_ATTEMPTS = 3
MAX_COST_USD = Decimal("2")
# Counted against the limit when a call does not say what it cost (a timeout, for example).
UNKNOWN_COST_USD = Decimal("0.50")
NO_CRITIQUES = "SEM CRÍTICAS"
MAX_REASON = 1500
PASSED = re.compile(r"(?:^|[ =])[1-9]\d* passed\b")
TOKEN_SHAPE = re.compile(rb"sk-ant-[a-z0-9]+-[A-Za-z0-9_\-]{20,}")
IGNORED = shutil.ignore_patterns(".git", "recibo", "__pycache__")
PROFILES = Path(__file__).parent / "agents"


def _files(root: Path) -> dict[str, bytes]:
    found = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if {".git", "recibo", "__pycache__"} & set(relative.parts):
            continue
        if path.is_symlink():
            found[relative.as_posix()] = b"<symlink>"
        elif path.is_file():
            found[relative.as_posix()] = path.read_bytes()
    return found


class Run:
    def __init__(self, runs: Path, run_id: str, clock=time.time):
        self.dir = runs / run_id
        self.id = run_id
        self.log_file = runs / f"{run_id}.jsonl"
        self.clock = clock

    # state

    def _load(self) -> dict:
        return json.loads((self.dir / "state.json").read_text(encoding="utf-8"))

    def _save(self, state: dict) -> None:
        text = json.dumps(state, ensure_ascii=False, indent=1)
        (self.dir / "state.json").write_text(text, encoding="utf-8")

    def _task(self, state: dict) -> Task:
        # Parsed once, at the start: by now the clone has the new test files.
        return Task(**{**state["task"], "code": tuple(state["task"]["code"]),
                       "tests": tuple(state["task"]["tests"])})

    def start(self, task_file: str) -> None:
        task = parse_task(self.dir / "clone" / task_file, self.dir / "clone")
        state = {
            "task": {"name": task.name, "text": task.text,
                     "code": list(task.code), "tests": list(task.tests)},
            "step": "testa",
            "phase": "agent",
            "failures": 0,
            "cost": "0",
            "feedback": "",
            "critiques": "",
            "call": None,
            "end": None,
        }
        self._save(state)

    # actions

    def next(self) -> str:
        state = self._load()
        if state["end"]:
            return "end " + state["end"]
        phase, step = state["phase"], state["step"]
        if step == "gate":
            return "gate"
        if phase == "check":
            paths = state["task"]["tests"] if step == "testa" else ["tests"]
            return "check " + " ".join(paths)
        if phase == "commit":
            return f"commit factory({state['task']['name']}): {step}"
        left = MAX_COST_USD - Decimal(state["cost"])
        if left <= 0:
            self._end(state, f"fail teto de custo de US$ {MAX_COST_USD} atingido em {step}")
            return self.next()
        return self._call_agent(state, left)

    def _call_agent(self, state: dict, left: Decimal) -> str:
        step = state["step"]
        model = BIG_MODEL if step == "revisa" or state["failures"] >= 2 else SMALL_MODEL
        profile = "implementa" if step == "corrige" else step
        task = self._task(state)
        sandbox = self.dir / "sandbox"
        if sandbox.exists():
            shutil.rmtree(sandbox)
        if step == "revisa":
            sandbox.mkdir()
            (sandbox / "tarefa.md").write_text(task.text, encoding="utf-8")
            shutil.copyfile(self.dir / "diff.patch", sandbox / "diff.patch")
        else:
            shutil.copytree(self.dir / "clone", sandbox, ignore=IGNORED)
        (self.dir / "out.json").unlink(missing_ok=True)

        parts = [(PROFILES / f"{profile}.md").read_text(encoding="utf-8")]
        if step != "revisa":
            parts.append(f"# Tarefa\n\n{task.text}")
            parts.append("# Arquivos que você pode escrever\n\n"
                         + "\n".join(f"- {p}" for p in self._allowed(step, task)))
        if step == "corrige":
            parts.append(f"# Críticas do revisor\n\n{state['critiques']}")
        if state["feedback"]:
            parts.append(f"# A tentativa anterior falhou\n\n{state['feedback']}")
        (self.dir / "prompt.txt").write_text("\n\n".join(parts) + "\n", encoding="utf-8")

        state["call"] = {"agente": step, "modelo": model, "inicio": self.clock()}
        self._save(state)
        mode = "ro" if step == "revisa" else "rw"
        return f"agent {step} {model} {left} {mode}"

    @staticmethod
    def _allowed(step: str, task: Task) -> tuple[str, ...]:
        return {
            "testa": task.tests,
            "implementa": task.code,
            "corrige": (*task.code, task.review_test),
            "revisa": (),
        }[step]

    # events

    def agent_done(self, rc: int) -> None:
        state = self._load()
        task = self._task(state)
        step = state["step"]
        sandbox = self.dir / "sandbox"
        out_file = self.dir / "out.json"
        raw = out_file.read_bytes() if out_file.exists() else b""
        try:
            out = json.loads(raw)
        except ValueError:
            out = {}
        call = state["call"]
        call["duracao_s"] = round(self.clock() - call["inicio"], 1)
        call["inicio"] = datetime.fromtimestamp(call["inicio"], UTC).isoformat(timespec="seconds")
        call["tokens"] = out.get("usage", {})
        cost = out.get("total_cost_usd")
        call["custo_usd"] = cost
        known = type(cost) in (int, float) and 0 <= cost < float("inf")
        spent = Decimal(str(cost)) if known else UNKNOWN_COST_USD
        state["cost"] = str(Decimal(state["cost"]) + spent)

        before = _files(self.dir / ("clone" if step != "revisa" else "sandbox"))
        after = _files(sandbox)
        if step == "revisa":
            # The review sandbox holds exactly these two files.
            before = {
                "tarefa.md": task.text.encode(),
                "diff.patch": (self.dir / "diff.patch").read_bytes(),
            }
            after = {name: data.replace(b"\r\n", b"\n") for name, data in after.items()}
            before = {name: data.replace(b"\r\n", b"\n") for name, data in before.items()}
        changed = {name for name, data in after.items() if before.get(name) != data}
        removed = set(before) - set(after)

        errors = self.dir / "agent.log"
        noise = errors.read_bytes() if errors.exists() else b""
        if self._leaked([raw, noise, *(after[name] for name in changed)]):
            shutil.rmtree(sandbox)
            out_file.unlink(missing_ok=True)
            errors.unlink(missing_ok=True)
            self._log(state, "vazou_token")
            self._end(state, f"fail o token apareceu na saída do agente {step}")
            return

        if rc != 0 or out.get("is_error", True):
            self._fail(state, "erro_claude", str(out.get("result", f"claude saiu com {rc}")))
            return

        outside = sorted((changed | removed) - set(self._allowed(step, task)))
        outside += sorted(name for name in changed if after[name] == b"<symlink>")
        if outside:
            self._fail(state, "fora_do_escopo",
                       "Arquivos que você não podia alterar: " + ", ".join(outside))
            return

        for name in sorted(changed):
            target = self.dir / "clone" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(after[name])

        answer = str(out.get("result", "")).strip()
        if step == "revisa":
            self._review(state, answer)
            return
        if step == "testa":
            missing = [p for p in task.tests if not (self.dir / "clone" / p).exists()]
            if missing:
                self._fail(state, "sem_testes", "Crie os arquivos: " + ", ".join(missing))
                return
        if step == "corrige":
            (self.dir / "criticas.md").write_text(
                f"# Críticas do revisor\n\n{state['critiques']}\n\n"
                f"# Resposta do implementador\n\n{answer}\n",
                encoding="utf-8",
            )
        state["phase"] = "check"
        self._save(state)

    def _review(self, state: dict, answer: str) -> None:
        if not answer:
            self._fail(state, "sem_resposta", "Responda com as críticas ou SEM CRÍTICAS.")
            return
        self._log(state, "ok")
        (self.dir / "criticas.md").write_text(
            f"# Críticas do revisor\n\n{answer}\n", encoding="utf-8"
        )
        if answer.rstrip(".").upper() == NO_CRITIQUES:
            self._advance(state, "gate")
        else:
            state["critiques"] = answer
            self._advance(state, "corrige")

    def checked(self, lint_rc: int, test_rc: int) -> None:
        state = self._load()
        step = state["step"]
        if step == "testa":
            # CA-17: new tests must fail (and be valid Python) before the code exists.
            passed = lint_rc == 0 and test_rc not in (0, 5)
            reason = ("lint" if lint_rc else
                      "testes_nao_falharam" if test_rc == 0 else "sem_testes")
        else:
            ran = self._tests_passed()
            passed = lint_rc == 0 and test_rc == 0 and ran
            reason = ("lint" if lint_rc else
                      "testes_falharam" if test_rc else "testes_nao_rodaram")
        if not passed:
            self._fail(state, reason, f"{reason}\n\n{self._output('lint.txt')}\n"
                                      f"{self._output('test.txt')}",
                       self._output("lint.txt" if reason == "lint" else "test.txt"))
            return
        self._log(state, "ok")
        state["phase"] = "commit"
        self._save(state)

    def committed(self) -> None:
        state = self._load()
        self._advance(state, {"testa": "implementa", "implementa": "revisa",
                              "corrige": "gate"}[state["step"]])

    def gated(self, rc: int) -> None:
        state = self._load()
        self._end(state, "ok gate aprovado" if rc == 0 else "fail o gate reprovou")

    # helpers

    def _output(self, name: str) -> str:
        path = self.dir / name
        if not path.exists():
            return ""
        return "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[-40:])

    @staticmethod
    def _scrub(text: str) -> str:
        """The record is read by a page: it never carries the token."""
        token = os.environ.get("CLAUDE_CODE_OAUTH_TOKEN", "")
        if token:
            text = text.replace(token, "[token]")
        return TOKEN_SHAPE.sub(b"[token]", text.encode()).decode(errors="replace")

    def _tests_passed(self) -> bool:
        """CA-37: success alone is not enough; the last line must be the summary of pytest."""
        lines = [line for line in self._output("test.txt").splitlines() if line.strip()]
        return bool(lines) and PASSED.search(lines[-1]) is not None

    @staticmethod
    def _leaked(blobs: list[bytes]) -> bool:
        token = os.environ.get("CLAUDE_CODE_OAUTH_TOKEN", "").encode()
        return any((token and token in blob) or TOKEN_SHAPE.search(blob) for blob in blobs)

    def _log(self, state: dict, result: str, reason: str = "") -> None:
        line = {**state["call"], "tentativa": state["failures"] + 1, "resultado": result}
        if reason.strip():
            line["motivo"] = self._scrub(reason.strip())[-MAX_REASON:]
        with self.log_file.open("a", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(line, ensure_ascii=False) + "\n")
        state["call"] = None

    def _advance(self, state: dict, step: str) -> None:
        state.update(step=step, phase="agent", failures=0, feedback="")
        self._save(state)

    def _fail(self, state: dict, result: str, feedback: str, reason: str = "") -> None:
        self._log(state, result, reason or feedback)
        state["failures"] += 1
        state["feedback"] = feedback
        state["phase"] = "agent"
        if state["failures"] >= MAX_ATTEMPTS:
            self._end(state, f"fail {MAX_ATTEMPTS} tentativas em {state['step']}, "
                             f"última: {result}")
            return
        self._save(state)

    def _end(self, state: dict, end: str) -> None:
        state["end"] = end
        self._save(state)
