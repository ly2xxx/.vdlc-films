"""Draws the films: every scene of the map as SVG, at any moment. Text is measured, so that it always fits its shape."""

import re
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

import reportlab
from PIL import ImageFont

WIDTH, HEIGHT = 1280, 720
FONT = Path(reportlab.__file__).parent / "fonts" / "VeraBd.ttf"   # the one that the frames are drawn with
INK, PAPER, YELLOW, GREEN = "#1d2329", "#fbfaf4", "#ffd84d", "#1f8a4c"
PEN = f'stroke="{INK}" stroke-linecap="round" stroke-linejoin="round"'
_fonts: dict[int, Any] = {}


# ---- small tools ----

def clip(x: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, x))


def go(t: float, a: float, b: float) -> float:
    """From 0 at `a` to 1 at `b`, softly."""
    x = clip((t - a) / max(1e-6, b - a))
    return x * x * (3 - 2 * x)


def pop(t: float, at: float) -> float:
    x = clip((t - at) / 0.32)
    return max(0.0, 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2)


def path_of(t: float, keys: list[tuple[float, float]]) -> float:
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            return x + (y - x) * go(t, a, b)
    return keys[-1][1]


def group(inner: str, x: float = 0.0, y: float = 0.0, size: float = 1.0, turn: float = 0.0, high: float | None = None) -> str:
    return f'<g transform="translate({x:.2f} {y:.2f}) rotate({turn:.2f}) scale({size:.3f} {size if high is None else high:.3f})">{inner}</g>'


def width(text: str, size: float) -> float:
    font = _fonts.setdefault(40, None) or _fonts.__setitem__(40, ImageFont.truetype(str(FONT), 40)) or _fonts[40]
    return float(font.getlength(text)) * size / 40


def _broken(word: str, size: float, wide: float) -> list[str]:
    """A word that is wider than its box, such as a path: first after a slash, a dot or a dash, else anywhere."""
    rows = [""]
    for piece in re.findall(r"[^/._-]*[/._-]?", word):
        if width(rows[-1] + piece, size) > wide and rows[-1]:
            rows.append("")
        for one in piece if width(piece, size) > wide else [piece]:
            if width(rows[-1] + one, size) > wide and rows[-1]:
                rows.append("")
            rows[-1] += one
    return rows


def fit(text: str, wide: float, high: float, size: float, least: float = 15, rows: int = 2) -> tuple[float, list[str]]:
    """The biggest size, at most `size`, at which the text fits in at most `rows` rows. Under `least` a long word may break; nothing is ever cut."""
    text = " ".join(re.sub(r"[\x00-\x1f\x7f]", " ", text).split()) or " "
    now = float(size)
    while True:
        lines: list[str] = []
        for word in text.split() or [" "]:
            pieces = [word] if width(word, now) <= wide or now > least else _broken(word, now, wide)
            for n, piece in enumerate(pieces):
                if lines and n == 0 and width(f"{lines[-1]} {piece}", now) <= wide:
                    lines[-1] += f" {piece}"
                else:
                    lines.append(piece)
        allowed = rows if now > least else max(rows, int(high / (now * 1.22)))
        if len(lines) <= allowed and len(lines) * now * 1.22 <= high and all(width(line, now) <= wide for line in lines):
            return now, lines
        now = now - 1 if now > 8 else now * 0.9


def label(x: float, y: float, wide: float, high: float, text: str, size: float, fill: str = INK, rows: int = 2, anchor: str = "middle", least: float = 15) -> str:
    """Text in the box whose middle is x, y (whose left edge is x with anchor "start")."""
    now, lines = fit(text, wide, high, size, least, rows)
    top = y - (len(lines) - 1) * now * 0.61 + now * 0.36
    return "".join(f'<text x="{x:.1f}" y="{top + n * now * 1.22:.1f}" font-size="{now:.1f}" fill="{fill}" text-anchor="{anchor}" data-wide="{wide:.0f}">{escape(line)}</text>' for n, line in enumerate(lines))


def plate(x: float, y: float, wide: float, high: float, text: str, size: float, fill: str = PAPER, ink: str = INK, rows: int = 2) -> str:
    return f'<rect x="{x - wide / 2:.1f}" y="{y - high / 2:.1f}" width="{wide:.1f}" height="{high:.1f}" rx="10" fill="{fill}" {PEN} stroke-width="5"/>' + label(x, y, wide - 24, high - 10, text, size, ink, rows)
