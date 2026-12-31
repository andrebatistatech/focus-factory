"""The report in Markdown (Portuguese). Every average is shown with how many years it has."""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from focus_factory.rules import is_hit

HORIZONS = ("12m", "6m", "1m")


@dataclass(frozen=True)
class Summary:
    indicador: str
    horizonte: str
    anos: int
    erro_medio: Decimal
    erro_abs_medio: Decimal
    acertos: int
    erro_abs_ingenuo: Decimal
    acertos_ingenuo: int


def mean(values: list[Decimal]) -> Decimal:
    return sum(values) / len(values)


def summarize(scores: Iterable) -> list[Summary]:
    """Forecast and naive guess are compared on the same years: those that have both."""
    groups: dict[tuple[str, str], list] = {}
    for s in scores:
        if s.erro is not None and s.ingenuo is not None:
            groups.setdefault((s.indicador, s.horizonte), []).append(s)
    return [
        Summary(
            indicator,
            horizon,
            anos=len(rows),
            erro_medio=mean([s.erro for s in rows]),
            erro_abs_medio=mean([s.erro_abs for s in rows]),
            acertos=sum(s.acertou == "sim" for s in rows),
            erro_abs_ingenuo=mean([s.erro_abs_ingenuo for s in rows]),
            acertos_ingenuo=sum(
                is_hit(indicator, s.ingenuo, s.realizado - s.ingenuo) for s in rows
            ),
        )
        for (indicator, horizon), rows in groups.items()
    ]


def br(value: Decimal | None, places: int = 2, signed: bool = False) -> str:
    if value is None:
        return "—"
    text = f"{value:{'+' if signed else ''}.{places}f}"
    return text.replace(".", ",")


def table(header: list[str], rows: Iterable[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return [*lines, ""]


def render(scores: list) -> str:
    indicators = list(dict.fromkeys(s.indicador for s in scores))
    lines = [
        "# O mercado acerta?",
        "",
        "Erro = realizado − previsão: positivo quer dizer que o mercado previu **menos** do que",
        "aconteceu. Acerto: erro absoluto de até 0,5 ponto (IPCA e Selic) ou 5% (câmbio).",
        "O palpite ingênuo é \"fica como está\", com o que já se sabia no dia da pesquisa.",
        "IPCA e Selic em pontos percentuais; câmbio em R$ por US$.",
        "",
        "## Resumo",
        "",
    ]
    lines += table(
        ["Indicador", "Horizonte", "Anos", "Erro médio", "Erro absoluto médio", "Acertos",
         "Ingênuo: erro absoluto médio", "Ingênuo: acertos"],
        ([s.indicador, s.horizonte, str(s.anos), br(s.erro_medio, signed=True),
          br(s.erro_abs_medio), f"{s.acertos} de {s.anos}", br(s.erro_abs_ingenuo),
          f"{s.acertos_ingenuo} de {s.anos}"] for s in summarize(scores)),
    )

    lines += ["## Câmbio em percentual", "", "Erro dividido pela previsão.", ""]
    shares: dict[str, list[Decimal]] = {}
    for s in scores:
        if s.indicador == "Câmbio" and s.erro is not None:
            shares.setdefault(s.horizonte, []).append(100 * s.erro / s.previsao)
    lines += table(
        ["Horizonte", "Anos", "Erro médio", "Erro absoluto médio"],
        ([h, str(len(v)), br(mean(v), 1, signed=True) + "%", br(mean([abs(x) for x in v]), 1) + "%"]
         for h, v in shares.items()),
    )

    lines += [
        "## O erro diminui ao longo do ano?",
        "",
        "Erro absoluto médio somente nos anos que têm os três horizontes, para comparar os",
        "mesmos anos.",
        "",
    ]
    by_year: dict[tuple[str, int], dict[str, object]] = {}
    for s in scores:
        by_year.setdefault((s.indicador, s.ano), {})[s.horizonte] = s
    rows = []
    for indicator in indicators:
        complete = [
            year for (name, _), year in by_year.items()
            if name == indicator
            and all(h in year and year[h].erro is not None for h in HORIZONS)
        ]
        if complete:
            rows.append([indicator, str(len(complete))]
                        + [br(mean([y[h].erro_abs for y in complete])) for h in HORIZONS])
    lines += table(["Indicador", "Anos", *HORIZONS], rows)

    lines += ["## Ano a ano", "", "Cada célula: previsão (erro). — quer dizer que não há dado.", ""]
    for indicator in indicators:
        places = 4 if indicator == "Câmbio" else 2
        rows = []
        for (name, year), horizons in by_year.items():
            if name != indicator:
                continue
            actual = next(iter(horizons.values())).realizado
            row = [str(year), br(actual, places)]
            for h in HORIZONS:
                s = horizons.get(h)
                if s is None or s.previsao is None:
                    row.append("—")
                else:
                    error = br(s.erro, places, signed=True)
                    if indicator == "Câmbio" and s.erro is not None:
                        error += f"; {br(100 * s.erro / s.previsao, 1, signed=True)}%"
                    row.append(f"{br(s.previsao, places)} ({error})")
            rows.append(row)
        lines += [f"### {indicator}", ""] + table(["Ano", "Realizado", *HORIZONS], rows)

    worst: dict[tuple[str, str], object] = {}
    for s in scores:
        if s.erro is None:
            continue
        key = (s.indicador, s.horizonte)
        if key not in worst or (abs(s.erro), s.ano) > (abs(worst[key].erro), worst[key].ano):
            worst[key] = s
    side: dict[tuple[str, str], list[int]] = {}
    for s in scores:
        if s.erro is None:
            continue
        counts = side.setdefault((s.indicador, s.horizonte), [0, 0, 0])
        counts[0 if s.erro > 0 else 1 if s.erro < 0 else 2] += 1
    duel: dict[tuple[str, str], list[int]] = {}
    for s in scores:
        if s.erro_abs is None or s.erro_abs_ingenuo is None:
            continue
        counts = duel.setdefault((s.indicador, s.horizonte), [0, 0, 0])
        if s.erro_abs < s.erro_abs_ingenuo:
            counts[0] += 1
        elif s.erro_abs > s.erro_abs_ingenuo:
            counts[1] += 1
        else:
            counts[2] += 1
    lines += [
        "## Focus ou palpite ingênuo",
        "",
        "Anos em que o erro absoluto do Focus ficou menor, maior ou igual ao do palpite ingênuo.",
        "",
    ]
    lines += table(
        ["Indicador", "Horizonte", "Focus melhor", "Ingênuo melhor", "Empate", "Anos"],
        ([i, h, str(a), str(b), str(c), str(a + b + c)]
         for (i, h), (a, b, c) in duel.items()),
    )

    lines += [
        "## Para que lado",
        "",
        "Anos em que o realizado ficou acima, abaixo ou igual à previsão.",
        "",
    ]
    lines += table(
        ["Indicador", "Horizonte", "Acima", "Abaixo", "Igual", "Anos"],
        ([i, h, str(a), str(b), str(c), str(a + b + c)]
         for (i, h), (a, b, c) in side.items()),
    )

    lines += ["## Maior erro", "", "Ano em que o mercado mais errou, em valor absoluto.", ""]
    lines += table(
        ["Indicador", "Horizonte", "Ano", "Erro"],
        ([s.indicador, s.horizonte, str(s.ano),
          br(s.erro, 4 if s.indicador == "Câmbio" else 2, signed=True)]
         for s in worst.values()),
    )

    lines += [
        "## Limites",
        "",
        "- O câmbio começa em 2021: poucos anos servem para descrever, não para concluir.",
        "- Anos de choque puxam a média; veja o ano a ano.",
        "- Errar não significa incompetência: compare com o palpite ingênuo.",
        "",
    ]
    return "\n".join(lines)
