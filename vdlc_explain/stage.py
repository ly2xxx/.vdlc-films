"""Draws the films: every scene of the map as SVG, at any moment. Text is measured, so that it always fits its shape."""

import math
import re
from pathlib import Path
from typing import Any, Callable
from xml.sax.saxutils import escape

import reportlab
from PIL import ImageFont

from vdlc.report import Report
from vdlc_cartoon.timeline import FPS
from vdlc_explain.lines import read_lines, to_make
from vdlc_explain.map import Map, read_map
from vdlc_explain.scan import GUIDE
from vdlc_explain.timeline import silent, timeline

WIDTH, HEIGHT = 1280, 720
FONT = Path(reportlab.__file__).parent / "fonts" / "VeraBd.ttf"   # the one that the frames are drawn with
INK, PAPER, YELLOW, GREEN = "#1d2329", "#fbfaf4", "#ffd84d", "#1f8a4c"
COLOURS = ("#ef8b6b", "#8d7bd8", "#4bb3a2", "#f3b72f", "#5b9bd5", "#e27ba8", "#9bb850", "#b98a5e")
PEN = f'stroke="{INK}" stroke-linecap="round" stroke-linejoin="round"'
BELT, STEP, GROUND = 510, 570, 565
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


# ---- the traveller ----

def _body(look: str, fill: str, plain: bool) -> str:
    edge = f'{PEN} stroke-width="5"'
    faint = "#c9d6df" if plain else "#ffffff"
    if look == "letter":
        return f'<rect x="-80" y="-158" width="160" height="116" rx="8" fill="{fill}" {edge}/><path d="M-78 -154 L0 -128 L78 -154" fill="none" stroke="{faint}" stroke-width="5"/>'
    if look == "coin":
        return f'<circle cx="0" cy="-104" r="66" fill="{fill}" {edge}/><circle cx="0" cy="-104" r="54" fill="none" stroke="{faint}" stroke-width="5"/>'
    if look == "photo":
        return f'<rect x="-64" y="-172" width="128" height="134" rx="5" fill="#fff" {edge}/><rect x="-52" y="-160" width="104" height="96" fill="{fill}" stroke="{INK}" stroke-width="3"/>'
    if look == "message":
        return f'<path d="M-62 -168 H62 Q80 -168 80 -150 V-66 Q80 -48 62 -48 H-16 L-46 -26 L-42 -48 H-62 Q-80 -48 -80 -66 V-150 Q-80 -168 -62 -168 Z" fill="{fill}" {edge}/>'
    if look == "table":
        rows = "".join(f'<path d="M-68 {y} H68" stroke="{faint}" stroke-width="4"/>' for y in (-140, -74)) + f'<path d="M-24 -72 V-42 M24 -72 V-42" stroke="{faint}" stroke-width="4"/>'
        return f'<rect x="-70" y="-168" width="140" height="128" rx="6" fill="{fill}" {edge}/>{rows}'
    if look == "page":
        rows = "".join(f'<path d="M-46 {y} H46" stroke="{faint}" stroke-width="4"/>' for y in (-154, -72, -56))
        return f'<path d="M-60 -176 H34 L60 -150 V-38 H-60 Z" fill="{fill}" {edge}/>{rows}<path d="M34 -176 V-150 H60" fill="{faint}" {edge}/>'
    return f'<rect x="-66" y="-160" width="132" height="120" rx="6" fill="{fill}" {edge}/><path d="M-66 -142 H66" {PEN} stroke-width="4"/><rect x="-13" y="-160" width="26" height="22" fill="{faint}"/>'


def traveller(t: float, look: str, passed: int, fill: str, mouth: float = 0.0, face: str = "smile", gaze: tuple[float, float] = (0.0, 0.0), walk: bool = False, plead: bool = False) -> str:
    """Feet at 0, 0; about 175 high. Every part it has passed leaves something: a colour, a scarf, a hat, a medal, a cape, dark glasses."""
    swing = 17 * math.sin(11 * t) if walk else 0
    out = f'<path d="M-46 -132 L-92 -30 L-30 -46 Z M46 -132 L92 -30 L30 -46 Z" fill="#c22f3a" {PEN} stroke-width="4"/>' if passed >= 5 else ""
    out += f'<path d="M-24 -44 L{-24 + swing:.1f} 0 h-11 M24 -44 L{24 - swing:.1f} 0 h11" fill="none" {PEN} stroke-width="8"/>'
    hands = ((-62, -90), (-16, -66)), ((62, -90), (16, -66)) if plead else ((62, -90), (92, -66 + 7 * math.sin(3 * t)))
    hands = hands if plead else (((-62, -90), (-92, -66 - 7 * math.sin(3 * t))), hands[1])
    out += _body(look, fill if passed else "#ffffff", not passed)
    out += "".join(f'<path d="M{a} {b} L{x:.1f} {y:.1f}" {PEN} stroke-width="8"/><circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="#fff" {PEN} stroke-width="4"/>' for (a, b), (x, y) in hands)
    if passed >= 2:
        out += f'<path d="M-52 -66 Q0 -46 52 -66 L52 -52 Q0 -32 -52 -52 Z" fill="#e8553d" {PEN} stroke-width="4"/><path d="M30 -52 l10 34 l14 -4 l-8 -34 Z" fill="#e8553d" {PEN} stroke-width="4"/>'
    if passed >= 3:
        out += f'<path d="M-34 -168 Q-30 -206 0 -206 Q30 -206 34 -168 Z" fill="#2f8f83" {PEN} stroke-width="4"/><path d="M-50 -168 H50" {PEN} stroke-width="9"/>'
    if passed >= 4:
        out += f'<circle cx="-34" cy="-38" r="13" fill="{YELLOW}" {PEN} stroke-width="4"/>'
    x, y = 5 * gaze[0], 4 * gaze[1]
    if passed >= 6:
        out += f'<path d="M-38 -126 L38 -126 L34 -104 Q20 -96 6 -108 L-6 -108 Q-20 -96 -34 -104 Z" fill="{INK}"/><path d="M-28 -120 h10 M14 -120 h10" stroke="#fff" stroke-width="3"/>'
    else:
        for side in (-19, 19):
            shut = (t % 2.9) > 2.78
            out += f'<path d="M{side - 7} -114 h14" {PEN} stroke-width="5"/>' if shut else (
                f'<ellipse cx="{side}" cy="-115" rx="12" ry="{8 if face == "flat" else 15 if face == "wide" else 13}" fill="#fff" {PEN} stroke-width="4"/><circle cx="{side + x:.1f}" cy="{-114 + y:.1f}" r="{4 if face == "wide" else 5.5}" fill="{INK}"/>')
        if face == "flat":
            out += f'<path d="M-32 -126 h26 M6 -126 h26" {PEN} stroke-width="5"/>'
        if plead or face == "wide":
            out += f'<path d="M-32 -132 L-10 -140 M10 -140 L32 -132" fill="none" {PEN} stroke-width="4"/>'
    if mouth > 0.1:
        return out + f'<ellipse cx="{x:.1f}" cy="-86" rx="{8 + 3 * mouth:.1f}" ry="{2.5 + 8 * mouth:.1f}" fill="#8c2f2a" {PEN} stroke-width="4"/>'
    curve = {"flat": f"M{x - 11:.1f} -86 h22", "wide": f"M{x - 8:.1f} -84 q8 -8 16 0"}.get("wide" if plead else face, f"M{x - 13:.1f} -90 q13 12 26 0")
    return out + f'<path d="{curve}" fill="none" {PEN} stroke-width="5"/>'


# ---- the parts ----

def _eyes(y: float, busy: float, apart: float = 52, size: float = 28) -> str:
    out = "".join(f'<circle cx="{side}" cy="{y}" r="{size}" fill="#fff" {PEN} stroke-width="5"/><circle cx="{side + (0 if busy else -9)}" cy="{y + 5}" r="{size * 0.39:.1f}" fill="{INK}"/>' for side in (-apart, apart))
    if busy:
        return out + f'<rect x="-46" y="{y + 44}" width="92" height="22" rx="6" fill="#fff" {PEN} stroke-width="5"/><path d="M-23 {y + 44} v22 M0 {y + 44} v22 M23 {y + 44} v22" {PEN} stroke-width="4"/>'
    return out + f'<path d="M-42 {y + 50} q42 26 84 0" fill="none" {PEN} stroke-width="6"/>'


def person(gaze: float = 0.0, smile: float = 1.0) -> str:
    """Somebody behind a counter: the waist at 0, 0."""
    out = f'<path d="M-70 0 V-52 Q-70 -92 -32 -96 H32 Q70 -92 70 -52 V0 Z" fill="{YELLOW}" {PEN} stroke-width="5"/><circle cx="0" cy="-142" r="46" fill="#c98a5e" {PEN} stroke-width="5"/>'
    out += f'<path d="M-47 -142 Q-56 -202 0 -200 Q56 -202 47 -142 Q30 -172 0 -170 Q-30 -172 -47 -142 Z" fill="{INK}"/><circle cx="0" cy="-206" r="16" fill="{INK}"/>'
    out += "".join(f'<circle cx="{side}" cy="-138" r="12" fill="#fff" {PEN} stroke-width="4"/><circle cx="{side + 5 * gaze:.1f}" cy="-137" r="5" fill="{INK}"/>' for side in (-16, 16))
    return out + f'<path d="M-13 -116 Q0 {-116 + 12 * smile:.1f} 13 -116" fill="none" {PEN} stroke-width="5"/>'


def _case(look: str, fill: str, busy: float) -> str:
    """What a part looks like: 300 wide, its floor at 0, so that the traveller is out of sight inside."""
    edge = f'{PEN} stroke-width="6"'
    if look == "person":
        return group(person(-1 if not busy else 0, 1), 0, -196, 1.05) + f'<path d="M-160 -204 H160 V0 H-160 Z" fill="{fill}" {edge}/><path d="M-172 -204 H172" {PEN} stroke-width="16"/>'
    if look == "cloud":
        return f'<path d="M-150 0 V-190 Q-204 -262 -128 -300 Q-112 -392 -14 -376 Q74 -420 118 -330 Q206 -302 150 -190 V0 Z" fill="{fill}" {edge}/>' + _eyes(-272, busy)
    if look == "shelf":
        books = "".join(f'<rect x="{x}" y="{-372 - high}" width="{wide}" height="{high}" fill="{colour}" {PEN} stroke-width="4"/>' for x, wide, high, colour in ((-120, 30, 58, "#e8553d"), (-90, 24, 74, "#fff"), (-66, 34, 50, YELLOW), (40, 26, 70, "#5b9bd5"), (66, 34, 56, "#fff")))
        return books + f'<rect x="-150" y="-372" width="300" height="372" rx="8" fill="{fill}" {edge}/><path d="M-150 -92 H150" {edge}/>' + _eyes(-292, busy)
    if look == "screen":
        return f'<path d="M-40 -400 L-70 -440 M40 -400 L70 -440" {PEN} stroke-width="6"/><rect x="-160" y="-400" width="320" height="400" rx="26" fill="{fill}" {edge}/><rect x="-132" y="-374" width="264" height="178" rx="14" fill="#223642" {edge}/>' + _eyes(-306, busy)
    if look == "desk":
        return (f'<path d="M70 -330 V-392 L116 -424" fill="none" {PEN} stroke-width="8"/><path d="M92 -432 L146 -442 L150 -398 Z" fill="{YELLOW}" {PEN} stroke-width="5"/><rect x="-156" y="-336" width="312" height="336" rx="8" fill="{fill}" {edge}/>'
                f'<path d="M-172 -336 H172" {PEN} stroke-width="16"/><path d="M-120 -50 h70 M50 -50 h70" {PEN} stroke-width="8"/>' + _eyes(-272, busy))
    return f'<path d="M60 -366 V-424 H104 V-366" fill="{fill}" {edge}/><path d="M-150 -330 Q-150 -372 -108 -372 H108 Q150 -372 150 -330 V0 H-150 Z" fill="{fill}" {edge}/>' + _eyes(-272, busy)


def part_drawn(t: float, part: dict[str, Any], fill: str, busy: float = 0.0, done: bool = False) -> str:
    out = ""
    if (busy > 0 or done) and part["look"] not in ("person", "cloud", "shelf", "screen", "desk"):
        for k in range(3):
            p = (t * 1.3 + k / 3) % 1
            out += f'<circle cx="{82 + 26 * p:.1f}" cy="{-430 - 62 * p:.1f}" r="{8 + 16 * p:.1f}" fill="#fff" opacity="{0.85 * (1 - p):.2f}"/>'
    out += _case(part["look"], fill, busy) + plate(0, -139, 280, 66, part["label"], 31)
    if part["outside"]:
        out += group(plate(0, 0, 190, 40, "somewhere else", 19, "#fff"), 0, -64, 1, -3)
    out += f'<circle cx="122" cy="-88" r="10" fill="{"#5fd35f" if done else YELLOW if busy else "#c9c9c9"}" {PEN} stroke-width="4"/>'
    return group(out, 4 * math.sin(60 * t) * busy, 0, 1, 0, 1 - 0.03 * busy * (1 + math.sin(40 * t)) / 2)


# ---- the film ----

class Stage:
    """The film as a picture at any second. `plan` comes from timeline.timeline."""

    def __init__(self, made: Map, plan: dict[str, Any]) -> None:
        self.made, self.plan = made, plan
        self.parts = {part["id"]: part for part in made["parts"]}
        self.colour = {part["id"]: COLOURS[n % len(COLOURS)] for n, part in enumerate(made["parts"])}
        self.look = (made["traveller"] or {}).get("look", "box")
        self.name = made["repo"].rpartition("/")[2]
        self.draw: dict[str, Callable[[float, dict[str, Any]], str]] = {
            "door": self._door, "belt": self._belt, "gate": self._gate, "talk": self._talk, "rooms": self._rooms, "desk": self._desk, "end": self._end}

    def svg(self, t: float) -> str:
        n = max((k for k, scene in enumerate(self.plan["scenes"]) if t >= scene["start"]), default=0)
        scene = self.plan["scenes"][n]
        out = self.draw[scene["scene"].partition(":")[0]](t, scene)
        for change in (one["start"] for one in self.plan["scenes"][1:]):   # a sheet of paper sweeps past
            p = (t - change + 0.22) / 0.44
            if 0 < p < 1:
                out += f'<rect x="{1400 - 2900 * p:.0f}" y="-20" width="1500" height="760" fill="{PAPER}" {PEN} stroke-width="6"/>'
        return out + self._caption(t)

    def _caption(self, t: float) -> str:
        for one in self.plan["captions"]:
            if one["start"] - 0.05 <= t < one["end"] + 0.08:
                size, rows = fit(one["text"], 1120, 44, 31, rows=1)
                wide = max(width(row, size) for row in rows) + 56
                return (f'<rect x="{WIDTH / 2 - wide / 2:.0f}" y="640" width="{wide:.0f}" height="58" rx="16" fill="#0e1210" fill-opacity=".86"/>'
                        + label(WIDTH / 2, 669, 1120, 44, one["text"], 31, YELLOW if one["who"] == "traveller" else "#ffffff", 1))
        return ""

    def _hero(self, t: float, passed: int, gaze: tuple[float, float] = (0.3, 0.0), walk: bool = False, plead: bool = False) -> str:
        mouth, face = 0.0, "smile"
        for line in self.plan["lines"]:
            if line["who"] == "traveller" and line["start"] - 0.1 <= t < line["end"] + 0.5:
                face = {"deadpan": "flat", "shock": "wide"}.get(line["mood"], "smile")
                if line["start"] <= t < line["end"]:
                    frame, moves = int(t * FPS) - line.get("first", 0), line.get("mouth", [])
                    mouth = (moves[frame] if 0 <= frame < len(moves) else 0.0) if moves else abs(math.sin(9 * t))
        last = self.made["journey"][passed - 1] if 0 < passed <= len(self.made["journey"]) else ""
        return traveller(t, self.look, passed, self.colour.get(last, COLOURS[3]), mouth, face, gaze, walk, plead)

    def _before(self, scene: dict[str, Any]) -> int:
        """How many parts of the way the traveller has passed when the scene begins."""
        passed = 0
        for one in self.plan["scenes"]:
            if one is scene:
                break
            passed += len(one["parts"]) if one["scene"].startswith("belt") else 0
        return passed

    def _door(self, t: float, scene: dict[str, Any]) -> str:
        a, b = scene["start"], scene["end"]
        x = path_of(t, [(a, -90), (a + 1.3, 265), (b - 1.0, 265), (b - 0.15, 830)])
        wide = go(t, b - 1.0, b - 0.7)
        out = f'<rect width="1280" height="720" fill="#bfe3ef"/><circle cx="150" cy="120" r="52" fill="{YELLOW}"/><path d="M0 480 Q300 410 640 465 T1280 440 V720 H0 Z" fill="#9ccf86"/><rect y="{GROUND}" width="1280" height="160" fill="#d9bd8c"/><path d="M0 {GROUND} H1280" {PEN} stroke-width="5"/>'
        out += f'<rect x="500" y="150" width="680" height="{GROUND - 150}" fill="#fdf3d2" {PEN} stroke-width="7"/><path d="M470 156 L540 70 H1140 L1210 156 Z" fill="#e8553d" {PEN} stroke-width="7"/>'
        out += "".join(f'<rect x="{left}" y="310" width="110" height="120" rx="6" fill="#a9dcf0" {PEN} stroke-width="6"/><path d="M{left + 55} 310 v120 M{left} 370 h110" {PEN} stroke-width="4"/>' for left in (540, 1030))
        out += f'<rect x="745" y="325" width="190" height="{GROUND - 325}" fill="#3a2f2a" {PEN} stroke-width="7"/>'
        out += plate(840, 222, 600, 108, self.name, 66, "#ffffff", rows=1)
        if t > b - 0.6 or x > 700:
            out += group(self._hero(t, 0, (1, 0), True), x, GROUND + 6, 1.15)
        out += f'<path d="M745 325 h{190 - 150 * wide:.1f} v{GROUND - 325 + 18 * wide:.1f} h{-(190 - 150 * wide):.1f} Z" fill="#2f8f83" {PEN} stroke-width="6"/><circle cx="{745 + (190 - 150 * wide) * 0.86:.1f}" cy="450" r="8" fill="{YELLOW}" {PEN} stroke-width="4"/>'
        who = self.made["purpose"].get("for_whom")
        if who and t > a + 0.9:
            out += group(plate(0, 0, 226, 96, f"for {who}", 24, YELLOW), 1070, 497, max(0.01, pop(t, a + 0.9)), -3)
        if t <= b - 0.6 and x <= 700:
            walk = t < a + 1.3 or t > b - 1.0
            out += group(self._hero(t, 0, (0.9, -0.3), walk), x, GROUND + 26, 1.35)
            name, at = (self.made["traveller"] or {}).get("name"), scene["cues"].get("traveller", a + 1.5)
            if name and at < t < b - 1.0:
                out += group(f'<path d="M-14 38 L0 62 L14 38 Z" fill="{INK}"/>' + plate(0, 0, 300, 76, name, 30), 265, 268, max(0.01, pop(t, at)))
        return out

    def _belt(self, t: float, scene: dict[str, Any]) -> str:
        a, b, stops = scene["start"], scene["end"], scene["parts"]
        at = {one: 700 + STEP * n for n, one in enumerate(stops)}
        cues = [scene["cues"].get(f"part:{one}", a + 0.75 + n) for n, one in enumerate(stops)]
        keys = [(a - 0.3, 230.0), (max(a, cues[0] - 0.6), 400.0)]
        for n, (one, cue) in enumerate(zip(stops, cues)):
            leave = min(cue + 1.35, (cues[n + 1] - 0.5) if n + 1 < len(cues) else b - 1.0)
            keys += [(cue + 0.25, at[one]), (max(cue + 0.3, leave), at[one]), (max(cue + 0.35, leave + 0.6), at[one] + STEP / 2)]
        keys += [(b - 0.9, at[stops[-1]] + STEP / 2), (b + 0.2, at[stops[-1]] + STEP / 2 + 420)]
        x = path_of(t, keys)
        cam = clip(x - 540, 0, max(0, at[stops[-1]] + 380 - WIDTH + 120))
        passed = self._before(scene) + sum(x > place + 2 for place in at.values())
        out = '<rect width="1280" height="720" fill="#f6e7c8"/>' + "".join(f'<rect x="{(k * 240 - cam * 0.5) % 1680 - 240:.1f}" y="40" width="130" height="130" rx="8" fill="#fdf6e4" stroke="#e2cfa4" stroke-width="6"/>' for k in range(7))
        out += f'<rect y="{BELT + 46}" width="1280" height="170" fill="#d9bd8c"/>'
        long = at[stops[-1]] + 1500
        row = f'<rect x="-100" y="{BELT}" width="{long}" height="46" rx="20" fill="#55606b" {PEN} stroke-width="5"/>' + "".join(
            f'<circle cx="{k * 80 + (t * 170) % 80:.1f}" cy="{BELT + 23}" r="11" fill="#aab4bd" {PEN} stroke-width="3"/>' for k in range(-1, long // 80) if -100 < k * 80 - cam < 1400)
        row += group(self._hero(t, passed, (0.6, -0.2)), x, BELT + 4 - 7 * abs(math.sin(7 * t)) * (0 if keys[-2][0] > t > cues[-1] + 2 else 0.6), 1.12)
        for one, place in at.items():
            if -175 < place - cam < WIDTH + 175:
                row += group(part_drawn(t, self.parts[one], self.colour[one], clip(1.6 - abs(x - place) / 60), x > place + 60), place, BELT)
            if self.plan["film"] == "developer" and self.parts[one]["path"] and -215 < place - cam < WIDTH + 215:
                row += plate(place, BELT + 80, 380, 48, self.parts[one]["path"], 23, "#223642", "#9ff0b8", 2)
        return out + group(row, -cam, 0)

    def _gate(self, t: float, scene: dict[str, Any]) -> str:
        one, a, b, opened = self.made["decisions"][int(scene["scene"][5:]) - 1], scene["start"], scene["end"], scene["open"]
        said = [line for line in self.plan["lines"] if line["scene"] == scene["scene"] and not line["joke"] and scene["claims"][0] in line["from"]]
        asked = said[0]["start"] if said else a + 1.5
        answers = said[1]["start"] if len(said) > 1 else (asked + said[0]["end"]) / 2 if said else asked + 1
        x = path_of(t, [(a - 0.3, 20), (a + 1.2, 300), (opened + 0.35, 300), (b + 0.2, 1000)])
        up = pop(t, opened + 0.2) if t > opened + 0.2 else 0.0
        out = f'<rect width="1280" height="720" fill="#bfe3ef"/><path d="M0 470 Q300 400 640 455 T1280 430 V720 H0 Z" fill="#9ccf86"/><rect y="{GROUND}" width="1280" height="160" fill="#8a929b"/><path d="M0 {GROUND} H1280" {PEN} stroke-width="5"/>'
        out += "".join(f'<rect x="{k * 170 + 20}" y="{GROUND + 32}" width="90" height="10" rx="5" fill="#f4f1e2"/>' for k in range(8))
        stamp = clip((t - opened + 0.16) / 0.16)
        lift = go(t, opened - 0.7, opened - 0.3) * (1 - stamp)
        who = one["who"] == "person"
        inside = group(person(-1 if t < opened - 0.7 else -0.3, 1 if t > opened - 0.7 else -0.4), 0, -122, 0.72) if who else (
            f'<rect x="-58" y="-250" width="116" height="100" rx="14" fill="#c9d3dc" {PEN} stroke-width="5"/>' + group(_eyes(-272, 0, 46, 24), 0, -78, 0.52) + f'<path d="M0 -250 V-272" {PEN} stroke-width="5"/><circle cx="0" cy="-274" r="9" fill="{"#5fd35f" if stamp else YELLOW if t % 0.6 < 0.3 else "#e23c3c"}" {PEN} stroke-width="4"/><rect x="-46" y="-150" width="92" height="40" fill="#c9d3dc" {PEN} stroke-width="5"/>')
        inside += f'<path d="M84 {-172 - 60 * lift:.1f} q9 -14 18 0 l4 28 h14 v16 h-54 v-16 h14 Z" fill="{GREEN}" {PEN} stroke-width="4"/>'
        booth = f'<rect x="-165" y="-330" width="330" height="330" fill="#e8553d" {PEN} stroke-width="6"/><rect x="-125" y="-292" width="250" height="172" fill="#fdf3d2" {PEN} stroke-width="5"/>' + inside
        booth += f'<rect x="-150" y="-126" width="300" height="22" fill="#a63524" {PEN} stroke-width="5"/><path d="M-185 -330 L-150 -408 H150 L185 -330 Z" fill="#fff" {PEN} stroke-width="6"/>' + label(0, -368, 290, 62, self.parts[one["at"]]["label"], 31)
        booth += plate(0, -58, 270, 54, "a person decides" if who else "the rules decide", 25, "#fdf3d2", rows=1)
        out += group(booth, 990, GROUND)
        bars = "".join(f'<rect x="{-300 + 60 * k}" y="-11" width="60" height="22" fill="{"#e23c3c" if k % 2 else "#fff"}"/>' for k in range(5))
        out += f'<rect x="742" y="{GROUND - 150}" width="36" height="150" rx="6" fill="#55606b" {PEN} stroke-width="5"/>' + group(bars + f'<rect x="-300" y="-11" width="300" height="22" rx="8" fill="none" {PEN} stroke-width="5"/>', 760, GROUND - 125, 1, 72 * up)
        out += f'<circle cx="760" cy="{GROUND - 125}" r="13" fill="{YELLOW}" {PEN} stroke-width="4"/>'
        if t > asked:
            board = f'<rect x="-330" y="-140" width="660" height="280" rx="16" fill="{PAPER}" {PEN} stroke-width="6"/>' + label(0, -84, 610, 84, one["question"], 35)
            if t > answers:
                for n, (word, text) in enumerate((("Yes", one["yes"]), ("No", one["no"]))):
                    y, at = 6 + 80 * n, answers + 0.35 * n
                    board += f'<g opacity="{go(t, at, at + 0.25):.2f}">{plate(-268, y, 86, 50, word, 26, YELLOW if n == 0 else "#ffffff", rows=1)}{label(-208, y, 520, 66, text, 26, anchor="start")}</g>'
            out += group(board, 372, 172, max(0.01, pop(t, asked)))
        moving = t < a + 1.2 or t > opened + 0.35
        waits = asked + 0.6 < t < opened
        hop = 26 * math.sin(math.pi * clip((t - opened) / 0.4))
        out += group(self._hero(t, self._before(scene), (0.9, -0.3), moving, waits), x - 20 * math.sin(math.pi * clip((t - a - 1.2) / 0.28)), GROUND + 44 - hop, 1.3)
        if t > opened - 0.16:
            fade = 1 - go(t, b - 0.7, b - 0.35)
            out += f'<g opacity="{fade:.2f}">' + group(f'<circle r="78" fill="#fff" fill-opacity=".94" stroke="{GREEN}" stroke-width="14"/><path d="M-34 4 l24 28 l46 -62" fill="none" stroke="{GREEN}" stroke-width="18" stroke-linecap="round" stroke-linejoin="round"/>', 610, 400, 1 + 1.6 * (1 - stamp), -8) + "</g>"
        return out

    def _talk(self, t: float, scene: dict[str, Any]) -> str:
        here, away = scene["parts"]
        link = next(one for one in self.made["links"] if {one["from"], one["to"]} == {here, away})
        a, told = scene["start"], next((at for claim, at in scene["cues"].items() if claim.startswith("link:")), scene["start"] + 1)
        out = f'<rect width="1280" height="720" fill="#cfe6f5"/><path d="M0 500 Q320 450 560 520 V720 H0 Z" fill="#9ccf86"/><path d="M780 720 V520 Q1000 440 1280 500 V720 Z" fill="#b7c7a0"/><path d="M540 720 Q560 600 640 590 Q720 600 800 720 Z" fill="#7fb7d8"/>'
        out += f'<path d="M340 250 Q640 330 940 250" fill="none" {PEN} stroke-width="6" stroke-dasharray="2 14"/>'
        out += group(part_drawn(t, self.parts[here], self.colour[here], 0, True), 200, 545, 0.92) + group(part_drawn(t, self.parts[away], "#dfe6ec", 0.3 if t > told + 1.2 else 0, t > told + 1.2), 1080, 545, 0.92, 0)
        p = go(t, told, told + 1.6)
        p = p if link["from"] == here else 1 - p
        if t > told - 0.1:
            out += group(plate(0, 0, 400, 88, link["what"], 29, YELLOW), 440 + 400 * p, 150 + 40 * math.sin(math.pi * p), max(0.01, pop(t, told - 0.1)), 3 * math.sin(5 * t))
        return out + group(self._hero(t, self._before(scene), (clip(p * 2 - 1, -1, 1), -0.8)), 640, 610, 1.3)

    def _rooms(self, t: float, scene: dict[str, Any]) -> str:
        shown, a = scene["parts"], scene["start"]
        rows = [shown] if len(shown) <= 3 else [shown[:(len(shown) + 1) // 2], shown[(len(shown) + 1) // 2:]]
        high, lit = 400 / len(rows), max((one for one in shown if t >= scene["cues"].get(f"part:{one}", 0)), key=lambda one: scene["cues"][f"part:{one}"], default="")
        out = f'<rect width="1280" height="720" fill="#bfe3ef"/><path d="M60 96 L160 22 H1120 L1220 96 Z" fill="#e8553d" {PEN} stroke-width="7"/>'
        for r, row in enumerate(rows):
            wide = 1120 / len(row)
            for n, one in enumerate(row):
                x, y, part, on = 80 + wide * n, 96 + high * r, self.parts[one], one == lit
                out += f'<rect x="{x:.1f}" y="{y:.1f}" width="{wide:.1f}" height="{high:.1f}" fill="{self.colour[one] if on else "#f4ead2"}" {PEN} stroke-width="7"/>'
                out += plate(x + wide / 2, y + 34, min(330, wide - 30), 46, part["label"], 27, rows=1) 
                if self.plan["film"] == "developer":
                    out += plate(x + wide / 2, y + 82, min(wide - 30, 440), 38, part["path"], 21, "#223642", "#9ff0b8", 1)
                if on:
                    size = 0.44 if len(rows) > 1 else 1.2
                    hop = 24 * math.sin(math.pi * clip((t - scene["cues"][f"part:{one}"]) / 0.35))
                    out += group(self._hero(t, len(self.made["journey"]), (0, 0)), x + wide / 2, y + high - 8 - hop, size)
        if lit:
            part = self.parts[lit]
            out += f'<rect x="60" y="506" width="1160" height="124" rx="14" fill="{PAPER}" {PEN} stroke-width="6"/>' + label(640, 568, 1110, 104, part["dev"] or part["plain"] if self.plan["film"] == "developer" else part["plain"], 29, rows=3)
        return out

    def _desk(self, t: float, scene: dict[str, Any]) -> str:
        start, heads = self.made["start"], {"run": "run it", "test": "test it", "read_first": "read first", "change_here": "a change goes here", "rule": "a rule to keep"}
        shown = [claim[6:] for claim in scene["claims"]]
        out = f'<rect width="1280" height="720" fill="#e8d9bd"/><rect y="590" width="1280" height="130" fill="#b98a5e"/><path d="M0 590 H1280" {PEN} stroke-width="6"/>'
        out += f'<rect x="345" y="30" width="905" height="540" rx="22" fill="#55606b" {PEN} stroke-width="7"/><rect x="367" y="52" width="861" height="496" rx="10" fill="#16242c"/><path d="M700 570 L680 592 H920 L900 570 Z" fill="#55606b" {PEN} stroke-width="6"/>'
        high = min(130.0, 484 / max(1, len(shown)))
        for n, key in enumerate(shown):
            at = scene["cues"][f"start:{key}"]
            if t < at:
                continue
            y = 58 + high * n
            text = "   ".join(f"{k}. {path}" for k, path in enumerate(start["read_first"], 1)) if key == "read_first" else ("$ " if key in ("run", "test") else "") + start[key]["text"]
            new = t < at + 1.6
            out += f'<g opacity="{go(t, at, at + 0.2):.2f}"><rect x="380" y="{y + 2:.1f}" width="835" height="{high - 6:.1f}" rx="8" fill="{"#24404c" if new else "#1b2d37"}"/>' + label(398, y + 19, 790, 26, heads[key], 20, YELLOW, 1, "start") + label(
                398, y + 14 + high / 2, 798, high - 42, text, 27, "#ffffff" if key in ("change_here", "rule") else "#9ff0b8", 2, "start") + "</g>"
        return out + group(self._hero(t, len(self.made["journey"]), (0.9, -0.5)), 180, 606, 1.4)

    def _end(self, t: float, scene: dict[str, Any]) -> str:
        a, passed = scene["start"], len(self.made["journey"])
        out = f'<rect width="1280" height="720" fill="{PAPER}"/>'
        for k in range(26):   # paper confetti once the last word is said
            fall = t - scene["open"] - 0.02 * k
            if fall > 0:
                out += f'<rect x="{(k * 197) % 1240 + 20 + 18 * math.sin(4 * fall + k):.1f}" y="{-30 + 330 * fall:.1f}" width="16" height="24" rx="3" fill="{COLOURS[k % len(COLOURS)]}" transform="rotate({(k * 47 + 200 * fall) % 360:.0f} {(k * 197) % 1240 + 28} {-18 + 330 * fall:.1f})"/>'
        out += group(traveller(t, self.look, 0, "#fff", face="flat"), 400, 330, max(0.01, 1.25 * pop(t, a + 0.15)))
        out += f'<g opacity="{go(t, a + 0.4, a + 0.6):.2f}"><path d="M540 235 h170 m-34 -30 l36 30 l-36 30" fill="none" stroke="#e8553d" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/></g>'
        hop = 16 * abs(math.sin(8 * t)) if t > scene["open"] else 0
        out += group(self._hero(t, max(1, passed), (0, 0)), 870, 330 - hop, max(0.01, 1.45 * pop(t, a + 0.55)))
        words = label(640, 440, 1120, 90, self.name, 74, rows=1)
        if "/" in self.made["repo"]:
            words += label(640, 520, 1120, 40, f"github.com/{self.made['repo']}", 28, "#2f6fb0", 1)
        words += label(640, 582, 1120, 40, f"The whole map: {GUIDE}", 26, "#4a545e", 1)
        return out + f'<g opacity="{go(t, a + 0.3, a + 0.6):.2f}">{words}</g>'


# ---- the stills ----

def moments(plan: dict[str, Any]) -> list[tuple[float, str]]:
    """A second of each scene in which most of it can be seen."""
    found = []
    for scene in plan["scenes"]:
        kind = scene["scene"].partition(":")[0]
        if kind == "belt":
            cues = list(scene["cues"].values())
            found += [(at + 2.1 if n + 1 == len(cues) else (at + cues[n + 1]) / 2, f"{scene['scene']}-{n + 1}") for n, at in enumerate(cues) if n % 2 == 0]
        elif kind == "rooms":
            found += [(at + 0.6, f"rooms-{n}") for n, at in enumerate(sorted(set(scene["cues"].values())), 1) if n in (1, 3)]
        else:
            found.append((scene["open"] - 0.35 if kind != "end" else scene["open"] + 0.5, scene["scene"]))
    return [(round(min(at, plan["seconds"] - 0.05), 3), name.replace(":", "")) for at, name in found]


def stills_repo(root: str | Path = ".", out: str | Path = "explain-work") -> tuple[Report, bool]:
    """The scenes of both films as pictures, before anything is recorded. Needs Chrome, no voices."""
    from vdlc_cartoon.frames import shoot
    made, report = read_map(root), Report("VDLC explain: the drawings")
    folder = Path(out) / "stills"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.jpg"):
        old.unlink()
    for film in to_make(root):
        lines = read_lines(root, film)
        plan = timeline(made, film, lines, silent(lines))
        shots = [(at, folder / f"{film}-{n:02}-{name}.jpg") for n, (at, name) in enumerate(moments(plan), 1)]
        shoot(Stage(made, plan), shots)
        report.add("ok", film, f"{len(shots)} pictures; the film will be about {plan['seconds']:.0f} seconds")
    return report, True
