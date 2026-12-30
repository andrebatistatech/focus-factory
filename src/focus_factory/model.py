"""Analytic layer: each forecast next to what happened and to a naive guess (spec 001).

Reads only the clean tables. The naive guess is "it stays as it is", using nothing that was
not yet known on the day of the survey.
"""

import csv
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from focus_factory.clean import to_csv
from focus_factory.ingest import write_atomically
from focus_factory.report import render
from focus_factory.rules import is_hit

# A daily value older than this is not "the current one": report it as missing instead.
MAX_AGE = timedelta(days=10)

Series = dict[str, dict[date, Decimal]]


@dataclass(frozen=True)
class Score:
    indicador: str
    ano: int
    horizonte: str
    data_pesquisa: date | None
    respondentes: int | None
    previsao: Decimal | None
    ingenuo: Decimal | None
    realizado: Decimal | None
    erro: Decimal | None
    erro_abs: Decimal | None
    acertou: str | None  # "sim" or "não"
    erro_abs_ingenuo: Decimal | None


def latest(values: dict[date, Decimal], until: date) -> Decimal | None:
    day = max((d for d in values if until - MAX_AGE <= d <= until), default=None)
    return values.get(day)


def naive_guess(indicator: str, survey: date, series: Series) -> Decimal | None:
    if indicator == "IPCA":
        # A month's IPCA comes out in the next month, so two months back is surely known.
        year, month = divmod(survey.year * 12 + survey.month - 1 - 2, 12)
        return series["13522"].get(date(year, month + 1, 1))
    if indicator == "Selic":
        return latest(series["432"], survey)
    return latest(series["1"], survey - timedelta(days=1))


def score(indicator, year, horizon, survey, respondents, forecast, naive, actual) -> Score:
    error = None if forecast is None or actual is None else actual - forecast
    return Score(
        indicator, year, horizon, survey, respondents, forecast, naive, actual,
        erro=error,
        erro_abs=None if error is None else abs(error),
        acertou=None if error is None else "sim" if is_hit(indicator, forecast, error) else "não",
        erro_abs_ingenuo=None if naive is None or actual is None else abs(actual - naive),
    )


def read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def number(text: str) -> Decimal | None:
    return Decimal(text) if text else None


def build_model(clean_dir: Path, out_dir: Path) -> int:
    series: Series = {}
    for row in read(clean_dir / "series.csv"):
        series.setdefault(row["serie"], {})[date.fromisoformat(row["data"])] = Decimal(row["valor"])
    actuals = {
        (r["indicador"], r["ano"]): number(r["realizado"]) for r in read(clean_dir / "actuals.csv")
    }

    scores = []
    for row in read(clean_dir / "forecasts.csv"):
        indicator = row["indicador"]
        survey = date.fromisoformat(row["data_pesquisa"]) if row["data_pesquisa"] else None
        scores.append(score(
            indicator,
            int(row["ano"]),
            row["horizonte"],
            survey,
            int(row["respondentes"]) if row["respondentes"] else None,
            number(row["previsao"]),
            None if survey is None else naive_guess(indicator, survey, series),
            actuals[indicator, row["ano"]],
        ))

    out_dir.mkdir(parents=True, exist_ok=True)
    write_atomically(out_dir / "acertos.csv", to_csv(Score, scores))
    write_atomically(out_dir / "relatorio.md", render(scores).encode("utf-8"))
    return len(scores)
