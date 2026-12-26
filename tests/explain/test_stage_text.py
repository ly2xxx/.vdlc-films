"""Text is measured before it is drawn: it shrinks, then breaks into rows, and is never cut."""

import re
import xml.etree.ElementTree as ElementTree

import pytest

from vdlc_explain.stage import FONT, fit, label, plate, width


def check(svg: str) -> ElementTree.Element:
    """Well-formed, no broken number, and every text as narrow as its box."""
    assert not re.search(r"\b(nan|inf|None)\b", re.sub(r">[^<]*<", "><", svg))
    root = ElementTree.fromstring(f"<svg>{svg}</svg>")
    for text in root.iter("text"):
        assert width(text.text or "", float(text.get("font-size", 0))) <= float(text.get("data-wide", 0)) + 0.5, text.text
    return root


def texts(svg: str) -> str:
    return " ".join(text.text or "" for text in check(svg).iter("text"))


@pytest.mark.parametrize(("text", "wide", "high", "rows"), [("Order page", 280, 60, 2), ("W" * 200, 100, 30, 1), ("a/very/long/path/that/never/ends/at_all/here.py", 160, 40, 2), ("", 100, 20, 1), ("one two three four five six seven", 120, 60, 3), ("bell\x07 and\nnew line", 200, 40, 2)])
def test_text_always_fits_and_is_never_cut(text: str, wide: float, high: float, rows: int) -> None:
    size, lines = fit(text, wide, high, 30, rows=rows)
    assert all(width(line, size) <= wide for line in lines) and len(lines) * size * 1.22 <= high + 0.01
    assert "".join("".join(lines).split()) == "".join(text.replace("\x07", "").split())
    check(label(0, 0, wide, high, text, 30, rows=rows))


def test_big_text_stays_big() -> None:
    assert fit("Order page", 280, 60, 31)[0] == 31 and fit("Order page", 280, 60, 31)[1] == ["Order page"] and FONT.is_file()


def test_a_plate_holds_its_text() -> None:
    root = check(plate(10, 20, 200, 60, "<b>& a very long name of a part", 30))
    box, text = root.find("rect"), root.find("text")
    assert box is not None and text is not None and float(text.get("data-wide", 0)) < float(box.get("width", 0)) and "<b>&" in "".join(root.itertext())
