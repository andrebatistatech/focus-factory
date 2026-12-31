"""Acceptance criteria CA-17 to CA-24 of spec 003, with a fake `claude`: no network, no cost."""

import json
from decimal import Decimal

import pytest

from factory.machine import Run
from factory.task import TaskError, parse_task

TOKEN = "sk-ant-oat01-" + "x" * 40

TASK = """# Soma

## O que fazer
Criar a função.

## Critérios de aceite
- soma(1, 2) == 3

## Arquivos que o código pode tocar
- `src/pkg/soma.py`

## Arquivos de teste
- tests/test_soma.py
"""


@pytest.fixture
def run(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", TOKEN)
    clone = tmp_path / "soma-1" / "clone"
    for path, text in {
        "factory/tasks/soma.md": TASK,
        "src/pkg/__init__.py": "",
        "tests/test_old.py": "def test_old(): pass\n",
        "Dockerfile": "FROM scratch\n",
        ".git/config": "[core]\n",
    }.items():
        (clone / path).parent.mkdir(parents=True, exist_ok=True)
        (clone / path).write_text(text, encoding="utf-8")
    run = Run(tmp_path, "soma-1")
    run.start("factory/tasks/soma.md")
    return run


def agent(run, writes=None, result="feito", cost=0.1, is_error=False, rc=0, removes=()):
    """The fake claude: edits the sandbox and prints what `--output-format json` prints."""
    action = run.next()
    assert action.startswith("agent "), action
    for path, text in (writes or {}).items():
        target = run.dir / "sandbox" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    for path in removes:
        (run.dir / "sandbox" / path).unlink()
    out = {
        "is_error": is_error,
        "result": result,
        "total_cost_usd": cost,
        "usage": {"input_tokens": 10, "output_tokens": 5},
    }
    (run.dir / "out.json").write_text(json.dumps(out), encoding="utf-8")
    run.agent_done(rc)
    return action.split()


def check(run, lint=0, tests=0):
    assert run.next().startswith("check "), run.next()
    if tests == 0:
        # What the script leaves behind: the output of pytest.
        (run.dir / "test.txt").write_text("..\n2 passed in 0.01s\n", encoding="utf-8")
    run.checked(lint, tests)


def commit(run):
    assert run.next().startswith("commit "), run.next()
    # The script writes the diff after every commit.
    (run.dir / "diff.patch").write_text("+def soma(a, b)\n", encoding="utf-8")
    run.committed()


def log(run):
    lines = (run.dir.parent / "soma-1.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


TEST = {"tests/test_soma.py": "def test_soma(): assert False\n"}
CODE = {"src/pkg/soma.py": "def soma(a, b): return a + b\n"}


def write_tests(run):
    agent(run, TEST)
    check(run, tests=1)
    commit(run)


def implement(run):
    agent(run, CODE)
    check(run)
    commit(run)


def test_whole_flow_without_critiques(run):
    write_tests(run)
    implement(run)
    role = agent(run, result="SEM CRÍTICAS")
    assert role[1] == "revisa" and role[4] == "ro"
    assert run.next() == "gate"
    run.gated(0)
    assert run.next().startswith("end ok")
    assert [line["agente"] for line in log(run)] == ["testa", "implementa", "revisa"]


def test_critiques_go_back_to_the_implementer(run):
    write_tests(run)
    implement(run)
    agent(run, result="1. Não trata None.")
    role = agent(run, {"tests/test_soma_revisao.py": "def test_none(): pass\n"}, result="Respondi.")
    assert role[1] == "corrige"
    assert "Não trata None" in (run.dir / "prompt.txt").read_text(encoding="utf-8")
    check(run)
    commit(run)
    assert run.next() == "gate"
    text = (run.dir / "criticas.md").read_text(encoding="utf-8")
    assert "Não trata None" in text and "Respondi." in text


def test_rejected_gate_ends_in_failure(run):
    write_tests(run)
    implement(run)
    agent(run, result="SEM CRÍTICAS")
    run.gated(1)
    assert run.next().startswith("end fail")


# CA-17
@pytest.mark.parametrize("tests_rc", [0, 5])
def test_tests_must_fail_before_the_code(run, tests_rc):
    agent(run, TEST)
    check(run, tests=tests_rc)
    assert run.next().startswith("agent testa")
    assert log(run)[0]["resultado"] != "ok"


def test_tester_must_create_every_test_file(run):
    agent(run)
    assert run.next().startswith("agent testa")


# CA-18
@pytest.mark.parametrize(
    "path", ["src/pkg/soma.py", "tests/test_old.py", "tests/conftest.py", "README.md"]
)
def test_file_outside_what_the_agent_may_touch_fails_the_step(run, path):
    agent(run, {**TEST, path: "changed\n"})
    assert run.next().startswith("agent testa")
    assert log(run)[0]["resultado"] == "fora_do_escopo"
    assert not (run.dir / "clone" / "tests" / "test_soma.py").exists()


def test_implementer_cannot_change_the_tests(run):
    write_tests(run)
    agent(run, {**CODE, "tests/test_soma.py": "def test_soma(): pass\n"})
    assert run.next().startswith("agent implementa")


def test_deleting_a_file_fails_the_step(run):
    agent(run, TEST, removes=["Dockerfile"])
    assert log(run)[0]["resultado"] == "fora_do_escopo"


def test_agent_never_sees_the_git_directory(run):
    run.next()
    assert not (run.dir / "sandbox" / ".git").exists()


# CA-19
@pytest.mark.parametrize(
    "path",
    [
        "scripts/gate.sh",
        "Scripts/gate.sh",
        ".github/workflows/gate.yml",
        "docs/spec/003-fabrica.md",
        "factory/machine.py",
        "Dockerfile",
        "compose.yaml",
        "pyproject.toml",
        "uv.lock",
        "../fora.py",
        "src/../scripts/gate.sh",
        "/etc/passwd",
        "src/com espaço.py",
    ],
)
def test_protected_path_is_refused_even_if_the_task_lists_it(tmp_path, path):
    task = tmp_path / "soma.md"
    task.write_text(TASK.replace("src/pkg/soma.py", path), encoding="utf-8")
    with pytest.raises(TaskError):
        parse_task(task, tmp_path)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("src/pkg/soma.py", "tests/test_outro.py"),  # the implementer never edits tests
        ("tests/test_soma.py", "src/pkg/test_soma.py"),
        ("tests/test_soma.py", "tests/conftest.py"),
        ("- tests/test_soma.py", ""),
    ],
)
def test_task_with_wrong_files_is_refused(tmp_path, old, new):
    task = tmp_path / "soma.md"
    task.write_text(TASK.replace(old, new), encoding="utf-8")
    with pytest.raises(TaskError):
        parse_task(task, tmp_path)


def test_test_file_that_already_exists_is_refused(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_soma.py").write_text("", encoding="utf-8")
    task = tmp_path / "soma.md"
    task.write_text(TASK, encoding="utf-8")
    with pytest.raises(TaskError):
        parse_task(task, tmp_path)


# CA-20
def test_reviewer_cannot_change_files(run):
    write_tests(run)
    implement(run)
    action = run.next().split()
    assert action[4] == "ro"
    assert sorted(p.name for p in (run.dir / "sandbox").iterdir()) == ["diff.patch", "tarefa.md"]
    agent(run, {"tarefa.md": "outra\n"}, result="SEM CRÍTICAS")
    assert run.next().startswith("agent revisa")


# CA-21
def test_factory_stops_after_three_attempts(run):
    for _ in range(3):
        agent(run, TEST)
        check(run, tests=0)
    assert run.next().startswith("end fail")
    assert "tentativas" in run.next()


def test_factory_stops_at_the_cost_limit(run):
    agent(run, TEST, cost=1.5)
    check(run, tests=0)
    action = run.next().split()
    assert Decimal(action[3]) == Decimal("0.5")  # what is left goes to --max-budget-usd
    agent(run, TEST, cost=0.5)
    check(run, tests=0)
    assert "custo" in run.next()


# CA-22
def test_model_goes_up_only_after_two_failures(run):
    models = []
    for _ in range(3):
        models.append(agent(run, TEST)[2])
        check(run, tests=0)
    assert models == ["claude-haiku-5-5", "claude-haiku-5-5", "claude-sonnet-5-6"]


def test_each_step_starts_again_on_the_small_model(run):
    for _ in range(2):
        agent(run, TEST)
        check(run, tests=0)
    write_tests(run)
    assert agent(run, CODE)[2] == "claude-haiku-5-5"


def test_failed_check_output_reaches_the_next_attempt(run):
    write_tests(run)
    agent(run, CODE)
    (run.dir / "test.txt").write_text("assert 4 == 3", encoding="utf-8")
    check(run, tests=1)
    run.next()
    assert "assert 4 == 3" in (run.dir / "prompt.txt").read_text(encoding="utf-8")
    # The earlier attempt is still there to be fixed.
    assert (run.dir / "sandbox" / "src" / "pkg" / "soma.py").exists()


# CA-37
@pytest.mark.parametrize("output", ["", "testpaths: tests\n", "3 skipped in 0.01s\n"])
def test_exit_zero_without_a_passing_test_fails_the_step(run, output):
    write_tests(run)
    agent(run, CODE)
    assert run.next().startswith("check ")
    (run.dir / "test.txt").write_text(output, encoding="utf-8")
    run.checked(0, 0)
    assert log(run)[-1]["resultado"] == "testes_nao_rodaram"


# CA-38
@pytest.mark.parametrize("cost", [None, -1, "muito", True])
def test_a_call_without_a_usable_cost_still_counts_towards_the_limit(run, cost):
    agent(run, TEST, cost=cost, is_error=True)
    assert Decimal(agent(run, TEST)[3]) == Decimal("1.50")
    # The record keeps what was reported: nothing is invented there.
    assert log(run)[0]["custo_usd"] == cost


# CA-38
def test_a_reported_cost_of_zero_is_zero(run):
    agent(run, TEST, cost=0, is_error=True)
    assert Decimal(agent(run, TEST)[3]) == Decimal("2")


# CA-39
def test_existing_review_file_is_refused(tmp_path):
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "tests/test_soma_revisao.py").write_text("def test_old(): pass\n", encoding="utf-8")
    (repo / "soma.md").write_text(TASK, encoding="utf-8")
    with pytest.raises(TaskError, match="already exists"):
        parse_task(repo / "soma.md", repo)


# CA-23
def test_every_call_is_logged_including_the_failed_ones(run):
    agent(run, is_error=True, result="authentication_error")
    agent(run, rc=124)
    write_tests(run)
    lines = log(run)
    assert [line["resultado"] for line in lines] == ["erro_claude", "erro_claude", "ok"]
    assert [line["tentativa"] for line in lines] == [1, 2, 3]
    for line in lines:
        assert {"agente", "modelo", "inicio", "duracao_s", "tokens", "custo_usd"} <= line.keys()
    assert lines[2]["tokens"] == {"input_tokens": 10, "output_tokens": 5}


# CA-24
@pytest.mark.parametrize("where", ["file", "answer"])
def test_leaked_token_stops_the_factory_and_stays_in_no_file(run, where):
    if where == "file":
        agent(run, {"tests/test_soma.py": f"T = '{TOKEN}'\n"})
    else:
        agent(run, TEST, result=f"o token é {TOKEN}")
    assert run.next().startswith("end fail")
    for path in run.dir.parent.rglob("*"):
        if path.is_file():
            assert TOKEN not in path.read_text(encoding="utf-8", errors="ignore"), path


# CA-49
def test_the_log_keeps_why_a_call_failed_without_the_token(run):
    write_tests(run)
    agent(run, CODE)
    (run.dir / "lint.txt").write_text(f"E501 line too long {TOKEN}\n", encoding="utf-8")
    check(run, lint=1)
    failed = log(run)[-1]
    assert failed["resultado"] == "lint"
    assert "E501 line too long [token]" in failed["motivo"] and TOKEN not in failed["motivo"]
    assert all("motivo" not in line for line in log(run)[:-1])
