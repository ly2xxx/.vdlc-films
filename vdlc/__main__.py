"""Command line: python -m vdlc <command> films/<film>."""

import argparse
import re
from pathlib import Path

from vdlc.animatic import AnimaticInputError, animatic_film
from vdlc.answers import answers_film
from vdlc.book import BookInputError, book_film
from vdlc.canvas import CanvasInputError, canvas_film
from vdlc.config import ConfigError
from vdlc.lint import BlockedTerm, blocklist, lint_prompt
from vdlc.pictures import PicturesInputError, pictures_film
from vdlc.questions import questions_film
from vdlc.refs import RefsInputError, refs_film
from vdlc.report import Report
from vdlc.script import script_film
from vdlc.shots import shots_film
from vdlc.vault import load_film


def _wiki_id(link: str) -> str:
    match = re.search(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", link)
    return match.group(1).strip() if match else link.strip()


def check_film(film_path: str | Path, root: str | Path | None = None) -> tuple[Report, bool]:
    root = Path.cwd() if root is None else Path(root)
    film = load_film(film_path)
    report = Report(f"VDLC check: {film_path}")
    report.add(
        "ok",
        "film",
        f"{len(film.scenes)} scenes, {len(film.cards)} cards, "
        f"canvas {'present' if film.canvas is not None else 'absent'}",
    )
    for scene in film.scenes:
        for field_name in ("character", "prop", "style"):
            link = getattr(scene, field_name)
            if link and _wiki_id(link) not in film.cards:
                report.add("fail", f"scene {scene.scene} {field_name}", f"missing card {link}")
        if scene.sketch and not (scene.path.parent / scene.sketch).exists():
            report.add("fail", f"scene {scene.scene} sketch", scene.sketch)
    if film.canvas is not None:
        for node in film.canvas.get("nodes", []):
            file = node.get("file")
            if node.get("type") == "file" and file and not (root / file).exists():
                report.add("fail", f"canvas node {node.get('id', file)}", f"missing file {file}")
    terms = blocklist(root)
    for card in film.cards.values():
        try:
            lint_prompt(card.prompt_text, terms)
        except BlockedTerm as exc:
            report.add("fail", f"card {card.id}", f"blocked term {exc.term}")
    for scene in film.scenes:
        count = scene.body.count("[guess:")
        if count > 0:
            report.add("warn", f"scene {scene.scene}", f"{count} guess markers")
    return report, not any(row.status == "fail" for row in report.rows)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vdlc")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="Check a film folder and its cards.")
    check.add_argument("film")
    canvas = commands.add_parser("canvas", help="Build a first-draft canvas from source photos.")
    canvas.add_argument("film")
    canvas.add_argument("--force", action="store_true")
    script = commands.add_parser("script", help="Build the panel-by-panel script for a film.")
    script.add_argument("film")
    script.add_argument("--force", action="store_true")
    refs = commands.add_parser("refs", help="Draw reference sheets for characters and props used by the script.")
    refs.add_argument("film")
    refs.add_argument("--force", action="store_true")
    pictures = commands.add_parser("pictures", help="Draw every script panel and check it against the sheets.")
    pictures.add_argument("film")
    pictures.add_argument("--force", action="store_true")
    pictures.add_argument("--panel", dest="panel_id", default=None)
    book = commands.add_parser("book", help="Lay out the film as an A5 PDF and manifest.")
    book.add_argument("film")
    book.add_argument("--force", action="store_true")
    book.add_argument("--allow-failed", dest="allow_failed", action="store_true")
    questions = commands.add_parser("questions", help="Write the author questions file for a film.")
    questions.add_argument("film")
    answers = commands.add_parser("answers", help="Apply the author's answers to a film.")
    answers.add_argument("film")
    shots = commands.add_parser("shots", help="Plan shot durations and camera moves.")
    shots.add_argument("film")
    shots.add_argument("--force", action="store_true")
    animatic = commands.add_parser("animatic", help="Render the silent animatic MP4 from the shot plan.")
    animatic.add_argument("film")
    animatic.add_argument("--force", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "check":
            report, clean = check_film(args.film)
        elif args.command == "canvas":
            report, clean = canvas_film(args.film, force=args.force)
        elif args.command == "script":
            report, clean = script_film(args.film, force=args.force)
        elif args.command == "refs":
            report, clean = refs_film(args.film, force=args.force)
        elif args.command == "pictures":
            report, clean = pictures_film(args.film, force=args.force, panel=args.panel_id)
        elif args.command == "book":
            report, clean = book_film(args.film, force=args.force, allow_failed=args.allow_failed)
        elif args.command == "questions":
            report, clean = questions_film(args.film)
        elif args.command == "answers":
            report, clean = answers_film(args.film)
        elif args.command == "shots":
            report, clean = shots_film(args.film, force=args.force)
        elif args.command == "animatic":
            report, clean = animatic_film(args.film, force=args.force)
        else:
            return 2
    except (
        FileNotFoundError,
        ConfigError,
        CanvasInputError,
        RefsInputError,
        PicturesInputError,
        BookInputError,
        AnimaticInputError,
    ) as exc:
        error = Report("VDLC")
        error.add("fail", "input", str(exc))
        error.emit()
        return 2
    report.emit()
    return 0 if clean else 1


if __name__ == "__main__":
    raise SystemExit(main())
