import json
from pathlib import Path

import pytest

from vdlc.__main__ import main
from vdlc.answers import _apply_title, answers_film
from vdlc.questions import Question, read_questions, render_questions
from vdlc.report import Report
from vdlc.vault import load_film

FILM_NAME = "001-walter-dad"


def _film(vault) -> Path:
    return vault / "films" / FILM_NAME


def _rows(report):
    return [(row.status, row.item, row.note) for row in report.rows]


def _write_questions(film: Path, questions: list[Question]) -> Path:
    path = film / "questions.md"
    path.write_text(render_questions(film.name, questions), encoding="utf-8")
    return path


def _title_q(answer="", status="") -> Question:
    return Question("title", "title", "", "", "", "What is the story's title?", answer, status)


def _title_line(film: Path) -> str:
    canvas = json.loads((film / "story.canvas").read_text(encoding="utf-8"))
    node = next(n for n in canvas["nodes"] if n["id"] == "title")
    return next(line for line in node["text"].split("\n") if line.startswith("# "))


def _status(film: Path, qid: str) -> str:
    return next(q.status for q in read_questions(film / "questions.md") if q.id == qid)


def test_answers_no_questions_reports_ok_and_cli_exits_zero(vault):
    film = _film(vault)
    report, clean = answers_film(film)
    assert clean is True
    assert ("ok", "answers", "no questions") in _rows(report)
    assert main(["answers", str(film)]) == 0


def test_answers_missing_film_raises_and_cli_exits_two(tmp_path, capsys):
    with pytest.raises(FileNotFoundError):
        answers_film(tmp_path / "missing")
    assert main(["answers", str(tmp_path / "missing")]) == 2
    assert "| fail | input |" in capsys.readouterr().out


def test_answers_title_replaces_title_keeps_suffix_and_marks_applied(vault):
    film = _film(vault)
    _write_questions(film, [_title_q("New Title")])
    report, clean = answers_film(film)
    assert clean is True
    assert _title_line(film) == "# New Title · story board"
    assert _status(film, "title") == "applied"
    assert not any(status == "warn" for status, _, _ in _rows(report))
    assert ("ok", "question title", "applied") in _rows(report)
    canvas_text = (film / "story.canvas").read_text(encoding="utf-8")
    assert canvas_text == json.dumps(json.loads(canvas_text), indent=1, ensure_ascii=False) + "\n"


def test_answers_invalid_title_warns_and_leaves_canvas_and_status(vault):
    film = _film(vault)
    before = (film / "story.canvas").read_bytes()
    _write_questions(film, [_title_q("x" * 81)])
    report, clean = answers_film(film)
    assert clean is True
    assert (film / "story.canvas").read_bytes() == before
    assert _status(film, "title") == ""
    warn = next(row for row in report.rows if row.status == "warn")
    assert warn.item == "question title"
    assert warn.note.startswith("answer not applied:")


def test_apply_title_rejects_a_line_break(vault):
    film = _film(vault)
    before = (film / "story.canvas").read_bytes()
    report = Report("t")
    assert _apply_title(load_film(film), _title_q("a\nb"), film, report) is False
    assert (film / "story.canvas").read_bytes() == before
    assert report.rows[0].note == "answer not applied: title answer must be one line of 1-80 characters"


def test_answers_skips_empty_and_already_applied_answers(vault):
    film = _film(vault)
    before = (film / "story.canvas").read_bytes()
    _write_questions(film, [
        _title_q(""),
        Question("note-1", "note", "1", "", "", "Old question?", "Old answer", "applied"),
    ])
    report, clean = answers_film(film)
    assert clean is True
    assert (film / "story.canvas").read_bytes() == before
    assert not any(status == "warn" for status, _, _ in _rows(report))
    assert _status(film, "note-1") == "applied"
    assert ("ok", "answers", "0 applied, 1 open") in _rows(report)
