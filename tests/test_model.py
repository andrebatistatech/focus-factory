"""Acceptance criteria CA-08 to CA-10 of spec 001, on recorded API responses."""

import csv
from datetime import date
from decimal import Decimal

import pytest
from test_clean import recorded_raw, table

from focus_factory.clean import clean
from focus_factory.model import build_model, naive_guess, score
from focus_factory.report import render, summarize
from focus_factory.sources import all_requests

D = Decimal

# Section 8 of the spec: actual, then forecast and error for 12m, 6m and 1m.
ANSWER_KEY = """
IPCA   2021 10.06  3.32   +6.74   6.0052 +4.0548 10.17  -0.11
IPCA   2022 5.79   5.0296 +0.7604 7.9622 -2.1722 5.9116 -0.1216
IPCA   2023 4.62   5.3005 -0.6805 4.9755 -0.3555 4.5379 +0.0821
IPCA   2024 4.83   3.90   +0.93   4.0094 +0.8206 4.7275 +0.1025
IPCA   2025 4.26   4.9944 -0.7344 5.1945 -0.9345 4.4306 -0.1706
Selic  2021 9.25   3.25   +6.00   6.50   +2.75   9.25   0.00
Selic  2022 13.75  11.50  +2.25   13.75  0.00    13.75  0.00
Selic  2023 11.75  12.25  -0.50   12.00  -0.25   11.75  0.00
Selic  2024 12.25  9.00   +3.25   10.50  +1.75   11.75  +0.50
Selic  2025 15.00  15.00  0.00    15.00  0.00    15.00  0.00
Câmbio 2021 5.6514 5.00   +0.6514 5.08   +0.5714 5.50   +0.1514
Câmbio 2022 5.2424 5.60   -0.3576 5.0925 +0.1499 5.2721 -0.0297
Câmbio 2023 4.8972 5.275  -0.3778 5.00   -0.1028 4.99   -0.0928
Câmbio 2024 6.0970 5.00   +1.0970 5.20   +0.8970 5.705  +0.3920
Câmbio 2025 5.4531 5.9997 -0.5466 5.70   -0.2469 5.40   +0.0531
"""

NEEDED = [
    f"{r.source}/{r.name}"
    for r in all_requests()
    if (r.source == "olinda" and r.name[-4:] >= "2021")
    or r.name.startswith(("13522_", "433_", "432_2020", "3698_", "1_"))
]


@pytest.fixture(scope="module")
def model(tmp_path_factory):
    root = tmp_path_factory.mktemp("data")
    requests = recorded_raw(root / "raw", *NEEDED)
    clean(requests, root / "raw", root / "clean")
    build_model(root / "clean", root / "gold")
    return root / "gold"


# CA-08
def test_table_reproduces_the_answer_key(model):
    rows = {(r["indicador"], r["ano"], r["horizonte"]): r for r in table(model / "acertos.csv")}
    lines = ANSWER_KEY.split("\n")[1:-1]

    for line in lines:
        indicator, year, actual, *pairs = line.split()
        cells = zip(("12m", "6m", "1m"), pairs[::2], pairs[1::2], strict=True)
        for horizon, forecast, error in cells:
            row = rows[indicator, year, horizon]
            assert (D(row["realizado"]), D(row["previsao"]), D(row["erro"])) == (
                D(actual), D(forecast), D(error)
            ), (indicator, year, horizon)
    assert len(rows) == len(lines) * 3 == 45


def test_columns_are_the_ones_in_the_spec(model):
    with (model / "acertos.csv").open(encoding="utf-8", newline="") as file:
        header = next(csv.reader(file))
    assert header == [
        "indicador", "ano", "horizonte", "data_pesquisa", "respondentes", "previsao", "ingenuo",
        "realizado", "erro", "erro_abs", "acertou", "erro_abs_ingenuo",
    ]


# CA-09: IPCA of a month is only published in the following month.
def test_naive_ipca_is_the_figure_from_two_months_before():
    series = {"13522": {date(2023, 11, 1): D("4.68"), date(2023, 12, 1): D("4.62"),
                        date(2024, 1, 1): D("4.51")}}

    assert naive_guess("IPCA", date(2024, 1, 2), series) == D("4.68")


# CA-09
def test_naive_selic_and_exchange_rate_ignore_later_days():
    survey = date(2024, 7, 1)
    series = {
        "432": {date(2024, 6, 30): D("10.50"), survey: D("10.50"), date(2024, 9, 19): D("10.75")},
        "1": {date(2024, 6, 28): D("5.55"), survey: D("5.65"), date(2024, 7, 2): D("5.70")},
    }

    assert naive_guess("Selic", survey, series) == D("10.50")
    # The rate of the survey day is not known yet: previous business day.
    assert naive_guess("Câmbio", survey, series) == D("5.55")


def test_naive_guess_is_missing_rather_than_old():
    series = {"1": {date(2024, 1, 2): D("4.90")}}

    assert naive_guess("Câmbio", date(2024, 7, 1), series) is None


def test_hit_tolerance_is_absolute_for_rates_and_relative_for_the_exchange_rate():
    def hit(indicator, forecast, actual):
        survey = date(2024, 12, 2)
        return score(indicator, 2024, "1m", survey, 1, D(forecast), None, D(actual)).acertou

    assert (hit("IPCA", "4.00", "4.50"), hit("IPCA", "4.00", "4.51")) == ("sim", "não")
    assert (hit("Câmbio", "5.00", "5.25"), hit("Câmbio", "5.00", "5.26")) == ("sim", "não")


# CA-07 again, now in the output.
def test_missing_forecast_has_no_error_and_no_verdict():
    row = score("Selic", 2015, "1m", None, None, None, None, D("14.25"))

    assert (row.erro, row.erro_abs, row.acertou, row.erro_abs_ingenuo) == (None,) * 4


def made_up(year, forecast):
    forecast = None if forecast is None else D(forecast)
    return score("Selic", year, "1m", None, None, forecast, D("10"), D("11"))


# CA-10
def test_every_average_comes_with_its_number_of_years():
    scores = [made_up(2014, "11"), made_up(2015, None), made_up(2016, "13")]

    (line,) = summarize(scores)

    assert (line.anos, line.acertos, line.erro_medio, line.erro_abs_medio) == (2, 1, D(-1), D(1))
    assert "| Selic | 1m | 2 |" in render(scores)


# CA-10
def test_report_of_the_recorded_years_states_them(model):
    text = (model / "relatorio.md").read_text("utf-8")

    for indicator in ("IPCA", "Selic", "Câmbio"):
        for horizon in ("12m", "6m", "1m"):
            assert f"| {indicator} | {horizon} | 5 |" in text


# Spec section 4: the exchange rate error is also shown as a share of the forecast.
def test_report_shows_the_exchange_rate_error_in_percent(model):
    text = (model / "relatorio.md").read_text("utf-8")

    assert "## Câmbio em percentual" in text
    # 2021, 12m: 0.6514 over a forecast of 5.00.
    assert "5,0000 (+0,6514; +13,0%)" in text
