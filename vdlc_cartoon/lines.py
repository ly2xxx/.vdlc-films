"""Write the film's words: the book's narration and spoken lines, word for word, and short added lines between them."""

import json
import re
from pathlib import Path
from typing import Any
from vdlc.lint import BlockedTerm, lint_prompt, planning_notes
from vdlc_cartoon.book import CartoonInputError
from vdlc_cartoon.cast import slug

MOODS = ("happy", "excited", "shock", "deadpan", "")
MAX_ADDED = 5       # a picture
MAX_WORDS = 12      # an added line
MAX_LENGTH = 1.6    # times the book's words alone
WORDS_A_SECOND = 2.6
GAP = 0.45          # seconds between two lines
LINE_KEYS = {"id", "panel", "who", "text", "mood", "added"}


class LinesError(ValueError):
    pass


def sentences(text: str) -> list[str]:
    return [part for part in re.split(r"(?<=[.!?…])[\"”’']?\s+(?=[\"“‘'A-Z0-9])", " ".join(text.split())) if part]


def seconds(lines: list[dict[str, Any]]) -> float:
    return sum(len(line["text"].split()) / WORDS_A_SECOND + GAP for line in lines)


def book_lines(book: dict[str, Any], who: dict[str, str]) -> list[dict[str, Any]]:
    """The book's own words in order: each picture's narration, then what is said in it. `who` names each speaker."""
    lines = []
    for panel in book["panels"]:
        for number, text in enumerate(sentences(panel["narration"]), start=1):
            lines.append({"ref": f"{panel['id']}.n{number}", "panel": panel["id"], "who": "narrator", "text": text,
                          "mood": "", "added": False})
        for number, line in enumerate(panel["lines"], start=1):
            if line["text"].strip():
                lines.append({"ref": f"{panel['id']}.d{number}", "panel": panel["id"], "who": who[line["speaker"]],
                              "text": " ".join(line["text"].split()), "mood": "excited", "added": False})
    return lines


def _names(cast: dict[str, Any]) -> dict[str, str]:
    """Everybody who may speak an added line, with the name to show; nobody without a name of their own."""
    names = {name: str(entry.get("name") or name) for part in ("people", "voices") for name, entry in cast[part].items()}
    return {name: shown for name, shown in names.items() if name != "narrator" and not name.startswith("extra-")}


def _story(book: dict[str, Any]) -> str:
    return " ".join([book["title"], book["logline"]] + [panel["narration"] for panel in book["panels"]]
                    + [line["text"] for panel in book["panels"] for line in panel["lines"]]).lower()


def _speaker(who: Any, names: dict[str, str], story: str, unseen: set[str]) -> str:
    """A known name, two of them ("brother+sister"), or the one unseen voice, whose name the story says."""
    if not isinstance(who, str) or not who.strip():
        raise LinesError("a line has no speaker")
    parts = [slug(part) for part in who.split("+")]
    if len(parts) > 2 or len(set(parts)) != len(parts):
        raise LinesError(f"{who!r} is not one speaker or two together")
    for part in parts:
        if part in names:
            continue
        if part == "narrator":
            raise LinesError("the narrator reads the book only")
        if not part or not re.search(rf"\b{re.escape(part.replace('-', ' '))}\b", story):
            raise LinesError(f"nobody is called {part!r}: use {', '.join(names)}")
        unseen.add(part)
    if len(unseen) > 1:
        raise LinesError(f"only one voice may be unseen, not {', '.join(sorted(unseen))}")
    return "+".join(parts)


def _check_words(text: str, terms: list[str] | tuple[str, ...]) -> None:
    if not text:
        raise LinesError("an added line has no words")
    if len(text.split()) > MAX_WORDS or len(text) > 90:
        raise LinesError(f"{text[:90]!r} has more than {MAX_WORDS} words")
    if re.search(r"[\u3400-\u9fff<>{}\[\]*_#|`]|https?:", text) or planning_notes(text):
        raise LinesError(f"{text!r} is not something a person says")
    try:
        lint_prompt(text, list(terms))
    except BlockedTerm as exc:
        raise LinesError(f"{text!r} has the blocked term {exc.term}") from None


def arrange(reply: Any, book: dict[str, Any], cast: dict[str, Any], terms: list[str]) -> list[dict[str, Any]]:
    """The film's lines from the model's answer, or LinesError with the first rule it breaks."""
    who = {said: name for name, voice in cast["voices"].items() for said in voice.get("speakers", [])}
    own = {line["ref"]: line for line in book_lines(book, who)}
    scenes = {panel["id"]: panel["scene"] for panel in book["panels"]}
    names, story, unseen = _names(cast), _story(book), set()
    if not isinstance(reply, dict) or not isinstance(reply.get("panels"), list):
        raise LinesError('the answer needs "panels"')
    if [panel.get("id") if isinstance(panel, dict) else None for panel in reply["panels"]] != list(scenes):
        raise LinesError("the answer needs every panel once, in the book's order")
    lines: list[dict[str, Any]] = []
    for panel in reply["panels"]:
        if not isinstance(panel.get("lines"), list):
            raise LinesError(f"panel {panel['id']} needs a list of lines")
        added = 0
        for item in panel["lines"]:
            if not isinstance(item, dict):
                raise LinesError(f"panel {panel['id']}: a line must be an object")
            mood = item.get("mood") or ""
            if mood not in MOODS:
                raise LinesError(f"panel {panel['id']}: {mood!r} is not a mood")
            if "say" in item:
                line = own.pop(item["say"], None) if isinstance(item["say"], str) else None
                if line is None:
                    raise LinesError(f"panel {panel['id']}: {item['say']!r} is not a line of the book, or is used twice")
                told = line["ref"].rsplit(".", 1)[1].startswith("n")
                if line["panel"] != panel["id"] and (told or scenes[line["panel"]] != scenes[panel["id"]]):
                    raise LinesError(f"{line['ref']} must stay in its " + ("picture" if told else "scene"))
                lines.append(line | {"panel": panel["id"], "mood": "" if told else mood or line["mood"]})
                continue
            text = " ".join(str(item.get("text") or "").split())
            _check_words(text, terms)
            added += 1
            lines.append({"ref": "", "panel": panel["id"], "who": _speaker(item.get("who"), names, story, unseen),
                          "text": text, "mood": mood, "added": True})
        if added > MAX_ADDED:
            raise LinesError(f"panel {panel['id']} has {added} added lines, at most {MAX_ADDED}")
    if own:
        raise LinesError("lines of the book are missing: " + ", ".join(own))
    told_order = [line["ref"] for line in lines if re.search(r"\.n\d+$", line["ref"])]
    if told_order != [line["ref"] for line in book_lines(book, who) if ".n" in line["ref"]]:
        raise LinesError("the narration is out of order")
    alone = [line for line in lines if not line["added"]]
    if seconds(lines) > MAX_LENGTH * seconds(alone):
        raise LinesError(f"too long: at most {MAX_LENGTH} times the book's words, now {seconds(lines) / seconds(alone):.1f}")
    return _number(_join(lines))


def _join(lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sentences of the narration that follow each other are one line again."""
    joined: list[dict[str, Any]] = []
    for line in lines:
        last = joined[-1] if joined else None
        if last and last["who"] == line["who"] == "narrator" and last["panel"] == line["panel"]:
            last["text"] += " " + line["text"]
        else:
            joined.append(dict(line))
    return joined


def _number(lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    count: dict[str, int] = {}
    for line in lines:
        line.pop("ref", None)
        count[line["panel"]] = count.get(line["panel"], 0) + 1
        line["id"] = f"{line['panel']}-{count[line['panel']]}"
    return lines


def plain_lines(book: dict[str, Any], cast: dict[str, Any]) -> list[dict[str, Any]]:
    who = {said: name for name, voice in cast["voices"].items() for said in voice.get("speakers", [])}
    return _number(_join(book_lines(book, who)))


def show(script: dict[str, Any], cast: dict[str, Any]) -> str:
    """script.md: the whole film in words, the added lines numbered for the replies."""
    names = _names(cast)
    out, panel, number = [f"# {script['title']}: the film's words", ""], None, 0
    if not any(line["added"] for line in script["lines"]):
        out += ["No added lines: the film has the book's words only.", ""]
    else:
        out += ["Numbered lines are new. Everything else is the book, word for word.", ""]
    for line in script["lines"]:
        if line["panel"] != panel:
            panel = line["panel"]
            out += ([""] if out[-1] else []) + [f"**{panel}**", ""]
        speaker = " and ".join(names.get(name, name.replace("-", " ").capitalize()) for name in line["who"].split("+"))
        if line["added"]:
            number += 1
            out.append(f"- **{number}. {speaker}:** {line['text']}")
        elif line["who"] == "narrator":
            out.append(f"- {line['text']}")
        else:
            out.append(f"- {speaker}: {line['text']}")
    return "\n".join(out) + "\n"


def read_script(film_path: str | Path) -> dict[str, Any]:
    path = Path(film_path) / "cartoon" / "script.json"
    try:
        script = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CartoonInputError(f"missing {path}; run the lines step first") from None
    except (OSError, ValueError) as exc:
        raise CartoonInputError(f"cannot read {path}: {exc}") from None
    if not isinstance(script, dict) or not isinstance(script.get("lines"), list) or not all(
            isinstance(line, dict) and set(line) == LINE_KEYS for line in script["lines"]):
        raise CartoonInputError(f"{path} needs lines, each with {', '.join(sorted(LINE_KEYS))}")
    return script
