"""The author's open questions for a film: a title question and every [guess: …] line."""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from vdlc.book import book_slug
from vdlc.script import ScriptValidationError, extract_title_logline
from vdlc.report import Report
from vdlc.vault import Film, load_film

GUESS = re.compile(r"\[guess(?::[^\]]*)?\]")
# "[guess: …]" with only an ellipsis explains the marker (a scene's header line); it asks nothing.
_PLACEHOLDER = re.compile(r"\[guess:\s*(?:…|\.\.\.)\s*\]")

LABELS = ("Scene", "File", "Line", "Question", "Answer", "Status")
HOW_TO = "Answer each question by writing after `Answer:` and keep the `Status:` line."


def is_placeholder(marker: str) -> bool:
    """True for a marker that only shows the form, such as "[guess: …]"."""
    return _PLACEHOLDER.fullmatch(marker.strip()) is not None


@dataclass
class Question:
    id: str
    kind: str
    scene: str
    file: str
    line: str
    question: str
    answer: str
    status: str


def _title_question(film: Film) -> Question | None:
    canvas = film.canvas or {}
    nodes = canvas.get("nodes", []) if isinstance(canvas, dict) else []
    if not any(isinstance(node, dict) and node.get("id") == "title" for node in nodes):
        return None
    try:
        title, _logline = extract_title_logline(canvas)
    except ScriptValidationError:
        # A title node without a heading or logline is the script stage's problem, not a question.
        return None
    if book_slug(title, film.path.name) != film.path.name:
        return None
    return Question(
        id="title",
        kind="title",
        scene="",
        file="",
        line="",
        question=f'The title is "{title}", the folder name. What is the story\'s title?',
        answer="",
        status="",
    )


def collect_questions(film: Film) -> list[Question]:
    """The title question (when the title is the folder name), then one question per guess line."""
    questions: list[Question] = []
    title = _title_question(film)
    if title is not None:
        questions.append(title)
    for scene in film.scenes:
        seen: set[str] = set()
        for raw in scene.body.splitlines():
            line = raw.strip()
            if line in seen or all(is_placeholder(marker) for marker in GUESS.findall(line)):
                continue
            seen.add(line)
            digest = hashlib.sha1(line.encode("utf-8")).hexdigest()[:6]
            questions.append(Question(
                id=f"{scene.scene}-{digest}",
                kind="guess",
                scene=scene.scene,
                file=f"scenes/{scene.path.name}",
                line=line,
                question=line,
                answer="",
                status="",
            ))
    return questions


def render_questions(film_name: str, questions: list[Question]) -> str:
    lines = [f"# Questions for the author: {film_name}", "", HOW_TO, ""]
    for q in questions:
        lines.append(f"## {q.id}")
        lines.append("")
        values = {"Scene": q.scene, "File": q.file, "Line": q.line, "Question": q.question,
                  "Answer": q.answer, "Status": q.status}
        for label in LABELS:
            value = (values[label] or "").strip()
            if label == "Answer":
                lines.append(f"Answer: {value}")
            elif value:
                lines.append(f"{label}: {value}")
        lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"


def read_questions(path: str | Path) -> list[Question]:
    text = Path(path).read_text(encoding="utf-8")
    blocks: list[tuple[str, list[str]]] = []
    for line in text.splitlines():
        if line.startswith("## "):
            blocks.append((line[3:].strip(), []))
        elif blocks:
            blocks[-1][1].append(line)
    questions: list[Question] = []
    for qid, body in blocks:
        fields = {label: "" for label in LABELS}
        for line in body:
            label, sep, value = line.partition(":")
            if sep and label in fields:
                fields[label] = value.strip()
        if qid == "title":
            kind = "title"
        elif fields["Line"]:
            kind = "guess"
        else:
            kind = "note"
        questions.append(Question(qid, kind, fields["Scene"], fields["File"], fields["Line"],
                                  fields["Question"], fields["Answer"], fields["Status"]))
    return questions


def questions_film(film_path: str | Path) -> tuple[Report, bool]:
    """Write films/<film>/questions.md, keeping earlier answers and unapplied notes."""
    film_dir = Path(film_path)
    if not film_dir.is_dir() or not (film_dir / "scenes").is_dir():
        raise FileNotFoundError(str(film_dir))
    film = load_film(film_dir)
    path = film_dir / "questions.md"
    existing = read_questions(path) if path.exists() else []
    existing_by_id = {q.id: q for q in existing if q.kind != "note"}
    kept_notes = [q for q in existing if q.kind == "note" and q.status.strip() != "applied"]
    questions = collect_questions(film)
    for question in questions:
        old = existing_by_id.get(question.id)
        if old is not None:
            question.answer = old.answer
            if old.status.strip() == "skipped":
                question.status = "skipped"
    questions.extend(kept_notes)
    path.write_text(render_questions(film.path.name, questions), encoding="utf-8")
    skipped_count = sum(1 for q in questions if q.status.strip() == "skipped")
    open_count = sum(1 for q in questions if not q.answer.strip() and q.status.strip() != "skipped")
    answered_count = len(questions) - open_count - skipped_count
    report = Report(f"VDLC questions: {film_dir}")
    report.add("ok", "questions", f"{open_count} open, {answered_count} answered, {skipped_count} skipped")
    return report, True
