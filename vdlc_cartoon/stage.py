"""The film at any moment: the book's own drawings with their people and things moved by the plan."""

import copy
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

import reportlab
from PIL import ImageFont

from vdlc_cartoon.figures import OUTLINE, figures
from vdlc_cartoon.timeline import moment

WIDTH, HEIGHT = 1280, 720
FONT = Path(reportlab.__file__).parent / "fonts" / "VeraBd.ttf"
PAPER, INK, LIT = "#fbfaf4", "#0e1210", "#ffd84d"
HUES = ("#f0a184", "#9dbbe0", "#dfe6a8", "#d9b8ea", "#f6e3b0", "#a9dcd0", "#f2b8c6")
SIDES = {"left": (-1.0, 0.0), "right": (1.0, 0.0), "up": (0.0, -1.0), "down": (0.0, 1.0), "camera": (0.0, 0.0)}
MARKS = re.compile(r' (?:data-[a-z]+|xmlns|id)="[^"]*"')
LINE = 'stroke-linecap="round" stroke-linejoin="round"'
MOUTHS = {"calm": "M-7 -175 L7 -175", "smile": "M-9 -177 Q0 -168 9 -177", "worried": "M-8 -173 Q0 -179 8 -173",
          "sly": "M-7 -174 Q3 -172 9 -179", "scared": "M-8 -172 L-4 -176 L0 -172 L4 -176 L8 -172"}

Matrix = tuple[float, float, float, float, float, float]


def _numbers(text: str) -> list[float]:
    return [float(number) for number in re.findall(r"-?\d*\.?\d+(?:e-?\d+)?", text)]


def matrix(transforms: str) -> Matrix:
    a, b, c, d, e, f = 1.0, 0.0, 0.0, 1.0, 0.0, 0.0
    for kind, inside in re.findall(r"(\w+)\(([^)]*)\)", transforms):
        n = _numbers(inside)
        steps: list[Matrix] = []
        if kind == "translate":
            steps = [(1, 0, 0, 1, n[0], n[1] if len(n) > 1 else 0)]
        elif kind == "scale":
            steps = [(n[0], 0, 0, n[1] if len(n) > 1 else n[0], 0, 0)]
        elif kind == "rotate":
            cos, sin = math.cos(math.radians(n[0])), math.sin(math.radians(n[0]))
            x, y = (n[1], n[2]) if len(n) > 2 else (0.0, 0.0)
            steps = [(1, 0, 0, 1, x, y), (cos, sin, -sin, cos, 0, 0), (1, 0, 0, 1, -x, -y)]
        for m in steps:
            a, b, c, d, e, f = (a * m[0] + c * m[1], b * m[0] + d * m[1], a * m[2] + c * m[3], b * m[2] + d * m[3],
                                a * m[4] + c * m[5] + e, b * m[4] + d * m[5] + f)
    return a, b, c, d, e, f


def _at(m: Matrix, x: float, y: float) -> tuple[float, float]:
    return m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]


def _points(shape: ET.Element) -> list[tuple[float, float]]:
    """Points that hold a shape, near enough for placing the camera."""
    kind = shape.tag.rsplit("}", 1)[-1]
    get = lambda key: float(shape.get(key) or 0)
    if kind == "rect":
        x, y = get("x"), get("y")
        return [(x, y), (x + get("width"), y + get("height"))]
    if kind in ("circle", "ellipse"):
        rx, ry = (get("r"), get("r")) if kind == "circle" else (get("rx"), get("ry"))
        return [(get("cx") - rx, get("cy") - ry), (get("cx") + rx, get("cy") + ry)]
    if kind == "line":
        return [(get("x1"), get("y1")), (get("x2"), get("y2"))]
    if kind in ("polyline", "polygon"):
        n = _numbers(shape.get("points", ""))
        return list(zip(n[::2], n[1::2]))
    if kind == "path":
        points, x, y = [], 0.0, 0.0
        for letter, inside in re.findall(r"([A-Za-z])([^A-Za-z]*)", shape.get("d", "")):
            n, low = _numbers(inside), letter.islower()
            if letter in "Hh":
                pairs = [(number, 0.0 if low else y) for number in n]
            elif letter in "Vv":
                pairs = [(0.0 if low else x, number) for number in n]
            elif letter in "Aa":
                pairs = [(n[k + 5], n[k + 6]) for k in range(0, len(n) - 6, 7)]
            else:
                pairs = list(zip(n[::2], n[1::2]))
            step = {"c": 3, "s": 2, "q": 2}.get(letter.lower(), 1)
            base = (x, y)
            for number, (px, py) in enumerate(pairs, start=1):
                points.append((base[0] + px, base[1] + py) if low else (px, py))
                if number % step == 0:
                    base = points[-1]
            if points:
                x, y = points[-1]
        return points
    return []


def _box(element: ET.Element, m: Matrix = (1, 0, 0, 1, 0, 0)) -> list[tuple[float, float]]:
    found = []
    if not len(element):
        found = [_at(m, *point) for point in _points(element)]
    for child in element:
        inner = matrix(child.get("transform", ""))
        both = (m[0] * inner[0] + m[2] * inner[1], m[1] * inner[0] + m[3] * inner[1], m[0] * inner[2] + m[2] * inner[3],
                m[1] * inner[2] + m[3] * inner[3], *_at(m, inner[4], inner[5]))
        found += _box(child, both)
    return found


def _text(element: ET.Element) -> str:
    return MARKS.sub("", ET.tostring(element, encoding="unicode")).replace("ns0:", "")


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _wide(shape: ET.Element) -> tuple[ET.Element, bool, bool]:
    """A background shape continued past the page's sides and its foot, and whether it is cut off at the left or the right instead."""
    kind = shape.tag.rsplit("}", 1)[-1]
    points = _box(shape)
    if not points or shape.get("transform"):
        return shape, False, False
    left, right = min(x for x, _ in points) <= 1, max(x for x, _ in points) >= 799
    foot = max(y for _, y in points) >= 599 and shape.get("fill") != "none"
    if not (left or right or foot):
        return shape, False, False
    shape = copy.deepcopy(shape)
    if foot and kind == "rect":
        shape.set("height", f"{float(shape.get('height') or 0) + 300:g}")
    elif foot and kind == "path" and not re.search(r"[a-yHVA]", shape.get("d", "")):
        shape.set("d", re.sub(r"(-?\d+(?:\.\d+)?)([ ,]+)(-?\d+(?:\.\d+)?)",
                              lambda m: f"{m[1]}{m[2]}{float(m[3]) + 300:g}" if float(m[3]) >= 599 else m[0], shape.get("d", "")))
    if kind == "rect":
        x, wide = float(shape.get("x") or 0), float(shape.get("width") or 0)
        shape.set("x", f"{x - 600 * left:g}")
        shape.set("width", f"{wide + 600 * (left + right):g}")
        return shape, False, False
    straight = kind == "path" and re.fullmatch(r"M ?-?\d+(?:\.\d+)?[ ,]-?\d+(?:\.\d+)? ?L ?-?\d+(?:\.\d+)?[ ,]-?\d+(?:\.\d+)?", shape.get("d", "").strip())
    if straight:
        (x1, y1), (x2, y2) = points
        slope = (y2 - y1) / (x2 - x1) if x2 != x1 else 0
        if x2 != x1:
            ends = sorted([(x1, y1), (x2, y2)])
            if left:
                ends[0] = (ends[0][0] - 600, ends[0][1] - 600 * slope)
            if right:
                ends[1] = (ends[1][0] + 600, ends[1][1] + 600 * slope)
            shape.set("d", "M{:g} {:g} L{:g} {:g}".format(*ends[0], *ends[1]))
            return shape, False, False
    return shape, left, right


class Actor:
    """Somebody or something in a picture that the plan can move."""

    def __init__(self, element: ET.Element, outer: str, name: str) -> None:
        self.element, self.name = element, name
        self.own = element.get("transform", "")
        self.outer = matrix(outer)
        self.place = matrix(f"{outer} {self.own}")
        self.cues: list[tuple[float, dict[str, str]]] = []
        self.said: list[dict[str, Any]] = []
        self.points = _box(element, self.place)
        self.seed = 0.0

    @property
    def middle(self) -> tuple[float, float]:
        xs, ys = [x for x, _ in self.points], [y for _, y in self.points]
        return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2

    @property
    def size(self) -> float:
        return math.hypot(self.place[0], self.place[1]) or 1.0

    def open(self, t: float) -> float:
        """How far open the mouth is: smooth between the frames."""
        wide = 0.0
        for line in self.said:
            frame = int(t * 24) - line.get("first", 0)
            mouth = line.get("mouth") or []
            if 0 <= frame < len(mouth):
                wide = max(wide, (mouth[frame] + (mouth[frame - 1] if frame else 0)) / 2)
        return wide

    def inside(self, dx: float, dy: float) -> tuple[float, float]:
        """A move on the page as a move inside the group that holds this one."""
        a, b, c, d, *_ = self.outer
        det = a * d - b * c or 1.0
        return (d * dx - c * dy) / det, (a * dy - b * dx) / det


class Person(Actor):
    def __init__(self, element: ET.Element, outer: str, name: str) -> None:
        super().__init__(element, outer, name)
        self.head = _at(self.place, 0, -188)
        self.parts = []
        for child in element:
            points = _points(child) or _box(child)
            part = child.get("data-part", "")
            middle = (min(y for _, y in points) + max(y for _, y in points)) / 2 if points else 0
            above = part in ("head", "hair", "eye", "mouth", "face") or middle < -170 and not part.startswith(("arm", "hand"))
            self.parts.append((part, child, above, points))
        self.eyes = [points for part, _, _, points in self.parts if part == "eye"]
        self.skin = next((child.get("fill", "") for part, child, *_ in self.parts if part == "head"), "#e8c4a0")
        self.arms = {side: next((_numbers(child.get("d", "")) for part, child, *_ in self.parts if part == f"arm-{side}"), []) for side in ("left", "right")}

    def _towards(self, dx: float, dy: float) -> tuple[float, float]:
        """A direction on the page as one inside the person, who may be turned or mirrored."""
        a, b, c, d, *_ = self.place
        det = a * d - b * c or 1.0
        x, y = (d * dx - c * dy) / det, (a * dy - b * dx) / det
        size = math.hypot(x, y) or 1.0
        return x / size, y / size

    def svg(self, t: float, stage: "Picture") -> str:
        look, looks, face, shake, walk, hands = (0.0, 0.0), 0.0, "", 0.0, 0.0, {}
        for at, cue in self.cues:
            if t < at:
                if cue["do"] == "walk-in":
                    walk = -(self.middle[0] + 260) if cue["to"] == "left" else 1060 - self.middle[0]
                continue
            do, since = cue["do"], t - at
            if do == "look":
                until = next((later for later, other in self.cues if other["do"] == "look" and later > at), cue["until"])
                strength = ease(since / 0.25) * (1 - ease((t - until) / 0.3))
                if strength > 0:
                    look, looks = self._towards(*stage.way(self, cue["to"])), strength
                    if cue["to"] == "camera":
                        look = (0.0, 0.0)
            elif do == "face":
                face = cue["to"]
            elif do == "shake" and since < 1.6:
                shake = (1 - since / 1.6) * 3
            elif do in ("point", "reach"):
                strength = ease(since / 0.35) * (1 - ease((t - cue["until"] - 0.4) / 0.5))
                way = self._towards(*stage.way(self, cue["to"]))
                side = "right" if way[0] >= 0 else "left"
                hands[side] = (strength, way, 78 if do == "point" else 92)
            elif do == "walk-in":
                far = -(self.middle[0] + 260) if cue["to"] == "left" else 1060 - self.middle[0]
                walk = far * (1 - ease(since / 1.3))
            elif do == "walk-out":
                far = -(self.middle[0] + 260) if cue["to"] == "left" else 1060 - self.middle[0]
                walk = far * ease(since / 1.5)
        extra = self.name.startswith("extra-")
        wide = 0.0 if extra else self.open(t)
        breath = 0.0 if extra else math.sin(t * 2.1 + self.seed) * 1.1
        tilt = 0.0 if extra else look[0] * looks * 4 + math.sin(t * 0.9 + self.seed) * 0.8 + (math.sin(t * 5 + self.seed) * 1.6 if wide > 0.12 else 0)
        eye = (look[0] * looks * 3.6, look[1] * looks * 2.4)
        blink = not extra and (t + self.seed * 1.3) % (3.1 + self.seed % 3 * 0.6) < 0.13
        head = f'<g transform="rotate({tilt:.2f} 0 -162) translate({eye[0] * 0.25:.2f} {breath - wide * 2.5:.2f})">'
        out, inside = [], False
        for part, child, above, _ in self.parts:
            if above != inside:
                out.append(head if above else "</g>")
                inside = above
            if part == "eye" and self.eyes:
                x = (_points(child)[0][0] + _points(child)[1][0]) / 2
                if face == "scared":
                    out.append(f'<circle cx="{x + eye[0] * 0.3:.2f}" cy="-190" r="6" fill="{PAPER}" stroke="{OUTLINE}" stroke-width="1.6"/>'
                               f'<circle cx="{x + eye[0]:.2f}" cy="{-190 + eye[1]:.2f}" r="2.4" fill="{OUTLINE}"/>')
                elif blink:
                    out.append(f'<path d="M{x - 3 + eye[0]:.2f} {-190 + eye[1]:.2f} l6 0" fill="none" stroke="{OUTLINE}" stroke-width="2.5" {LINE}/>')
                else:
                    out.append(f'<circle cx="{x + eye[0]:.2f}" cy="{-190 + eye[1]:.2f}" r="2.5" fill="{OUTLINE}" stroke="{OUTLINE}"/>')
            elif part == "mouth":
                out.append(self._mouth(child, wide, face, eye[0] * 0.6))
            elif part.startswith(("arm-", "hand-")):
                out.append(self._arm(part, child, hands, wide, t, breath))
            elif above or extra or part in ("shirt", "") and not child.get("data-legs"):
                out.append(_text(child) if above or extra else f'<g transform="translate(0 {breath * 0.5:.2f})">{_text(child)}</g>')
            else:
                out.append(_text(child))
        if inside:
            out.append(self._brows(face, eye[0]))
            out.append("</g>")
        step = abs(math.sin(t * 9)) * -7 if abs(walk) > 2 else 0
        x, y = self.inside(walk + shake * math.sin(t * 47 + self.seed), step)
        return f'<g transform="translate({x:.2f} {y:.2f}) {self.own}">{"".join(out)}</g>'

    def _mouth(self, child: ET.Element, wide: float, face: str, x: float) -> str:
        if wide > 0.12:
            tongue = f'<ellipse cx="{x:.2f}" cy="{-175 + 4 * wide:.2f}" rx="3.6" ry="{2.4 * wide:.2f}" fill="#d9777a"/>' if wide > 0.5 else ""
            return f'<ellipse cx="{x:.2f}" cy="-175" rx="{5.5 + 2.5 * wide:.2f}" ry="{1.8 + 7 * wide:.2f}" fill="#6b1f24" stroke="{OUTLINE}" stroke-width="2.5"/>{tongue}'
        if face:
            return f'<path d="{MOUTHS[face]}" transform="translate({x:.2f} 0)" fill="none" stroke="{OUTLINE}" stroke-width="3" {LINE}/>'
        return f'<g transform="translate({x:.2f} 0)">{_text(child)}</g>'

    def _brows(self, face: str, x: float) -> str:
        if face not in ("worried", "scared", "sly") or not self.eyes:
            return ""
        inner, outer = (-3, 0) if face != "sly" else (2, -2)
        return (f'<path d="M{-13 + x:.2f} {-199 + outer} L{-4 + x:.2f} {-199 + inner} M{13 + x:.2f} {-199 + outer} L{4 + x:.2f} {-199 + inner}" '
                f'fill="none" stroke="{OUTLINE}" stroke-width="2.4" {LINE}/>')

    def _arm(self, part: str, child: ET.Element, hands: dict[str, Any], wide: float, t: float, breath: float) -> str:
        side = part.split("-")[1]
        points = self.arms[side]
        if len(points) != 6:
            return _text(child)
        _, _, ex, ey, hx, hy = points
        strength, way, reach = hands.get(side, (0.0, (0.0, 0.0), 0.0))
        shoulder = (-28 if side == "left" else 28, -152)
        if strength > 0:
            tx, ty = shoulder[0] + way[0] * reach, shoulder[1] + way[1] * reach
            ex += (shoulder[0] + way[0] * reach / 2 - ex) * strength
            ey += (shoulder[1] + way[1] * reach / 2 + 7 - ey) * strength
            hx, hy = hx + (tx - hx) * strength, hy + (ty - hy) * strength
        if not self.name.startswith("extra-"):
            swing = math.sin(t * 6.5 + self.seed + shoulder[0]) * min(1.0, wide * 1.6) * 3.5
            hx, hy = hx + swing * 0.5, hy + swing + breath * 0.5
        shape = copy.deepcopy(child)
        if part.startswith("arm"):
            shape.set("d", f"M{shoulder[0]} {shoulder[1]} L{ex:.2f} {ey:.2f} L{hx:.2f} {hy:.2f}")
        else:
            shape.set("cx", f"{hx:.2f}")
            shape.set("cy", f"{hy:.2f}")
        return _text(shape)


class Prop(Actor):
    def __init__(self, element: ET.Element, outer: str, name: str) -> None:
        super().__init__(element, outer, name)
        self.mouth = self._find_mouth()

    def _find_mouth(self) -> ET.Element | None:
        """The mouth of a creature: a short line under two equal eyes. A pot has none."""
        circles = [(float(c.get("cx") or 0), float(c.get("cy") or 0), c.get("r")) for c in self.element if c.tag.endswith("circle")]
        for one in circles:
            for two in circles:
                if one[0] < two[0] and one[1:] == two[1:]:
                    for path in self.element:
                        points = _points(path)
                        if path.tag.endswith("path") and path.get("fill") == "none" and points and all(
                                one[0] - 3 <= x <= two[0] + 3 and one[1] + 5 < y < one[1] + 45 for x, y in points):
                            return path
        return None

    def moved(self, t: float, stage: "Picture") -> tuple[float, float]:
        """How far it has slid and hopped over the page."""
        x = y = 0.0
        for at, cue in self.cues:
            if cue["do"] in ("slide", "hop") and t >= at:
                aim = stage.where(cue["to"], self)
                go = ease((t - at) / (1.6 if cue["do"] == "slide" else 0.6))
                x, y = x + (aim[0] - self.middle[0] - x) * go, y + (aim[1] - self.middle[1] - y) * go
        return x, y

    def seen(self, t: float, start: float) -> float:
        """How long it has been there to look at, in seconds: below 0 before it comes and after it has gone."""
        comes = max([start, *(at for at, cue in self.cues if cue["do"] in ("appear", "rise", "drop"))])
        goes = min([math.inf, *(at for at, cue in self.cues if cue["do"] == "vanish")])
        return t - comes if t < goes else -1.0

    def svg(self, t: float, stage: "Picture") -> str:
        lift = shake = 0.0
        shown, stretch = 1.0, 1.0
        x, y = self.moved(t, stage)
        for at, cue in self.cues:
            do, since = cue["do"], t - at
            if since < 0:
                if do == "appear":
                    shown = 0.0
                elif do == "drop":
                    lift = -420.0
                elif do == "rise":
                    lift = 260.0
                continue
            if do in ("slide", "hop"):
                go = ease(since / 0.6)
                if do == "hop" and go < 1:
                    y -= math.sin(go * math.pi) * 110
                    stretch = 1 + 0.18 * math.sin(go * math.pi)
            elif do == "shake" and since < 1.4:
                shake = (1 - since / 1.4) * 7
            elif do == "rise":
                lift = 260 * (1 - ease(since / 0.9))
            elif do == "drop":
                fall = min(1.0, since / 0.45)
                lift = -420 * (1 - fall * fall)
                if 0.45 < since < 0.8:
                    lift = -14 * math.sin((since - 0.45) / 0.35 * math.pi)
            elif do == "appear":
                shown = ease(since / 0.4)
            elif do == "vanish":
                shown = 1 - ease(since / 0.4)
        wide = self.open(t)
        if self.said and wide > 0.05:
            stretch *= 1 + 0.07 * wide
        elif self.mouth is not None:
            stretch *= 1 + 0.015 * math.sin(t * 2.4 + self.seed)
        if shown <= 0:
            return ""
        body = "".join(self._open_mouth(child, wide) if child is self.mouth else _text(child) for child in self.element)
        foot = max(py for _, py in _box(self.element)) if len(self.element) else 0
        dx, dy = self.inside(x + shake * math.sin(t * 40), y + lift)
        faint = f' opacity="{shown:.2f}"' if shown < 1 else ""
        return (f'<g transform="translate({dx:.2f} {dy:.2f}) {self.own} translate(0 {foot:.2f}) scale({2 - stretch:.4f} {stretch:.4f}) '
                f'translate(0 {-foot:.2f})"{faint}>{body}</g>')

    def _open_mouth(self, child: ET.Element, wide: float) -> str:
        if wide <= 0.12:
            return _text(child)
        points = _points(child)
        x, y = sum(px for px, _ in points) / len(points), sum(py for _, py in points) / len(points)
        return f'<ellipse cx="{x:.2f}" cy="{y:.2f}" rx="{5 + 3 * wide:.2f}" ry="{1.5 + 6 * wide:.2f}" fill="#6b1f24" stroke="{OUTLINE}" stroke-width="2.5"/>'


class Picture:
    """One panel: its drawing in pieces, and where the camera is."""

    def __init__(self, panel: dict[str, Any], names: dict[str, list[str]], entry: dict[str, Any], start: float, end: float,
                 lines: list[dict[str, Any]], trousers: dict[str, str], known: set[str]) -> None:
        self.start, self.end, self.lines = start, end, lines
        found = figures(panel["drawing"])
        root = ET.fromstring(found["drawing"])
        self.actors: dict[str, Actor] = {}
        self.pieces: list[str | Actor] = []
        self.cut_left = self.cut_right = False
        self.held: list[tuple[float, float]] = []   # small things in front of people, which the camera should not lose
        self.surfaces = self._surfaces(root)
        people = names.get("people", [])
        props = names.get("props", [])

        def walk(parent: ET.Element, outer: str) -> None:
            for child in parent:
                if child.get("data-person"):
                    number = int(child.get("data-person", "1"))
                    person = Person(child, outer, people[number - 1] if number <= len(people) else f"extra-{number}")
                    person.seed = number * 1.7
                    legs = self._legs(person, parent, trousers)
                    if legs:
                        self.pieces.append(legs)
                    self.actors[person.name] = person
                    self.pieces.append(person)
                elif child.get("data-prop"):
                    number = int(child.get("data-prop", "1"))
                    prop = Prop(child, outer, f"prop-{number}")
                    prop.seed = number * 0.9
                    self.actors[prop.name] = prop
                    card = props[number - 1] if number <= len(props) else ""
                    if card and card not in self.actors and card not in people:
                        self.actors[card] = prop
                    self.pieces.append(prop)
                elif any(inner.get("data-person") for inner in child.iter()):
                    transform = child.get("transform", "")
                    self.pieces.append(f'<g transform="{transform}">')
                    walk(child, f"{outer} {transform}")
                    self.pieces.append("</g>")
                elif parent is root:
                    shape, left, right = _wide(child)
                    self.cut_left, self.cut_right = self.cut_left or left, self.cut_right or right
                    self.pieces.append(_text(shape))
                    box = _box(child)
                    if child.get("data-layer") == "front" and box and all(4 < x < 796 and y < 596 for x, y in box):
                        self.held += box
                else:
                    self.pieces.append(_text(child))

        walk(root, "")
        self.pieces = self._joined()
        faces = [actor for actor in dict.fromkeys(self.actors.values()) if isinstance(actor, Prop) and actor.mouth is not None]
        absent = {who for line in lines for who in line["who"].split("+") if who in known and who not in self.actors}
        if len(faces) == 1 and len(absent) == 1:   # a creature that the drawing didn't name
            self.actors[absent.pop()] = faces[0]
        by_id = {line["id"]: line for line in lines}
        for cue in entry.get("cues", []):
            actor = self.actors.get(cue["who"])
            if actor and cue["line"] in by_id:
                line = by_id[cue["line"]]
                actor.cues.append((moment(line, cue["at"]), {**cue, "until": line["end"] + 0.3}))
        for actor in set(self.actors.values()):
            actor.cues.sort(key=lambda cue: cue[0])
        for line in lines:
            for who in line["who"].split("+"):
                if who in self.actors:
                    self.actors[who].said.append(line)
        self.camera = entry.get("camera") or {"move": "hold", "on": ""}
        self.closer: list[tuple[dict[str, Any], tuple[float, float, float]]] = []   # a line, and the view of who says it
        self.follow: Prop | None = None   # the camera stays on it while it is there
        self.views = self._views()

    def _joined(self) -> list[str | Actor]:
        out: list[str | Actor] = []
        for piece in self.pieces:
            if isinstance(piece, str) and out and isinstance(out[-1], str):
                out[-1] += piece
            else:
                out.append(piece)
        return out

    @staticmethod
    def _surfaces(root: ET.Element) -> list[tuple[float, float, float, float]]:
        """Tops that somebody can stand behind: left, right, top, and how much lower the top is at the two ends."""
        found = []

        def walk(element: ET.Element, outer: str) -> None:
            for child in element:
                if child.get("data-person"):
                    continue
                own = f"{outer} {child.get('transform', '')}"
                if len(child):
                    walk(child, own)
                elif child.tag.endswith(("rect", "ellipse")) and child.get("fill") != "none":
                    points = [_at(matrix(own), *point) for point in _points(child)]
                    xs, ys = [x for x, _ in points], [y for _, y in points]
                    if max(xs) - min(xs) >= 60 and min(ys) > 150:
                        found.append((min(xs), max(xs), min(ys), (max(ys) - min(ys)) / 2 if child.tag.endswith("ellipse") else 0.0))

        walk(root, "")
        return found

    def _legs(self, person: Person, parent: ET.Element, trousers: dict[str, str]) -> str:
        """The book ends some people at the waist, behind a table that a camera would show is not there: give them legs down to it."""
        for shape in [*person.element, *parent]:
            first = re.match(r"M-1\d -8\d ", shape.get("d", ""))
            if first and shape.get("stroke") not in (None, "none", OUTLINE):
                trousers.setdefault(person.name, shape.get("stroke", ""))
            if first:
                return ""
        if abs(person.place[1]) > 0.3 * abs(person.place[0]):
            return ""
        x, waist = _at(person.place, 0, -90)
        size = person.size
        tops = [top + round_ * (1 - math.sqrt(max(0.0, 1 - ((2 * x - left - right) / (right - left)) ** 2)))
                for left, right, top, round_ in self.surfaces if left <= x <= right]
        if any(waist - 70 * size < top <= waist + 4 for top in tops):   # behind a table already
            return ""
        top = min((top for top in tops if top > waist), default=900.0)
        out = ""
        for colour, wide in ((OUTLINE, 23), (trousers.get(person.name, "#4f5d75"), 16)):
            for side in (-12, 12):
                out += f'<path d="M{x + side * size:.1f} {waist:.1f} L{x + side * size * 1.1:.1f} {top:.1f}" fill="none" stroke="{colour}" stroke-width="{wide * size:.1f}"/>'
        a, b, c, d, e, f = person.outer
        det = a * d - b * c or 1.0
        back = (d / det, -b / det, -c / det, a / det, (c * f - d * e) / det, (b * e - a * f) / det)
        return f'<g transform="matrix({" ".join(f"{number:g}" for number in back)})">{out}</g>'

    def where(self, name: str, asking: Actor) -> tuple[float, float]:
        if name in SIDES:
            x, y = asking.middle
            wide, tall = (max(at) - min(at) for at in zip(*asking.points))
            x, y = x + SIDES[name][0] * 170, y + SIDES[name][1] * 110
            return max(min(x, 790 - wide / 2), 10 + wide / 2), max(min(y, 590 - tall / 2), 10 + tall / 2)   # not off the page
        other = self.actors.get(name)
        if other is None:
            return asking.middle
        x, y = other.middle
        if isinstance(asking, Prop) and isinstance(other, Person):   # beside them, not in them
            x += -90 if asking.middle[0] < x else 90
            y = max(py for _, py in other.points) - 20
        return x, y

    def way(self, person: Person, name: str) -> tuple[float, float]:
        if name in SIDES:
            return SIDES[name] if name != "camera" else (0.0, 0.3)
        other = self.actors.get(name)
        if other is None:
            return 1.0, 0.0
        x, y = other.head if isinstance(other, Person) else other.middle
        return x - person.head[0], y - person.head[1]

    def _view(self, x: float, wide: float, top: float, bottom: float) -> tuple[float, float, float]:
        """A view that keeps what is between top and bottom clear of the captions, and stays on the page."""
        tall, half = wide * 9 / 16, wide / 2
        y = (top + bottom) / 2 - 0.42 * tall if bottom - top <= 0.72 * tall else top - 0.05 * tall
        x = max(400 - self.full / 2 + half, min(400 + self.full / 2 - half, x))
        return x, max(0.0, min(600 + 0.2 * tall - tall, y)) + tall / 2, wide

    def _cuts(self, near: tuple[float, float, float]) -> bool:
        """Whether an edge of a view goes through somebody's head."""
        return any(abs(abs(actor.head[0] - near[0]) - near[2] / 2) < 32 * actor.size for actor in self.actors.values() if isinstance(actor, Person))

    def _on(self, prop: Prop, t: float) -> tuple[float, float, float]:
        """The close view of a prop, wherever it has got to."""
        dx, dy = prop.moved(t, self)
        low, high = min(y for _, y in prop.points), max(y for _, y in prop.points)
        return self._view(prop.middle[0] + dx, self.full * max(0.4, min(0.9, (high - low) / 0.7 * 16 / 9 / self.full)), low + dy, high + dy)

    def _views(self) -> tuple[tuple[float, float, float], tuple[float, float, float], float]:
        """Where the camera starts and ends, as middle and width, and how long it takes."""
        actors = [actor for actor in dict.fromkeys(self.actors.values()) if actor.points]
        held = [point for actor in actors for point in actor.points] + self.held or [(150.0, 100.0), (650.0, 500.0)]
        left, right = max(0.0, min(x for x, _ in held)), min(800.0, max(x for x, _ in held))
        top, bottom = max(0.0, min(y for _, y in held)), min(600.0, max(y for _, y in held))
        cut = self.cut_left or self.cut_right   # something ends at the page's edge: stay on the page, and lose a strip above or below
        full = 788.0 if cut else 1066.0
        move, long = self.camera["move"], max(1.0, self.end - self.start)

        self.full = full
        view = self._view

        def around(x: float, share: float) -> tuple[float, float, float]:
            return view(x, full * share, top, bottom)

        talk = [line for line in self.lines if line["who"] != "narrator"]
        for line in talk if len(talk) > 1 and self.camera["move"] != "close-up" else []:   # a conversation: lean in on who speaks
            who = [self.actors[name] for name in line["who"].split("+") if name in self.actors]
            if len(who) == 1:
                x, y = who[0].head if isinstance(who[0], Person) else who[0].middle
                low, high = y - 34 * who[0].size, y + 100 * who[0].size
                share = max(0.56, min(0.86, (high - low) / 0.72 * 16 / 9 / full))
                near = view(x, full * share, low, high)
                while share < 0.86 and self._cuts(near):
                    share += 0.03
                    near = view(x, full * share, low, high)
                self.closer.append((line, near))

        middle = (left + right) / 2
        near = around(middle, max(0.74, min(0.92, (right - left) * 1.12 / full), min(0.92, (bottom - top) / 0.74 * 16 / 9 / full)))
        if move == "push-in":
            return around(400, 1.0), near, long
        if move == "pull-back":
            return near, around(400, 1.0), long
        if move in ("pan-left", "pan-right"):
            one, two = around(400 - full * 0.08, 0.84), around(400 + full * 0.08, 0.84)
            return (one, two, long) if move == "pan-right" else (two, one, long)
        if move == "close-up":
            actor = self.actors.get(self.camera["on"])
            if actor is not None:
                if isinstance(actor, Prop):
                    self.follow = actor
                    return around(400, 1.0), self._on(actor, self.start), min(long, 1.8)
                low, high = actor.head[1] - 34 * actor.size, actor.head[1] + 75 * actor.size
                return around(400, 1.0), view(actor.head[0], full * max(0.4, min(0.9, (high - low) / 0.7 * 16 / 9 / full)), low, high), min(long, 1.8)
        return around(400, 1.0), around(400, 0.96), long

    def svg(self, t: float) -> str:
        one, two, long = self.views
        go = ease((t - self.start) / long)
        if self.follow:
            two, there = self._on(self.follow, t), self.follow.seen(t, self.start)
            go = ease(there / long) if there >= 0 else 0.0
        x, y, wide = (a + (b - a) * go for a, b in zip(one, two))
        for line, near in self.closer:
            speaker = self.actors.get(line["who"])
            if isinstance(speaker, Prop):   # it may have moved since
                dx, dy = speaker.moved(t, self)
                sx, sy = speaker.middle
                near = self._view(sx + dx, near[2], sy + dy - 34 * speaker.size, sy + dy + 100 * speaker.size)
            share = ease((t - line["start"] + 0.3) / 0.5) * (1 - ease((t - line["end"] - 0.15) / 0.6))
            x, y, wide = (a + (b - a) * share for a, b in zip((x, y, wide), near))
        inside = "".join(piece if isinstance(piece, str) else piece.svg(t, self) for piece in self.pieces)
        size = WIDTH / wide
        return f'<g transform="translate({WIDTH / 2} {HEIGHT / 2}) scale({size:.5f}) translate({-x:.3f} {-y:.3f})">{inside}</g>'


class Stage:
    """The whole film: `svg(t)` is what is inside the frame, 1280 by 720, at second t."""

    def __init__(self, book: dict[str, Any], cast: dict[str, Any], acting: dict[str, Any], plan: dict[str, Any]) -> None:
        self.plan, self.title, self.logline = plan, book["title"], book["logline"]
        self.names = {**{key: entry["name"] for key, entry in cast["people"].items()}, **{key: entry["name"] for key, entry in cast["voices"].items()}}
        speakers = list(dict.fromkeys(line["who"] for line in plan["lines"] if line["who"] != "narrator"))
        self.hues = {who: HUES[number % len(HUES)] for number, who in enumerate(speakers)}
        panels, trousers = {panel["id"]: panel for panel in book["panels"]}, {}
        for _ in range(2):   # once to learn everybody's trousers, once with them
            self.pictures = [Picture(panels[entry["id"]], cast["panels"].get(entry["id"], {}), acting.get(entry["id"], {}), entry["start"], entry["end"],
                                     [line for line in plan["lines"] if line["panel"] == entry["id"]], trousers, set(cast["voices"]) - {"narrator", *cast["people"]}) for entry in plan["panels"]]
        self.scenes = [panels[entry["id"]]["scene"] for entry in plan["panels"]]
        self.seconds = plan["seconds"]
        self.fonts: dict[int, Any] = {}

    def wide(self, text: str, size: int) -> float:
        font = self.fonts.setdefault(size, ImageFont.truetype(str(FONT), size))
        return float(font.getlength(text))

    def _rows(self, words: list[str], size: int, room: float) -> list[list[int]]:
        """The words in as few rows as fit, evenly filled."""
        space, wide = self.wide(" ", size), [self.wide(word, size) for word in words]
        total = sum(wide) + space * (len(words) - 1)
        count = max(1, math.ceil(total / room))
        while True:
            rows, at = [[]], 0.0
            for number, width in enumerate(wide):
                if rows[-1] and (at + width > room or at + width / 2 > total / count and len(rows) < count):
                    rows.append([])
                    at = 0.0
                rows[-1].append(number)
                at += width + space
            if len(rows) <= count:
                return rows
            count = len(rows)

    def caption(self, t: float) -> str:
        for line in self.plan["lines"]:
            for number, part in enumerate(line["parts"]):
                start, end = line["start"] + part["start"], line["start"] + part["end"]
                after = line["start"] + line["parts"][number + 1]["start"] if number + 1 < len(line["parts"]) else end + 0.22
                if start - 0.05 <= t < min(end + 0.22, after - 0.05 if number + 1 < len(line["parts"]) else after):
                    return self._caption(line, part["text"], (t - start) / max(0.01, end - start))
        return ""

    def _caption(self, line: dict[str, Any], text: str, share: float) -> str:
        words, size = text.split(), 32
        while len(rows := self._rows(words, size, 1040)) > 2 and size > 12:
            size -= 2
        lit, passed = 0, 0
        for number, word in enumerate(words):
            if share >= passed / len(text):
                lit = number
            passed += len(word) + 1
        space = self.wide(" ", size)
        widths = [sum(self.wide(words[n], size) + space for n in row) - space for row in rows]
        high, wide = len(rows) * (size + 10) + 22, max(widths) + 48
        left, top = WIDTH / 2 - wide / 2, HEIGHT - 18 - high
        out = [f'<rect x="{left:.1f}" y="{top:.1f}" width="{wide:.1f}" height="{high}" rx="12" fill="{INK}" opacity=".8"/>']
        if line["who"] != "narrator":
            name = " and ".join(self.names.get(who, who.replace("-", " ").capitalize()) for who in line["who"].split("+"))
            out.append(f'<rect x="{left:.1f}" y="{top - 34:.1f}" width="{self.wide(name, 22) + 28:.1f}" height="32" rx="8" fill="{self.hues[line["who"]]}"/>'
                       f'<text x="{left + 14:.1f}" y="{top - 10:.1f}" font-size="22" fill="{INK}">{escape(name)}</text>')
        for number, row in enumerate(rows):
            x, y = WIDTH / 2 - widths[number] / 2, top + 11 + size + number * (size + 10)
            for n in row:
                out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{LIT if n == lit else PAPER}">{escape(words[n])}</text>')
                x += self.wide(words[n], size) + space
        return "".join(out)

    def _card(self, big: str, small: str) -> str:
        size = 64
        while len(rows := self._rows(big.split(), size, 1080)) > 2 and size > 30:
            size -= 4
        lines = [(" ".join(big.split()[n] for n in row), size, PAPER) for row in rows]
        words = small.split()
        lines += [(" ".join(words[n] for n in row), 26, LIT) for row in (self._rows(words, 26, 980) if words else [])[:3]]
        y, out = HEIGHT / 2 - sum(size * 1.35 for _, size, _ in lines) / 2, ""
        for text, size, colour in lines:
            y += size * 1.35
            out += f'<text x="{WIDTH / 2}" y="{y:.1f}" text-anchor="middle" font-size="{size}" fill="{colour}">{escape(text)}</text>'
        return f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{INK}" opacity=".72"/>{out}'

    def svg(self, t: float) -> str:
        here = next((number for number in range(len(self.pictures) - 1, -1, -1) if t >= self.pictures[number].start), 0)
        picture = self.pictures[here]
        out = picture.svg(max(t, picture.start) if t < self.plan["title"] else min(t, picture.end))
        dark = 0.0
        if t < self.plan["title"]:
            out += self._card(self.title, self.logline)
            dark = 1 - ease(t / 0.4)
        elif t >= self.plan["end"]:
            out += self._card("The End", self.title)
            dark = ease((t - self.seconds + 0.7) / 0.6)
        else:
            if here and self.scenes[here] != self.scenes[here - 1]:   # a new scene opens from the dark
                dark = 1 - ease((t - picture.start) / 0.35)
            out += self.caption(t)
        return out + (f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{INK}" opacity="{dark:.3f}"/>' if dark > 0.004 else "")
