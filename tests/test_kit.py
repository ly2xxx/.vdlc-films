import inspect
import types

import pytest

import vdlc.kit
from vdlc.kit import ALLOWED_TAGS, KIT_MAX_BYTES, kit_path, svg_problems

GOOD = '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="80" viewBox="0 0 100 80">' \
       '<rect x="0" y="0" width="100" height="80" fill="#fff"/><circle cx="50" cy="40" r="20" fill="#333"/></svg>'


def _write(tmp_path, text, name="kit.svg"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _fake_drawing(monkeypatch, width=10, height=10):
    monkeypatch.setattr("vdlc.kit.svg2rlg", lambda path: types.SimpleNamespace(width=width, height=height))


def test_constants():
    assert KIT_MAX_BYTES == 200_000
    assert ALLOWED_TAGS == {"svg", "g", "rect", "circle", "ellipse", "line", "polyline", "polygon", "path"}


def test_kit_path(tmp_path):
    assert kit_path(tmp_path, "dad-v2") == tmp_path / "cards/kit/dad-v2.svg"


def test_good_kit_has_no_problems(tmp_path):
    assert svg_problems(_write(tmp_path, GOOD)) == []


def _padded(size: int) -> str:
    head, tail = GOOD[:-len("</svg>")], "</svg>"
    filler = "<!--" + "x" * (size - len(head) - len(tail) - 7) + "-->"
    text = head + filler + tail
    assert len(text.encode("utf-8")) == size
    return text


def test_size_boundary_and_over_limit(tmp_path):
    assert "larger than 200 KB" not in svg_problems(_write(tmp_path, _padded(200_000), "a.svg"))
    assert "larger than 200 KB" in svg_problems(_write(tmp_path, _padded(200_001), "b.svg"))


@pytest.mark.parametrize("marker", ["<!DOCTYPE svg>", "<!ENTITY x 'y'>"])
def test_entities(tmp_path, marker):
    text = GOOD.replace("<rect", f"<!-- {marker} --><rect", 1)
    assert "entities are not allowed" in svg_problems(_write(tmp_path, text))


def test_unreadable_missing_file(tmp_path):
    assert svg_problems(tmp_path / "missing.svg") == ["not readable SVG"]


@pytest.mark.parametrize("text", ["<svg><rect></svg>", "<html><rect/></html>", "not xml at all"])
def test_unreadable_xml_or_root(tmp_path, text):
    assert "not readable SVG" in svg_problems(_write(tmp_path, text))


def test_unreadable_when_svglib_gives_none(tmp_path, monkeypatch):
    monkeypatch.setattr("vdlc.kit.svg2rlg", lambda path: None)
    assert "not readable SVG" in svg_problems(_write(tmp_path, GOOD))


def test_unreadable_when_svglib_raises(tmp_path, monkeypatch):
    def boom(path):
        raise ValueError("bad")
    monkeypatch.setattr("vdlc.kit.svg2rlg", boom)
    assert "not readable SVG" in svg_problems(_write(tmp_path, GOOD))


@pytest.mark.parametrize("size", [(0, 10), (10, 0)])
def test_unreadable_when_drawing_has_no_size(tmp_path, monkeypatch, size):
    _fake_drawing(monkeypatch, *size)
    assert "not readable SVG" in svg_problems(_write(tmp_path, GOOD))


def test_disallowed_elements_sorted_once(tmp_path, monkeypatch):
    _fake_drawing(monkeypatch)
    problems = svg_problems(_write(tmp_path, "<svg><foo/><bar/><foo/><text>hi</text></svg>"))
    assert [p for p in problems if p.startswith("element ")] == [
        "element bar not allowed", "element foo not allowed", "element text not allowed"]


@pytest.mark.parametrize("text", [
    '<svg><rect href="x"/><rect href="y"/></svg>',
    '<svg xmlns:xlink="http://www.w3.org/1999/xlink"><rect xlink:href="x"/></svg>',
])
def test_links(tmp_path, monkeypatch, text):
    _fake_drawing(monkeypatch)
    problems = svg_problems(_write(tmp_path, text))
    assert problems.count("links are not allowed") == 1


def test_problem_order_no_duplicates(tmp_path, monkeypatch):
    _fake_drawing(monkeypatch)
    text = '<svg xmlns="http://www.w3.org/2000/svg"><foo/><rect href="x"/><!--' + "x" * 200_100 + "--></svg>"
    assert svg_problems(_write(tmp_path, text)) == [
        "larger than 200 KB", "element foo not allowed", "links are not allowed"]


def test_entities_stop_before_parsing(tmp_path, monkeypatch):
    _fake_drawing(monkeypatch)
    text = '<svg><!-- <!ENTITY x "y"> --><foo/><rect href="x"/><!--' + "x" * 200_100 + "--></svg>"
    assert svg_problems(_write(tmp_path, text)) == ["larger than 200 KB", "entities are not allowed"]


def test_does_not_import_book():
    assert "vdlc.book" not in inspect.getsource(vdlc.kit)
