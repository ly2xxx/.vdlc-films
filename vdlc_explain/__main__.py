"""Command line: python -m vdlc_explain <command>, in the folder of the repository to explain."""

import argparse

from vdlc.report import Report
from vdlc_explain.map import check_repo
from vdlc_explain.scan import ExplainInputError, scan


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vdlc_explain")
    parser.add_argument("--root", default=".", help="The repository to explain; this folder without it.")
    commands = parser.add_subparsers(dest="command", required=True)
    look = commands.add_parser("scan", help="What a model may see of the repository. Needs no key.")
    look.add_argument("--focus", default="", help="Only this folder is to be explained.")
    look.add_argument("--read", nargs="+", metavar="PATH", help="Files to read in full, too.")
    look.add_argument("--out", help="A file for the outline.")
    commands.add_parser("check", help="Is every quote of the map still in the code? Needs no key.")
    return parser


def run(args: argparse.Namespace) -> tuple[Report, bool]:
    if args.command == "check":
        return check_repo(args.root)
    return scan(args.root, args.focus, args.read, args.out)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report, clean = run(args)
    except ExplainInputError as exc:
        error = Report("VDLC explain")
        error.add("fail", "input", str(exc))
        error.emit()
        return 2
    report.emit()
    return 0 if clean else 1


if __name__ == "__main__":
    raise SystemExit(main())
