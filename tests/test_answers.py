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
    assert ("ok", "answers", "0 applied, 0 skipped, 1 open") in _rows(report)


LINE = "- Co-worker 1: Hi dummy [guess]"
OUTRO_GUESS = "[guess: the notebook only gives the line, not the picture]"


def _guess_q(answer, line=LINE, qid="q1") -> Question:
    return Question(qid, "guess", "4", "scenes/s4-elevator.md", line, line, answer, "")


def _scene_text(film: Path, name: str) -> str:
    return (film / "scenes" / name).read_text(encoding="utf-8")


def _fake(replies, calls):
    queue = list(replies)

    def post(url, headers, body):
        calls.append(body["messages"][0]["content"])
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return {"message": {"content": json.dumps(item, ensure_ascii=False)}}

    return post


@pytest.fixture
def scene4(vault):
    film = _film(vault)
    scene_id = next(s.scene for s in load_film(film).scenes if s.path.name == "s4-elevator.md")
    return film, scene_id


@pytest.mark.parametrize("answer", ["yes", "keep", "correct", "YES.", "Correct!"])
def test_answers_simple_guess_removes_marker_only_on_recorded_line(scene4, answer):
    film, scene_id = scene4
    q = _guess_q(answer)
    q.scene = scene_id
    _write_questions(film, [q])
    outro_before = _scene_text(film, "outro.md")
    calls = []
    report, clean = answers_film(film, post_json=_fake([], calls))
    text = _scene_text(film, "s4-elevator.md")
    assert clean is True
    assert "- Co-worker 1: Hi dummy\n" in text
    assert "- Co-worker 2: Hi dummy [guess]" in text
    assert OUTRO_GUESS in _scene_text(film, "outro.md")
    assert _scene_text(film, "outro.md") == outro_before
    assert calls == []
    assert _status(film, "q1") == "applied"
    assert not any(status == "warn" for status, _, _ in _rows(report))
    assert text.startswith("---\n")


def test_answers_simple_guess_missing_line_warns_line_changed(scene4):
    film, scene_id = scene4
    q = _guess_q("yes", line="- Not in the scene [guess]")
    q.scene = scene_id
    _write_questions(film, [q])
    before = _scene_text(film, "s4-elevator.md")
    report, _ = answers_film(film)
    assert ("warn", "question q1", "line changed") in _rows(report)
    assert _scene_text(film, "s4-elevator.md") == before
    assert _status(film, "q1") == ""


def test_answers_complex_guess_applies_valid_changes(scene4):
    film, scene_id = scene4
    q = _guess_q("It is Danny")
    q.scene = scene_id
    _write_questions(film, [q])
    calls = []
    reply = {"changes": [{"old": LINE, "new": "- Co-worker 1: Hi Danny"}]}
    report, clean = answers_film(film, post_json=_fake([reply], calls))
    assert clean is True
    assert len(calls) == 1
    assert LINE in calls[0] and "It is Danny" in calls[0]
    text = _scene_text(film, "s4-elevator.md")
    assert "- Co-worker 1: Hi Danny\n" in text and LINE not in text
    assert _status(film, "q1") == "applied"
    assert not any(status == "warn" for status, _, _ in _rows(report))


def test_answers_complex_guess_retries_once_with_error(scene4):
    film, scene_id = scene4
    q = _guess_q("It is Danny")
    q.scene = scene_id
    _write_questions(film, [q])
    calls = []
    good = {"changes": [{"old": LINE, "new": "- Co-worker 1: Hi Danny"}]}
    answers_film(film, post_json=_fake([{"changes": []}, good], calls))
    assert len(calls) == 2
    assert "reply must have 1-6 changes" in calls[1]
    assert "- Co-worker 1: Hi Danny" in _scene_text(film, "s4-elevator.md")
    assert _status(film, "q1") == "applied"


OTHER = "- Co-worker 2: Hi dummy [guess]"
INVALID_REPLIES = {
    "none": {"changes": []},
    "too many": {"changes": [{"old": LINE, "new": "- a"}] + [{"old": f"x{i}", "new": "x"} for i in range(6)]},
    "missing old": {"changes": [{"new": "- Co-worker 1: Hi Danny"}]},
    "duplicate old": {"changes": [{"old": LINE, "new": "- a"}, {"old": LINE, "new": "- b"}]},
    "question line absent": {"changes": [{"old": OTHER, "new": "- Co-worker 2: Hi Danny"}]},
    "guess kept": {"changes": [{"old": LINE, "new": "- Co-worker 1: Hi Danny [guess]"}]},
    "first character": {"changes": [{"old": LINE, "new": "Co-worker 1: Hi Danny"}]},
    "pipe count": {"changes": [{"old": LINE, "new": "- Co-worker 1: Hi | Danny"}]},
    "heading": {"changes": [{"old": LINE, "new": "- Hi"}, {"old": "## Dialogue", "new": "## Lines"}]},
    "blocked term": {"changes": [{"old": LINE, "new": "- Co-worker 1: Hi Ben Stiller"}]},
}


@pytest.mark.parametrize("name", sorted(INVALID_REPLIES))
def test_answers_complex_guess_invalid_twice_warns(scene4, name):
    film, scene_id = scene4
    q = _guess_q("It is Danny")
    q.scene = scene_id
    _write_questions(film, [q])
    before = _scene_text(film, "s4-elevator.md")
    calls = []
    reply = INVALID_REPLIES[name]
    report, clean = answers_film(film, post_json=_fake([reply, reply], calls))
    assert clean is True
    assert len(calls) == 2
    warn = next(row for row in report.rows if row.status == "warn")
    assert warn.item == "question q1"
    assert warn.note.startswith("answer not applied:")
    assert _scene_text(film, "s4-elevator.md") == before
    assert _status(film, "q1") == ""


@pytest.mark.parametrize("error", [OSError("network down"), ValueError("bad json")])
def test_answers_complex_guess_ollama_errors_are_invalid_and_retried(scene4, error):
    film, scene_id = scene4
    q = _guess_q("It is Danny")
    q.scene = scene_id
    _write_questions(film, [q])
    before = _scene_text(film, "s4-elevator.md")
    calls = []
    report, _ = answers_film(film, post_json=_fake([error, error], calls))
    assert len(calls) == 2
    warn = next(row for row in report.rows if row.status == "warn")
    assert warn.note.startswith("answer not applied: Ollama call failed:")
    assert _scene_text(film, "s4-elevator.md") == before
    assert _status(film, "q1") == ""


def test_answers_blocked_name_elsewhere_in_scene_does_not_block(vault):
    film = _film(vault)
    path = film / "scenes/s2a-commute.md"
    loaded = load_film(film)
    scene = next(s for s in loaded.scenes if s.path == path)
    line = next(raw.strip() for raw in scene.body.splitlines() if "[guess" in raw)
    q = Question("q2", "guess", scene.scene, "scenes/s2a-commute.md", line, line, "A bus", "")
    _write_questions(film, [q])
    new = line.replace(line[line.index(" [guess"):line.index("]", line.index("[guess")) + 1], "")
    calls = []
    report, _ = answers_film(film, post_json=_fake([{"changes": [{"old": next(
        raw for raw in scene.body.split("\n") if raw.strip() == line), "new": new}]}], calls))
    assert "Ben Stiller" in path.read_text(encoding="utf-8")
    assert _status(film, "q2") == "applied", _rows(report)


def _note_q(scene="", file="", qid="note-1", question="Who is possessed?", answer="The sister.") -> Question:
    return Question(qid, "note", scene, file, "", question, answer, "")


def test_answers_note_appends_under_new_author_notes_section(vault):
    film = _film(vault)
    path = film / "scenes/s1-dinner.md"
    before = path.read_text(encoding="utf-8")
    _write_questions(film, [_note_q(file="scenes/s1-dinner.md")])
    report, clean = answers_film(film)
    after = path.read_text(encoding="utf-8")
    assert clean is True
    assert after.startswith(before.rstrip("\n"))
    assert after.endswith("\n\n## Author notes\n- Who is possessed? The sister.\n")
    assert _status(film, "note-1") == "applied"


def test_answers_note_found_by_scene_id_without_file(vault):
    film = _film(vault)
    scene = next(s for s in load_film(film).scenes if s.path.name == "s1-dinner.md")
    _write_questions(film, [_note_q(scene=scene.scene)])
    answers_film(film)
    assert "## Author notes\n- Who is possessed? The sister.\n" in scene.path.read_text(encoding="utf-8")
    assert _status(film, "note-1") == "applied"


def test_answers_note_appends_to_existing_author_notes_section(vault):
    film = _film(vault)
    path = film / "scenes/s1-dinner.md"
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n")
                    + "\n\n## Author notes\n- old note\n\n## Later\nText.\n", encoding="utf-8")
    _write_questions(film, [_note_q(file="scenes/s1-dinner.md")])
    answers_film(film)
    after = path.read_text(encoding="utf-8")
    assert "## Author notes\n- old note\n- Who is possessed? The sister.\n\n## Later\nText.\n" in after


@pytest.mark.parametrize("file", ["scenes/missing.md", "../../cards/rules/ip-blocklist.md", "story.canvas",
                                  "questions.md", "README.md"])
def test_answers_note_missing_file_warns_and_leaves_status(vault, file):
    film = _film(vault)
    scenes_before = {p.name: p.read_text(encoding="utf-8") for p in (film / "scenes").glob("*.md")}
    _write_questions(film, [_note_q(file=file)])
    report, clean = answers_film(film)
    assert clean is True
    warn = next(row for row in report.rows if row.status == "warn")
    assert warn.item == "question note-1"
    assert warn.note.startswith("answer not applied:")
    assert {p.name: p.read_text(encoding="utf-8") for p in (film / "scenes").glob("*.md")} == scenes_before
    assert _status(film, "note-1") == ""


def test_answers_note_never_touches_canvas_or_questions(vault):
    film = _film(vault)
    canvas_before = (film / "story.canvas").read_bytes()
    _write_questions(film, [_note_q(file="story.canvas")])
    report, _ = answers_film(film)
    assert (film / "story.canvas").read_bytes() == canvas_before
    assert any(row.status == "warn" and row.item == "question note-1" for row in report.rows)



def _no_post(calls):
    return _fake([], calls)


def test_answers_skip_title_normalized_marks_skipped_without_post_or_writes(vault):
    film = _film(vault)
    _write_questions(film, [_title_q(answer="Skip.")])
    title, canvas = _title_line(film), (film / "story.canvas").read_text(encoding="utf-8")
    calls = []
    report, ok = answers_film(film, _no_post(calls))
    assert ok is True and calls == []
    assert _title_line(film) == title
    assert (film / "story.canvas").read_text(encoding="utf-8") == canvas
    assert _status(film, "title") == "skipped"
    assert ("ok", "question title", "skipped") in _rows(report)
    assert _rows(report)[-1] == ("ok", "answers", "0 applied, 1 skipped, 0 open")
    # The answer is kept as written.
    assert next(q.answer for q in read_questions(film / "questions.md") if q.id == "title") == "Skip."


def test_answers_skip_guess_does_not_change_scene_or_canvas(scene4):
    film, _ = scene4
    _write_questions(film, [_guess_q("skip")])
    scene, canvas = _scene_text(film, "s4-elevator.md"), (film / "story.canvas").read_text(encoding="utf-8")
    calls = []
    report, ok = answers_film(film, _no_post(calls))
    assert ok is True and calls == []
    assert _scene_text(film, "s4-elevator.md") == scene
    assert (film / "story.canvas").read_text(encoding="utf-8") == canvas
    assert _status(film, "q1") == "skipped"
    assert ("ok", "question q1", "skipped") in _rows(report)
    assert _rows(report)[-1] == ("ok", "answers", "0 applied, 1 skipped, 0 open")


def test_answers_skip_note_does_not_append_or_touch_canvas(vault):
    film = _film(vault)
    _write_questions(film, [_note_q(file="scenes/s1-dinner.md", answer="SKIP!")])
    scene, canvas = _scene_text(film, "s1-dinner.md"), (film / "story.canvas").read_text(encoding="utf-8")
    calls = []
    report, ok = answers_film(film, _no_post(calls))
    assert ok is True and calls == []
    assert _scene_text(film, "s1-dinner.md") == scene
    assert (film / "story.canvas").read_text(encoding="utf-8") == canvas
    assert _status(film, "note-1") == "skipped"
    assert ("ok", "question note-1", "skipped") in _rows(report)
    assert _rows(report)[-1] == ("ok", "answers", "0 applied, 1 skipped, 0 open")


def test_answers_skip_mixed_with_applied_and_open(scene4):
    film, _ = scene4
    _write_questions(film, [_title_q(answer=""), _guess_q("keep"), _guess_q("skip", line=OTHER, qid="q2")])
    report, _ = answers_film(film, _no_post([]))
    assert _status(film, "q1") == "applied"
    assert _status(film, "q2") == "skipped"
    assert _rows(report)[-1] == ("ok", "answers", "1 applied, 1 skipped, 1 open")
    # A word that only contains "skip" is an ordinary answer, not a skip.
    _write_questions(film, [_note_q(file="scenes/s1-dinner.md", answer="skip the dinner scene")])
    answers_film(film, _no_post([]))
    assert _status(film, "note-1") == "applied"


def test_answers_empty_answer_stays_open_and_no_question_row(vault):
    film = _film(vault)
    _write_questions(film, [_title_q(answer="")])
    calls = []
    report, ok = answers_film(film, _no_post(calls))
    assert ok is True and calls == []
    assert _status(film, "title") == ""
    assert not [row for row in _rows(report) if row[1].startswith("question")]
    assert _rows(report)[-1] == ("ok", "answers", "0 applied, 0 skipped, 1 open")


def test_answers_already_skipped_is_left_alone(vault):
    film = _film(vault)
    path = _write_questions(film, [_title_q(answer="Skip.", status="skipped")])
    before = path.read_text(encoding="utf-8")
    calls = []
    report, _ = answers_film(film, _no_post(calls))
    assert calls == []
    assert path.read_text(encoding="utf-8") == before
    assert _status(film, "title") == "skipped"
    assert not [row for row in _rows(report) if row[1].startswith("question")]
    assert _rows(report)[-1] == ("ok", "answers", "0 applied, 0 skipped, 0 open")
