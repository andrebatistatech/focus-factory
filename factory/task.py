"""A task file, written by a person (spec 003, section 3), and the paths nobody may write."""

import re
from dataclasses import dataclass
from pathlib import Path

PROTECTED_DIRS = ("scripts/", ".github/", "docs/spec/", "factory/", "planos/", ".claude/")
PROTECTED_FILES = (
    "dockerfile",
    "compose.yaml",
    "pyproject.toml",
    "uv.lock",
    ".dockerignore",
    ".gitignore",
    ".gitattributes",
    "claude.md",
)
# No spaces or shell characters: these paths travel through a shell script.
SAFE_PATH = re.compile(r"[A-Za-z0-9_.\-/]+")

CODE_HEADING = "Arquivos que o código pode tocar"
TEST_HEADING = "Arquivos de teste"


class TaskError(Exception):
    pass


@dataclass(frozen=True)
class Task:
    name: str
    text: str
    code: tuple[str, ...]
    tests: tuple[str, ...]

    @property
    def review_test(self) -> str:
        """Where the implementer may show that a critique does not hold."""
        return f"tests/test_{self.name.replace('-', '_')}_revisao.py"


def is_protected(path: str) -> bool:
    # Lower case: on Windows and macOS `Scripts/gate.sh` is the same file as `scripts/gate.sh`.
    low = path.lower()
    return low.startswith(PROTECTED_DIRS) or low in PROTECTED_FILES


def _listed(text: str, heading: str) -> tuple[str, ...]:
    section = re.search(rf"^## {heading}[ \t]*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not section:
        raise TaskError(f"missing section: ## {heading}")
    paths = tuple(
        line[2:].strip().strip("`")
        for line in section.group(1).splitlines()
        if line.startswith("- ")
    )
    if not paths:
        raise TaskError(f"no files listed under: ## {heading}")
    return paths


def _check_path(path: str) -> None:
    parts = path.split("/")
    if not SAFE_PATH.fullmatch(path) or any(p in ("", ".", "..") for p in parts):
        raise TaskError(f"not a plain relative path: {path}")
    if is_protected(path):
        raise TaskError(f"protected path: {path}")


def parse_task(file: Path, repo: Path) -> Task:
    name = file.stem
    if not re.fullmatch(r"[a-z0-9][a-z0-9\-]*", name):
        raise TaskError(f"task file name must be lower case letters, digits and '-': {name}")
    text = file.read_text(encoding="utf-8")
    code = _listed(text, CODE_HEADING)
    tests = _listed(text, TEST_HEADING)
    for path in (*code, *tests):
        _check_path(path)
    for path in code:
        if path.lower().startswith("tests/"):
            raise TaskError(f"the implementer never edits tests: {path}")
    for path in tests:
        if not re.fullmatch(r"tests/test_[A-Za-z0-9_]+\.py", path):
            raise TaskError(f"a test file must be tests/test_*.py: {path}")
        # A new file: the tester cannot weaken tests that already pass.
        if (repo / path).exists():
            raise TaskError(f"test file already exists: {path}")
    task = Task(name, text, code, tests)
    # The fix step may write it: an existing one could be weakened.
    if (repo / task.review_test).exists():
        raise TaskError(f"review test file already exists: {task.review_test}")
    return task
