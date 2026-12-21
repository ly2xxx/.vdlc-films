"""Layout check for the book: boxes drawn on a page and the ways they collide."""

from dataclasses import dataclass

from reportlab.pdfbase.pdfmetrics import getAscentDescent, stringWidth

TOLERANCE = 0.01


@dataclass(frozen=True)
class Box:
    """One drawn thing on a page, in PDF points with y up (x0 < x1, y0 < y1)."""

    kind: str
    label: str
    x0: float
    y0: float
    x1: float
    y1: float


def text_line_box(label: str, line: str, x: float, baseline: float, font_name: str,
                  font_size: float) -> Box | None:
    """The box one drawn line of text covers, from its font's ascent and descent."""
    if line == "":
        return None
    ascent, descent = getAscentDescent(font_name, font_size)
    return Box(kind="text", label=label, x0=x, y0=baseline + descent,
               x1=x + stringWidth(line, font_name, font_size), y1=baseline + ascent)


def _overlaps(a: Box, b: Box) -> bool:
    return min(a.x1, b.x1) - max(a.x0, b.x0) > TOLERANCE and min(a.y1, b.y1) - max(a.y0, b.y0) > TOLERANCE


def _wholly_inside(text: Box, caption: Box) -> bool:
    return text.x0 >= caption.x0 and text.x1 <= caption.x1 and text.y0 >= caption.y0 and text.y1 <= caption.y1


def layout_problems(boxes: list[Box]) -> list[str]:
    """Each collision between text and anything else, in draw order, once."""
    messages: list[str] = []
    seen: set[str] = set()

    def add(message: str) -> None:
        if message not in seen:
            seen.add(message)
            messages.append(message)

    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if not _overlaps(a, b):
                continue
            if a.kind == "text" and b.kind == "text":
                add(f"{a.label} overlaps {b.label}")
                continue
            if "text" not in (a.kind, b.kind):
                continue
            text, other = (a, b) if a.kind == "text" else (b, a)
            if other.kind in ("picture", "illustration"):
                add(f"{text.label} overlaps the {other.kind}")
            elif other.kind == "caption" and not _wholly_inside(text, other):
                add(f"{text.label} crosses the caption box border")
    return messages
