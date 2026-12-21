"""The shared character kit: one SVG per card in cards/kit/, checked before the book uses it."""

from pathlib import Path
from xml.etree import ElementTree

from svglib.svglib import svg2rlg

KIT_MAX_BYTES = 200_000
ALLOWED_TAGS = {"svg", "g", "rect", "circle", "ellipse", "line", "polyline", "polygon", "path"}


def kit_path(root: str | Path, card_id: str) -> Path:
    return Path(root) / "cards" / "kit" / f"{card_id}.svg"


def _local(name: str) -> str:
    return name.rsplit("}", 1)[-1]


def svg_problems(path: str | Path) -> list[str]:
    """Everything that keeps a kit SVG off the page; an empty list means it is fine."""
    path = Path(path)
    try:
        size = path.stat().st_size
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ["not readable SVG"]
    problems: list[str] = []
    if size > KIT_MAX_BYTES:
        problems.append("larger than 200 KB")
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        # Never hand entities to a parser: they can expand without limit.
        problems.append("entities are not allowed")
        return problems
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError:
        problems.append("not readable SVG")
        return problems
    if _local(root.tag) != "svg":
        problems.append("not readable SVG")
        return problems
    try:
        drawing = svg2rlg(str(path))
    except Exception:
        drawing = None
    if drawing is None or not getattr(drawing, "width", 0) or not getattr(drawing, "height", 0):
        problems.append("not readable SVG")
    elements = root.iter()
    tags = sorted({_local(el.tag) for el in elements if isinstance(el.tag, str)} - ALLOWED_TAGS)
    problems.extend(f"element {tag} not allowed" for tag in tags)
    if any(_local(name) == "href" for el in root.iter() for name in el.attrib):
        problems.append("links are not allowed")
    return list(dict.fromkeys(problems))
