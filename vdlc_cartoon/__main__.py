"""Command line: python -m vdlc_cartoon <command> films/<film>."""

import argparse

from vdlc.book import BookInputError
from vdlc.report import Report
from vdlc_cartoon.acting import acting_film
from vdlc_cartoon.book import CartoonInputError
from vdlc_cartoon.cast import cast_film
from vdlc_cartoon.lines import lines_film


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vdlc_cartoon")
    commands = parser.add_subparsers(dest="command", required=True)
    cast = commands.add_parser("cast", help="Name the people in a finished book's drawings.")
    cast.add_argument("film")
    lines = commands.add_parser("lines", help="Write the film's words: the book's, and short added lines.")
    lines.add_argument("film")
    lines.add_argument("--note", default="", help="What to change: the lines are written again.")
    lines.add_argument("--reply", default="", help='One change: "/line 3 new words" or "/line 3 drop".')
    lines.add_argument("--force", action="store_true", help="Write them again.")
    acting = commands.add_parser("acting", help="Plan the camera and what people and props do.")
    acting.add_argument("film")
    acting.add_argument("--force", action="store_true", help="Plan it again.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "cast":
            report, clean = cast_film(args.film)
        elif args.command == "acting":
            report, clean = acting_film(args.film, force=args.force)
        else:
            report, clean = lines_film(args.film, note=args.note, reply=args.reply, force=args.force)
    except (BookInputError, CartoonInputError) as exc:
        error = Report("VDLC cartoon")
        error.add("fail", "input", str(exc))
        error.emit()
        return 2
    report.emit()
    return 0 if clean else 1


if __name__ == "__main__":
    raise SystemExit(main())
