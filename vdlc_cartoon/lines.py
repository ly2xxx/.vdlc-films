"""Write the film's words: the book's narration and spoken lines, word for word, and short added lines between them."""

import json
import re
from pathlib import Path
from typing import Any
from vdlc_cartoon.book import CartoonInputError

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
