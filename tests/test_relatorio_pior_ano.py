"""Acceptance criteria of "Maior erro por indicador e horizonte": the report's "## Maior erro"
section, on made-up scores and on the recorded years."""

from decimal import Decimal

import pytest
from test_clean import recorded_raw
from test_model import NEEDED

from focus_factory.clean import clean
from focus_factory.model import build_model, score
from focus_factory.report import render

D = Decimal


def made_up(indicator, year, horizon, forecast, actual):
    forecast = None if forecast is None else D(forecast)
    return score(indicator, year, horizon, None, None, forecast, None, D(actual))


def data_rows(text):
    """The rows of the "## Maior erro" table, without its header."""
    assert "## Maior erro" in text, "the report has no '## Maior erro' section"
    start = text.index("## Maior erro")
    section = text[start:text.index("## Limites")].splitlines()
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


def test_section_comes_before_limits_and_has_the_four_columns():
    text = render([made_up("IPCA", 2014, "12m", "5.00", "5.50")])

    assert text.index("## Maior erro") < text.index("## Limites")
    assert "| Indicador | Horizonte | Ano | Erro |" in text.splitlines()


def test_one_row_per_indicator_and_horizon_with_the_largest_absolute_error():
    scores = [
        made_up("IPCA", 2014, "12m", "5.00", "5.50"),
        made_up("IPCA", 2015, "12m", "5.00", "4.00"),
        made_up("IPCA", 2015, "1m", "5.00", "5.10"),
        made_up("Selic", 2015, "12m", "10.00", "10.20"),
    ]

    assert set(data_rows(render(scores))) == {
        "| IPCA | 12m | 2015 | -1,00 |",
        "| IPCA | 1m | 2015 | +0,10 |",
        "| Selic | 12m | 2015 | +0,20 |",
    }


def test_largest_error_is_chosen_by_absolute_value_not_by_sign():
    scores = [
        made_up("Selic", 2014, "1m", "10.00", "11.00"),  # +1
        made_up("Selic", 2015, "1m", "14.00", "11.00"),  # -3
        made_up("Selic", 2016, "1m", "10.00", "12.00"),  # +2
    ]

    assert data_rows(render(scores)) == ["| Selic | 1m | 2015 | -3,00 |"]


def test_tie_in_absolute_value_goes_to_the_most_recent_year():
    scores = [
        made_up("Selic", 2016, "1m", "10.00", "8.00"),  # -2
        made_up("Selic", 2014, "1m", "10.00", "12.00"),  # +2
    ]

    assert data_rows(render(scores)) == ["| Selic | 1m | 2016 | -2,00 |"]


def test_years_without_forecast_are_ignored():
    scores = [
        made_up("Selic", 2014, "1m", None, "11.00"),
        made_up("Selic", 2015, "1m", "10.00", "10.50"),
    ]

    assert data_rows(render(scores)) == ["| Selic | 1m | 2015 | +0,50 |"]


def test_combination_without_any_error_has_no_row():
    scores = [
        made_up("Câmbio", 2014, "6m", None, "5.00"),
        made_up("Câmbio", 2015, "6m", None, "5.20"),
        made_up("Selic", 2015, "1m", "10.00", "10.50"),
    ]

    assert data_rows(render(scores)) == ["| Selic | 1m | 2015 | +0,50 |"]


def test_exchange_rate_error_has_four_decimal_places_and_the_rest_two():
    scores = [
        made_up("Câmbio", 2024, "12m", "5.00", "6.0970"),
        made_up("IPCA", 2024, "12m", "4.00", "4.05"),
    ]

    rows = data_rows(render(scores))

    assert "| Câmbio | 12m | 2024 | +1,0970 |" in rows
    assert "| IPCA | 12m | 2024 | +0,05 |" in rows


def test_recorded_years_pick_the_largest_error_of_each_combination(recorded_text):
    rows = data_rows(recorded_text)

    assert len(rows) == 9
    for expected in (
        "| IPCA | 12m | 2021 | +6,74 |",
        "| IPCA | 6m | 2021 | +4,05 |",
        "| IPCA | 1m | 2025 | -0,17 |",
        "| Selic | 12m | 2021 | +6,00 |",
        "| Selic | 6m | 2021 | +2,75 |",
        "| Selic | 1m | 2024 | +0,50 |",
        "| Câmbio | 12m | 2024 | +1,0970 |",
        "| Câmbio | 6m | 2024 | +0,8970 |",
        "| Câmbio | 1m | 2024 | +0,3920 |",
    ):
        assert expected in rows
