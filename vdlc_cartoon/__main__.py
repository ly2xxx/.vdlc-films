"""Command line: python -m vdlc_cartoon <command> films/<film>."""

import argparse

from vdlc.book import BookInputError
from vdlc.report import Report
from vdlc_cartoon.acting import acting_film
from vdlc_cartoon.book import CartoonInputError
from vdlc_cartoon.cast import cast_film
from vdlc_cartoon.lines import lines_film
from vdlc_cartoon.page import page
from vdlc_cartoon.request import output, request_run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vdlc_cartoon")
    commands = parser.add_subparsers(dest="command", required=True)
    cast = commands.add_parser("cast", help="Name the people in a finished book's drawings.")
    cast.add_argument("film")
    lines = commands.add_parser("lines", help="Write the film's words: the book's, and short added lines.")
    lines.add_argument("film")
    lines.add_argument("--note", default="", help="What to change: the lines are written again.")
    lines.add_argument("--reply", default="", help='Changes, one a row: "/line 3 new words" or "/line 3 drop".')
    lines.add_argument("--force", action="store_true", help="Write them again.")
    acting = commands.add_parser("acting", help="Plan the camera and what people and props do.")
    acting.add_argument("film")
    acting.add_argument("--force", action="store_true", help="Plan it again.")
    for name, text in (("voices", "Record every line."), ("sound", "Mix the voices with sounds and music."), ("film", "Draw the film and join it with its sound.")):
        step = commands.add_parser(name, help=text)
        step.add_argument("film")
        step.add_argument("--out", help="Where the sound and the video go; cartoon-work/<film> without it.")
        if name == "film":
            step.add_argument("--stills", action="store_true", help="Only a picture of each panel, in films/<film>/cartoon/stills; needs no sound.")
    request = commands.add_parser("request", help="In GitHub Actions: what this run is asked to do.")
    request.add_argument("--pull", help="A file with the pull request, as GitHub's API gives it, when the run answers a reply.")
    text = commands.add_parser("page", help="Print the text of the cartoon's pull request.")
    text.add_argument("film")
    text.add_argument("--address", default="", help="Where the film's folder is shown on GitHub, at one commit.")
    text.add_argument("--video", default="", help="The finished film's download.")
    text.add_argument("--run", default="", help="The run's own page.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "page":
            print(page(args.film, args.address, args.video, args.run), end="")
            return 0
        if args.command == "request":
            report, clean = request_run(args.pull)
        elif args.command == "cast":
            report, clean = cast_film(args.film)
        elif args.command == "acting":
            report, clean = acting_film(args.film, force=args.force)
        elif args.command == "voices":   # these need requirements-cartoon.txt, so nothing else imports them
            from vdlc_cartoon.voices import voices_film
            report, clean = voices_film(args.film, args.out)
        elif args.command == "sound":
            from vdlc_cartoon.sound import sound_film
            report, clean = sound_film(args.film, args.out)
        elif args.command == "film":
            from vdlc_cartoon.frames import film_film, stills_film
            report, clean = stills_film(args.film) if args.stills else film_film(args.film, args.out)
        else:
            report, clean = lines_film(args.film, note=args.note, reply=args.reply, force=args.force)
    except (BookInputError, CartoonInputError, ModuleNotFoundError) as exc:
        reason = f"{exc}: install requirements-cartoon.txt and put the shows' engine on PYTHONPATH" if isinstance(exc, ModuleNotFoundError) else str(exc)
        error = Report("VDLC cartoon")
        error.add("fail", "input", reason)
        error.emit()
        output({"problem": reason})
        return 2
    report.emit()
    if not clean:
        output({"problem": "; ".join(row.note for row in report.rows if row.status == "fail")})
    return 0 if clean else 1


if __name__ == "__main__":
    raise SystemExit(main())
