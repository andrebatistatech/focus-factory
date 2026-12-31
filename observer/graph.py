"""Draws one run as a graph (spec 004, section 9): the coordinator on top, one card per call.

Only geometry here. What each card says is decided by page.py; every text is escaped here.
"""

from dataclasses import dataclass
from html import escape

COLUMNS = 6
WIDTH, CARD_W, CARD_H, GAP, LEFT = 960, 143, 96, 10, 24
ROOT_W, ROOT_H = 260, 92
ROW = CARD_H + 56
CENTER = WIDTH // 2
MAX_CHARS = 22


@dataclass(frozen=True)
class Card:
    kind: str  # call, current, pending or gate
    step: str
    state: str
    lines: tuple[str, ...]
    tooltip: str = ""
    delegated: bool = False
    returned: bool = False


def _text(x: int, y: int, line: str, strong: bool) -> str:
    if len(line) > MAX_CHARS:
        line = line[: MAX_CHARS - 1] + "…"
    css = ' class="strong"' if strong else ""
    return f'<text x="{x}" y="{y}"{css}>{escape(line)}</text>'


def _box(x: int, y: int, width: int, height: int, lines: tuple[str, ...]) -> str:
    parts = [f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="10"/>']
    parts += [_text(x + width // 2, y + 22 + 20 * i, line, i == 0)
              for i, line in enumerate(lines)]
    return "".join(parts)


def _edges(card: Card, x: int, top: int, row: int) -> str:
    """Solid line down: delegated. Dashed line back: it returned. Later rows go by the left side."""
    first = ROOT_H + 28
    parts = []
    if card.delegated:
        down = x + CARD_W // 2 - 14
        side = f"V {first} H 8 " if row else ""
        parts.append(f'<path data-edge="delegou" d="M {CENTER - 14} {ROOT_H} {side}'
                     f'V {top - 28} H {down} V {top}"/>'
                     f'<polygon points="{down - 4},{top - 7} {down + 4},{top - 7} {down},{top}"/>')
    if card.returned:
        up = x + CARD_W // 2 + 14
        side = f"H 16 V {first + 10} " if row else ""
        back = CENTER + 14
        parts.append(f'<path data-edge="retorno" d="M {up} {top} V {top - 18} {side}'
                     f'H {back} V {ROOT_H}"/>'
                     f'<polygon points="{back - 4},{ROOT_H + 7} {back + 4},{ROOT_H + 7} '
                     f'{back},{ROOT_H}"/>')
    return "".join(parts)


def draw(coordinator: tuple[str, ...], status: str, cards: list[Card]) -> str:
    rows = max(1, -(-len(cards) // COLUMNS))
    height = ROOT_H + rows * ROW + 2
    body = [f'<g data-card="coordinator" data-step="" data-state="{status}">'
            f"{_box(CENTER - ROOT_W // 2, 1, ROOT_W, ROOT_H - 1, coordinator)}</g>"]
    for position, card in enumerate(cards):
        row, column = divmod(position, COLUMNS)
        in_row = min(COLUMNS, len(cards) - row * COLUMNS)
        start = LEFT + (COLUMNS - in_row) * (CARD_W + GAP) // 2
        x, top = start + column * (CARD_W + GAP), ROOT_H + 56 + row * ROW
        title = f"<title>{escape(card.tooltip)}</title>" if card.tooltip else ""
        body.append(f'<g data-card="{card.kind}" data-step="{card.step}" '
                    f'data-state="{card.state}">{title}{_edges(card, x, top, row)}'
                    f"{_box(x, top, CARD_W, CARD_H, card.lines)}</g>")
    return (f'<div class="scroll"><svg class="graph" viewBox="0 0 {WIDTH} {height}" role="img" '
            f'aria-label="grafo da execução">{"".join(body)}</svg></div>')
