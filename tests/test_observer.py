"""Acceptance criteria of spec 004: the observer page. CA-34 is in scripts/test_factory.sh."""

import json
import re
import shutil
from pathlib import Path

import pytest

from observer.__main__ import main

FIRST_RUN = "maior-erro-por-ano-20261231-082614"
FIRST_COMMIT = "15e99235b90e61f6f5ebe034c3fa669c103916a8"
RECORDED = Path(__file__).parent / "fixtures" / "observer"
COMMIT = "a" * 40


def call(agente="testa", resultado="ok", cost=0.01, seconds=10.0, **extra):
    return {
        "agente": agente, "modelo": "claude-haiku-5-5", "inicio": "2026-12-31T11:00:00+00:00",
        "duracao_s": seconds, "custo_usd": cost, "tentativa": 1, "resultado": resultado,
        "tokens": {"input_tokens": 100, "output_tokens": 20,
                   "cache_creation_input_tokens": 3, "cache_read_input_tokens": 4},
        **extra,
    }


def add_run(runs, run_id, calls, end="ok gate aprovado", step="gate", commit=COMMIT,
            critiques=None, current=None):
    directory = runs / run_id
    directory.mkdir(parents=True)
    lines = "".join(json.dumps(c) + "\n" for c in calls)
    (runs / f"{run_id}.jsonl").write_text(lines, encoding="utf-8")
    state = {"step": step, "end": end, "call": current, "failures": 0, "cost": "0"}
    (directory / "state.json").write_text(json.dumps(state), encoding="utf-8")
    if commit:
        receipt = directory / "clone" / "recibo"
        receipt.mkdir(parents=True)
        (receipt / "recibo.md").write_text(f"# Recibo\n\n- commit: `{commit}`\n", encoding="utf-8")
    if critiques:
        (directory / "criticas.md").write_text(critiques, encoding="utf-8")


def page(runs, in_main=(COMMIT,)):
    if in_main is not None:
        (runs / "main.txt").write_text("".join(f"{c}\n" for c in in_main), encoding="utf-8")
    assert main([str(runs)]) == 0
    return (runs / "index.html").read_text(encoding="utf-8")


def section(text, run_id):
    return re.search(rf'<section[^>]*data-run="{run_id}".*?</section>', text, re.S).group(0)


def value(text, name):
    """The text of the element marked with data-value="name"."""
    found = re.search(rf'data-value="{name}">(.*?)</', text, re.S)
    assert found, f"no {name} on the page"
    return found.group(1).strip()


def rows(text):
    return re.findall(r'<tr data-call.*?</tr>', text, re.S)


def test_one_row_per_log_line_including_failures(tmp_path):
    add_run(tmp_path, "um", [call(resultado="erro_claude"), call(), call("implementa")])

    text = page(tmp_path)

    assert len(rows(section(text, "um"))) == 3
    assert "erro_claude" in rows(text)[0]


def test_totals_match_the_sum_of_the_log(tmp_path):
    add_run(tmp_path, "um", [call(cost=0.0125, seconds=57.6), call(cost=0.003, seconds=15.1)])

    run = section(page(tmp_path), "um")

    assert value(run, "duracao") == "72,7 s"
    assert value(run, "custo") == "US$ 0,0155"
    assert value(run, "tokens-entrada") == "200"
    assert value(run, "tokens-saida") == "40"
    assert value(run, "tokens-cache") == "14"


def test_rework_is_failed_calls_plus_the_fix_step(tmp_path):
    add_run(tmp_path, "um", [call(resultado="lint", cost=0.01), call(cost=0.02),
                             call("corrige", cost=0.04)])

    assert value(section(page(tmp_path), "um"), "retrabalho") == "US$ 0,0500"


def test_missing_data_is_not_shown_as_zero(tmp_path):
    add_run(tmp_path, "um", [call(cost=None, tokens={})])

    run = section(page(tmp_path), "um")

    assert value(run, "custo") == "sem dado"
    assert value(run, "tokens-entrada") == "sem dado"
    assert "US$ 0,0000" not in run


def test_partly_missing_cost_is_marked_as_partial(tmp_path):
    add_run(tmp_path, "um", [call(cost=None), call(cost=0.02)])

    assert value(section(page(tmp_path), "um"), "custo") == "US$ 0,0200 (parcial)"


def test_running_run_shows_the_current_step_and_reloads(tmp_path):
    add_run(tmp_path, "um", [call()], end=None, step="implementa", commit=None,
            current={"agente": "implementa", "modelo": "claude-haiku-5-5", "inicio": 0})

    text = page(tmp_path)

    assert 'http-equiv="refresh"' in text
    assert "em andamento" in section(text, "um")
    assert re.search(r'data-step="implementa" data-state="atual"', text)
    assert re.search(r'data-step="revisa" data-state="pendente"', text)


@pytest.mark.parametrize("end", ["ok gate aprovado", "fail o gate reprovou"])
def test_finished_runs_do_not_reload(tmp_path, end):
    add_run(tmp_path, "um", [call()], end=end)

    assert 'http-equiv="refresh"' not in page(tmp_path)


def test_failed_run_shows_why(tmp_path):
    add_run(tmp_path, "um", [call(resultado="lint")], end="fail 3 tentativas em testa",
            step="testa", commit=None)

    run = section(page(tmp_path), "um")

    assert "falhou" in run and "3 tentativas em testa" in run
    assert 'data-step="testa" data-state="falhou"' in run


def test_delivery_is_accepted_only_when_the_receipt_commit_is_in_main(tmp_path):
    add_run(tmp_path, "dentro", [call()], commit=COMMIT)
    add_run(tmp_path, "fora", [call()], commit="b" * 40)

    text = page(tmp_path)

    assert 'data-status="aceita"' in section(text, "dentro")
    assert 'data-status="aprovada"' in section(text, "fora")
    assert value(text, "aceitas") == "1"


def test_without_the_list_of_main_acceptance_is_unknown(tmp_path):
    add_run(tmp_path, "um", [call()])

    text = page(tmp_path, in_main=None)

    assert value(text, "aceitas") == "sem dado"
    assert value(text, "custo-por-entrega") == "sem dado"


def test_cost_per_accepted_delivery_includes_failed_runs(tmp_path):
    add_run(tmp_path, "aceita", [call(cost=0.02)])
    add_run(tmp_path, "falha", [call(cost=0.05, resultado="lint")],
            end="fail 3 tentativas em testa", commit=None)

    assert value(page(tmp_path), "custo-por-entrega") == "US$ 0,0700"


def test_without_accepted_delivery_the_page_says_so(tmp_path):
    add_run(tmp_path, "um", [call()], commit="b" * 40)

    assert value(page(tmp_path), "custo-por-entrega") == "nenhuma entrega aceita"


def test_markup_written_by_an_agent_shows_as_text(tmp_path):
    attack = '<script>alert(1)</script><img src="http://x">'
    add_run(tmp_path, "um", [call(resultado=attack, modelo=attack)], critiques=attack,
            end=f"fail {attack}")

    text = page(tmp_path)

    assert "<script" not in text and "<img" not in text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in text


def test_broken_records_are_flagged_and_the_other_runs_still_show(tmp_path):
    add_run(tmp_path, "boa", [call()])
    add_run(tmp_path, "ruim", [call()])
    with (tmp_path / "ruim.jsonl").open("a", encoding="utf-8") as file:
        file.write('{"agente": "implementa", "custo')
    (tmp_path / "ruim" / "state.json").write_text("{", encoding="utf-8")
    add_run(tmp_path, "estranha", [{"custo_usd": "muito", "tokens": 3}])
    (tmp_path / "vazia").mkdir()

    text = page(tmp_path)

    assert len(rows(section(text, "boa"))) == 1
    assert "linha 2 do registro ilegível" in section(text, "ruim")
    assert "state.json ilegível" in section(text, "ruim")
    assert value(section(text, "estranha"), "custo") == "sem dado"
    assert "state.json ausente" in section(text, "vazia")


def test_page_has_no_script_and_nothing_external(tmp_path):
    add_run(tmp_path, "um", [call()])

    text = page(tmp_path)

    assert "<script" not in text
    assert not re.search(r'(src|href)="(https?:)?//', text)


def test_no_runs_yet(tmp_path):
    assert "Nenhuma execução" in page(tmp_path)


def test_first_real_run_shows_the_numbers_of_the_spec(tmp_path):
    shutil.copytree(RECORDED, tmp_path, dirs_exist_ok=True)

    text = page(tmp_path, in_main=(FIRST_COMMIT,))
    run = section(text, FIRST_RUN)

    for row, seconds, cost in zip(
        rows(run),
        ("57,6 s", "15,1 s", "17,5 s", "15,2 s"),
        ("US$ 0,0126", "US$ 0,0030", "US$ 0,0450", "US$ 0,0033"),
        strict=True,
    ):
        assert seconds in row and cost in row
    assert value(run, "duracao") == "105,4 s"
    assert value(run, "custo") == "US$ 0,0639"
    assert 'data-status="aceita"' in run
    assert "o teste de empate passaria com o código errado" in run


def cards(text, kind=None):
    """The cards of the graph, as (kind, step, state, markup)."""
    found = re.findall(
        r'(<g data-card="(\w+)" data-step="(\w*)" data-state="(\w*)">.*?</g>)', text, re.S)
    return [(k, step, state, markup) for markup, k, step, state in found
            if kind in (None, k)]


def card_text(markup):
    return " ".join(re.findall(r">([^<]+)</text>", markup))


def test_one_numbered_card_per_log_line_in_order(tmp_path):  # CA-40
    add_run(tmp_path, "um", [call(), call("implementa", "lint"), call("implementa"),
                             call("revisa")])

    calls = cards(page(tmp_path), "call")

    assert [(step, state) for _, step, state, _ in calls] == [
        ("testa", "feito"), ("implementa", "falhou"), ("implementa", "feito"), ("revisa", "feito")]
    assert [card_text(markup).split()[0] for *_, markup in calls] == ["1", "2", "3", "4"]
    for *_, markup in calls:
        assert 'data-edge="delegou"' in markup and 'data-edge="retorno"' in markup


def test_running_call_has_a_card_with_no_return_arrow(tmp_path):  # CA-41
    add_run(tmp_path, "um", [call()], end=None, step="implementa", commit=None,
            current={"agente": "implementa", "modelo": "claude-haiku-5-5", "inicio": 0})

    [(_, step, state, markup)] = cards(page(tmp_path), "current")

    assert (step, state) == ("implementa", "atual")
    assert 'data-edge="delegou"' in markup and 'data-edge="retorno"' not in markup
    assert "2" == card_text(markup).split()[0] and "em andamento" in markup


def test_steps_not_run_have_no_arrows_and_no_numbers(tmp_path):  # CA-42
    add_run(tmp_path, "um", [call()], end=None, step="implementa", commit=None,
            current={"agente": "implementa", "modelo": "claude-haiku-5-5", "inicio": 0})
    add_run(tmp_path, "dois", [call(), call("implementa"), call("revisa")])

    text = page(tmp_path)

    pending = cards(section(text, "um"), "pending")
    assert [(step, state) for _, step, state, _ in pending] == [
        ("revisa", "pendente"), ("corrige", "pendente")]
    [(_, step, state, markup)] = cards(section(text, "dois"), "pending")
    assert (step, state) == ("corrige", "dispensada")
    for *_, markup in (*pending, *cards(section(text, "dois"), "pending")):
        assert "data-edge" not in markup and "US$" not in markup


def test_card_says_the_situation_in_words_and_missing_data(tmp_path):  # CA-43
    add_run(tmp_path, "um", [call(resultado="lint", cost=None, seconds=None)])

    [(*_, markup)] = cards(page(tmp_path), "call")

    assert "✕ lint" in markup and markup.count("sem dado") >= 1
    assert "US$ 0,0000" not in markup


def test_coordinator_card_is_a_script_without_cost(tmp_path):  # CA-44
    add_run(tmp_path, "tarefa-20261231-103441", [call()])

    [(*_, markup)] = cards(page(tmp_path), "coordinator")

    assert "script, sem IA" in markup and "US$" not in markup
    assert card_text(markup).split()[:2] == ["COORDENADOR", "tarefa"]


def test_agent_text_is_escaped_in_the_cards(tmp_path):  # CA-45, CA-32
    add_run(tmp_path, "um", [call(resultado="<b>x</b>", modelo="<i>y</i>")])

    [(*_, markup)] = cards(page(tmp_path), "call")

    assert "<b>" not in markup and "<i>" not in markup


def failures(text):
    return dict(re.findall(r'<li data-failure="(\d+)">(.*?)</li>', text, re.S))


def test_each_failed_call_is_explained_in_plain_words(tmp_path):  # CA-46
    add_run(tmp_path, "um", [call(), call("implementa", "lint"), call("implementa")])

    found = failures(page(tmp_path))

    assert list(found) == ["2"]
    assert "implementa" in found["2"] and "verificador de código" in found["2"]


def test_recorded_message_shows_escaped_and_a_missing_one_is_said(tmp_path):  # CA-47
    add_run(tmp_path, "um", [call(resultado="lint", motivo="E501 <b>line too long</b>"),
                             call(resultado="lint")])

    found = failures(page(tmp_path))

    assert "E501 &lt;b&gt;line too long&lt;/b&gt;" in found["1"]
    assert "não foi gravada" in found["2"]


def test_says_what_happened_after_each_failure(tmp_path):  # CA-48
    add_run(tmp_path, "um", [call(resultado="lint"), call(resultado="testes_falharam"), call()])
    add_run(tmp_path, "dois", [call(resultado="lint")], end="fail teto", step="testa")

    text = page(tmp_path)
    one, two = failures(section(text, "um")), failures(section(text, "dois"))

    assert "também falhou (cartão 2)" in one["1"]
    assert "Quem corrigiu: o próprio implementa" not in one["1"]
    assert "Quem corrigiu: o próprio testa (claude-haiku-5-5)" in one["2"]
    assert "passou (cartão 3)" in one["2"]
    assert "a fábrica parou" in two["1"]


def test_says_the_fix_step_is_something_else(tmp_path):
    add_run(tmp_path, "um", [call("implementa", "lint"), call("implementa")])

    assert "só responde a críticas do revisor" in page(tmp_path)


def test_run_without_failures_has_no_explanation(tmp_path):
    add_run(tmp_path, "um", [call(), call("revisa")])

    assert not failures(page(tmp_path))


def test_the_arrow_to_whoever_is_working_moves(tmp_path):  # CA-50
    add_run(tmp_path, "um", [call()], end=None, step="implementa", current=call("implementa"))

    text = page(tmp_path)

    working = re.findall(r'<g data-card="(\w+)" data-step="\w*" data-state="atual">(.*?)</g>',
                         text, re.S)
    assert [kind for kind, _ in working] == ["current"]
    assert 'data-edge="delegou"' in working[0][1]
    assert 'g[data-state="atual"] path[data-edge="delegou"]' in text
    assert "@keyframes flow" in text and "prefers-reduced-motion" in text
