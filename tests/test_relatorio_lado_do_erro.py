"""Acceptance criteria of "Para que lado o mercado erra": the report's "## Para que lado"
section counts the years above, below and at the forecast, on made-up scores and on the
recorded years."""

from decimal import Decimal

import pytest
from test_clean import recorded_raw
from test_model import NEEDED

from focus_factory.clean import clean
from focus_factory.model import build_model, score
from focus_factory.report import render

D = Decimal

HEADER = "| Indicador | Horizonte | Acima | Abaixo | Igual | Anos |"


def made_up(indicator, year, horizon, forecast, actual):
    forecast = None if forecast is None else D(forecast)
    return score(indicator, year, horizon, None, None, forecast, None, D(actual))


def side_rows(text):
    """The rows of the "## Para que lado" table, without its header."""
    assert "## Para que lado" in text, "the report has no '## Para que lado' section"
    start = text.index("## Para que lado")
    section = text[start:].split("\n## ")[0].splitlines()
    return [
        line for line in section
        if line.startswith("| ") and not line.startswith("| Indicador")
    ]


@pytest.fixture(scope="module")
def recorded_text(tmp_path_factory):
    root = tmp_path_factory.mktemp("data")
    requests = recorded_raw(root / "raw", *NEEDED)
    clean(requests, root / "raw", root / "clean")
    build_model(root / "clean", root / "gold")
    return (root / "gold" / "relatorio.md").read_text("utf-8")


def test_section_has_the_six_columns_and_comes_before_maior_erro():
    text = render([made_up("IPCA", 2014, "12m", "5.00", "5.50")])

    assert text.index("## Para que lado") < text.index("## Maior erro")
    assert HEADER in text.splitlines()


def test_counts_years_above_below_and_equal_and_the_total():
    scores = [
        made_up("IPCA", 2014, "12m", "5.00", "5.50"),  # +0,50: acima
        made_up("IPCA", 2015, "12m", "5.00", "4.00"),  # -1,00: abaixo
        made_up("IPCA", 2016, "12m", "5.00", "5.00"),  # 0: igual
        made_up("IPCA", 2017, "12m", "4.00", "4.20"),  # +0,20: acima
    ]

    assert side_rows(render(scores)) == ["| IPCA | 12m | 2 | 1 | 1 | 4 |"]


def test_zero_error_counts_as_equal_and_nothing_else():
    scores = [
        made_up("Selic", 2014, "1m", "10.00", "10.00"),
        made_up("Selic", 2015, "1m", "10.00", "10.00"),
    ]

    assert side_rows(render(scores)) == ["| Selic | 1m | 0 | 0 | 2 | 2 |"]


def test_one_row_per_indicator_and_horizon():
    scores = [
        made_up("IPCA", 2014, "12m", "5.00", "5.50"),
        made_up("IPCA", 2015, "1m", "5.00", "4.00"),
        made_up("Selic", 2015, "12m", "10.00", "10.20"),
    ]

    assert sorted(side_rows(render(scores))) == sorted([
        "| IPCA | 12m | 1 | 0 | 0 | 1 |",
        "| IPCA | 1m | 0 | 1 | 0 | 1 |",
        "| Selic | 12m | 1 | 0 | 0 | 1 |",
    ])


def test_years_without_forecast_are_ignored():
    scores = [
        made_up("Selic", 2014, "1m", None, "11.00"),
        made_up("Selic", 2015, "1m", "10.00", "10.50"),
    ]

    assert side_rows(render(scores)) == ["| Selic | 1m | 1 | 0 | 0 | 1 |"]


def test_combination_without_any_error_has_no_row():
    scores = [
        made_up("Câmbio", 2014, "6m", None, "5.00"),
        made_up("Câmbio", 2015, "6m", None, "5.20"),
        made_up("Selic", 2015, "1m", "10.00", "10.50"),
    ]

    assert side_rows(render(scores)) == ["| Selic | 1m | 1 | 0 | 0 | 1 |"]


def test_maior_erro_section_keeps_its_content():
    # Not a new behaviour: a guard that the new section did not change the old one.
    scores = [
        made_up("IPCA", 2014, "12m", "5.00", "5.50"),
        made_up("IPCA", 2015, "12m", "5.00", "4.00"),
    ]
    text = render(scores)
    section = text[text.index("## Maior erro"):text.index("## Limites")]

    assert section.splitlines() == [
        "## Maior erro",
        "",
        "Ano em que o mercado mais errou, em valor absoluto.",
        "",
        "| Indicador | Horizonte | Ano | Erro |",
        "|---|---|---|---|",
        "| IPCA | 12m | 2015 | -1,00 |",
        "",
    ]


def test_recorded_years_count_each_side(recorded_text):
    rows = side_rows(recorded_text)

    assert len(rows) == 9
    for expected in (
        "| IPCA | 12m | 3 | 2 | 0 | 5 |",
        "| IPCA | 6m | 2 | 3 | 0 | 5 |",
        "| IPCA | 1m | 2 | 3 | 0 | 5 |",
        "| Selic | 12m | 3 | 1 | 1 | 5 |",
        "| Selic | 6m | 2 | 1 | 2 | 5 |",
        "| Selic | 1m | 1 | 0 | 4 | 5 |",
        "| Câmbio | 12m | 2 | 3 | 0 | 5 |",
        "| Câmbio | 6m | 3 | 2 | 0 | 5 |",
        "| Câmbio | 1m | 3 | 2 | 0 | 5 |",
    ):
        assert expected in rows
