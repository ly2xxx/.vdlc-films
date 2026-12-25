"""A finished book as panels with their words and drawings."""

import json
from pathlib import Path

import pytest

from vdlc_cartoon.__main__ import main
from vdlc_cartoon.book import CartoonInputError, read_book

SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600"><rect x="0" y="0" width="10" height="10" fill="#fff"/></svg>'


@pytest.fixture
def film(tmp_path: Path) -> Path:
    film = tmp_path / "films/001-test"
    (film / "book/illustrations").mkdir(parents=True)
    panel = {"id": "p1", "narration": "It rains.", "shot": "wide", "characters": ["sister"],
             "props": [{"id": "bag", "form": "wet"}], "dialogue": [{"speaker": "Sister", "line": "下雨了", "gloss": "Rain!"}]}
    script = {"film": "001-test", "title": "Rain", "logline": "It rains on her.",
              "scenes": [{"scene": "1", "title": "Outside", "panels": [panel, panel | {"id": "p2", "dialogue": [], "props": []}]}]}
    (film / "book/script.json").write_text(json.dumps(script), encoding="utf-8")
    for name in ("p1", "p2"):
        (film / f"book/illustrations/{name}.svg").write_text(SVG, encoding="utf-8")
    return film


def test_read_book_returns_approved_panel_shape(film: Path) -> None:
    book = read_book(film)
    assert set(book) == {"film", "title", "logline", "panels"} and book["title"] == "Rain"
    assert [panel["id"] for panel in book["panels"]] == ["p1", "p2"]
    assert book["panels"][0] == {"id": "p1", "scene": "Outside", "narration": "It rains.", "lines": [{"speaker": "Sister", "text": "Rain!"}],
                                 "cards": ["sister"], "props": ["bag"], "drawing": SVG}


def test_missing_script_raises_and_says_finish(tmp_path: Path) -> None:
    with pytest.raises(CartoonInputError, match="finish the book first"):
        read_book(tmp_path)


def test_missing_drawing_raises_and_says_finish(film: Path) -> None:
    (film / "book/illustrations/p2.svg").unlink()
    with pytest.raises(CartoonInputError, match=r"finish the book first: .*p2\.svg is missing"):
        read_book(film)


def test_a_huge_drawing_and_a_book_without_panels_are_refused(film: Path) -> None:
    (film / "book/illustrations/p1.svg").write_text(SVG + " " * 1_000_000, encoding="utf-8")
    with pytest.raises(CartoonInputError, match="over 1000000 bytes"):
        read_book(film)
    (film / "book/script.json").write_text(json.dumps({"title": "T", "logline": "L", "scenes": []}), encoding="utf-8")
    with pytest.raises(CartoonInputError, match="no panels"):
        read_book(film)


def test_cli_missing_book_exits_2_without_cast(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["cast", str(tmp_path)]) == 2 and "finish the book first" in capsys.readouterr().out
    assert not (tmp_path / "cartoon/cast.json").exists()


def test_cli_missing_drawing_exits_2_without_cast(film: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (film / "book/illustrations/p1.svg").unlink()
    assert main(["cast", str(film)]) == 2 and "finish the book first" in capsys.readouterr().out
    assert not (film / "cartoon/cast.json").exists()
