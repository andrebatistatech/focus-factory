"""Entry point: `python -m focus_factory [ingest]`."""

import argparse
import os
import platform
import sys
from pathlib import Path

from focus_factory import __version__
from focus_factory.ingest import IngestError, ingest
from focus_factory.sources import all_requests


def banner() -> str:
    return (
        f"focus-factory {__version__} | "
        f"Python {platform.python_version()} | {platform.system()}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="focus_factory")
    commands = parser.add_subparsers(dest="command")
    command = commands.add_parser("ingest", help="download the raw data from the Central Bank")
    command.add_argument("--refresh", action="store_true", help="download again what is stored")
    args = parser.parse_args(argv)

    print(banner())
    if args.command != "ingest":
        return 0

    raw_dir = Path(os.environ.get("DATA_DIR", "data")) / "raw"
    try:
        result = ingest(all_requests(), raw_dir, refresh=args.refresh, log=print)
    except IngestError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"done: {result.downloaded} downloaded, {result.skipped} already stored, in {raw_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
