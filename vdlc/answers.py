"""Apply the author's answers from films/<film>/questions.md to the canvas and the scene files."""

import dataclasses
import json
from pathlib import Path
from typing import Callable

from vdlc.questions import Question, read_questions, render_questions
from vdlc.report import Report
from vdlc.vault import Film, load_film

PostJson = Callable[[str, dict[str, str], dict], dict]


def _replace_status(question: Question, status: str) -> Question:
    return dataclasses.replace(question, status=status)


def _warn(report: Report, question: Question, reason: str) -> None:
    report.add("warn", f"question {question.id}", f"answer not applied: {reason}")


def _apply_title(film: Film, question: Question, film_path: Path, report: Report) -> bool:
    answer = question.answer
    if "\n" in answer or "\r" in answer or not 1 <= len(answer) <= 80:
        _warn(report, question, "title answer must be one line of 1-80 characters")
        return False
    if film.canvas is None:
        _warn(report, question, "canvas missing")
        return False
    nodes = film.canvas.get("nodes", []) if isinstance(film.canvas, dict) else []
    node = next((n for n in nodes if isinstance(n, dict) and n.get("id") == "title"), None)
    if node is None:
        _warn(report, question, "title node missing")
        return False
    lines = str(node.get("text", "")).split("\n")
    index = next((i for i, line in enumerate(lines) if line.startswith("# ")), None)
    if index is None:
        _warn(report, question, "title node has no # line")
        return False
    _title, separator, suffix = lines[index][2:].partition(" · ")
    lines[index] = "# " + answer + separator + suffix
    node["text"] = "\n".join(lines)
    (film_path / "story.canvas").write_text(
        json.dumps(film.canvas, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return True


def answers_film(film_path: str | Path, post_json: PostJson | None = None) -> tuple[Report, bool]:
    path = Path(film_path)
    if not path.is_dir():
        raise FileNotFoundError(str(film_path))
    film = load_film(path)
    report = Report(f"VDLC answers: {film_path}")
    questions_path = path / "questions.md"
    if not questions_path.exists():
        report.add("ok", "answers", "no questions")
        return report, True
    questions = read_questions(questions_path)
    applied: set[str] = set()
    for question in questions:
        if not question.answer.strip() or question.status.strip() == "applied":
            continue
        done = False
        if question.kind == "title":
            done = _apply_title(film, question, path, report)
        if done:
            applied.add(question.id)
            report.add("ok", f"question {question.id}", "applied")
    if applied:
        updated = [_replace_status(q, "applied") if q.id in applied else q for q in questions]
        questions_path.write_text(render_questions(path.name, updated), encoding="utf-8")
    still_open = sum(1 for q in questions if q.id not in applied and q.status.strip() != "applied")
    report.add("ok", "answers", f"{len(applied)} applied, {still_open} open")
    return report, True
