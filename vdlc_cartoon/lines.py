"""Write the film's words: the book's narration and spoken lines, word for word, and short added lines between them."""

import json
import re
import urllib.request
from pathlib import Path
from typing import Any, Callable

from vdlc.config import load_config
from vdlc.lint import BlockedTerm, blocklist, lint_prompt, planning_notes
from vdlc.ollama import chat
from vdlc.report import Report
from vdlc_cartoon.book import CartoonInputError, read_book
from vdlc_cartoon.cast import read_cast, slug

PostJson = Callable[[str, dict[str, str], dict], dict]

MOODS = ("happy", "excited", "shock", "deadpan", "")
MAX_ADDED = 5       # a picture
MAX_WORDS = 12      # an added line
MAX_LENGTH = 1.6    # times the book's words alone
WORDS_A_SECOND = 2.6
GAP = 0.45          # seconds between two lines
MAX_NOTE = 600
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
                if line["speaker"] not in who:
                    raise CartoonInputError(f"cast.json has no voice for {line['speaker']!r}: add the name to somebody's speakers")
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
        raise LinesError(f"{text[:90]!r} is too long: at most {MAX_WORDS} words, or 90 characters")
    if re.search(r"[\u3400-\u9fff<>{}\[\]*_#|`]|https?:|\bwww\.", text) or planning_notes(text):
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


def lines_prompt(book: dict[str, Any], cast: dict[str, Any], note: str = "") -> str:
    who = {said: name for name, voice in cast["voices"].items() for said in voice.get("speakers", [])}
    names = _names(cast)
    parts = [
        "A finished picture book becomes a short cartoon film. The narrator reads the book's narration, and the people "
        "speak. You write short extra lines so that the scenes play like a film: people talk to each other, react, joke "
        "and disagree. Write in English.",
        f"Book: {book['title']}. {book['logline']}",
        "Speakers: " + ", ".join(f"{name} ({shown})" for name, shown in names.items())
        + ". Two may speak together, such as " + " + ".join(list(names)[:2] or ["a", "b"]).replace(" ", "")
        + ". One person who is only named in the story may be heard but not seen.",
        'Reply with JSON exactly: {"panels": [{"id": "1-p1", "lines": [{"say": "1-p1.n1"}, '
        '{"who": "name", "text": "words", "mood": "happy"}]}]}',
        "Rules:",
        "- Every panel once, in order. Every line of the book once, as {\"say\": \"its number\"}, never its words.",
        "- Narration (.n) stays in its panel and in order. You may put an added line between two of its sentences.",
        "- A spoken line of the book (.d) may move to another panel of its scene, where it plays best.",
        f"- At most {MAX_ADDED} added lines a panel and {MAX_WORDS} words a line. Many panels need none: a quiet moment stays quiet.",
        f"- The whole film is at most {MAX_LENGTH} times as long as the book's words.",
        "- An added line says what the person feels or wants, never what the narrator has just told. It contradicts nothing in the book.",
        "- The best lines are funny because of who says them: a small lie, a wrong worry, a calm answer to something mad.",
        "- mood is one of happy, excited, shock, deadpan, or empty.",
        "- Only words a person says: no stage directions, brands or real people.",
    ]
    if note:
        parts.append(f"The author asks for this change: {note}")
    parts.append("The book:")
    scene, own = None, book_lines(book, who)
    for panel in book["panels"]:
        if panel["scene"] != scene:
            scene = panel["scene"]
            parts.append(f"Scene: {scene}")
        there = [name for name in cast["panels"].get(panel["id"], {}).get("people", []) if name in names]
        parts.append(f"panel {panel['id']} (in the picture: {', '.join(there) or 'nobody'})")
        parts += [f"  {line['ref']} {line['who']}: {line['text']}" for line in own if line["panel"] == panel["id"]]
    return "\n".join(parts) + "\n"


def slow_post(url: str, headers: dict[str, str], body: dict) -> dict:
    """vdlc's own call gives up after a minute; the lines of a whole book take longer."""
    request = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json", **headers}, method="POST")
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.loads(response.read().decode("utf-8"))


def _ask(book: dict[str, Any], cast: dict[str, Any], terms: list[str], note: str,
         post_json: PostJson) -> tuple[list[dict[str, Any]] | None, str]:
    prompt, reason = lines_prompt(book, cast, note), ""
    for attempt in range(2):
        asked = prompt if attempt == 0 else f"{prompt}\nYour last answer broke a rule: {reason}\nAnswer again, all of it.\n"
        try:
            reply = chat(asked, load_config().text_model, post_json=post_json)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            return None, f"the model did not answer: {exc}"
        try:
            return arrange(reply, book, cast, terms), ""
        except LinesError as exc:
            reason = str(exc)
    return None, reason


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


def edit(script: dict[str, Any], reply: str, terms: list[str] | tuple[str, ...] = ()) -> dict[str, Any]:
    """The script after "/line 3 new words" or "/line 3 drop"; LinesError says why not."""
    match = re.fullmatch(r"/line\s+(\d{1,3})\s+(\S.*)", " ".join(reply.split()))
    if not match:
        raise LinesError("write /line, the number, and the new words or drop")
    number, words = int(match.group(1)), match.group(2)
    added = [line for line in script["lines"] if line["added"]]
    if not 1 <= number <= len(added):
        raise LinesError(f"there is no added line {number}: they go from 1 to {len(added)}")
    target = added[number - 1]
    if words.lower() == "drop":
        lines = [line for line in script["lines"] if line is not target]
    else:
        _check_words(words, terms)
        lines = [line | {"text": words} if line is target else line for line in script["lines"]]
    return script | {"source": "edited", "lines": _number(_join([dict(line) for line in lines]))}


def edits(script: dict[str, Any], reply: str, terms: list[str] | tuple[str, ...] = ()) -> dict[str, Any]:
    """Several /line rows, whose numbers are those the author sees: so the last line changes first."""
    rows = [row for row in reply.replace("\r", "").splitlines() if row.strip()]
    numbers = [re.match(r"\s*/line\s+(\d{1,3})\s", row) for row in rows]
    if sum(map(bool, numbers)) < 2:
        return edit(script, reply, terms)
    if not all(numbers):
        raise LinesError(f"every row starts with /line and a number, not {rows[numbers.index(None)].strip()[:60]!r}")
    if len({int(number[1]) for number in numbers if number}) < len(rows):
        raise LinesError("one line is changed twice")
    for _, row in sorted(((int(number[1]), row) for number, row in zip(numbers, rows) if number), reverse=True):
        script = edit(script, row, terms)
    return script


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


def write_script(film: Path, script: dict[str, Any], cast: dict[str, Any]) -> None:
    folder = film / "cartoon"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "script.json").write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (folder / "script.md").write_text(show(script, cast), encoding="utf-8")


def lines_film(film_path: str | Path, note: str = "", reply: str = "", force: bool = False,
               post_json: PostJson | None = None, root: str | Path | None = None) -> tuple[Report, bool]:
    film = Path(film_path)
    book, cast = read_book(film), read_cast(film)
    terms = blocklist(Path.cwd() if root is None else Path(root))
    report = Report(f"VDLC cartoon lines: {film_path}")
    if reply:
        try:
            script = edits(read_script(film), reply, terms)
        except LinesError as exc:
            report.add("fail", "reply", str(exc))
            return report, False
        write_script(film, script, cast)
        report.add("ok", "reply", " ".join(reply.split()))
        return report, True
    note = " ".join(note.split())[:MAX_NOTE]
    if (film / "cartoon" / "script.json").is_file() and not note and not force:
        read_script(film)
        report.add("ok", "script.json", "kept as it is")
        return report, True
    lines, reason = _ask(book, cast, terms, note, post_json or slow_post)
    if lines is None and (film / "cartoon" / "script.json").is_file():
        report.add("fail", "lines", f"{reason}. The lines stay as they were")
        return report, False
    if lines is None:
        report.add("warn", "lines", f"{reason}. The film has the book's words only")
    script = {"film": film.name, "title": book["title"], "source": "book" if lines is None else "ollama",
              "lines": plain_lines(book, cast) if lines is None else lines}
    write_script(film, script, cast)
    count = sum(line["added"] for line in script["lines"])
    report.add("ok", "script.json", f"{len(script['lines'])} lines, {count} added, about {round(seconds(script['lines']))} seconds")
    return report, True
