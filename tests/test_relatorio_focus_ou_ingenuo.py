"""Acceptance criteria of "Focus ou palpite ingênuo, ano a ano": the report's "## Focus ou palpite
ingênuo" section counts, per indicator and horizon, the years in which the Focus error was
smaller, larger or equal to the naive guess's error, on made-up scores and on the recorded years.
"""

from decimal import Decimal

import pytest
from test_clean import recorded_raw
from test_model import NEEDED

from focus_factory.clean import clean
from focus_factory.model import build_model, read, score
from focus_factory.report import render

D = Decimal

HEADER = "| Indicador | Horizonte | Focus melhor | Ingênuo melhor | Empate | Anos |"
TITLE = "## Focus ou palpite ingênuo"


def made_up(indicator, year, horizon, forecast, naive, actual):
    forecast = None if forecast is None else D(forecast)
    naive = None if naive is None else D(naive)
    return score(indicator, year, horizon, None, None, forecast, naive, D(actual))


def section_rows(text):
    """The rows of the "## Focus ou palpite ingênuo" table, without its header."""
    assert TITLE in text, "the report has no '## Focus ou palpite ingênuo' section"
    start = text.index(TITLE)
    section = text[start:].split("\n## ")[0].splitlines()
    return [
        line for line in section
        if line.startswith("| ") and not line.startswith("| Indicador")
    ]


def expected_rows(acertos):
    """Counts from the recorded absolute errors, read from acertos.csv: a year counts only when
    it has both the Focus and the naive error."""
    counts: dict[tuple[str, str], list[int]] = {}
    for row in acertos:
        if not row["erro_abs"] or not row["erro_abs_ingenuo"]:
            continue
        focus, naive = D(row["erro_abs"]), D(row["erro_abs_ingenuo"])
        key = (row["indicador"], row["horizonte"])
        counts.setdefault(key, [0, 0, 0])[0 if focus < naive else 1 if focus > naive else 2] += 1
    return {
        f"| {i} | {h} | {a} | {b} | {c} | {a + b + c} |"
        for (i, h), (a, b, c) in counts.items()
    }


@pytest.fixture(scope="module")
def recorded_gold(tmp_path_factory):
    root = tmp_path_factory.mktemp("data")
    requests = recorded_raw(root / "raw", *NEEDED)
    clean(requests, root / "raw", root / "clean")
    build_model(root / "clean", root / "gold")
    return root / "gold"


def test_section_has_the_six_columns_and_comes_before_para_que_lado():
    text = render([made_up("IPCA", 2014, "12m", "5.00", "5.20", "5.50")])

    assert text.index(TITLE) < text.index("## Para que lado")
    assert HEADER in text.splitlines()


def test_counts_years_where_focus_is_closer_further_and_equal():
    scores = [
        made_up("IPCA", 2014, "12m", "5.00", "5.20", "5.50"),  # Focus 0,50; ingênuo 0,30
        made_up("IPCA", 2015, "12m", "5.00", "4.00", "5.10"),  # Focus 0,10; ingênuo 1,10
        made_up("IPCA", 2016, "12m", "5.00", "3.00", "4.00"),  # Focus 1,00; ingênuo 1,00
        made_up("IPCA", 2017, "12m", "4.00", "4.20", "4.20"),  # Focus 0,20; ingênuo 0,00
    ]

    assert section_rows(render(scores)) == ["| IPCA | 12m | 1 | 2 | 1 | 4 |"]


def test_compares_absolute_errors_not_signed_ones():
    # Focus error -0,30 and naive error -0,20: the naive guess is closer, although -0,30 < -0,20.
    scores = [made_up("Selic", 2014, "1m", "10.00", "9.50", "9.70")]

    assert section_rows(render(scores)) == ["| Selic | 1m | 0 | 1 | 0 | 1 |"]


def test_equal_errors_count_as_tie_and_zero_errors_too():
    scores = [
        made_up("Selic", 2014, "12m", "10.00", "10.00", "10.00"),
        made_up("Selic", 2015, "12m", "10.00", "9.00", "9.00"),  # Focus 1,00; ingênuo 0,00
        made_up("Selic", 2016, "12m", "10.00", "8.00", "10.00"),  # Focus 0,00; ingênuo 2,00
        made_up("Selic", 2017, "12m", "10.00", "12.00", "11.00"),  # Focus 1,00; ingênuo 1,00
    ]

    assert section_rows(render(scores)) == ["| Selic | 12m | 1 | 1 | 2 | 4 |"]


def test_one_row_per_indicator_and_horizon():
    scores = [
        made_up("IPCA", 2014, "12m", "5.00", "5.20", "5.50"),
        made_up("IPCA", 2015, "1m", "5.00", "4.00", "4.00"),
        made_up("Selic", 2015, "12m", "10.00", "12.00", "10.20"),
    ]

    assert sorted(section_rows(render(scores))) == sorted([
        "| IPCA | 12m | 0 | 1 | 0 | 1 |",
        "| IPCA | 1m | 0 | 1 | 0 | 1 |",
        "| Selic | 12m | 1 | 0 | 0 | 1 |",
    ])


def test_years_without_forecast_or_naive_guess_are_ignored():
    scores = [
        made_up("Selic", 2014, "1m", None, "10.00", "11.00"),
        made_up("Selic", 2015, "1m", "10.00", None, "10.50"),
        made_up("Selic", 2016, "1m", "10.00", "12.00", "10.50"),
    ]

    assert section_rows(render(scores)) == ["| Selic | 1m | 1 | 0 | 0 | 1 |"]


def test_combination_without_any_comparable_year_has_no_row():
    scores = [
        made_up("Câmbio", 2014, "6m", None, "5.00", "5.20"),
        made_up("Câmbio", 2015, "6m", "5.00", None, "5.20"),
        made_up("Selic", 2015, "1m", "10.00", "12.00", "10.50"),
    ]

    assert section_rows(render(scores)) == ["| Selic | 1m | 1 | 0 | 0 | 1 |"]


def test_para_que_lado_and_maior_erro_sections_keep_their_content():
    # Not a new behaviour: a guard that the new section did not change the old ones.
    scores = [
        made_up("IPCA", 2014, "12m", "5.00", "5.20", "5.50"),
        made_up("IPCA", 2015, "12m", "5.00", "3.00", "4.00"),
    ]
    text = render(scores)
    side = text[text.index("## Para que lado"):text.index("## Maior erro")]
    biggest = text[text.index("## Maior erro"):text.index("## Limites")]

    assert [line for line in side.splitlines() if line.startswith("| ")] == [
        "| Indicador | Horizonte | Acima | Abaixo | Igual | Anos |",
        "| IPCA | 12m | 1 | 1 | 0 | 2 |",
    ]
    assert biggest.splitlines() == [
        "## Maior erro",
        "",
        "Ano em que o mercado mais errou, em valor absoluto.",
        "",
        "| Indicador | Horizonte | Ano | Erro |",
        "|---|---|---|---|",
        "| IPCA | 12m | 2015 | -1,00 |",
        "",
    ]


def test_recorded_years_count_each_side_by_absolute_error(recorded_gold):
    text = (recorded_gold / "relatorio.md").read_text("utf-8")
    expected = expected_rows(read(recorded_gold / "acertos.csv"))

    assert expected, "the recorded years have no comparable pair"
    assert set(section_rows(text)) == expected
