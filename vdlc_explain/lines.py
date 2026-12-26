"""The words of both films. Code chooses the scenes from the map; a model writes what is said in them, and code checks every line."""

import json
import re
from typing import Any

from vdlc_cartoon.lines import MOODS, sentences
from vdlc_explain.map import Map, claims
from vdlc_explain.scan import HIDDEN

FILMS = ("everyone", "developer")
WORDS = {"everyone": 150, "developer": 250}   # in a film
SENTENCE = 14                                 # words
KEYS = {"id", "scene", "who", "text", "mood", "from", "joke"}
SPEAKERS = ("narrator", "traveller")
JARGON = {"api", "backend", "branch", "commit", "commits", "container", "cron", "database", "deploy", "deployed", "endpoint", "frontend", "git", "json", "merge", "merged", "merges", "module",
          "modules", "parser", "pipeline", "pull", "queue", "repo", "repository", "script", "scripts", "server", "sql", "token", "url", "webhook", "workflow", "workflows", "yaml"}
NUMBERS = {"two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12", "hundred": "100", "thousand": "1000"}
Line = dict[str, Any]


# ---- the scenes ----

def scenes(made: Map, film: str) -> list[dict[str, Any]]:
    """The film's scenes in order, each with its parts and the claims that may be told in it."""
    parts = {part["id"]: part for part in made["parts"]}
    known = {name for name, _, _ in claims(made)}
    found: list[dict[str, Any]] = []

    def add(name: str, shown: list[str], told: list[str]) -> None:
        found.append({"scene": name, "parts": shown, "claims": [claim for claim in dict.fromkeys(told) if claim in known or claim == "start:read_first"]})

    add("door", [], ["purpose", "traveller"])
    stops, belt, gates, belts = made["journey"], [], [], 0
    for n, stop in enumerate(stops):
        belt.append(stop)
        here = [f"gate:{k}" for k, one in enumerate(made["decisions"], 1) if one["at"] == stop]
        if here or n == len(stops) - 1:   # the belt stops where somebody decides, then goes on
            belts += 1
            ways = [f"link:{a}>{b}" for a, b in zip(stops, stops[1:]) if b in belt]
            add(f"belt:{belts}", belt, [f"part:{one}" for one in belt] + ways)
            for name in here:
                add(name, [stop], [f"decision:{name[5:]}", f"part:{stop}"])
            belt = []
        gates += here
    for n, one in enumerate(made["decisions"], 1):
        if f"gate:{n}" not in gates:
            add(f"gate:{n}", [one["at"]], [f"decision:{n}", f"part:{one['at']}"])
    talks = 0
    for link in made["links"]:
        away = [one for one in (link["from"], link["to"]) if parts[one]["outside"]]
        if len(away) == 1 and away[0] not in stops and talks < (1 if film == "everyone" else 2) and not any(away[0] in scene["parts"] for scene in found):
            talks += 1
            add(f"talk:{talks}", [link["to"] if away[0] == link["from"] else link["from"], away[0]], [f"link:{link['from']}>{link['to']}", f"part:{away[0]}"])
    rooms = [part["id"] for part in made["parts"] if part["path"]][:5]
    if film == "everyone" and stops:   # what the way doesn't pass is shown here, or nobody would hear of it
        rooms = [part["id"] for part in made["parts"] if not part["outside"] and not any(part["id"] in scene["parts"] for scene in found)][:3]
    if rooms:
        add("rooms", rooms, [f"part:{one}" for one in rooms])
    first = [f"start:{key}" for key in ("run", "test", "read_first", "change_here", "rule") if made["start"].get(key)]
    if film == "developer" and first:
        add("desk", [], first)
    add("end", [], ["purpose", "traveller"])
    return found


# ---- the checks ----

def _known(made: Map) -> str:
    """Everything the map says, its quotes too: a name or a number of a line has to be in it."""
    return json.dumps({key: value for key, value in made.items() if key not in ("left_out", "commit")}, ensure_ascii=False).lower()


def spoken(text: str) -> str:
    """Why nobody can say this aloud; "" when one can."""
    if HIDDEN in text or re.search(r"://|\bwww\.", text):
        return "has a link or a hidden value"
    odd = re.search(r"\S*[\w)][/\\_.=:](?=[\w/])\S*|[`<>{}\[\]*_#|$~^\\/=@+]|(?<!\w)--?\w+", re.sub(r"\b\d+[.:]\d+\b", "", text))
    return f"has {odd.group(0)!r}, which nobody can say: commands and paths are shown on the screen" if odd else ""


def check_line(line: Line, scene: dict[str, Any], made: Map, film: str, known: str) -> list[str]:
    text, wrong = line["text"], []
    if not text:
        return ["a line has no words"]
    if why := spoken(text):
        return [f"\"{text[:80]}\" {why}"]
    for sentence in sentences(text):
        if len(sentence.split()) > SENTENCE:
            wrong.append(f"\"{sentence[:80]}\" has {len(sentence.split())} words, at most {SENTENCE} a sentence")
        words = re.findall(r"[\w'’-]+", sentence)
        for word in words[1:]:
            if word[0].isupper() and not re.match(r"I(['’]\w+)?$", word) and re.sub(r"['’]s$", "", word).lower() not in known:
                wrong.append(f"\"{sentence[:80]}\" names {word}, which is not in the map")
    low = [word.lower() for word in re.findall(r"[\w'’]+", text)]
    for word in low:
        if (word.isdigit() or word in NUMBERS) and not re.search(rf"\b({re.escape(word)}|{NUMBERS.get(word, next((name for name, digit in NUMBERS.items() if digit == word), word))})\b", known):
            wrong.append(f"\"{text[:80]}\" has the number {word}, which is not in the map")
    if film == "everyone":
        explained = " ".join([word["term"] for word in made["words"]] + [part["label"] for part in made["parts"]]).lower()
        wrong += [f"\"{text[:80]}\" says {word}, a word for developers" for word in dict.fromkeys(low) if word in JARGON and word not in explained]
    if line["who"] not in SPEAKERS:
        wrong.append(f"\"{text[:80]}\": the speaker is narrator or traveller")
    if line["mood"] not in MOODS:
        wrong.append(f"\"{text[:80]}\": {line['mood']!r} is no mood")
    if line["joke"]:
        if line["who"] != "traveller":
            wrong.append(f"\"{text[:80]}\": only the traveller jokes")
        if re.search(r"\d", text):
            wrong.append(f"\"{text[:80]}\": a joke states no fact, so no number")
    elif not line["from"] or not set(line["from"]) <= set(scene["claims"]):
        wrong.append(f"\"{text[:80]}\": \"from\" needs claims of its scene {scene['scene']}: {', '.join(scene['claims'])}")
    return wrong


def _scene_wrong(scene: dict[str, Any], lines: list[Line]) -> list[str]:
    """What a scene as a whole lacks: the belt needs a word about each of its parts, in order."""
    told = [claim for line in lines if not line["joke"] for claim in line["from"]]
    if scene["scene"].startswith("belt"):
        first = [told.index(f"part:{one}") if f"part:{one}" in told else -1 for one in scene["parts"]]
        if -1 in first or first != sorted(first):
            return [f"{scene['scene']}: each of {', '.join(scene['parts'])} needs a line \"from\" its part, in this order"]
    elif scene["scene"].startswith("gate") and scene["claims"][0] not in told:
        return [f"{scene['scene']}: no line tells {scene['claims'][0]}"]
    return [] if told else [f"{scene['scene']}: no line tells what is there"]


def arrange(answer: Any, made: Map, film: str, keep: bool = False) -> tuple[list[Line], list[str]]:
    """The film's lines from a model's answer, scene by scene, and what is wrong with it. With `keep`, a scene that breaks a rule gets the map's own sentences."""
    given: dict[str, list[Any]] = {}
    for one in answer.get("scenes", []) if isinstance(answer, dict) and isinstance(answer.get("scenes"), list) else []:
        if isinstance(one, dict) and isinstance(one.get("lines"), list):
            given.setdefault(str(one.get("scene")), one["lines"])
    known, lines, problems = _known(made), [], []
    for scene in scenes(made, film):
        here: list[Line] = []
        wrong = [] if scene["scene"] in given else [f"{scene['scene']}: there are no lines for it"]
        for one in given.get(scene["scene"], [])[:10]:
            if not isinstance(one, dict):
                wrong.append(f"{scene['scene']}: a line is no object")
                continue
            source = one.get("from") if isinstance(one.get("from"), list) else [one.get("from")]
            line = {"id": 0, "scene": scene["scene"], "who": str(one.get("who") or ""), "text": " ".join(str(one.get("text") or "").split()), "mood": str(one.get("mood") or ""),
                    "from": [claim for claim in source if isinstance(claim, str) and claim], "joke": one.get("joke") is True}
            if line["joke"]:
                line["from"] = []
            bad = check_line(line, scene, made, film, known)
            wrong += bad
            if not bad or not line["joke"] or not keep:   # a joke that breaks a rule is only left out
                here.append(line)
        if keep:
            wrong = [bad for line in here for bad in check_line(line, scene, made, film, known)] + ([] if scene["scene"] in given else ["missing"])
        wrong += _scene_wrong(scene, here) if not wrong else []
        problems += wrong
        lines += plain_lines(scene, made) if wrong and keep else here
    count = sum(len(line["text"].split()) for line in lines)
    if count > WORDS[film]:
        if keep:
            lines = _shorter(lines, made, film)
        else:
            problems.append(f"the film has {count} words, at most {WORDS[film]}")
    return lines, problems


def _shorter(lines: list[Line], made: Map, film: str) -> list[Line]:
    """Without the last jokes, then without lines that no scene needs, until it fits."""
    there = {scene["scene"]: scene for scene in scenes(made, film)}
    for joke in (True, False):
        for line in [line for line in reversed(lines) if line["joke"] == joke]:
            if sum(len(one["text"].split()) for one in lines) <= WORDS[film]:
                return lines
            rest = [one for one in lines if one is not line]
            if joke or not _scene_wrong(there[line["scene"]], [one for one in rest if one["scene"] == line["scene"]]):
                lines = rest
    return lines


# ---- the map's own sentences ----

def aloud(text: str) -> str:
    """A sentence of the map so that a voice can read it: "web/server.js" is "server"."""
    text = re.sub(r"`", "", text)
    text = re.sub(r"[\w.~-]*(?:/[\w.-]+)+/?", lambda found: found.group(0).rstrip("/").rpartition("/")[2], text)
    text = re.sub(r"\b([\w-]*[A-Za-z_][\w-]*)\.[a-zA-Z]{1,5}\b", r"\1", text)
    text = re.sub(r"[\\_<>{}\[\]*#|$~^/=@+]|(?<!\w)--?(?=\w)", " ", text)
    text = " ".join(re.sub(r"\(\s*\)", "", text).replace("…", ".").split()) or "This."
    return text[:1].upper() + text[1:] + ("" if text[-1] in ".!?" else ".")


def plain_lines(scene: dict[str, Any], made: Map) -> list[Line]:
    """What the map says about a scene, without a joke."""
    parts, (what, _, number) = {part["id"]: part for part in made["parts"]}, scene["scene"].partition(":")
    rows: list[tuple[str, list[str]]] = []
    if what == "door":
        rows = [(aloud(made["purpose"]["text"]), ["purpose"])]
        if made["traveller"]:
            rows.append((aloud(f"In goes {made['traveller']['name']}"), ["traveller"]))
    elif what in ("belt", "rooms"):
        rows = [(f"{aloud(parts[one]['label'])} {aloud(parts[one]['plain'])}", [f"part:{one}"]) for one in scene["parts"]]
    elif what == "gate":
        one = made["decisions"][int(number) - 1]
        who = "Here a person decides." if one["who"] == "person" else "Here the rules decide."
        rows = [(f"{who} {aloud(one['question'])}", [f"decision:{number}"]), (f"If yes: {aloud(one['yes'])} If no: {aloud(one['no'])}", [f"decision:{number}"])]
    elif what == "talk":
        link = next(one for one in made["links"] if {one["from"], one["to"]} == set(scene["parts"]))
        rows = [(f"{aloud(parts[scene['parts'][1]]['label'])[:-1]} is not part of this project.", [f"part:{scene['parts'][1]}"]),
                (f"From {aloud(parts[link['from']]['label'])[:-1]} to {aloud(parts[link['to']]['label'])[:-1]} goes this: {aloud(link['what'])}", [f"link:{link['from']}>{link['to']}"])]
    elif what == "desk":
        says = {"run": "This is how you run it.", "test": "This is how you test it.", "read_first": "Read these first.", "change_here": "", "rule": ""}
        rows = [(says[claim[6:]] or aloud(made["start"][claim[6:]]["text"]), [claim]) for claim in scene["claims"]]
    else:
        rows = [("That is how it works. The page has the rest.", ["purpose"])]
    return [{"id": 0, "scene": scene["scene"], "who": "narrator", "text": text, "mood": "", "from": source, "joke": False} for text, source in rows]
