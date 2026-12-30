"""Clean layer: typed tables built from the raw responses, with the quality rules of spec 001.

Numbers are kept as `Decimal`, exactly as published. A value that does not exist is `None`
here and an empty field in the CSV, never zero. Nothing is written if a check fails.
"""

import csv
import io
import json
from collections.abc import Iterable
from dataclasses import astuple, dataclass, fields
from datetime import date
from decimal import Decimal
from pathlib import Path

from focus_factory.ingest import Request, is_stored, write_atomically
from focus_factory.sources import INDICATORS, LAST_YEAR

CUTOFF = date(LAST_YEAR, 12, 31)
# horizon -> month whose first survey is used
HORIZONS = {"12m": 1, "6m": 7, "1m": 12}
# indicator -> (series with the actual value, month and day that hold the value of the year)
ACTUALS = {"IPCA": ("13522", 12, 1), "Selic": ("432", 12, 31), "Câmbio": ("3698", 12, 1)}
IPCA_MONTHLY = "433"
IPCA_TOLERANCE = Decimal("0.01")


class QualityError(Exception):
    pass


@dataclass(frozen=True)
class Forecast:
    indicador: str
    ano: int
    horizonte: str
    data_pesquisa: date | None
    respondentes: int | None
    previsao: Decimal | None


@dataclass(frozen=True)
class Actual:
    indicador: str
    ano: int
    realizado: Decimal | None


@dataclass(frozen=True)
class Point:
    serie: str
    data: date
    valor: Decimal


@dataclass(frozen=True)
class Result:
    forecasts: int
    missing_forecasts: int
    actuals: int


def read_series(rows: Iterable[dict], cutoff: date) -> dict[date, Decimal]:
    """An SGS series as date -> value, without empty values or dates after the cut-off."""
    values: dict[date, Decimal] = {}
    for row in rows:
        day, month, year = (int(part) for part in row["data"].split("/"))
        when = date(year, month, day)
        if when > cutoff or row["valor"] in (None, ""):
            continue
        value = Decimal(row["valor"])
        if values.setdefault(when, value) != value:
            raise QualityError(f"two different values on {when}: {values[when]} and {value}")
    return values


def pick_forecasts(
    indicator: str, year: int, rows: Iterable[dict], cutoff: date
) -> list[Forecast]:
    """One forecast per horizon: the first survey from that month on, within the year."""
    surveys: dict[date, tuple[int | None, Decimal | None]] = {}
    for row in rows:
        when = date.fromisoformat(row["Data"])
        # baseCalculo 1 is a second sample of the same day (spec section 5).
        if row["baseCalculo"] != 0 or when.year != year or when > cutoff:
            continue
        median = None if row["Mediana"] is None else Decimal(str(row["Mediana"]))
        answer = (row["numeroRespondentes"], median)
        if surveys.setdefault(when, answer) != answer:
            raise QualityError(f"{indicator} {year}: two different surveys on {when}")

    forecasts = []
    for horizon, month in HORIZONS.items():
        when = min((day for day in surveys if day >= date(year, month, 1)), default=None)
        respondents, median = surveys.get(when, (None, None))
        forecasts.append(Forecast(indicator, year, horizon, when, respondents, median))
    return forecasts


def check_unique(forecasts: Iterable[Forecast]) -> None:
    seen = set()
    for forecast in forecasts:
        key = (forecast.indicador, forecast.ano, forecast.horizonte)
        if key in seen:
            raise QualityError(f"more than one forecast for {' '.join(map(str, key))}")
        seen.add(key)


def check_ipca(
    monthly: dict[date, Decimal], accumulated: dict[date, Decimal], years: Iterable[int]
) -> None:
    """Two official series must agree: 12 compounded months and the accumulated figure."""
    for year in years:
        official = accumulated.get(date(year, 12, 1))
        if official is None:
            continue
        factor = Decimal(1)
        for month in range(1, 13):
            value = monthly.get(date(year, month, 1))
            if value is None:
                raise QualityError(f"IPCA {year}: month {month} is missing in series 433")
            factor *= 1 + value / 100
        compounded = (factor - 1) * 100
        if abs(compounded - official) > IPCA_TOLERANCE:
            raise QualityError(
                f"IPCA {year}: 12 months compound to {compounded:.4f}, series 13522 says {official}"
            )


def load(request: Request, raw_dir: Path):
    body_path = raw_dir / request.source / f"{request.name}.json"
    meta_path = body_path.with_suffix(".meta.json")
    if not is_stored(request, body_path, meta_path):
        raise QualityError(
            f"raw data missing or damaged: {request.source}/{request.name}; run ingest first"
        )
    return json.loads(body_path.read_bytes().decode("utf-8-sig"), parse_float=Decimal)


def to_csv(kind: type, records: Iterable) -> bytes:
    text = io.StringIO()
    writer = csv.writer(text, lineterminator="\n")
    writer.writerow(field.name for field in fields(kind))
    # csv writes None as an empty field, which is how "missing" is shown.
    writer.writerows(astuple(record) for record in records)
    return text.getvalue().encode("utf-8")


def clean(
    requests: Iterable[Request], raw_dir: Path, out_dir: Path, *, cutoff: date = CUTOFF
) -> Result:
    surveys = []
    rows: dict[str, list] = {}
    for request in requests:
        payload = load(request, raw_dir)
        if request.source == "olinda":
            prefix, year = request.name.split("_")
            surveys.append((INDICATORS[prefix][0], int(year), payload["value"]))
        else:
            rows.setdefault(request.name.split("_")[0], []).extend(payload)
    series = {code: read_series(values, cutoff) for code, values in rows.items()}

    def needed(code: str) -> dict[date, Decimal]:
        if code not in series:
            raise QualityError(f"series {code} was not loaded")
        return series[code]

    forecasts: list[Forecast] = []
    actuals: list[Actual] = []
    for indicator, year, survey_rows in surveys:
        forecasts += pick_forecasts(indicator, year, survey_rows, cutoff)
        code, month, day = ACTUALS[indicator]
        # A year that is not over yet has no actual, even if part of it is published.
        over = date(year, 12, 31) <= cutoff
        value = needed(code).get(date(year, month, day))
        actuals.append(Actual(indicator, year, value if over else None))

    check_unique(forecasts)
    ipca_years = [a.ano for a in actuals if a.indicador == "IPCA" and a.realizado is not None]
    if ipca_years:
        check_ipca(needed(IPCA_MONTHLY), needed("13522"), ipca_years)

    out_dir.mkdir(parents=True, exist_ok=True)
    write_atomically(out_dir / "forecasts.csv", to_csv(Forecast, forecasts))
    write_atomically(out_dir / "actuals.csv", to_csv(Actual, actuals))
    points = [
        Point(code, day, value)
        for code in sorted(series)
        for day, value in sorted(series[code].items())
    ]
    write_atomically(out_dir / "series.csv", to_csv(Point, points))
    missing = sum(f.previsao is None for f in forecasts)
    return Result(len(forecasts), missing, len(actuals))
