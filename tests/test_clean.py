"""Acceptance criteria CA-04 to CA-07 of spec 001, on recorded API responses."""

import csv
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from focus_factory.clean import (
    QualityError,
    check_ipca,
    check_unique,
    clean,
    pick_forecasts,
    read_series,
)
from focus_factory.ingest import ingest
from focus_factory.sources import all_requests

RECORDED = Path(__file__).parent / "fixtures" / "raw"
CUTOFF = date(2025, 12, 31)


def recorded(name):
    return json.loads((RECORDED / f"{name}.json").read_bytes(), parse_float=Decimal)


def series(code):
    rows = [row for path in sorted((RECORDED / "sgs").glob(f"{code}_*.json"))
            for row in json.loads(path.read_bytes())]
    return read_series(rows, CUTOFF)


def survey(day, median="4.0", base=0, respondents=100):
    return {
        "Data": day,
        "Mediana": None if median is None else Decimal(median),
        "baseCalculo": base,
        "numeroRespondentes": respondents,
    }


def recorded_raw(raw, *names):
    """A raw layer built by the real ingestion, answered by the recorded files."""
    requests = [r for r in all_requests() if f"{r.source}/{r.name}" in names]
    assert len(requests) == len(names)
    bodies = {r.url: (RECORDED / r.source / f"{r.name}.json").read_bytes() for r in requests}
    ingest(requests, raw, fetch=bodies.__getitem__)
    return requests


def table(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


# CA-04
def test_one_forecast_per_horizon_from_the_first_survey_with_the_30_day_sample():
    forecasts = pick_forecasts("IPCA", 2024, recorded("olinda/ipca_2024")["value"], CUTOFF)

    assert [f.horizonte for f in forecasts] == ["12m", "6m", "1m"]
    assert [f.data_pesquisa for f in forecasts] == [
        date(2024, 1, 2), date(2024, 7, 1), date(2024, 12, 2)
    ]
    # Values from the answer key in section 8 of the spec.
    assert [f.previsao for f in forecasts] == [
        Decimal("3.90"), Decimal("4.0094"), Decimal("4.7275")
    ]


# CA-04
def test_repeated_rows_are_one_forecast_and_conflicting_rows_are_an_error():
    row = survey("2024-01-02")
    forecasts = pick_forecasts("IPCA", 2024, [row, dict(row)], CUTOFF)
    check_unique(forecasts)
    assert len(forecasts) == 3

    with pytest.raises(QualityError, match="IPCA 2024.*2024-01-02"):
        pick_forecasts("IPCA", 2024, [row, survey("2024-01-02", "5.0")], CUTOFF)


# CA-04
def test_two_forecasts_for_the_same_key_are_refused():
    forecasts = pick_forecasts("IPCA", 2024, [survey("2024-01-02")], CUTOFF)

    with pytest.raises(QualityError, match="IPCA 2024 12m"):
        check_unique(forecasts + forecasts[:1])


# CA-05
def test_nothing_after_the_cutoff_is_used():
    rows = [{"data": "31/12/2025", "valor": "15.00"}, {"data": "27/01/2027", "valor": "14.00"}]
    assert list(read_series(rows, CUTOFF)) == [date(2025, 12, 31)]

    early = pick_forecasts("IPCA", 2024, recorded("olinda/ipca_2024")["value"], date(2024, 6, 30))
    assert [f.data_pesquisa for f in early] == [date(2024, 1, 2), None, None]


# CA-05: a year that is not over on the cut-off date has no actual value yet.
def test_open_year_has_no_actual(tmp_path):
    requests = recorded_raw(tmp_path / "raw", "olinda/ipca_2024", "sgs/13522_2020_2025",
                            "sgs/433_2020_2025")

    clean(requests, tmp_path / "raw", tmp_path / "clean", cutoff=date(2024, 6, 30))

    assert table(tmp_path / "clean" / "actuals.csv") == [
        {"indicador": "IPCA", "ano": "2024", "realizado": ""}
    ]


# CA-06
def test_compounded_monthly_ipca_matches_the_official_year_for_every_year():
    check_ipca(series("433"), series("13522"), range(2001, 2026))


# CA-06
def test_ipca_that_does_not_match_is_an_error():
    accumulated = series("13522")
    accumulated[date(2024, 12, 1)] += Decimal("0.02")

    with pytest.raises(QualityError, match="IPCA 2024"):
        check_ipca(series("433"), accumulated, [2024])


# CA-06: a missing month would make the comparison meaningless.
def test_ipca_with_a_missing_month_is_an_error():
    monthly = series("433")
    del monthly[date(2024, 3, 1)]

    with pytest.raises(QualityError, match="IPCA 2024"):
        check_ipca(monthly, series("13522"), [2024])


# CA-07: in 2015 the Selic survey stopped in November, after the last Copom meeting.
def test_missing_forecast_is_empty_not_zero(tmp_path):
    requests = recorded_raw(tmp_path / "raw", "olinda/selic_2015")

    with pytest.raises(QualityError, match="432"):
        clean(requests, tmp_path / "raw", tmp_path / "clean")

    requests += recorded_raw(tmp_path / "raw", "sgs/432_2020_2025")
    clean(requests, tmp_path / "raw", tmp_path / "clean")

    last = table(tmp_path / "clean" / "forecasts.csv")[-1]
    assert last == {"indicador": "Selic", "ano": "2015", "horizonte": "1m",
                    "data_pesquisa": "", "respondentes": "", "previsao": ""}
    assert table(tmp_path / "clean" / "actuals.csv")[0]["realizado"] == ""


# CA-07
def test_empty_values_stay_empty():
    forecasts = pick_forecasts(
        "IPCA", 2024, [survey("2024-01-02", median=None, respondents=None)], CUTOFF
    )
    assert (forecasts[0].previsao, forecasts[0].respondentes) == (None, None)
    assert read_series([{"data": "01/12/2024", "valor": ""}], CUTOFF) == {}


def test_missing_raw_data_stops_before_writing(tmp_path):
    requests = [r for r in all_requests() if r.name == "ipca_2024"]

    with pytest.raises(QualityError, match="ingest"):
        clean(requests, tmp_path / "raw", tmp_path / "clean")

    assert not (tmp_path / "clean").exists()
