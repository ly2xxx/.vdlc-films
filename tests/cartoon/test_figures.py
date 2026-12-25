"""The people in the drawings, on the 44 drawings of the three books."""

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from vdlc_cartoon.figures import DrawingError, figures, plain

DRAWINGS = sorted((Path(__file__).parent / "studio/films").glob("*/book/illustrations/*.svg"))
EMPTY = {"001 2A-p3", "001 2B-p2", "002 1-p4", "002 2-p3", "002 3-p2", "003 2-p2", "003 2-p3", "003 3-p3"}
SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600">{}</svg>'
PERSON = '<g{} transform="translate(5 6)"><path d="M-30 -160 L30 -160" fill="#ff0000"/><circle cx="0" cy="-188" r="24" fill="#e8c4a0"/></g>'


def name(path: Path) -> str:
    return f"{path.parts[-4][:3]} {path.stem}"


def shapes(svg: str) -> list[tuple[str, dict[str, str]]]:
    return [(element.tag, dict(element.attrib)) for element in ET.fromstring(svg).iter()]


def test_the_three_books_have_65_people_in_36_of_44_drawings() -> None:
    found = {name(path): len(figures(path.read_text(encoding="utf-8"))["people"]) for path in DRAWINGS}
    assert len(found) == 44 and sum(found.values()) == 65
    assert {panel for panel, people in found.items() if not people} == EMPTY


@pytest.mark.parametrize("path", DRAWINGS, ids=name)
def test_every_person_can_move_and_the_picture_stays_the_same(path: Path) -> None:
    svg = path.read_text(encoding="utf-8")
    found = figures(svg)
    assert shapes(plain(found["drawing"])) == shapes(svg)
    root = ET.fromstring(found["drawing"])
    marked = [group for group in root.iter() if group.get("data-person")]
    assert [group.get("data-person") for group in marked] == [str(person["person"]) for person in found["people"]]
    for group, person in zip(marked, found["people"]):
        parts = [shape.get("data-part") for shape in group]
        assert person["mouth"] and set(person["arms"]) == {"left", "right"}
        assert person["shirt"].startswith("#") and person["skin"].startswith("#") and person["hair"].startswith("#")
        for part in ("head", "shirt", "hand-left", "hand-right"):
            assert parts.count(part) == 1, part
        assert parts.count("arm-left") == parts.count("arm-right") == 2 and "mouth" in parts
        assert parts.count("eye") == person["eyes"] and ("eye" in parts or "face" in parts)
    layers = [child.get("data-layer") for child in root]
    assert layers == sorted(layers, key=("background", "people", "front").index)


def test_a_drawing_can_name_its_own_groups_and_a_person_inside_a_group_keeps_both_places() -> None:
    svg = SVG.format('<rect x="0"/><g transform="scale(2)">' + PERSON.format(' id="who:sister"') + "</g>"
                     '<g id="prop:jar" transform="translate(1 2)"><rect fill="#abcdef" stroke="#1f1f24"/></g>')
    found = figures(svg)
    assert found["people"][0]["label"] == "sister" and found["people"][0]["transform"] == "scale(2) translate(5 6)"
    assert found["props"] == [{"prop": 1, "label": "jar", "transform": "translate(1 2)", "colours": ["#abcdef"]}]


@pytest.mark.parametrize(("svg", "why"), [
    ("<svg", "not a drawing"), ("<html/>", "not an SVG"), (SVG.format("<script>alert(1)</script>"), "script"),
    (SVG.format('<image href="x"/>'), "image"), ('<!DOCTYPE svg [<!ENTITY a "b">]>' + SVG.format(""), "document type"),
])
def test_anything_the_book_does_not_draw_is_refused(svg: str, why: str) -> None:
    with pytest.raises(DrawingError, match=why):
        figures(svg)
