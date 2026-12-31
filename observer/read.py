"""Reads the factory records (spec 004). Only reads; a broken record is reported, never fatal."""

import json
import re
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

RECEIPT_COMMIT = re.compile(r"^- commit: `([0-9a-f]{40})`", re.M)


@dataclass
class Run:
    id: str
    calls: list[dict] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)
    status: str = "desconhecida"  # rodando, aprovada, aceita, falhou or desconhecida
    step: str = ""
    reason: str = ""
    current: dict | None = None
    critiques: str = ""


def number(value) -> Decimal | None:
    """A recorded amount, or None when there is none: missing is never zero."""
    if isinstance(value, bool) or not isinstance(value, int | Decimal):
        return None
    value = Decimal(value)
    return value if value.is_finite() and value >= 0 else None


def _parse(text: str):
    return json.loads(text, parse_float=Decimal, parse_constant=lambda _: None)


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _read_calls(run: Run, log: Path) -> None:
    if not log.exists():
        return
    for position, line in enumerate(_text(log).splitlines(), 1):
        if not line.strip():
            continue
        try:
            call = _parse(line)
        except ValueError:
            call = None
        if isinstance(call, dict):
            run.calls.append(call)
        else:
            run.problems.append(f"linha {position} do registro ilegível")


def _read_state(run: Run, path: Path) -> None:
    if not path.exists():
        run.problems.append("state.json ausente")
        return
    try:
        state = _parse(_text(path))
    except ValueError:
        state = None
    if not isinstance(state, dict):
        run.problems.append("state.json ilegível")
        return
    run.step = str(state.get("step") or "")
    end = state.get("end")
    if end is None:
        run.status = "rodando"
        run.current = state["call"] if isinstance(state.get("call"), dict) else None
        return
    outcome, _, run.reason = str(end).partition(" ")
    run.status = "aprovada" if outcome == "ok" else "falhou"


def load_run(runs: Path, run_id: str, main: set[str] | None) -> Run:
    run = Run(run_id)
    directory = runs / run_id
    try:
        _read_calls(run, runs / f"{run_id}.jsonl")
        _read_state(run, directory / "state.json")
        if (directory / "criticas.md").exists():
            run.critiques = _text(directory / "criticas.md")
        receipt = directory / "clone" / "recibo" / "recibo.md"
        if run.status == "aprovada" and main is not None and receipt.exists():
            found = RECEIPT_COMMIT.search(_text(receipt))
            if found and found.group(1) in main:
                run.status = "aceita"
    except OSError as error:
        run.problems.append(f"não foi possível ler: {error.__class__.__name__}")
    return run


def main_commits(runs: Path) -> set[str] | None:
    """The commits of `main`, listed by scripts/observer.sh; None when there is no list."""
    try:
        return set(_text(runs / "main.txt").split()) or None
    except OSError:
        return None


def load(runs: Path) -> tuple[list[Run], bool]:
    """Every run, newest first, and whether the list of `main` is known."""
    main = main_commits(runs)
    ids = {path.stem for path in runs.glob("*.jsonl")}
    ids |= {path.name for path in runs.iterdir() if path.is_dir()}
    found = [load_run(runs, run_id, main) for run_id in ids]
    # Run ids end in the date and time they started.
    found.sort(key=lambda run: (run.id[-15:], run.id), reverse=True)
    return found, main is not None
