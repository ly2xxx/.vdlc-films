"""Read a film folder and the shared cards into dataclasses."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Scene:
    type: str
    film: str
    scene: str
    title: str
    layer: str
    order: int
    character: str
    prop: str
    style: str
    sketch: str
    status: str
    action: str
    dialogue: str
    ad_slots: str
    prompt_text: str
    body: str
    path: Path


@dataclass
class Card:
    type: str
    id: str
    face_refs: list[str]
    refs: list[str]
    aspect: str
    negative_terms: list[str]
    prompt_text: str
    sections: dict[str, str]
    path: Path


@dataclass
class Film:
    path: Path
    root: Path
    scenes: list[Scene]
    cards: dict[str, Card]
    canvas: dict | None = field(default=None)

    def resolve_link(self, link: str) -> Card:
        match = re.search(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", link)
        card_id = (match.group(1) if match else link).strip()
        if card_id not in self.cards:
            raise KeyError(f"card not found: {card_id}")
        return self.cards[card_id]


def resolve_link(film: Film, link: str) -> Card:
    return film.resolve_link(link)


def _read_front_matter(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            meta = yaml.safe_load("".join(lines[1:i])) or {}
            return (meta if isinstance(meta, dict) else {}), "".join(lines[i + 1 :])
    return {}, text


def _sections(body: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    heading = None
    buf: list[str] = []
    for line in body.splitlines():
        if line.startswith("## "):
            if heading is not None:
                sections[heading] = "\n".join(buf).strip()
            heading = line[3:].strip()
            buf = []
        elif heading is not None:
            buf.append(line)
    if heading is not None:
        sections[heading] = "\n".join(buf).strip()
    return sections


def _first_quote(section: str) -> str:
    for line in section.splitlines():
        stripped = line.strip()
        if stripped.startswith("> "):
            return stripped[2:].strip()
    return ""


def _prop_prompt(body: str) -> str:
    rows = []
    for line in body.splitlines():
        stripped = line.strip()
        if not (stripped.startswith("|") and stripped.endswith("|")):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if cells and cells[0] == "Form":
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        rows.append(" | ".join(c for c in cells if c))
    return "\n".join(rows)


def _negative_terms(section: str) -> list[str]:
    terms = [line.strip()[2:].strip() for line in section.splitlines() if line.strip().startswith("- ")]
    quote = _first_quote(section)
    terms.extend(part.strip() for part in quote.split(", ") if part.strip())
    return terms


def _str(value) -> str:
    return "" if value is None else str(value)


def _list(value) -> list[str]:
    return [str(v) for v in value] if isinstance(value, list) else []


def _load_scene(path: Path) -> Scene:
    meta, body = _read_front_matter(path)
    sections = _sections(body)
    action = sections.get("Action", "")
    dialogue = sections.get("Dialogue", "")
    ad_slots = sections.get("Ad slot", sections.get("Ad slots", ""))
    return Scene(
        type=_str(meta.get("type")),
        film=_str(meta.get("film")),
        scene=_str(meta.get("scene")),
        title=_str(meta.get("title")),
        layer=_str(meta.get("layer")),
        order=int(meta.get("order") or 0),
        character=_str(meta.get("character")),
        prop=_str(meta.get("prop")),
        style=_str(meta.get("style")),
        sketch=_str(meta.get("sketch")),
        status=_str(meta.get("status")),
        action=action,
        dialogue=dialogue,
        ad_slots=ad_slots,
        prompt_text="\n\n".join(part for part in (action, dialogue, ad_slots) if part),
        body=body,
        path=path,
    )


def _load_card(path: Path) -> Card | None:
    meta, body = _read_front_matter(path)
    if "id" not in meta:
        return None
    sections = _sections(body)
    card_type = _str(meta.get("type"))
    if card_type == "character":
        prompt = _first_quote(sections.get("Prompt text (compiled into every shot)", ""))
    elif card_type == "style":
        prompt = _first_quote(sections.get("Style tokens (compiled into every shot)", ""))
    elif card_type == "prop":
        prompt = _prop_prompt(body)
    else:
        prompt = ""
    return Card(
        type=card_type,
        id=_str(meta.get("id")),
        face_refs=_list(meta.get("face_refs")),
        refs=_list(meta.get("refs")),
        aspect=_str(meta.get("aspect")),
        negative_terms=_negative_terms(sections.get("Negative terms", "")),
        prompt_text=prompt,
        sections=sections,
        path=path,
    )


def load_film(path: str | Path) -> Film:
    film_dir = Path(path)
    if not film_dir.is_dir() or not (film_dir / "scenes").is_dir():
        raise FileNotFoundError(f"film folder or scenes/ not found: {film_dir}")
    root = film_dir.parents[1]
    scenes = [_load_scene(p) for p in sorted((film_dir / "scenes").glob("*.md"))]
    scenes.sort(key=lambda s: s.order)
    cards: dict[str, Card] = {}
    for card_path in sorted((root / "cards").glob("**/*.md")):
        card = _load_card(card_path)
        if card is not None:
            cards[card.id] = card
    canvas_path = film_dir / "story.canvas"
    canvas = json.loads(canvas_path.read_text(encoding="utf-8")) if canvas_path.exists() else None
    return Film(path=film_dir, root=root, scenes=scenes, cards=cards, canvas=canvas)
