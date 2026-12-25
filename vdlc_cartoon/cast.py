"""Who is who: name the people in the book's drawings and its speakers in cartoon/cast.json."""

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

from vdlc.report import Report
from vdlc_cartoon.book import CartoonInputError, read_book
from vdlc_cartoon.figures import DrawingError, figures

KEYS = {"people", "voices", "panels"}


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _cards(root: Path) -> dict[str, dict[str, Any]]:
    """Every character and prop card: its display name, kind and the colours of its kit."""
    cards: dict[str, dict[str, Any]] = {}
    for kind in ("characters", "props"):
        for path in sorted((root / "cards" / kind).glob("*.md")):
            match = re.match(r"---\n(.*?)\n---", path.read_text(encoding="utf-8"), re.DOTALL)
            try:
                front = yaml.safe_load(match.group(1)) if match else {}
            except yaml.YAMLError:
                front = {}
            front = front if isinstance(front, dict) else {}
            kit = root / "cards" / "kit" / f"{path.stem}.svg"
            text = kit.read_text(encoding="utf-8") if kit.is_file() else ""
            cards[path.stem] = {"kind": kind, "name": str(front.get("name") or path.stem),
                                "colours": set(re.findall(r'(?:fill|stroke)="(#[0-9a-fA-F]{6})"', text))}
    return cards


def speaker(text: str, cards: dict[str, dict[str, Any]]) -> tuple[str, str]:
    """The name in cast.json for a book's free-text speaker, and how to show it: "Sister, possessed" is sister."""
    said = slug(text)
    names = [(slug(card["name"]), name) for name, card in cards.items()] + [(name, name) for name in cards]
    first = slug(re.split(r"[,(]", text)[0])
    for word, name in names:
        if first == word:
            return name, cards[name]["name"]
    for word, name in sorted(names, key=lambda pair: -len(pair[0])):
        if re.search(rf"(^|-){re.escape(word)}(-|$)", said) and cards[name]["kind"] == "props":
            return name, cards[name]["name"]
    shown = re.split(r"[,(]", text)[0].strip()
    return first or "someone", shown or "Someone"


def _by_kit(cards: dict[str, dict[str, Any]]) -> dict[str, str]:
    """A colour that only one character's kit has names that character."""
    kits = {name: card["colours"] for name, card in cards.items() if card["kind"] == "characters"}
    count = Counter(colour for colours in kits.values() for colour in colours)
    return {colour: name for name, colours in kits.items() for colour in colours if count[colour] == 1}


def _by_panels(drawn: list[tuple[dict[str, Any], dict[str, Any]]], kits: dict[str, str]) -> dict[str, str]:
    """A shirt worn by the only person of a picture whose only card is one character's is that character's."""
    votes: dict[str, Counter[str]] = {}
    for panel, found in drawn:
        if len(found["people"]) == 1 and len(panel["cards"]) == 1:
            shirt = found["people"][0]["shirt"]
            if shirt and shirt not in kits:
                votes.setdefault(shirt, Counter())[panel["cards"][0]] += 1
    return {shirt: count.most_common(1)[0][0] for shirt, count in votes.items()}


def build(book: dict[str, Any], root: Path) -> dict[str, Any]:
    cards = _cards(root)
    drawn = []
    for panel in book["panels"]:
        try:
            drawn.append((panel, figures(panel["drawing"])))
        except DrawingError as exc:
            raise CartoonInputError(f"the drawing of {panel['id']}: {exc}") from None
    kits = _by_kit(cards)
    shirts = _by_panels(drawn, kits) | kits
    people: dict[str, dict[str, Any]] = {}
    extras: dict[tuple[str, str, int], str] = {}
    speakers: dict[str, dict[str, Any]] = {}
    panels: dict[str, dict[str, Any]] = {}
    for panel, found in drawn:
        names: list[str] = []
        for person in found["people"]:
            name = person["label"] or shirts.get(person["shirt"], "")
            again = sum(1 for other in names if name and re.fullmatch(rf"{re.escape(name)}(-\d+)?", other))
            names.append(f"{name}-{again + 1}" if again else name)
        for line in panel["lines"]:
            who, shown = speaker(line["speaker"], cards)
            said = speakers.setdefault(who, {"name": shown, "speakers": []})["speakers"]
            if line["speaker"] not in said:
                said.append(line["speaker"])
            if who not in names and who not in cards and names.count("") == 1:
                names[names.index("")] = who   # the one person of the picture without a name is the one who speaks
        seen: Counter[tuple[str, str]] = Counter()
        for index, person in enumerate(found["people"]):
            if not names[index]:
                before = seen[person["shirt"], person["hair"]]
                seen[person["shirt"], person["hair"]] += 1
                names[index] = extras.setdefault((person["shirt"], person["hair"], before), f"extra-{len(extras) + 1}")
        props = [prop["label"] or _prop(prop["colours"], cards) for prop in found["props"]]
        panels[panel["id"]] = {"people": names, "props": props}
        for name in names:
            people.setdefault(name, {"name": cards[name]["name"] if name in cards else
                                     speakers.get(name, {}).get("name") or name.replace("-", " ").capitalize()})
    return {"people": people, "voices": {"narrator": {"name": "Narrator", "speakers": []}, **speakers}, "panels": panels}


def _prop(colours: list[str], cards: dict[str, dict[str, Any]]) -> str:
    """The prop card whose kit has the most of this group's colours, from two on."""
    best = max(((len(card["colours"] & set(colours)), name) for name, card in cards.items() if card["kind"] == "props"),
               default=(0, ""))
    return best[1] if best[0] >= 2 else ""


def read_cast(film_path: str | Path) -> dict[str, Any]:
    path = Path(film_path) / "cartoon" / "cast.json"
    try:
        cast = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CartoonInputError(f"missing {path}; run the cast step first") from None
    except (OSError, ValueError) as exc:
        raise CartoonInputError(f"cannot read {path}: {exc}") from None
    if not isinstance(cast, dict) or not all(isinstance(cast.get(key), dict) for key in KEYS):
        raise CartoonInputError(f"{path} needs people, voices and panels")
    return cast


def cast_film(film_path: str | Path, root: str | Path | None = None) -> tuple[Report, bool]:
    film = Path(film_path)
    book = read_book(film)
    report = Report(f"VDLC cartoon cast: {film_path}")
    path = film / "cartoon" / "cast.json"
    if path.is_file():
        cast = read_cast(film)
        report.add("ok", "cast.json", "kept as it is: delete it to name everybody again")
    else:
        cast = build(book, Path.cwd() if root is None else Path(root))
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(cast, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except OSError as exc:
            report.add("fail", "cast.json", str(exc))
            return report, False
        report.add("ok", "cast.json", f"{len(cast['people'])} people, {len(cast['voices'])} voices")
    for name in cast["people"]:
        where = [panel for panel, found in cast["panels"].items() if name in found["people"]]
        extra = name.startswith("extra-")
        report.add("warn" if extra else "ok", name, ("nobody knows who this is, so they keep still: " if extra else "") + ", ".join(where))
    return report, True
