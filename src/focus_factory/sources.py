"""What to download, as defined by spec 001. No network access here."""

from urllib.parse import quote

from focus_factory.ingest import Request

OLINDA = (
    "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/"
    "ExpectativasMercadoAnuais"
)
SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados"

# Closed years only: fixed ranges give the same URLs, and the same data, on any day.
LAST_YEAR = 2025
# The API accepts at most 10 years per query on daily series.
WINDOW_YEARS = 10
# Far above the few hundred rows of one indicator and year; reaching it means truncation.
ROW_LIMIT = 10_000

# file name prefix -> (name in the API, first year in scope)
INDICATORS = {"ipca": ("IPCA", 2001), "selic": ("Selic", 2001), "cambio": ("Câmbio", 2021)}

# series code -> first year needed (the naive guess looks back before the first forecast)
SERIES = {13522: 2000, 433: 2000, 432: 2000, 3698: 2021, 1: 2020}


def expectation_requests():
    for prefix, (indicator, first_year) in INDICATORS.items():
        for year in range(first_year, LAST_YEAR + 1):
            condition = (
                f"Indicador eq '{indicator}' and DataReferencia eq '{year}' "
                f"and Data ge '{year}-01-01' and Data le '{year}-12-31'"
            )
            url = (
                f"{OLINDA}?$filter={quote(condition)}&$orderby=Data"
                f"&$top={ROW_LIMIT}&$format=json"
            )
            yield Request("olinda", f"{prefix}_{year}", url, ROW_LIMIT)


def series_requests():
    for code, first_year in SERIES.items():
        for start in range(first_year, LAST_YEAR + 1, WINDOW_YEARS):
            end = min(start + WINDOW_YEARS - 1, LAST_YEAR)
            url = (
                f"{SGS.format(code=code)}?formato=json"
                f"&dataInicial=01/01/{start}&dataFinal=31/12/{end}"
            )
            yield Request("sgs", f"{code}_{start}_{end}", url)


def all_requests() -> list[Request]:
    return [*expectation_requests(), *series_requests()]
