"""The observer page (spec 004): plain HTML, no script, nothing external.

Everything that comes from the records goes through `escape`: agents write some of it.
"""

import re
from datetime import UTC, datetime
from decimal import Decimal
from html import escape

from observer.graph import Card, draw
from observer.read import Run, number

STEPS = ("testa", "implementa", "revisa", "corrige", "gate")
NO_DATA = "sem dado"
STATUS = {
    "rodando": ("●", "em andamento"),
    "aprovada": ("✓", "aprovada no gate, ainda fora da main"),
    "aceita": ("✓✓", "aceita: está na main"),
    "falhou": ("✕", "falhou"),
    "desconhecida": ("?", NO_DATA),
}
STATES = {"feito": "✓", "atual": "●", "falhou": "✕", "pendente": "○", "dispensada": "–"}
STYLE = """
:root { color-scheme: dark; --page:#0b0b0b; --card:#191919; --ink:#efefef; --soft:#9c9c9c;
  --line:#303030; --bar:#338ced; --good:#0aac23; --bad:#dc3c3d; --warn:#fbb315; }
* { box-sizing: border-box; }
body { margin:0; padding:24px; background:var(--page); color:var(--ink);
  font:14px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; }
main { max-width:980px; margin:0 auto; }
h1 { font-size:22px; margin:0 0 4px; } h2 { font-size:15px; margin:0; overflow-wrap:anywhere; }
.soft { color:var(--soft); }
.tiles { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:8px;
  margin:16px 0; }
.tile, section { background:var(--card); border:1px solid var(--line); border-radius:8px; }
.tile { padding:12px; } .tile strong { display:block; font-size:20px; }
section { padding:16px; margin-bottom:16px; }
.badge { display:inline-block; border:1px solid var(--line); border-left:4px solid var(--soft);
  border-radius:4px; padding:2px 8px; margin:6px 0; }
.aceita, .aprovada { border-left-color:var(--good); } .falhou { border-left-color:var(--bad); }
.rodando { border-left-color:var(--bar); }
.graph { display:block; width:100%; min-width:720px; margin:14px 0; }
.graph rect { fill:var(--page); stroke:var(--line); stroke-width:1.5; }
.graph text { fill:var(--soft); text-anchor:middle; font-size:12px; }
.graph text.strong { fill:var(--ink); font-weight:600; }
.graph path { fill:none; stroke:var(--soft); stroke-width:1.5; }
.graph path[data-edge="retorno"] { stroke-dasharray:4 4; }
.graph polygon { fill:var(--soft); }
g[data-state="feito"] rect, g[data-state="aceita"] rect,
g[data-state="aprovada"] rect { stroke:var(--good); }
g[data-state="falhou"] rect { stroke:var(--bad); }
g[data-state="atual"] rect, g[data-state="rodando"] rect { stroke:var(--bar); stroke-width:3; }
g[data-state="pendente"] rect, g[data-state="dispensada"] rect { stroke-dasharray:5 5; }
g[data-state="atual"] path[data-edge="delegou"] { stroke:var(--bar); stroke-width:3;
  stroke-dasharray:9 7; animation:flow .6s linear infinite; }
g[data-state="atual"] polygon { fill:var(--bar); }
@keyframes flow { to { stroke-dashoffset:-16; } }
@media (prefers-reduced-motion: reduce) {
  g[data-state="atual"] path { animation:none !important; } }
.failures { border-left:4px solid var(--bad); padding:0 0 0 12px; margin:0 0 14px; }
.failures h3 { font-size:14px; margin:0 0 6px; } .failures ul { margin:0; padding-left:18px; }
.failures p { margin:8px 0 0; }
.scroll { overflow-x:auto; }
table { width:100%; border-collapse:collapse; font-variant-numeric:tabular-nums; }
th, td { text-align:right; padding:6px 8px; border-bottom:1px solid var(--line);
  white-space:nowrap; }
th:nth-child(-n+2), td:nth-child(-n+2), th:nth-child(4), td:nth-child(4) { text-align:left; }
th { color:var(--soft); font-weight:500; }
tr[data-call]:hover { background:var(--page); }
.bar { display:block; height:6px; min-width:2px; margin-left:auto; background:var(--bar);
  border-radius:0 4px 4px 0; }
dl { display:flex; flex-wrap:wrap; gap:8px 24px; margin:12px 0 0; }
dt { color:var(--soft); } dd { margin:0; font-weight:600; }
pre { white-space:pre-wrap; overflow-wrap:anywhere; }
.problem { border-left:4px solid var(--warn); padding-left:8px; }
"""


def _number(value: Decimal, places: int) -> str:
    text = f"{value:,.{places}f}"
    return text.translate(str.maketrans(",.", ".,"))


def money(value: Decimal) -> str:
    return "US$ " + _number(value, 4)


def seconds(value: Decimal) -> str:
    return _number(value, 1) + " s"


def count(value: Decimal) -> str:
    return _number(value, 0)


def total(values: list[Decimal | None], format, partial=False) -> str:
    """The sum of what is known, saying so when something is missing."""
    known = [value for value in values if value is not None]
    if not known:
        return NO_DATA
    partial = partial or len(known) < len(values)
    return format(sum(known)) + (" (parcial)" if partial else "")


def show(value: Decimal | None, format) -> str:
    return NO_DATA if value is None else format(value)


def _tokens(call: dict, *names: str) -> Decimal | None:
    usage = call.get("tokens")
    if not isinstance(usage, dict):
        return None
    known = [n for n in (number(usage.get(name)) for name in names) if n is not None]
    return sum(known) if known else None


def _cost(call: dict) -> Decimal | None:
    return number(call.get("custo_usd"))


def _field(call: dict, name: str) -> str:
    value = call.get(name)
    return escape(NO_DATA if value is None else str(value))


def _when(value) -> str:
    try:
        moment = (datetime.fromtimestamp(float(value), UTC) if isinstance(value, int | Decimal)
                  else datetime.fromisoformat(str(value)).astimezone(UTC))
    except (ValueError, OverflowError, OSError):
        return NO_DATA
    return moment.strftime("%d/%m/%Y %H:%M:%S UTC")


def _step_state(run: Run, step: str) -> str:
    calls = [c for c in run.calls if c.get("agente") == step]
    if run.step == step and run.status in ("rodando", "falhou"):
        return "atual" if run.status == "rodando" else "falhou"
    if step == "gate":
        return "feito" if run.status in ("aprovada", "aceita") else "pendente"
    if any(c.get("resultado") == "ok" for c in calls):
        return "feito"
    if step == "corrige" and run.step == "gate":
        return "dispensada"  # the reviewer had no critiques
    return "falhou" if calls else "pendente"


WORDS = {"feito": "concluído", "atual": "em andamento", "falhou": "falhou",
         "pendente": "pendente", "dispensada": "dispensada"}


def _situation(state: str) -> str:
    return f"{STATES[state]} {WORDS[state]}"


def _name(call: dict, field: str) -> str:
    value = call.get(field)
    return NO_DATA if value is None else str(value)


MEANING = {
    "erro_claude": "a chamada ao modelo falhou ou passou do tempo",
    "fora_do_escopo": "o agente alterou um arquivo que não podia",
    "sem_testes": "o arquivo de teste pedido não foi criado ou não tem teste",
    "testes_nao_falharam": "os testes novos passaram antes de o código existir",
    "testes_falharam": "o código não passou nos testes",
    "testes_nao_rodaram": "os testes não chegaram a rodar",
    "lint": "o verificador de código (ruff) recusou o arquivo, por estilo ou erro",
    "sem_resposta": "o revisor não respondeu",
    "vazou_token": "o token apareceu na saída do agente",
}


def _afterwards(run: Run, position: int, call: dict) -> str:
    """What came of a failure: the next call of the same step, if there was one."""
    for number_, later in enumerate(run.calls[position:], position + 1):
        if later.get("agente") != call.get("agente"):
            continue
        who = f"o próprio {_field(later, 'agente')} ({_field(later, 'modelo')})"
        if later.get("resultado") == "ok":
            return (f"Quem corrigiu: {who}. A fábrica devolveu o erro a ele, e a tentativa "
                    f"seguinte passou (cartão {number_}).")
        return (f"A fábrica devolveu o erro, e {who} tentou de novo, mas a tentativa seguinte "
                f"também falhou (cartão {number_}).")
    if run.status == "rodando":
        return "Aguardando uma nova tentativa."
    return "Não houve nova tentativa: a fábrica parou."


def _failures(run: Run) -> str:
    """Each refused attempt in words a newcomer can follow."""
    items = []
    for position, call in enumerate(run.calls, 1):
        result = call.get("resultado")
        if result == "ok":
            continue
        meaning = MEANING.get(str(result), "resultado não reconhecido")
        reason = call.get("motivo")
        message = (f"<details><summary>mensagem do erro</summary><pre>{escape(str(reason))}</pre>"
                   "</details>" if reason else
                   '<div class="soft">A mensagem do erro não foi gravada nesta execução.</div>')
        items.append(
            f'<li data-failure="{position}"><strong>Cartão {position} · '
            f"{_field(call, 'agente')} · {_field(call, 'resultado')}:</strong> {meaning}."
            f"<div>{_afterwards(run, position, call)}</div>{message}</li>"
        )
    if not items:
        return ""
    note = ('<p class="soft">A etapa <em>corrige</em> é outra coisa: ela só responde a críticas '
            "do revisor.</p>")
    if any(call.get("agente") == "revisa" for call in run.calls):
        note += ('<p class="soft">O revisor lê só a tarefa e o resultado final. Tentativas '
                 "recusadas antes disso não chegam até ele.</p>")
    return (f'<div class="failures"><h3>O que deu errado e o que foi feito</h3>'
            f"<ul>{''.join(items)}</ul>{note}</div>")


def _cards(run: Run) -> list[Card]:
    """One card per log line, then the call in progress, the steps still missing and the gate."""
    cards = []
    for position, call in enumerate(run.calls, 1):
        step = call.get("agente") if call.get("agente") in STEPS else ""
        ok = call.get("resultado") == "ok"
        cards.append(Card(
            "call", step, "feito" if ok else "falhou",
            (f"{position} · {_name(call, 'agente')}", _name(call, "modelo"),
             _situation("feito") if ok else f"✕ {_name(call, 'resultado')}",
             f"{show(number(call.get('duracao_s')), seconds)} · {show(_cost(call), money)}"),
            f"início: {_when(call.get('inicio'))}", delegated=True, returned=True,
        ))
    if run.status == "rodando" and run.current and run.step != "gate":
        current = run.current
        cards.append(Card(
            "current", run.step if run.step in STEPS else "", "atual",
            (f"{len(run.calls) + 1} · {_name(current, 'agente')}", _name(current, "modelo"),
             _situation("atual")),
            f"desde {_when(current.get('inicio'))}", delegated=True,
        ))
    drawn = {card.step for card in cards}
    for step in STEPS[:-1]:
        if step not in drawn:
            state = _step_state(run, step)
            cards.append(Card("pending", step, state, (step, _situation(state))))
    state = _step_state(run, "gate")
    ran = state != "pendente"
    cards.append(Card("gate", "gate", state, ("gate", "sem modelo", _situation(state)),
                      delegated=ran, returned=state in ("feito", "falhou")))
    return cards


def _graph(run: Run, label: str) -> str:
    task = re.sub(r"-\d{8}-\d{6}$", "", run.id)
    return draw(("COORDENADOR", task, "script, sem IA", label), run.status, _cards(run))


def _rows(run: Run) -> str:
    largest = max((c for c in map(_cost, run.calls) if c is not None), default=Decimal(0))
    rows = []
    for call in run.calls:
        cost = _cost(call)
        bar = ""
        if cost is not None and largest:
            bar = f'<span class="bar" style="width:{cost / largest * 100:.0f}%"></span>'
        mark = "✓" if call.get("resultado") == "ok" else "✕"
        rows.append(
            f'<tr data-call title="início: {escape(_when(call.get("inicio")))}">'
            f"<td>{_field(call, 'agente')}</td>"
            f"<td>{_field(call, 'modelo')}</td>"
            f"<td>{_field(call, 'tentativa')}</td>"
            f"<td>{mark} {_field(call, 'resultado')}</td>"
            f"<td>{show(number(call.get('duracao_s')), seconds)}</td>"
            f"<td>{show(_tokens(call, 'input_tokens'), count)}</td>"
            f"<td>{show(_tokens(call, 'output_tokens'), count)}</td>"
            f"<td>{show(_tokens(call, *CACHE), count)}</td>"
            f"<td>{show(cost, money)}{bar}</td></tr>"
        )
    return "".join(rows)


CACHE = ("cache_creation_input_tokens", "cache_read_input_tokens")


def _rework(run: Run) -> str:
    redone = [c for c in run.calls if c.get("resultado") != "ok" or c.get("agente") == "corrige"]
    if not redone:
        return "nenhum" if run.calls else NO_DATA
    return total([_cost(c) for c in redone], money)


def _run(run: Run) -> str:
    icon, label = STATUS[run.status]
    reason = f": {escape(run.reason)}" if run.status == "falhou" else ""
    parts = [
        f'<section data-run="{escape(run.id)}">',
        f"<h2>{escape(run.id)}</h2>",
        f'<div class="badge {run.status}" data-status="{run.status}">{icon} {label}{reason}</div>',
    ]
    parts += [f'<p class="problem">⚠ {escape(problem)}</p>' for problem in run.problems]
    first = run.calls[0] if run.calls else run.current or {}
    totals = (
        ("inicio", "início", _when(first.get("inicio"))),
        ("duracao", "duração dos agentes",
         total([number(c.get("duracao_s")) for c in run.calls], seconds)),
        ("custo", "custo estimado", total([_cost(c) for c in run.calls], money)),
        ("retrabalho", "retrabalho", _rework(run)),
        ("tokens-entrada", "tokens de entrada",
         total([_tokens(c, "input_tokens") for c in run.calls], count)),
        ("tokens-saida", "tokens de saída",
         total([_tokens(c, "output_tokens") for c in run.calls], count)),
        ("tokens-cache", "tokens de cache",
         total([_tokens(c, *CACHE) for c in run.calls], count)),
    )
    parts.append("<dl>" + "".join(
        f'<div><dt>{title}</dt><dd data-value="{name}">{text}</dd></div>'
        for name, title, text in totals) + "</dl>")
    parts.append(_graph(run, "em andamento" if run.status == "rodando" else
                        NO_DATA if run.status == "desconhecida" else run.status))
    parts.append(_failures(run))
    if run.calls:
        parts.append(
            '<div class="scroll"><table><tr><th>etapa</th><th>modelo</th><th>tentativa</th>'
            "<th>resultado</th><th>duração</th><th>entrada</th><th>saída</th><th>cache</th>"
            f"<th>custo</th></tr>{_rows(run)}</table></div>"
        )
    if run.critiques:
        parts.append("<details><summary>Críticas do revisor e resposta</summary>"
                     f"<pre>{escape(run.critiques)}</pre></details>")
    parts.append("</section>")
    return "\n".join(parts)


def _summary(runs: list[Run], knows_main: bool) -> str:
    accepted = sum(run.status == "aceita" for run in runs)
    approved = accepted + sum(run.status == "aprovada" for run in runs)
    costs = [_cost(call) for run in runs for call in run.calls]
    broken = any(run.problems for run in runs)
    cost = total(costs, money, broken)
    if not knows_main:
        accepted_text = per_delivery = NO_DATA
    else:
        accepted_text = str(accepted)
        per_delivery = ("nenhuma entrega aceita" if not accepted else
                        total(costs, lambda spent: money(spent / accepted), broken))
    tiles = (
        ("execucoes", "execuções", str(len(runs))),
        ("aprovadas", "passaram no gate", str(approved)),
        ("aceitas", "entregas aceitas", accepted_text),
        ("custo-total", "custo estimado total", cost),
        ("custo-por-entrega", "custo por entrega aceita", per_delivery),
    )
    return '<div class="tiles">' + "".join(
        f'<div class="tile">{title}<strong data-value="{name}">{text}</strong></div>'
        for name, title, text in tiles) + "</div>"


def render(runs: list[Run], knows_main: bool, now: datetime) -> str:
    refresh = ('<meta http-equiv="refresh" content="5">'
               if any(run.status == "rodando" for run in runs) else "")
    body = "\n".join(map(_run, runs)) or "<p>Nenhuma execução registrada.</p>"
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
{refresh}
<title>Observador da fábrica</title>
<style>{STYLE}</style>
</head>
<body><main>
<h1>Observador da fábrica</h1>
<div class="soft">gerado em {now.strftime("%d/%m/%Y %H:%M:%S UTC")}; custos são estimativas
do Claude Code</div>
{_summary(runs, knows_main)}
{body}
</main></body>
</html>
"""
