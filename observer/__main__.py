"""`python -m observer <runs dir>` writes <runs dir>/index.html. Run by scripts/observer.sh."""

import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from observer.page import render
from observer.read import load


def main(argv: list[str]) -> int:
    if len(argv) != 1 or not Path(argv[0]).is_dir():
        print("usage: python -m observer <runs dir>", file=sys.stderr)
        return 2
    runs = Path(argv[0])
    found, knows_main = load(runs)
    # Written aside and renamed, so a browser never reads half a page.
    draft = runs / "index.html.tmp"
    draft.write_text(render(found, knows_main, datetime.now(UTC)), encoding="utf-8")
    os.replace(draft, runs / "index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
