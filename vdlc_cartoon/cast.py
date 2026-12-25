"""Who is who: phase 1 only reads the book, phase 3 names the people."""

from pathlib import Path

from vdlc.report import Report
from vdlc_cartoon.book import read_book


def cast_film(film_path: str | Path, root: str | Path | None = None) -> tuple[Report, bool]:
    read_book(film_path)
    raise NotImplementedError("cast is implemented in phase 3")
