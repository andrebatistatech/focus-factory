"""Entry point: `python -m focus_factory [ingest | clean | model | run]`."""

import argparse
import os
import platform
import sys
from pathlib import Path

from focus_factory import __version__
from focus_factory.clean import QualityError, clean
from focus_factory.ingest import IngestError, ingest
from focus_factory.model import build_model
from focus_factory.sources import all_requests


def banner() -> str:
    return (
        f"focus-factory {__version__} | "
        f"Python {platform.python_version()} | {platform.system()}"
    )


def run_ingest(data_dir: Path, refresh: bool) -> None:
    raw_dir = data_dir / "raw"
    result = ingest(all_requests(), raw_dir, refresh=refresh, log=print)
    print(f"ingest: {result.downloaded} downloaded, {result.skipped} already stored, in {raw_dir}")


def run_clean(data_dir: Path) -> None:
    out_dir = data_dir / "clean"
    result = clean(all_requests(), data_dir / "raw", out_dir)
    print(
        f"clean: {result.forecasts} forecasts ({result.missing_forecasts} missing) and "
        f"{result.actuals} actual values, in {out_dir}"
    )


def run_model(data_dir: Path) -> None:
    out_dir = data_dir / "gold"
    rows = build_model(data_dir / "clean", out_dir)
    print(f"model: {rows} rows in {out_dir / 'acertos.csv'}, report in {out_dir / 'relatorio.md'}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="focus_factory")
    commands = parser.add_subparsers(dest="command")
    ingest_command = commands.add_parser("ingest", help="download the raw data")
    run_command = commands.add_parser("run", help="ingest, clean, then model")
    commands.add_parser("clean", help="build the clean tables and check their quality")
    commands.add_parser("model", help="compare forecasts with what happened and write the report")
    for command in (ingest_command, run_command):
        command.add_argument("--refresh", action="store_true", help="download again what is stored")
    args = parser.parse_args(argv)

    print(banner())
    data_dir = Path(os.environ.get("DATA_DIR", "data"))
    try:
        if args.command in ("ingest", "run"):
            run_ingest(data_dir, args.refresh)
        if args.command in ("clean", "run"):
            run_clean(data_dir)
        if args.command in ("model", "run"):
            run_model(data_dir)
    except (IngestError, QualityError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
