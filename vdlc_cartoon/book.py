"""Read a finished picture book: its panels in order, with their words and drawings."""

from pathlib import Path
from typing import Any

from vdlc.book import ILLUSTRATION_MAX_BYTES, _illustration_target, _read_script


class CartoonInputError(ValueError):
    pass


def read_book(film_path: str | Path) -> dict[str, Any]:
    """The title, and each panel with its scene, narration, spoken lines, cards and drawing."""
    film = Path(film_path)
    if not (film / "book" / "script.json").is_file():
        raise CartoonInputError(f"finish the book first: {film}/book/script.json is missing")
    script = _read_script(film)
    panels = []
    for scene in script["scenes"]:
        for panel in scene["panels"]:
            path = _illustration_target(film, panel["id"])
            if not path.is_file():
                raise CartoonInputError(f"finish the book first: {path} is missing")
            if path.stat().st_size > ILLUSTRATION_MAX_BYTES:
                raise CartoonInputError(f"{path} is over {ILLUSTRATION_MAX_BYTES} bytes")
            panels.append({
                "id": panel["id"],
                "scene": str(scene.get("title") or scene.get("scene") or ""),
                "narration": panel["narration"],
                "lines": [{"speaker": line["speaker"], "text": line["gloss"]} for line in panel["dialogue"]],
                "cards": [str(card) for card in panel.get("characters") or []],
                "props": [str(card.get("id") if isinstance(card, dict) else card) for card in panel.get("props") or []],
                "drawing": path.read_text(encoding="utf-8"),
            })
    if not panels:
        raise CartoonInputError(f"{film}'s book has no panels")
    return {"film": film.name, "title": script["title"], "logline": script["logline"], "panels": panels}
