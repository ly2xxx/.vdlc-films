"""Plan what moves: a camera for each picture and cues tied to the film's lines, in cartoon/acting.json."""

import json
import re
from pathlib import Path
from typing import Any

from vdlc.config import load_config
from vdlc.ollama import chat
from vdlc.report import Report
from vdlc_cartoon.book import CartoonInputError, read_book
from vdlc_cartoon.cast import read_cast
from vdlc_cartoon.lines import PostJson, read_script, slow_post

CAMERAS = ("hold", "push-in", "pull-back", "pan-left", "pan-right", "close-up")
FACES = ("calm", "smile", "worried", "scared", "sly")
SIDES = ("left", "right", "up", "down", "camera")
PERSON = {"look": "a name or a side", "face": "one of " + ", ".join(FACES), "point": "a name or a side",
          "reach": "a name or a side", "shake": "", "walk-in": "left or right", "walk-out": "left or right"}
PROP = {"slide": "a name or a side", "hop": "a name or a side", "shake": "", "rise": "", "drop": "", "appear": "", "vanish": ""}
SOUNDS = ("footsteps", "door", "clunk", "slither", "whoosh", "splash", "engine", "birds", "traffic")
MAX_CUES = 8   # a picture
MOVES = {"hold": "hold", "zoom-in": "push-in", "zoom-out": "pull-back", "pan-left": "pan-left", "pan-right": "pan-right"}
MOOD_FACES = {"happy": "smile", "excited": "smile", "shock": "scared", "deadpan": "calm"}
HEARD = (("footsteps", r"footsteps?|steps grow"), ("door", r"doors?|knock\w*"), ("clunk", r"lid|clicks?|slams?|shuts?"),
         ("slither", r"slides?|slither\w*|crawls?"), ("splash", r"splash\w*|paddy|pond|stew|pours?"),
         ("whoosh", r"flies|fl(?:ew|ying)|rush\w*|falls?|spins?|vanish\w*|crash\w*"), ("engine", r"cars?|bus|engine|drives?|plane"),
         ("traffic", r"traffic|street|commut\w*|city"), ("birds", r"birds?|fields?|countryside|garden|morning"))


class ActingError(ValueError):
    pass


def cast_of(panel: str, cast: dict[str, Any]) -> tuple[list[str], list[str]]:
    """The people and the props a cue may name in this picture. A prop is its card, or prop-1, prop-2, …"""
    found = cast["panels"].get(panel, {})
    people = [name for name in found.get("people", []) if not name.startswith("extra-")]
    props = [f"prop-{number}" for number, _ in enumerate(found.get("props", []), start=1)]
    return people, props + [name for name in dict.fromkeys(found.get("props", [])) if name and name not in people]


def check(plan: Any, script: dict[str, Any], cast: dict[str, Any]) -> dict[str, Any]:
    """The plan with every picture, or ActingError with the first thing in it that can't be played."""
    lines: dict[str, list[dict[str, Any]]] = {}
    for line in script["lines"]:
        lines.setdefault(line["panel"], []).append(line)
    if not isinstance(plan, dict) or not isinstance(plan.get("panels"), dict):
        raise ActingError('the plan needs "panels"')
    unknown = [name for name in plan["panels"] if name not in lines]
    if unknown:
        raise ActingError(f"there is no picture {unknown[0]!r}")
    panels = {}
    for name in lines:
        entry = plan["panels"].get(name) or {}
        if not isinstance(entry, dict) or not isinstance(entry.get("cues", []), list):
            raise ActingError(f"{name} needs a camera and a list of cues")
        people, props = cast_of(name, cast)
        camera = entry.get("camera") or {"move": "hold"}
        if not isinstance(camera, dict) or camera.get("move") not in CAMERAS:
            raise ActingError(f"{name}: the camera is one of {', '.join(CAMERAS)}")
        on = camera.get("on") or ""
        if camera["move"] == "close-up" and on not in people + props:
            raise ActingError(f"{name}: a close-up needs somebody in the picture, not {on!r}")
        if len(entry.get("cues", [])) > MAX_CUES:
            raise ActingError(f"{name} has more than {MAX_CUES} cues")
        cues = [_cue(cue, name, lines[name], people, props) for cue in entry.get("cues", [])]
        panels[name] = {"camera": {"move": camera["move"], "on": on if camera["move"] == "close-up" else ""}, "cues": cues}
    return panels


def said(text: str, word: str) -> int:
    """Where a whole word (or a few of them) is in a line; -1 when nobody says it."""
    found = re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text, re.IGNORECASE)
    return found.start() if found else -1


def _cue(cue: Any, panel: str, lines: list[dict[str, Any]], people: list[str], props: list[str]) -> dict[str, str]:
    if not isinstance(cue, dict) or not all(isinstance(value, str) for value in cue.values()):
        raise ActingError(f"{panel}: a cue is an object of words")
    line = next((line for line in lines if line["id"] == cue.get("line")), None)
    if line is None:
        raise ActingError(f"{panel}: there is no line {cue.get('line')!r}")
    at = cue.get("at") or "start"
    if at not in ("start", "end") and said(line["text"], at) < 0:
        raise ActingError(f"{panel}: {at!r} is not said in line {line['id']}")
    who, do, to = cue.get("who", ""), cue.get("do", ""), cue.get("to") or ""
    if who == "room":
        if do != "sound" or to not in SOUNDS:
            raise ActingError(f"{line['id']}: the room has only a sound: {', '.join(SOUNDS)}")
    elif who in people or who in props:
        able = PERSON if who in people else PROP
        if do not in able:
            raise ActingError(f"{line['id']}: {who} can't {do!r}, only {', '.join(able)}")
        wanted = able[do]
        if (wanted.startswith("one of") and to not in FACES) or (wanted == "left or right" and to not in SIDES[:2]) or (
                wanted.startswith("a name") and (to == who or to not in (*people, *props, *SIDES))) or (not wanted and to):
            raise ActingError(f"{line['id']}: {who} {do} needs {wanted or 'nothing more'}, not {to!r}")
    else:
        raise ActingError(f"{line['id']}: {who!r} is not in the picture")
    return {"line": line["id"], "at": at, "who": who, "do": do, "to": to}


def default_plan(script: dict[str, Any], cast: dict[str, Any], shots: dict[str, str]) -> dict[str, Any]:
    """The film without a model: people look at who speaks, moods set faces, and the words make the sounds."""
    panels: dict[str, dict[str, Any]] = {}
    for line in script["lines"]:
        name = line["panel"]
        people, _ = cast_of(name, cast)
        entry = panels.setdefault(name, {"camera": {"move": MOVES.get(shots.get(name, ""), "push-in"), "on": ""}, "cues": []})
        cues, here = entry["cues"], [who for who in line["who"].split("+") if who in people]

        def add(who: str, do: str, to: str, at: str = "start") -> None:
            if len(cues) < MAX_CUES:
                cues.append({"line": line["id"], "at": at, "who": who, "do": do, "to": to})

        if line["who"] == "narrator":
            used = {cue["to"] for cue in cues if cue["do"] == "sound"}
            for sound, words in HEARD:
                found = re.search(rf"\b(?:{words})\b", line["text"], re.IGNORECASE)
                if found and sound not in used and len(used) < 2:
                    add("room", "sound", sound, found.group(0))
                    used.add(sound)
            continue
        for who in here:
            if line["mood"]:
                add(who, "face", MOOD_FACES[line["mood"]])
        for who in people:
            if who not in here:
                add(who, "look", here[0] if here else "right")
    return {"panels": panels}


def read_shots(film: Path) -> dict[str, str]:
    """The camera moves of the book's animatic, when it has one."""
    try:
        shots = json.loads((film / "book" / "shots.json").read_text(encoding="utf-8"))["shots"]
        return {str(shot["panel"]): str(shot["move"]) for shot in shots}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def acting_prompt(book: dict[str, Any], script: dict[str, Any], cast: dict[str, Any]) -> str:
    def table(actions: dict[str, str]) -> str:
        return "; ".join(f"{do} (to: {to})" if to else do for do, to in actions.items())
    parts = [
        ("You direct a cartoon made from a picture book. The drawings stay; you decide what moves in them. "
         "Everybody already breathes, blinks and talks. Give each picture a camera and a few cues that make the "
         "story clear and the jokes land."),
        ('Reply with JSON exactly: {"panels": {"1-p1": {"camera": {"move": "push-in", "on": ""}, "cues": '
         '[{"line": "1-p1-1", "at": "start", "who": "name", "do": "look", "to": "name"}]}}}'),
        "camera move: " + ", ".join(CAMERAS) + ". close-up needs on: a person or prop of the picture.",
        "at: start, end, or a word that is said in that line.",
        "A person can: " + table(PERSON) + ".",
        "A prop can: " + table(PROP) + ".",
        'The room can: {"who": "room", "do": "sound", "to": one of ' + ", ".join(SOUNDS) + "}.",
        "Sides: " + ", ".join(SIDES) + ".",
        f"At most {MAX_CUES} cues a picture, and only the people and props listed for it. Often two or three are best.",
        "The pictures:",
    ]
    shots = {panel["id"]: panel for panel in book["panels"]}
    for name in dict.fromkeys(line["panel"] for line in script["lines"]):
        people, props = cast_of(name, cast)
        parts.append(f"{name}: {shots[name]['scene'] if name in shots else ''}. People: {', '.join(people) or 'nobody'}. "
                     f"Props: {', '.join(props) or 'none'}")
        parts += [f"  {line['id']} {line['who']}: {line['text']}" for line in script["lines"] if line["panel"] == name]
    return "\n".join(parts) + "\n"


def _ask(prompt: str, script: dict[str, Any], cast: dict[str, Any], post_json: PostJson) -> tuple[dict[str, Any] | None, str]:
    reason = ""
    for attempt in range(2):
        asked = prompt if attempt == 0 else f"{prompt}\nYour last answer broke a rule: {reason}\nAnswer again, all of it.\n"
        try:
            reply = chat(asked, load_config().text_model, post_json=post_json)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            return None, f"the model did not answer: {exc}"
        try:
            return check(reply, script, cast), ""
        except ActingError as exc:
            reason = str(exc)
    return None, reason


def read_acting(film_path: str | Path, script: dict[str, Any], cast: dict[str, Any]) -> dict[str, Any]:
    """cartoon/acting.json's pictures, checked against today's lines: people and Claude edit this file."""
    path = Path(film_path) / "cartoon" / "acting.json"
    try:
        return check(json.loads(path.read_text(encoding="utf-8")), script, cast)
    except FileNotFoundError:
        raise CartoonInputError(f"missing {path}; run the acting step first") from None
    except (OSError, ValueError) as exc:
        raise CartoonInputError(f"{path}: {exc}") from None


def acting_film(film_path: str | Path, force: bool = False, post_json: PostJson | None = None) -> tuple[Report, bool]:
    film = Path(film_path)
    book, cast, script = read_book(film), read_cast(film), read_script(film)
    report = Report(f"VDLC cartoon acting: {film_path}")
    path = film / "cartoon" / "acting.json"
    if path.is_file() and not force:
        try:
            read_acting(film, script, cast)
            report.add("ok", "acting.json", "kept as it is")
            return report, True
        except CartoonInputError as exc:
            report.add("warn", "acting.json", f"{exc}. It is planned again")
    panels, reason = _ask(acting_prompt(book, script, cast), script, cast, post_json or slow_post)
    source = "ollama"
    if panels is None:
        source = "default"
        report.add("warn", "acting", f"{reason}. The film has the simple plan")
        panels = check(default_plan(script, cast, read_shots(film)), script, cast)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"film": film.name, "source": source, "panels": panels}, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    report.add("ok", "acting.json", f"{len(panels)} pictures, {sum(len(panel['cues']) for panel in panels.values())} cues")
    return report, True
