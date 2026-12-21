"""Apply the author's answers from films/<film>/questions.md to the canvas and the scene files."""

import dataclasses
import json
import re
from pathlib import Path
from typing import Any, Callable

from vdlc.config import load_config
from vdlc.lint import BlockedTerm, blocklist, lint_prompt
from vdlc.ollama import chat
from vdlc.questions import Question, read_questions, render_questions
from vdlc.report import Report
from vdlc.vault import Film, Scene, _read_front_matter, load_film

PostJson = Callable[[str, dict[str, str], dict], dict]

_GUESS_MARKER = re.compile(r" ?\[guess(?::[^\]]*)?\]")
_SIMPLE_GUESS = {"yes", "keep", "correct"}
SKIP = "skip"
MAX_CHANGES = 6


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


def _find_scene(film: Film, film_path: Path, question: Question) -> Scene | None:
    for scene in film.scenes:
        if question.scene and scene.scene == question.scene:
            return scene
    if question.file:
        target = (film_path / question.file).resolve()
        for scene in film.scenes:
            if scene.path.resolve() == target:
                return scene
    return None


def _write_scene_body(path: Path, old_body: str, new_body: str) -> None:
    text = path.read_text(encoding="utf-8")
    prefix = text[: len(text) - len(old_body)] if old_body else text
    path.write_text(prefix + new_body, encoding="utf-8")


def _replace_lines(body: str, changes: list[dict[str, str]]) -> str:
    lines = body.split("\n")
    for change in changes:
        lines[lines.index(change["old"])] = change["new"]
    return "\n".join(lines)


def _guess_prompt(body: str, question: Question) -> str:
    return "\n\n".join([
        "You are correcting a scene file of a picture-book script. The author answered a question "
        "about a line marked as a guess.",
        f"Scene file (Markdown):\n{body}",
        f"The line asked about:\n{question.line}",
        f"Question: {question.question}",
        f"The author's answer: {question.answer}",
        "Reply with JSON only: {\"changes\": [{\"old\": \"...\", \"new\": \"...\"}]}. "
        f"Give 1-{MAX_CHANGES} changes. Each old is a whole line copied exactly from the scene file, "
        "and the line asked about must be one of them. Apply the answer everywhere it matters, for "
        "example in the Action and the Dialogue bullets. No new line may contain [guess. Each new line "
        "keeps its old line's first character and its number of | characters. Never change a # heading "
        "or the front matter.",
    ])


def _validate_changes(reply: Any, body: str, question: Question, terms: list[str]) -> tuple[list[dict[str, str]] | None, str | None]:
    changes = reply.get("changes") if isinstance(reply, dict) else None
    if not isinstance(changes, list) or not 1 <= len(changes) <= MAX_CHANGES:
        return None, f"reply must have 1-{MAX_CHANGES} changes"
    lines = body.split("\n")
    olds: list[str] = []
    for change in changes:
        if not isinstance(change, dict) or not isinstance(change.get("old"), str) or not isinstance(change.get("new"), str):
            return None, "each change needs text old and new"
        old, new = change["old"], change["new"]
        if old in olds:
            return None, f"old line repeated: {old}"
        olds.append(old)
        if lines.count(old) != 1:
            return None, f"old line not found exactly once: {old}"
        if "\n" in new or "\r" in new:
            return None, "new must be one line"
        if "[guess" in new:
            return None, "new line still has [guess"
        if old.lstrip().startswith("#") or new.lstrip().startswith("#"):
            return None, "headings may not change"
        if old.startswith("---") or new.startswith("---"):
            return None, "front matter may not change"
        if old[:1] != new[:1] or old.count("|") != new.count("|"):
            return None, f"new line must keep the shape of: {old}"
    if question.line not in [old.strip() for old in olds]:
        return None, "reply must change the question line"
    try:
        # Only the new lines: scene transcriptions may quote blocked names on purpose.
        lint_prompt("\n".join(change["new"] for change in changes), terms)
    except BlockedTerm as exc:
        return None, f"blocked term: {exc.term}"
    return [{"old": c["old"], "new": c["new"]} for c in changes], None


def _complex_guess(question: Question, scene: Scene, body: str, film: Film, post_json: PostJson | None,
                   report: Report) -> bool:
    prompt = _guess_prompt(body, question)
    terms = blocklist(film.root)
    model = load_config().text_model
    kwargs = {"post_json": post_json} if post_json is not None else {}
    reason = ""
    for attempt in range(2):
        asked = prompt if attempt == 0 else prompt + f"\n\nPrevious reply was invalid: {reason}\nReturn only valid JSON."
        try:
            reply = chat(asked, model, as_json=True, **kwargs)
        except (OSError, ValueError) as exc:
            reason = f"Ollama call failed: {exc}"
            continue
        changes, reason = _validate_changes(reply, body, question, terms)
        if changes is not None:
            _write_scene_body(scene.path, body, _replace_lines(body, changes))
            return True
    _warn(report, question, reason)
    return False


def _apply_guess(question: Question, film: Film, film_path: Path, post_json: PostJson | None,
                 report: Report) -> bool:
    scene = _find_scene(film, film_path, question)
    if scene is None:
        report.add("warn", f"question {question.id}", "line changed")
        return False
    body = _read_front_matter(scene.path)[1]
    if question.line not in [line.strip() for line in body.split("\n")]:
        report.add("warn", f"question {question.id}", "line changed")
        return False
    if question.answer.strip().lower().rstrip(".!") in _SIMPLE_GUESS:
        lines = body.split("\n")
        new_lines = [_GUESS_MARKER.sub("", line) if line.strip() == question.line else line for line in lines]
        _write_scene_body(scene.path, body, "\n".join(new_lines))
        return True
    return _complex_guess(question, scene, body, film, post_json, report)


def _append_author_note(body: str, line: str) -> str:
    lines = body.split("\n")
    if "## Author notes" not in lines:
        while lines and not lines[-1].strip():
            lines.pop()
        if lines:
            lines.append("")
        return "\n".join(lines + ["## Author notes", line, ""])
    start = lines.index("## Author notes")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    last = max((i for i in range(start, end) if lines[i].strip()), default=start)
    lines.insert(last + 1, line)
    return "\n".join(lines)


def _note_path(film: Film, film_path: Path, question: Question) -> Path | None:
    """The note's scene file: its File: line when given, else the scene named by Scene:."""
    scenes = (film_path / "scenes").resolve()
    if question.file:
        path = (film_path / question.file).resolve()
        # Only a scene file: never the canvas, questions.md or anything outside scenes/.
        if path.parent != scenes or path.suffix != ".md" or not path.is_file():
            return None
        return path
    scene = _find_scene(film, film_path, question)
    return scene.path if scene is not None else None


def _apply_note(film: Film, film_path: Path, question: Question, report: Report) -> bool:
    path = _note_path(film, film_path, question)
    if path is None:
        _warn(report, question, "scene file not found")
        return False
    body = _read_front_matter(path)[1]
    note = f"- {question.question} {question.answer}"
    _write_scene_body(path, body, _append_author_note(body, note))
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
    skipped: set[str] = set()
    for question in questions:
        if question.status.strip() in ("applied", "skipped"):
            continue
        if question.answer.strip().lower().rstrip(".!") == SKIP:
            # The author chose not to answer: close the question and change nothing else.
            skipped.add(question.id)
            report.add("ok", f"question {question.id}", "skipped")
            continue
        if not question.answer.strip():
            continue
        done = False
        if question.kind == "title":
            done = _apply_title(film, question, path, report)
        elif question.kind == "guess":
            done = _apply_guess(question, film, path, post_json, report)
        elif question.kind == "note":
            done = _apply_note(film, path, question, report)
        if done:
            applied.add(question.id)
            report.add("ok", f"question {question.id}", "applied")
    if applied or skipped:
        updated = [_replace_status(q, "applied") if q.id in applied
                   else _replace_status(q, "skipped") if q.id in skipped else q for q in questions]
        questions_path.write_text(render_questions(path.name, updated), encoding="utf-8")
    still_open = sum(1 for q in questions if q.id not in applied | skipped
                     and q.status.strip() not in ("applied", "skipped"))
    report.add("ok", "answers", f"{len(applied)} applied, {len(skipped)} skipped, {still_open} open")
    return report, True
