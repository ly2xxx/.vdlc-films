"""The map of a repository: what it is for, its parts, the way through them and who decides, each with a quote from the code."""

import json
import re
from pathlib import Path
from typing import Any, Iterator

from vdlc.report import Report
from vdlc_explain.scan import GUIDE, HIDDEN, ExplainInputError, _text, files

MAP = f"{GUIDE}/map.json"
KINDS = ("app", "website", "tool", "library", "pipeline", "collection")
LOOKS = ("machine", "desk", "shelf", "screen", "person", "cloud")
TRAVELLERS = ("page", "letter", "coin", "box", "photo", "message", "table")
WHO = ("person", "code")
SUPPORT = ("yes", "unclear", "no")
LABEL = 18   # characters
WORDS = {"purpose": 25, "for_whom": 10, "plain": 14, "dev": 25, "what": 8, "question": 10, "yes": 8, "no": 8, "text": 20, "word": 16}
QUOTE = 12   # characters
Map = dict[str, Any]


# ---- reading and naming ----

def read_map(root: str | Path) -> Map:
    path = Path(root) / MAP
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except OSError:
        raise ExplainInputError(f"there is no {MAP}; make the map first") from None
    except ValueError as exc:
        raise ExplainInputError(f"{MAP} is no JSON: {exc}") from None
    if not isinstance(found, dict):
        raise ExplainInputError(f"{MAP} is no map")
    return found


def write_map(root: str | Path, made: Map) -> None:
    path = Path(root) / MAP
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(made, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def claims(made: Map) -> Iterator[tuple[str, dict[str, Any], str]]:
    """Every claim with a quote: its name, its entry in the map, and what it says in a sentence."""
    label = {part["id"]: part["label"] for part in made["parts"]}
    if made["purpose"]:
        yield "purpose", made["purpose"], f"The project: {made['purpose']['text']} It is for: {made['purpose']['for_whom']}"
    if made["traveller"]:
        yield "traveller", made["traveller"], f"What goes in and travels through the project is: {made['traveller']['name']}"
    for part in made["parts"]:
        yield f"part:{part['id']}", part, f"{part['label']} is {'used from outside this repository' if part['outside'] else 'a part of it'}: {part['plain']} {part['dev']}"
    for link in made["links"]:
        yield f"link:{link['from']}>{link['to']}", link, f"{label.get(link['from'], link['from'])} gives {label.get(link['to'], link['to'])}: {link['what']}"
    for n, one in enumerate(made["decisions"], 1):
        yield f"decision:{n}", one, f"At {label.get(one['at'], one['at'])}, {'a person' if one['who'] == 'person' else 'code'} decides: {one['question']} Yes: {one['yes']} No: {one['no']}"
    for name in ("run", "test", "change_here", "rule"):
        if made["start"].get(name):
            says = {"run": "It is run with", "test": "Its tests are run with", "change_here": "A typical change is made here", "rule": "A rule for everybody who changes it"}[name]
            yield f"start:{name}", made["start"][name], f"{says}: {made['start'][name]['text']}"


# ---- the checks ----

def _clean(value: Any, words: int, problems: list[str], where: str, clip: bool) -> str:
    text = " ".join(re.sub(r"[\x00-\x1f<>]", " ", str(value if value is not None else "")).split())
    if re.search(r"://|\bwww\.|" + re.escape(HIDDEN), text):
        problems.append(f"{where} has a link or a hidden value in it")
        return ""
    if len(text.split()) > words:
        if not clip:
            problems.append(f"{where} has {len(text.split())} words, at most {words}")
        text = " ".join(text.split()[:words]).rstrip(",;:") + ("" if text.split()[words - 1][-1] in ".!?" else "…")
    return text


def locate(root: Path, evidence: Any, known: set[str]) -> tuple[list[dict[str, Any]], str]:
    """The quotes that are really in the code, each with its line; and why another one isn't."""
    found, wrong = [], "it has no quote"
    for one in evidence if isinstance(evidence, list) else [evidence]:
        if not isinstance(one, dict):
            continue
        path, quote = str(one.get("path", "")).strip().removeprefix("./"), str(one.get("quote", "")).strip("\r\n")
        quote = re.sub(r"^\s*\d+: ", "", quote)   # the number that `read` puts before a line
        if path not in known:
            wrong = f"there is no readable file {path or '(no path)'}"
            continue
        if len(quote.strip()) < QUOTE or HIDDEN in quote:
            wrong = f"its quote from {path} is shorter than {QUOTE} characters or hidden"
            continue
        text = _text(root / path) or ""
        places = [match.start() for match in re.finditer(re.escape(quote.strip()), text)]
        if not places:
            wrong = f"{path} does not say \"{quote.strip()[:80]}\""
            continue
        lines = [text.count("\n", 0, place) + 1 for place in places]
        near = one.get("line") if isinstance(one.get("line"), int) else lines[0]
        found.append({"path": path, "quote": quote.strip(), "line": min(lines, key=lambda line: abs(line - near))})
    return found, "" if found else wrong


def _list(value: Any) -> list[dict[str, Any]]:
    return [one for one in value if isinstance(one, dict)] if isinstance(value, list) else []


def check_map(answer: Any, root: str | Path, clip: bool = False) -> tuple[Map, list[str]]:
    """The answer in the map's own shape, without what the code doesn't bear out; and what was wrong with it.
    With `clip`, too many words are cut instead of refused."""
    root = Path(root)
    known, problems = set(files(root)), []
    folders = {str(parent) for path in known for parent in Path(path).parents if str(parent) != "."}
    answer = answer if isinstance(answer, dict) else {}
    left: list[str] = []

    def proved(entry: dict[str, Any], name: str, made: dict[str, Any], says: str) -> bool:
        evidence, wrong = locate(root, entry.get("evidence"), known)
        if wrong:
            problems.append(f"{name}: {wrong}")
            left.append(f"{says}: {wrong}")
            return False
        made["evidence"] = evidence
        made["support"] = entry["support"] if entry.get("support") in SUPPORT else "unclear"
        return True

    def words(entry: dict[str, Any], key: str, where: str, kind: str = "") -> str:
        return _clean(entry.get(key), WORDS[kind or key], problems, f"{where} {key}", clip)

    kind = answer.get("kind") if answer.get("kind") in KINDS else "tool"
    entry = answer.get("purpose") if isinstance(answer.get("purpose"), dict) else {}
    purpose = {"text": words(entry, "text", "purpose", "purpose"), "for_whom": words(entry, "for_whom", "purpose")}
    if not purpose["text"] or not proved(entry, "purpose", purpose, "What it is for"):
        problems.append("purpose is missing")
        purpose = {}

    parts: list[dict[str, Any]] = []
    for entry in _list(answer.get("parts"))[:8]:
        made = {"id": re.sub(r"[^a-z0-9]+", "-", str(entry.get("id") or entry.get("label") or "").lower()).strip("-")[:24]}
        name = f"part:{made['id']}"
        label = _clean(entry.get("label"), 4, problems, f"{name} label", True).rstrip("…")
        if len(label) > LABEL:
            if not clip:
                problems.append(f"{name}: the label \"{label}\" has {len(label)} characters, at most {LABEL}")
            label = label[:LABEL + 1].rsplit(" ", 1)[0][:LABEL]
        path = str(entry.get("path") or "").strip().removeprefix("./").rstrip("/")
        outside = entry.get("outside") is True
        made |= {"label": label, "plain": words(entry, "plain", name), "dev": words(entry, "dev", name), "look": entry.get("look") if entry.get("look") in LOOKS else "machine",
                 "path": "" if outside else path, "outside": outside}
        if not (made["id"] and label and made["plain"]) or any(made["id"] == part["id"] or label == part["label"] for part in parts):
            problems.append(f"{name}: an id, a label and plain words are needed, and no two parts are called the same")
            continue
        if not outside and path not in known and path not in folders:
            problems.append(f"{name}: there is no file or folder {path or '(no path)'}")
            left.append(f"{label}: there is no file or folder {path or '(no path)'}")
            continue
        if proved(entry, name, made, label):
            parts.append(made)
    ids = {part["id"] for part in parts}
    if not 3 <= len(_list(answer.get("parts"))) <= 8:
        problems.append("3 to 8 parts are needed")

    def person(entry: dict[str, Any], key: str) -> str:
        wanted = re.sub(r"[^a-z0-9]+", "-", str(entry.get(key, "")).lower()).strip("-")[:24]
        return wanted if wanted in ids else ""

    links: list[dict[str, Any]] = []
    for entry in _list(answer.get("links"))[:12]:
        made = {"from": person(entry, "from"), "to": person(entry, "to")}
        name = f"link:{entry.get('from')}>{entry.get('to')}"
        made["what"] = words(entry, "what", name)
        if not made["from"] or not made["to"] or made["from"] == made["to"] or not made["what"]:
            problems.append(f"{name}: a link joins two different parts of the map and says what passes")
        elif not any((made["from"], made["to"]) == (link["from"], link["to"]) for link in links) and proved(entry, name, made, f"{made['from']} to {made['to']}"):
            links.append(made)

    entry = answer.get("traveller") if isinstance(answer.get("traveller"), dict) else {}
    traveller = {"name": _clean(entry.get("name"), 4, problems, "traveller name", clip), "look": entry.get("look") if entry.get("look") in TRAVELLERS else "box"}
    if not traveller["name"] or not proved(entry, "traveller", traveller, "What goes in"):
        traveller = {}
    asked = [person({"id": one}, "id") for one in answer.get("journey", []) if isinstance(one, str)] if isinstance(answer.get("journey"), list) else []
    journey = walk(asked, links)
    if kind != "collection" and len(journey) < min(2, len(asked) or 2):
        problems.append("journey: every step needs a link from the part before it, with a quote")

    decisions: list[dict[str, Any]] = []
    for n, entry in enumerate(_list(answer.get("decisions"))[:3], 1):
        name = f"decision:{n}"
        made = {"at": person(entry, "at"), "who": entry.get("who") if entry.get("who") in WHO else "code", **{key: words(entry, key, name) for key in ("question", "yes", "no")}}
        if not (made["at"] and made["question"] and made["yes"] and made["no"]):
            problems.append(f"{name}: it needs a part of the map, a question, and what follows a yes and a no")
        elif proved(entry, name, made, made["question"]):
            decisions.append(made)

    given, start = answer.get("start") if isinstance(answer.get("start"), dict) else {}, {}
    for key in ("run", "test", "change_here", "rule"):
        entry = given.get(key)
        if isinstance(entry, dict) and entry.get("text"):
            made = {"text": words(entry, "text", f"start:{key}")}
            if made["text"] and proved(entry, f"start:{key}", made, made["text"]):
                start[key] = made
    first = [str(path).strip().removeprefix("./") for path in given.get("read_first", [])] if isinstance(given.get("read_first"), list) else []
    problems += [f"start:read_first: there is no readable file {path}" for path in first if path not in known]
    start["read_first"] = list(dict.fromkeys(path for path in first if path in known))[:3]

    everything = ""
    meanings = []
    for entry in _list(answer.get("words"))[:8]:
        term, plain = _clean(entry.get("term"), 3, problems, "word", True), words(entry, "plain", "word", "word")
        everything = everything or "\n".join((_text(root / path) or "").lower() for path in known)
        if term and plain and term.lower() in everything:
            meanings.append({"term": term, "plain": plain})
        elif term:
            problems.append(f"word:{term}: the repository never says it")
    return {"kind": kind, "purpose": purpose, "traveller": traveller, "parts": parts, "links": links, "journey": journey, "decisions": decisions,
            "start": start, "words": meanings, "left_out": list(dict.fromkeys(left))}, list(dict.fromkeys(problems))


def walk(asked: list[str], links: list[dict[str, Any]]) -> list[str]:
    """The longest stretch of the journey in which every step has its link; at most six parts, none twice."""
    joined, best, run = {(link["from"], link["to"]) for link in links}, [], []
    for one in dict.fromkeys(asked):
        run = [*run, one] if one and run and (run[-1], one) in joined else [one] if one else []
        best = run if len(run) > len(best) else best
    return best[:6] if len(best) > 1 else []


def usable(made: Map) -> str:
    """Why no guide can be made of it; "" when one can."""
    if not made["purpose"]:
        return "nothing in the code says what the project is for"
    if len(made["parts"]) < 3:
        return f"only {len(made['parts'])} of its parts could be shown in the code, 3 are needed"
    if not made["journey"] and not any(part["path"] for part in made["parts"]):
        return "neither a way through the project nor its folders could be shown in the code"
    return ""


def _nothing() -> Map:
    return {"kind": "tool", "purpose": {}, "traveller": {}, "parts": [], "links": [], "journey": [], "decisions": [], "start": {"read_first": []}, "words": [], "left_out": []}


def check_repo(root: str | Path = ".") -> tuple[Report, bool]:
    """Is every quote of the map still in the code? Needs no key. It fills in the lines, and takes nothing out by itself."""
    root = Path(root)
    given = read_map(root)
    made, problems = check_map(given, root, clip=False)
    report = Report("VDLC explain: the map against the code")
    for problem in problems:
        report.add("fail", "map.json", problem)
    if not problems and (why := usable(made)):
        report.add("fail", "map.json", why)
    if any(row.status == "fail" for row in report.rows):
        return report, False
    made["left_out"] = given.get("left_out", []) if isinstance(given.get("left_out"), list) else []
    new = {key: str(given.get(key, "")) for key in ("repo", "commit", "focus")} | made
    if new != given:
        write_map(root, new)
    report.add("ok", "map.json", f"{sum(1 for _ in claims(made))} claims, every quote is in the code")
    return report, True
