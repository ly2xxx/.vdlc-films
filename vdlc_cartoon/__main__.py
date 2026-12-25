"""Command line: python -m vdlc_cartoon <command> films/<film>."""

import argparse

from vdlc.book import BookInputError
from vdlc.report import Report
from vdlc_cartoon.book import CartoonInputError
from vdlc_cartoon.cast import cast_film


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vdlc_cartoon")
    commands = parser.add_subparsers(dest="command", required=True)
    cast = commands.add_parser("cast", help="Name the people in a finished book's drawings.")
    cast.add_argument("film")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report, clean = cast_film(args.film)
    except (BookInputError, CartoonInputError) as exc:
        error = Report("VDLC cartoon")
        error.add("fail", "input", str(exc))
        error.emit()
        return 2
    report.emit()
    return 0 if clean else 1


if __name__ == "__main__":
    raise SystemExit(main())
