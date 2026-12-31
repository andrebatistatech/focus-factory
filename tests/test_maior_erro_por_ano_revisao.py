"""Review of "Maior erro por indicador e horizonte": a tie in absolute value goes to the most
recent year whatever the order of the input (the existing test only gives the newest year first)."""

from decimal import Decimal

import pytest

from focus_factory.model import score
from focus_factory.report import render

D = Decimal


def made_up(indicator, year, horizon, forecast, actual):
    return score(indicator, year, horizon, None, None, D(forecast), None, D(actual))


def data_rows(text):
    start = text.index("## Maior erro")
    section = text[start:text.index("## Limites")].splitlines()
    return [
        line for line in section
        if line.startswith("| ") and not line.startswith("| Indicador")
    ]


@pytest.mark.parametrize("order", [(2014, 2016), (2016, 2014)])
def test_tie_goes_to_the_most_recent_year_in_either_input_order(order):
    errors = {2014: ("10.00", "12.00"), 2016: ("10.00", "8.00")}  # +2 and -2
    scores = [made_up("Selic", year, "1m", *errors[year]) for year in order]

    assert data_rows(render(scores)) == ["| Selic | 1m | 2016 | -2,00 |"]
