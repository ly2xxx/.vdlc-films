import hashlib
import json
from pathlib import Path

import pytest

from vdlc.__main__ import build_parser, main
from vdlc.questions import GUESS, Question, is_placeholder, collect_questions, questions_film, read_questions, render_questions
from vdlc.vault import load_film

TITLE_QUESTION = 'The title is "001 walter-dad", the folder name. What is the story\'s title?'


def _film(vault) -> Path:
    return vault / "films/001-walter-dad"


def _load(vault):
    return load_film(_film(vault))


def _write_canvas(film: Path, canvas: dict) -> None:
    (film / "story.canvas").write_text(json.dumps(canvas, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def _canvas(film: Path) -> dict:
    return json.loads((film / "story.canvas").read_text(encoding="utf-8"))


def test_collect_title_question(vault):
    questions = collect_questions(_load(vault))
    first = questions[0]
    assert (first.id, first.kind, first.question) == ("title", "title", TITLE_QUESTION)
    assert (first.scene, first.file, first.line) == ("", "", "")


def test_no_title_question_when_node_missing(vault):
    film = _film(vault)
    canvas = _canvas(film)
    canvas["nodes"] = [n for n in canvas["nodes"] if n.get("id") != "title"]
    _write_canvas(film, canvas)
    assert not any(q.kind == "title" for q in collect_questions(load_film(film)))


def test_no_title_question_when_slug_differs(vault):
    film = _film(vault)
    canvas = _canvas(film)
    node = next(n for n in canvas["nodes"] if n.get("id") == "title")
    rest = node["text"].split("\n", 1)[1]
    node["text"] = "# 999 other · story board\n" + rest
    _write_canvas(film, canvas)
    assert not any(q.kind == "title" for q in collect_questions(load_film(film)))


def test_collect_guess_questions_order_and_ids(vault):
    film = _load(vault)
    expected = []
    for scene in film.scenes:
        seen = set()
        for raw in scene.body.splitlines():
            line = raw.strip()
            if line in seen or not GUESS.search(line):
                continue
            seen.add(line)
            expected.append((scene.scene, line, scene.path.name))
    guesses = [q for q in collect_questions(film) if q.kind == "guess"]
    assert expected, "the fixture film has guess lines"
    assert [(q.scene, q.line) for q in guesses] == [(s, line) for s, line, _ in expected]
    for q, (scene_id, line, name) in zip(guesses, expected):
        assert q.id == f"{scene_id}-{hashlib.sha1(line.encode('utf-8')).hexdigest()[:6]}"
        assert q.file == f"scenes/{name}"


def test_equal_guess_lines_in_one_scene_give_one_question(vault):
    path = _film(vault) / "scenes/s4-elevator.md"
    text = path.read_text(encoding="utf-8")
    line = next(raw.strip() for raw in text.splitlines() if GUESS.search(raw))
    path.write_text(text.rstrip("\n") + "\n\n" + line + "\n", encoding="utf-8")
    film = load_film(_film(vault))
    scene_id = next(s.scene for s in film.scenes if s.path == path)
    matching = [q for q in collect_questions(film) if q.scene == scene_id and q.line == line]
    assert len(matching) == 1


def test_scene_without_guess_has_no_guess_question(vault):
    path = _film(vault) / "scenes/s1-dinner.md"
    kept = [raw for raw in path.read_text(encoding="utf-8").splitlines() if not GUESS.search(raw)]
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")
    film = load_film(_film(vault))
    scene_id = next(s.scene for s in film.scenes if s.path == path)
    assert not any(q.kind == "guess" and q.scene == scene_id for q in collect_questions(film))


def _sample() -> list[Question]:
    return [
        Question("title", "title", "", "", "", "What is the title?", "", ""),
        Question("2A-abc123", "guess", "2A", "scenes/s2a.md", "- a [guess]", "- a [guess]", "", ""),
        Question("note-1", "note", "3", "", "", "Who is it?", "", "open"),
    ]


def test_render_questions_shape():
    text = render_questions("001-walter-dad", _sample())
    assert text.startswith("# Questions for the author: 001-walter-dad\n")
    assert "Answer each question by writing after `Answer:` and keep the `Status:` line." in text
    assert text.index("## title") < text.index("## 2A-abc123") < text.index("## note-1")
    guess_block = text[text.index("## 2A-abc123"):text.index("## note-1")]
    positions = [guess_block.index(f"{label}:") for label in ("Scene", "File", "Line", "Question", "Answer")]
    assert positions == sorted(positions)
    note_block = text[text.index("## note-1"):]
    positions = [note_block.index(f"{label}:") for label in ("Scene", "Question", "Answer", "Status")]
    assert positions == sorted(positions)
    title_block = text[text.index("## title"):text.index("## 2A-abc123")]
    for label in ("Scene:", "File:", "Line:"):
        assert label not in title_block
    assert "Answer:" in title_block
    assert text.endswith("\n")


def test_read_questions_kinds(tmp_path):
    path = tmp_path / "questions.md"
    path.write_text(
        "# Questions for the author: f\n\nHow.\n\n"
        "## title\n\nQuestion: What is the title?\nAnswer: Big Day\n\n"
        "## guess-id\n\nScene: 2A\nFile: scenes/s2a.md\nLine: - a [guess]\nQuestion: - a [guess]\nAnswer: \n\n"
        "## note-id\n\nScene: 3\nQuestion: Who is it?\nAnswer: yes\nStatus: applied\n",
        encoding="utf-8",
    )
    questions = read_questions(path)
    assert [q.kind for q in questions] == ["title", "guess", "note"]
    assert questions[0].answer == "Big Day"
    assert (questions[1].scene, questions[1].file, questions[1].line, questions[1].answer) == (
        "2A", "scenes/s2a.md", "- a [guess]", "")
    assert (questions[2].scene, questions[2].question, questions[2].status) == ("3", "Who is it?", "applied")


def test_render_then_read_round_trips(tmp_path):
    questions = _sample()
    path = tmp_path / "q.md"
    path.write_text(render_questions("f", questions), encoding="utf-8")
    assert read_questions(path) == questions


def _question_row(report):
    return next(row for row in report.rows if row.item == "questions")


def _counts(text: str) -> tuple[int, int]:
    answers = [line[len("Answer:"):].strip() for line in text.splitlines() if line.startswith("Answer:")]
    open_count = sum(1 for a in answers if not a)
    return open_count, len(answers) - open_count


def test_questions_film_creates_file_and_reports(vault):
    film = _film(vault)
    report, clean = questions_film(film)
    path = film / "questions.md"
    assert clean is True
    assert path.exists()
    assert path.read_text(encoding="utf-8").startswith("# Questions for the author: 001-walter-dad")
    collected = collect_questions(load_film(film))
    assert [q.id for q in read_questions(path)] == [q.id for q in collected]
    row = _question_row(report)
    assert (row.status, row.item, row.note) == ("ok", "questions", f"{len(collected)} open, 0 answered, 0 skipped")


def test_questions_film_keeps_answer_by_id(vault):
    film = _film(vault)
    questions_film(film)
    path = film / "questions.md"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("Answer: \n", "Answer: A better title\n", 1), encoding="utf-8")
    report, _ = questions_film(film)
    title = next(q for q in read_questions(path) if q.id == "title")
    assert title.answer == "A better title"
    assert _question_row(report).note.endswith(" 1 answered, 0 skipped")


def test_questions_film_keeps_unapplied_notes_and_drops_applied_and_stale(vault):
    film = _film(vault)
    (film / "questions.md").write_text(
        "# Questions for the author: 001-walter-dad\n\n"
        "## note-open\n\nScene: 3\nQuestion: Who is possessed?\nAnswer: \n\n"
        "## note-applied\n\nScene: 3\nQuestion: Old?\nAnswer: yes\nStatus: applied\n\n"
        "## stale\n\nScene: 3\nLine: old [guess]\nAnswer: \n",
        encoding="utf-8",
    )
    questions_film(film)
    ids = [q.id for q in read_questions(film / "questions.md")]
    assert "note-open" in ids
    assert "note-applied" not in ids
    assert "stale" not in ids
    assert ids[-1] == "note-open"


def test_questions_film_no_scenes_writes_without_guess(vault):
    film = _film(vault)
    for scene in (film / "scenes").iterdir():
        scene.unlink()
    report, clean = questions_film(film)
    assert clean is True
    assert (film / "questions.md").exists()
    assert not any(q.kind == "guess" for q in read_questions(film / "questions.md"))
    row = _question_row(report)
    assert (row.status, row.item) == ("ok", "questions")
    assert row.note.endswith(" answered, 0 skipped") and " open, " in row.note


def test_questions_film_reports_open_and_answered_counts(vault):
    film = _film(vault)
    questions_film(film)
    path = film / "questions.md"
    text = path.read_text(encoding="utf-8")
    text = text.replace("Answer: \n", "Answer: one\n", 1).replace("Answer: \n", "Answer: two\n", 1)
    path.write_text(text, encoding="utf-8")
    report, _ = questions_film(film)
    open_count, answered_count = _counts(path.read_text(encoding="utf-8"))
    assert answered_count == 2
    assert _question_row(report).note == f"{open_count} open, {answered_count} answered, 0 skipped"


def test_build_parser_adds_questions_command():
    args = build_parser().parse_args(["questions", "films/001-walter-dad"])
    assert args.command == "questions"
    assert args.film == "films/001-walter-dad"
    assert not hasattr(args, "force")


def test_main_questions_writes_file_and_exits_zero(vault, capsys):
    assert main(["questions", "films/001-walter-dad"]) == 0
    assert (vault / "films/001-walter-dad/questions.md").exists()
    out = capsys.readouterr().out
    assert "| ok | questions |" in out


def test_main_questions_missing_film_exits_two(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["questions", "films/missing"]) == 2
    out = capsys.readouterr().out
    assert "| fail | input |" in out
    assert not (tmp_path / "films/missing/questions.md").exists()


def test_main_questions_without_scenes_exits_two(vault, capsys):
    import shutil
    shutil.rmtree(vault / "films/001-walter-dad/scenes")
    assert main(["questions", "films/001-walter-dad"]) == 2
    assert not (vault / "films/001-walter-dad/questions.md").exists()



@pytest.mark.parametrize("marker, expected", [
    ("[guess: …]", True), ("[guess: ...]", True), ("[guess:   …   ]", True), ("[guess: ... ]", True),
    ("[guess]", False), ("[guess: 瞒着父母]", False), ("[guess: … more]", False),
])
def test_is_placeholder(marker, expected):
    assert is_placeholder(marker) is expected


HEADER = "Read by hand from the spread; unsure words are marked [guess: …]."


def test_collect_questions_ignores_header_and_placeholders_but_keeps_real_markers(vault):
    film = load_film(_film(vault))
    scene = film.scenes[0]
    real = "> 兄妹偷偷煮了它，瞒着父母 [guess: 瞒着父母]"
    bare = "- The parents help [guess]."
    mixed = "Unsure words are marked [guess: …]; this one [guess: a stew pot]."
    text = scene.path.read_text(encoding="utf-8")
    head, sep, _ = text.partition("\n---\n")
    body = "\n".join([HEADER, "", real, bare, mixed, real, "Only the form: [guess: ...]", ""])
    scene.path.write_text(head + sep + body, encoding="utf-8")
    questions = [q for q in collect_questions(load_film(_film(vault))) if q.kind == "guess" and q.scene == scene.scene]
    assert [q.line for q in questions] == [real, bare, mixed]
    assert questions[0].id == f"{scene.scene}-{hashlib.sha1(real.encode('utf-8')).hexdigest()[:6]}"
    assert questions[0].file == f"scenes/{scene.path.name}"


def test_questions_film_preserves_skipped_answer_and_reports_skipped(vault):
    film_path = _film(vault)
    film = load_film(film_path)
    all_questions = collect_questions(film)
    target = next(q for q in all_questions if q.kind == "guess")
    (film_path / "questions.md").write_text(render_questions(film.path.name, [Question(
        id=target.id, kind=target.kind, scene=target.scene, file=target.file, line=target.line,
        question=target.question, answer="Skip.", status="skipped")]), encoding="utf-8")
    report, ok = questions_film(film_path)
    assert ok is True
    text = (film_path / "questions.md").read_text(encoding="utf-8")
    assert "Answer: Skip." in text and "Status: skipped" in text
    kept = next(q for q in read_questions(film_path / "questions.md") if q.id == target.id)
    assert (kept.answer, kept.status) == ("Skip.", "skipped")
    assert _question_row(report).note == f"{len(all_questions) - 1} open, 0 answered, 1 skipped"
