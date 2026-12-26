"""Command line: python -m vdlc_explain <command>, in the folder of the repository to explain."""

import argparse

from vdlc.report import Report
from vdlc_explain.lines import lines_repo
from vdlc_explain.map import check_repo, map_repo
from vdlc_explain.page import page_repo
from vdlc_explain.request import output, request_run
from vdlc_explain.scan import ExplainInputError, scan


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vdlc_explain")
    parser.add_argument("--root", default=".", help="The repository to explain; this folder without it.")
    commands = parser.add_subparsers(dest="command", required=True)
    look = commands.add_parser("scan", help="What a model may see of the repository. Needs no key.")
    look.add_argument("--focus", default="", help="Only this folder is to be explained.")
    look.add_argument("--read", nargs="+", metavar="PATH", help="Files to read in full, too.")
    look.add_argument("--out", help="A file for the outline.")
    draw = commands.add_parser("map", help="What it is for, its parts and the way through, each with a quote: docs/explain/map.json. Needs OLLAMA_API_KEY.")
    draw.add_argument("--focus", default="", help="Only this folder is to be explained.")
    draw.add_argument("--note", default="", help="What to change in the map that is there.")
    commands.add_parser("check", help="Is every quote of the map still in the code? Needs no key.")
    write = commands.add_parser("page", help="docs/explain/README.md from the map. Needs no key.")
    write.add_argument("--pull", metavar="FILE", help="Where to write the pull request's text.")
    write.add_argument("--stills", default="", help="A link to the drawings, for the pull request's text.")
    words = commands.add_parser("lines", help="The words of the films. Needs OLLAMA_API_KEY, but not for a reply.")
    words.add_argument("--note", default="", help="What to change in the words that are there.")
    words.add_argument("--reply", default="", help='One or more rows such as "/line 3 new words" or "/line 3 drop".')
    words.add_argument("--for", dest="films", choices=("everyone", "developer", "both"), default="", help="Which film; without it those that are there, or both.")
    for name, says in (("stills", "A picture of each scene. Needs Chrome, no voices."),
                       ("voices", "Records the lines. Needs the voice model."),
                       ("sound", "Mixes voices, sounds and music."),
                       ("film", "Draws the films and joins them with their sound.")):
        commands.add_parser(name, help=says).add_argument("--out", default="explain-work", help="The folder for what is never committed; explain-work without it.")
    ask = commands.add_parser("request", help="In GitHub Actions: what the event asks for, as outputs.")
    ask.add_argument("--pull", help="A file with the pull request of the comment, from GitHub's API.")
    return parser


def run(args: argparse.Namespace) -> tuple[Report, bool]:
    if args.command == "map":
        return map_repo(args.root, args.focus, args.note)
    if args.command == "check":
        return check_repo(args.root)
    if args.command == "page":
        return page_repo(args.root, args.pull, args.stills)
    if args.command == "lines":
        return lines_repo(args.root, args.note, args.reply, args.films)
    if args.command == "stills":
        from vdlc_explain.stage import stills_repo
        return stills_repo(args.root, args.out)
    if args.command in ("voices", "sound"):
        from vdlc_explain import sound   # only here: it needs the packages for sound
        return (sound.voices_repo if args.command == "voices" else sound.sound_repo)(args.root, args.out)
    if args.command == "film":
        from vdlc_explain.film import film_repo
        return film_repo(args.root, args.out)
    if args.command == "request":
        return request_run(args.root, args.pull)
    return scan(args.root, args.focus, args.read, args.out)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report, clean = run(args)
    except ExplainInputError as exc:
        error = Report("VDLC explain")
        error.add("fail", "input", str(exc))
        error.emit()
        output({"problem": str(exc)})
        return 2
    report.emit()
    if not clean:
        output({"problem": "; ".join(f"{row.item}: {row.note}" for row in report.rows if row.status == "fail")})
    return 0 if clean else 1


if __name__ == "__main__":
    raise SystemExit(main())
