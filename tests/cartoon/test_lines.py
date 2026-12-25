"""The film's words: the book word for word, the added lines within their rules, and the author's replies."""

from pathlib import Path

import pytest
from vdlc_cartoon.book import CartoonInputError, read_book
from vdlc_cartoon.cast import build
from vdlc_cartoon.lines import book_lines, plain_lines, read_script, seconds, sentences, show

STUDIO = Path(__file__).parent / "studio"
BOOK = read_book(STUDIO / "films/002-field-snail")
CAST = build(BOOK, STUDIO)
WHO = {said: name for name, voice in CAST["voices"].items() for said in voice["speakers"]}


def test_the_narration_is_cut_between_sentences_only() -> None:
    assert sentences("She waits… Then “Run!” he says. It costs $3.50 a day. OK?") == [
        "She waits…", "Then “Run!” he says.", "It costs $3.50 a day.", "OK?"]
    for entry in BOOK["panels"]:
        assert " ".join(sentences(entry["narration"])) == entry["narration"]


def test_the_books_words_alone() -> None:
    lines = plain_lines(BOOK, CAST)
    assert lines[0] == {"panel": "1-p1", "who": "narrator", "text": BOOK["panels"][0]["narration"], "mood": "", "added": False, "id": "1-p1-1"}
    assert not any(line["added"] for line in lines) and all(set(line) == {"id", "panel", "who", "text", "mood", "added"} for line in lines)
    assert "No added lines" in show({"title": "T", "lines": lines}, CAST)
    assert seconds([{"text": "one two three"}, {"text": "four"}]) == pytest.approx(4 / 2.6 + 2 * 0.45)


def test_an_empty_narration_or_line_makes_no_line() -> None:
    book = {"panels": [{"id": "p1", "narration": " ", "lines": [{"speaker": "Sister", "text": ""}]}]}
    assert book_lines(book, {"Sister": "sister"}) == []


def test_a_script_that_is_missing_or_wrong_is_named(tmp_path: Path) -> None:
    with pytest.raises(CartoonInputError, match="run the lines step first"):
        read_script(tmp_path)
    (tmp_path / "cartoon").mkdir()
    (tmp_path / "cartoon/script.json").write_text('{"lines": [{"id": "1"}]}', encoding="utf-8")
    with pytest.raises(CartoonInputError, match="needs lines, each with"):
        read_script(tmp_path)
