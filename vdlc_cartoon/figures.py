"""Find the people in a drawing of the book, and draw the same picture again from its parts."""

import copy
import re
import xml.etree.ElementTree as ET
from typing import Any

SVG = "http://www.w3.org/2000/svg"
HEAD = {"r": "24", "cx": "0", "cy": "-188"}
SHAPES = {"rect", "circle", "ellipse", "line", "polyline", "polygon", "path", "g"}
OUTLINE = "#1f1f24"

ET.register_namespace("", SVG)


class DrawingError(ValueError):
    pass


def _name(element: ET.Element) -> str:
    return element.tag.rsplit("}", 1)[-1] if isinstance(element.tag, str) else ""


def _parse(svg: str) -> ET.Element:
    if "<!DOCTYPE" in svg or "<!ENTITY" in svg:
        raise DrawingError("a drawing has no document type")
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as exc:
        raise DrawingError(f"not a drawing: {exc}") from None
    if _name(root) != "svg":
        raise DrawingError("not an SVG drawing")
    other = sorted({_name(element) for element in root.iter()} - SHAPES - {"svg"})
    if other:
        raise DrawingError(f"shapes the book does not use: {', '.join(other)}")
    return root


def is_person(group: ET.Element) -> bool:
    return _name(group) == "g" and any(
        _name(child) == "circle" and all(child.get(key) == value for key, value in HEAD.items()) for child in group)


def _label(group: ET.Element, kind: str) -> str:
    """The name a drawing gives its own group: id="who:sister", id="prop:jar"."""
    name = group.get("id", "")
    return name[len(kind) + 1:] if name.startswith(kind + ":") else ""


def _numbers(text: str) -> list[float]:
    return [float(number) for number in re.findall(r"-?\d+(?:\.\d+)?", text or "")]


def _arms(children: list[ET.Element]) -> dict[str, dict[str, Any]]:
    """Each arm is an outline and a sleeve with the same points, from the shoulder at x -28 or 28; the hand ends it."""
    arms: dict[str, dict[str, Any]] = {}
    for child in children:
        path = child.get("d", "")
        side = "left" if path.startswith("M-28 -152") else "right" if path.startswith("M28 -152") else None
        if _name(child) == "path" and side and child.get("fill") == "none" and side not in arms:
            points = _numbers(path)
            if len(points) == 6:
                arms[side] = {"elbow": points[2:4], "hand": points[4:6]}
    return arms


def _part(child: ET.Element, hands: list[list[float]]) -> str:
    """What a shape of the person template is, for the film to move; "" for a shape that only moves with the body."""
    kind, path = _name(child), child.get("d", "")
    if kind == "circle":
        centre = [float(child.get("cx", 0)), float(child.get("cy", 0))]
        if child.get("r") == "24" and centre == [0, -188]:
            return "head"
        if child.get("r") == "2.5" and centre[1] == -190:
            return "eye"
        if child.get("r") == "8" and centre in hands:
            return "hand-left" if centre == hands[0] else "hand-right"
        return "hair" if centre[1] < -205 else ""
    if kind == "path":
        if path.startswith("M-28 -152") and child.get("fill") == "none":
            return "arm-left"
        if path.startswith("M28 -152") and child.get("fill") == "none":
            return "arm-right"
        if path.startswith("M-30 -160"):
            return "shirt"
        points = _numbers(path)
        if len(points) >= 4:
            if points[1] <= -192 and abs(points[0]) >= 20:
                return "hair"
            if -182 <= points[1] <= -169 and -10 <= points[0] < 0:
                return "mouth"
            if -200 <= points[1] <= -184 and abs(points[0]) <= 14:
                return "face"
    if kind == "rect" and -200 <= float(child.get("y", 0)) <= -184:
        return "face"
    return ""


def _fill(children: list[ET.Element], parts: list[str], wanted: str) -> str:
    return next((child.get("fill", "") for child, part in zip(children, parts) if part == wanted), "")


def _colours(element: ET.Element) -> list[str]:
    seen: list[str] = []
    for shape in element.iter():
        for value in (shape.get("fill"), shape.get("stroke")):
            if value and value != "none" and value not in (OUTLINE, *seen):
                seen.append(value)
    return seen


def figures(svg: str) -> dict[str, Any]:
    """The people of a drawing, its other groups (`props`), and the drawing with every part marked."""
    root = copy.deepcopy(_parse(svg))
    people: list[dict[str, Any]] = []
    props: list[dict[str, Any]] = []

    def walk(parent: ET.Element, outer: list[str]) -> None:
        for child in parent:
            if _name(child) != "g":
                continue
            place = outer + ([child.get("transform")] if child.get("transform") else [])
            if is_person(child):
                index = len(people) + 1
                children = list(child)
                arms = _arms(children)
                hands = [arms.get(side, {}).get("hand", []) for side in ("left", "right")]
                parts = [_part(shape, hands) for shape in children]
                for shape, part in zip(children, parts):
                    if part:
                        shape.set("data-part", part)
                child.set("data-person", str(index))
                people.append({"person": index, "label": _label(child, "who"), "transform": " ".join(place), "shirt": _fill(children, parts, "shirt"),
                               "skin": _fill(children, parts, "head"), "hair": _fill(children, parts, "hair"),
                               "arms": arms, "mouth": "mouth" in parts, "eyes": parts.count("eye")})
            elif any(is_person(inner) for inner in child.iter()):
                walk(child, place)
            elif parent is root:
                index = len(props) + 1
                child.set("data-prop", str(index))
                props.append({"prop": index, "label": _label(child, "prop"), "transform": " ".join(place), "colours": _colours(child)})

    walk(root, [])
    places = [number for number, child in enumerate(root)
              if any(is_person(inner) for inner in child.iter())]
    for number, child in enumerate(root):
        layer = "background" if not places or number < places[0] else "front" if number > places[-1] else "people"
        child.set("data-layer", layer)
    return {"people": people, "props": props, "drawing": ET.tostring(root, encoding="unicode")}


def plain(svg: str) -> str:
    """The drawing without the marks: the picture of the book again."""
    root = _parse(svg)
    for element in root.iter():
        for key in [key for key in element.attrib if key.startswith("data-")]:
            del element.attrib[key]
    return ET.tostring(root, encoding="unicode")
