import json
import re
from pathlib import Path

import pytest
from PIL import Image
from reportlab.lib.pagesizes import A5
from reportlab.pdfbase.pdfmetrics import stringWidth

from vdlc.__main__ import main
from vdlc.book import _fit_size, _wrap, book_film, book_slug

FILM = "films/001-walter-dad"
PASSED = {"scores": {}, "issues": [], "attempts": 1, "passed": True}


def _write_script(film: Path, scenes: list[dict], title: str = "Test Film", logline: str = "A logline.") -> None:
    path = film / "book" / "script.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"film": film.name, "title": title, "logline": logline, "scenes": scenes},
                               ensure_ascii=False), encoding="utf-8")


def _write_checks(film: Path, checks: dict) -> None:
    path = film / "book" / "checks.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(checks), encoding="utf-8")


def _write_picture(film: Path, panel_id: str, color=(120, 90, 60)) -> Path:
    target = film / "book" / "pictures" / f"{panel_id}.jpg"
    target.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (120, 80), color).save(target, "JPEG")
    return target


def _panel(panel_id: str, narration: str = "Narration.", dialogue: list[dict] | None = None) -> dict:
    return {"id": panel_id, "narration": narration,
            "dialogue": dialogue if dialogue is not None else [{"speaker": "Dad", "line": "Hi", "gloss": ""}],
            "shot": f"shot {panel_id}", "characters": [], "props": []}


def _scene(*panels, scene="2A", layer="daydream"):
    return {"scene": scene, "title": "t", "layer": layer, "panels": list(panels)}


def _film(vault) -> Path:
    return vault / FILM


def _outputs(film: Path) -> tuple[Path, Path]:
    try:
        script = json.loads((film / "book/script.json").read_text(encoding="utf-8"))
        slug = book_slug(script["title"], film.name)
    except (OSError, ValueError, KeyError, TypeError):
        # No readable script: no book can have been written, so name the fallback file.
        slug = film.name
    return film / "book" / f"{slug}.pdf", film / "book" / "book.json"


def _manifest(film: Path) -> dict:
    return json.loads(_outputs(film)[1].read_text(encoding="utf-8"))


def _valid_book(film: Path, panels=("p1", "p2")) -> None:
    _write_script(film, [_scene(*(_panel(pid) for pid in panels))])
    for pid in panels:
        _write_picture(film, pid)
    _write_checks(film, {pid: dict(PASSED) for pid in panels})


def test_requirements_lists_reportlab():
    text = (Path(__file__).resolve().parents[1] / "requirements.txt").read_text(encoding="utf-8")
    assert "reportlab>=5.1.3" in text


def test_manifest_shape_and_repo_relative_paths(vault):
    film = _film(vault)
    p1 = _panel("p1", dialogue=[{"speaker": "Dad", "line": "Hi", "gloss": "hello"}])
    _write_script(film, [_scene(p1, _panel("p2"))])
    _write_picture(film, "p1")
    _write_picture(film, "p2")
    checks = {"p1": dict(PASSED), "p2": dict(PASSED, attempts=2)}
    _write_checks(film, checks)
    report, clean = book_film(FILM)
    assert clean is True
    pdf, manifest_path = _outputs(film)
    assert pdf.exists() and manifest_path.exists()
    manifest = _manifest(film)
    assert set(manifest) == {"film", "title", "logline", "pages", "backend", "pdf", "cast"}
    assert manifest["pdf"] == "test-film.pdf"
    assert manifest["backend"] == "gemini"
    assert manifest["film"] == "001-walter-dad"
    assert manifest["title"] == "Test Film" and manifest["logline"] == "A logline."
    pages = manifest["pages"]
    assert len(pages) == 2
    first = pages[0]
    assert set(first) == {"page", "panel", "scene", "layer", "picture", "illustration", "narration", "dialogue",
                          "shot", "check"}
    assert all(page["illustration"] is None for page in pages)
    assert first["page"] == 2 and pages[1]["page"] == 3
    assert first["scene"] == "2A" and first["layer"] == "daydream"
    assert first["picture"] == "films/001-walter-dad/book/pictures/p1.jpg"
    assert first["narration"] == p1["narration"]
    assert first["dialogue"] == p1["dialogue"]
    assert first["shot"] == p1["shot"]
    assert set(first["dialogue"][0]) == {"speaker", "line", "gloss"}
    assert first["check"] == checks["p1"]


def test_missing_checks_allow_failed_null_check(vault):
    film = _film(vault)
    _write_script(film, [_scene(_panel("p1"), _panel("p2"))])
    _write_picture(film, "p1")
    _write_picture(film, "p2")
    report, clean = book_film(FILM, allow_failed=True)
    assert clean is True
    assert all(path.exists() for path in _outputs(film))
    assert all(page["check"] is None for page in _manifest(film)["pages"])


def test_missing_picture_refuses_and_writes_nothing(vault):
    film = _film(vault)
    _valid_book(film)
    (film / "book/pictures/p2.jpg").unlink()
    report, clean = book_film(FILM)
    assert clean is False
    assert not any(path.exists() for path in _outputs(film))
    assert "missing" in report.markdown()


def test_failed_check_refuses_and_writes_nothing(vault):
    film = _film(vault)
    _write_script(film, [_scene(_panel("p1"))])
    _write_picture(film, "p1")
    _write_checks(film, {"p1": {"passed": False}})
    report, clean = book_film(FILM)
    assert clean is False
    assert not any(path.exists() for path in _outputs(film))
    assert "check" in report.markdown()


def test_missing_check_refuses_without_allow_failed(vault):
    film = _film(vault)
    _write_script(film, [_scene(_panel("p1"))])
    _write_picture(film, "p1")
    report, clean = book_film(FILM)
    assert clean is False
    assert not any(path.exists() for path in _outputs(film))
    assert "missing check" in report.markdown()


def test_allow_failed_writes_both_outputs(vault):
    film = _film(vault)
    _write_script(film, [_scene(_panel("p1"), _panel("p2"))])
    _write_picture(film, "p2")
    _write_checks(film, {"p1": dict(PASSED), "p2": {"passed": False}})
    report, clean = book_film(FILM, allow_failed=True)
    assert clean is True
    assert all(path.exists() for path in _outputs(film))
    pages = _manifest(film)["pages"]
    assert len(pages) == 2
    assert pages[0]["picture"] == "films/001-walter-dad/book/pictures/p1.jpg"


def test_skip_when_both_outputs_exist(vault):
    film = _film(vault)
    _valid_book(film)
    pdf, manifest = _outputs(film)
    pdf.parent.mkdir(parents=True, exist_ok=True)
    pdf.write_bytes(b"sentinel pdf")
    manifest.write_text(json.dumps({"pdf": "test-film.pdf"}), encoding="utf-8")
    sentinel_json = manifest.read_bytes()
    report, clean = book_film(FILM)
    assert clean is True
    assert "exists" in report.markdown()
    assert pdf.read_bytes() == b"sentinel pdf"
    assert manifest.read_bytes() == sentinel_json


def test_rebuild_when_one_output_exists(vault):
    film = _film(vault)
    _valid_book(film)
    pdf, manifest = _outputs(film)
    pdf.write_bytes(b"sentinel pdf")
    report, clean = book_film(FILM)
    assert clean is True
    assert manifest.exists()
    assert pdf.read_bytes().startswith(b"%PDF")
    assert "exists" not in report.markdown()


def test_force_replaces_existing_outputs(vault):
    film = _film(vault)
    _valid_book(film)
    pdf, manifest = _outputs(film)
    pdf.parent.mkdir(parents=True, exist_ok=True)
    pdf.write_bytes(b"sentinel pdf")
    manifest.write_text(json.dumps({"pdf": "test-film.pdf"}), encoding="utf-8")
    report, clean = book_film(FILM, force=True)
    assert clean is True
    assert pdf.read_bytes() != b"sentinel pdf"
    assert _manifest(film)["pdf"] == "test-film.pdf"
    assert "exists" not in report.markdown()


def test_empty_scenes_writes_empty_pages(vault):
    film = _film(vault)
    _write_script(film, [])
    report, clean = book_film(FILM)
    assert clean is True
    assert _manifest(film)["pages"] == []
    assert _outputs(film)[0].exists()


@pytest.mark.parametrize("content", [None, "[]"])
def test_bad_script_exits_2(vault, content):
    film = _film(vault)
    path = film / "book/script.json"
    path.unlink(missing_ok=True)
    if content is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    assert main(["book", str(film)]) == 2
    assert not any(p.exists() for p in _outputs(film))


def test_malformed_checks_exits_2(vault):
    film = _film(vault)
    _write_script(film, [_scene(_panel("p1"))])
    _write_picture(film, "p1")
    (film / "book/checks.json").write_text("[]", encoding="utf-8")
    assert main(["book", str(film)]) == 2
    assert not any(p.exists() for p in _outputs(film))


def test_cli_missing_picture_exits_1(vault):
    film = _film(vault)
    _valid_book(film, panels=("p1",))
    (film / "book/pictures/p1.jpg").unlink()
    assert main(["book", str(film)]) == 1
    assert not any(p.exists() for p in _outputs(film))


def test_cli_allow_failed_exits_0(vault):
    film = _film(vault)
    _valid_book(film, panels=("p1",))
    (film / "book/pictures/p1.jpg").unlink()
    assert main(["book", str(film), "--allow-failed"]) == 0
    assert all(p.exists() for p in _outputs(film))


def test_summary_appended(vault, monkeypatch, tmp_path):
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    film = _film(vault)
    _valid_book(film)
    assert main(["book", str(film)]) == 0
    assert "VDLC book:" in summary.read_text(encoding="utf-8")


PAGE_RE = re.compile(rb"/Type\s*/Page\b")
MEDIABOX_RE = re.compile(rb"/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\]")


def _pdf(film: Path) -> bytes:
    return _outputs(film)[0].read_bytes()


def test_fit_size_preserves_aspect_ratio():
    assert _fit_size(200, 100, 100, 100) == (100, 50)
    assert _fit_size(100, 200, 100, 100) == (50, 100)


def test_pdf_has_three_pages_for_two_panels_and_a5_media_box(vault):
    film = _film(vault)
    _valid_book(film)
    assert book_film(FILM)[1] is True
    data = _pdf(film)
    assert len(PAGE_RE.findall(data)) == 3
    box = MEDIABOX_RE.search(data)
    assert box is not None
    x0, y0, x1, y1 = (float(v) for v in box.groups())
    assert (x0, y0) == (0, 0)
    assert x1 == pytest.approx(A5[0], abs=0.01) and y1 == pytest.approx(A5[1], abs=0.01)
    assert x1 < y1


def test_pdf_title_and_panel_text_and_images(vault):
    film = _film(vault)
    dialogue = [{"speaker": "Alice", "line": "Hello", "gloss": "greeting"}]
    _write_script(film, [_scene(_panel("p1", "First narration.", dialogue), _panel("p2"))])
    _write_picture(film, "p1")
    _write_picture(film, "p2", (10, 200, 10))
    _write_checks(film, {"p1": dict(PASSED), "p2": dict(PASSED)})
    assert book_film(FILM)[1] is True
    data = _pdf(film)
    for text in (b"Test Film", b"A logline.", b"First narration.", b"Alice: Hello", b"greeting",
                 b"Helvetica-Oblique"):
        assert text in data
    assert data.count(b"/Subtype /Image") == 2


def test_han_text_uses_stsong_light(vault):
    film = _film(vault)
    _write_script(film, [_scene(_panel("p1", "你好世界"))])
    _write_picture(film, "p1")
    _write_checks(film, {"p1": dict(PASSED)})
    assert book_film(FILM)[1] is True
    assert b"STSong-Light" in _pdf(film)


def test_allow_failed_missing_picture_omits_image_but_keeps_text(vault):
    film = _film(vault)
    dialogue = [{"speaker": "Bob", "line": "Still here", "gloss": "gloss"}]
    _write_script(film, [_scene(_panel("p1", "Narration stays.", dialogue))])
    _write_checks(film, {"p1": {"passed": True}})
    assert book_film(FILM, allow_failed=True)[1] is True
    data = _pdf(film)
    assert len(PAGE_RE.findall(data)) == 2
    assert b"/Subtype /Image" not in data
    assert b"Narration stays." in data and b"Bob: Still here" in data
    assert _manifest(film)["pages"][0]["picture"] == "films/001-walter-dad/book/pictures/p1.jpg"


def test_empty_scenes_pdf_has_one_title_page(vault):
    film = _film(vault)
    _write_script(film, [])
    assert book_film(FILM)[1] is True
    data = _pdf(film)
    assert len(PAGE_RE.findall(data)) == 1
    assert b"Test Film" in data and b"A logline." in data


def test_empty_dialogue_adds_no_dialogue_lines(vault):
    film = _film(vault)
    _write_script(film, [_scene(_panel("p1", "Narration", []))], title="Title", logline="Logline")
    _write_picture(film, "p1")
    _write_checks(film, {"p1": dict(PASSED)})
    assert book_film(FILM)[1] is True
    data = _pdf(film)
    assert b"Narration" in data
    assert b": " not in data


def test_long_han_text_wraps_inside_the_page():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont

    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    lines = _wrap("你" * 200, "STSong-Light", 11, 348)
    assert len(lines) > 1
    assert all(stringWidth(line, "STSong-Light", 11) <= 348 for line in lines)
    assert "".join(lines) == "你" * 200


import vdlc.book

DRAFT_LINE = "Sketch draft: pictures are the notebook sketches"


def _record_draw_text(monkeypatch):
    calls = []
    original = vdlc.book._draw_text

    def recording(c, text, x, y, font_size=11, *args, **kwargs):
        returned_y = original(c, text, x, y, font_size, *args, **kwargs)
        calls.append({"text": text, "x": x, "y": y, "font_size": font_size,
                      "leading": kwargs.get("leading", 14), "returned": returned_y})
        return returned_y

    monkeypatch.setattr(vdlc.book, "_draw_text", recording)
    return calls


SIMPLE_ILLUSTRATION = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
    '<circle cx="50" cy="50" r="40" fill="black"/></svg>'
)


def _record_caption_box(monkeypatch) -> list[dict]:
    records: list[dict] = []
    state: dict = {}
    canvas_cls = vdlc.book.canvas.Canvas
    original_rect = canvas_cls.rect
    original_fill = canvas_cls.setFillColorRGB
    original_stroke = canvas_cls.setStrokeColorRGB
    original_line_width = canvas_cls.setLineWidth

    def set_fill(self, r, g, b, *args, **kwargs):
        state["fill"] = (r, g, b)
        return original_fill(self, r, g, b, *args, **kwargs)

    def set_stroke(self, r, g, b, *args, **kwargs):
        state["stroke"] = (r, g, b)
        return original_stroke(self, r, g, b, *args, **kwargs)

    def set_line_width(self, width, *args, **kwargs):
        state["line_width"] = width
        return original_line_width(self, width, *args, **kwargs)

    def rect(self, x, y, width, height, stroke=1, fill=0):
        records.append({
            "x": x,
            "y": y,
            "width": width,
            "height": height,
            "fill": state.get("fill"),
            "stroke": state.get("stroke"),
            "line_width": state.get("line_width"),
            "stroke_arg": stroke,
            "fill_arg": fill,
        })
        return original_rect(self, x, y, width, height, stroke=stroke, fill=fill)

    monkeypatch.setattr(canvas_cls, "setFillColorRGB", set_fill)
    monkeypatch.setattr(canvas_cls, "setStrokeColorRGB", set_stroke)
    monkeypatch.setattr(canvas_cls, "setLineWidth", set_line_width)
    monkeypatch.setattr(canvas_cls, "rect", rect)
    return records


def _backend_rows(report):
    return [row for row in report.rows if row.item == "backend"]


def test_manifest_backend_sketch_and_draft_line(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    _write_checks(film, {pid: dict(PASSED, backend="sketch") for pid in ("p1", "p2")})
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "sketch")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    calls = _record_draw_text(monkeypatch)
    report, clean = book_film(FILM, force=True)
    assert clean is True
    assert _manifest(film)["backend"] == "sketch"
    rows = _backend_rows(report)
    assert len(rows) == 1 and rows[0].status == "warn" and rows[0].note == "sketch"
    draft = [call for call in calls if call["text"] == DRAFT_LINE]
    assert len(draft) == 1
    logline_call = next(call for call in calls if call["text"] == "A logline.")
    assert draft[0]["font_size"] == 11 and draft[0]["y"] == logline_call["returned"] - 12


def test_manifest_backend_mixed_and_draft_line(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    _write_checks(film, {"p1": dict(PASSED, backend="sketch"), "p2": dict(PASSED, backend="gemini")})
    calls = _record_draw_text(monkeypatch)
    report, clean = book_film(FILM, force=True)
    assert clean is True
    assert _manifest(film)["backend"] == "mixed"
    assert [row.note for row in _backend_rows(report)] == ["mixed"]
    draft = [call for call in calls if call["text"] == DRAFT_LINE]
    logline_call = next(call for call in calls if call["text"] == "A logline.")
    assert len(draft) == 1 and draft[0]["y"] == logline_call["returned"] - 12


def test_manifest_backend_missing_counts_as_gemini(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    calls = _record_draw_text(monkeypatch)
    report, clean = book_film(FILM, force=True)
    assert clean is True
    assert _manifest(film)["backend"] == "gemini"
    assert _backend_rows(report) == []
    assert not any(call["text"] == DRAFT_LINE for call in calls)


def test_book_bad_backend_main_exits_2(vault, capsys, monkeypatch):
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "wat")
    _valid_book(_film(vault))
    assert main(["book", FILM]) == 2
    out = capsys.readouterr().out
    assert "| fail |" in out and "input" in out and "VDLC_IMAGE_BACKEND" in out


def test_book_gemini_without_key_main_exits_2(vault, capsys, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "gemini")
    _valid_book(_film(vault))
    assert main(["book", FILM]) == 2
    assert "GEMINI_API_KEY" in capsys.readouterr().out


from vdlc.book import _manifest_backend


def _script_with(*panel_ids):
    return {"scenes": [{"scene": "1", "panels": [{"id": pid} for pid in panel_ids]}]}


def test_manifest_backend_existing_counts_as_gemini():
    assert _manifest_backend(_script_with("p1"), {"p1": {"backend": "existing"}}) == "gemini"


def test_manifest_backend_existing_and_sketch_is_mixed():
    checks = {"p1": {"backend": "existing"}, "p2": {"backend": "sketch"}}
    assert _manifest_backend(_script_with("p1", "p2"), checks) == "mixed"


def test_book_slug_normalises_title():
    assert book_slug("The Banking Job", "001-walter-dad") == "the-banking-job"
    assert book_slug("Café: Déjà Vu!", "001-walter-dad") == "cafe-deja-vu"


@pytest.mark.parametrize("title", ["", "!!!", "漢字"])
def test_book_slug_falls_back_for_empty_normalised_title(title):
    assert book_slug(title, "001-walter-dad") == "001-walter-dad"


def test_book_slug_cuts_to_60_without_edge_hyphens():
    slug = book_slug("A" * 30 + " " + "B" * 40, "fallback")
    assert len(slug) <= 60
    assert not slug.startswith("-")
    assert not slug.endswith("-")
    assert book_slug("x" * 61, "fallback") == "x" * 60


def _rows(report, item):
    return [row for row in report.rows if row.item == item]


def test_book_filename_and_manifest_pdf(vault):
    film = _film(vault)
    _valid_book(film)
    _write_script(film, [_scene(_panel("p1"), _panel("p2"))], title="The Banking Job")
    report, clean = book_film(FILM)
    assert clean is True
    assert (film / "book/the-banking-job.pdf").is_file()
    assert _manifest(film)["pdf"] == "the-banking-job.pdf"
    assert not (film / "book/book.pdf").exists()


def test_existing_named_pdf_skips(vault):
    film = _film(vault)
    _valid_book(film)
    book_film(FILM)
    pdf = film / "book/test-film.pdf"
    before = pdf.read_bytes()
    report, clean = book_film(FILM)
    assert clean is True
    assert pdf.read_bytes() == before
    rows = _rows(report, "exists")
    assert len(rows) == 1
    assert rows[0].status == "ok"
    assert rows[0].note == "test-film.pdf and book.json already exist"


def test_manifest_without_pdf_rebuilds(vault):
    film = _film(vault)
    _valid_book(film)
    book_film(FILM)
    manifest_path = film / "book/book.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    del data["pdf"]
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    report, clean = book_film(FILM)
    assert clean is True
    assert _rows(report, "exists") == []
    assert _manifest(film)["pdf"] == "test-film.pdf"


@pytest.mark.parametrize("state", ["missing", "malformed", "wrong"])
def test_missing_bad_or_wrong_manifest_rebuilds(vault, state):
    film = _film(vault)
    _valid_book(film)
    book_film(FILM)
    manifest_path = film / "book/book.json"
    if state == "missing":
        manifest_path.unlink()
    elif state == "malformed":
        manifest_path.write_text("{", encoding="utf-8")
    else:
        manifest_path.write_text(json.dumps({"pdf": "missing.pdf"}), encoding="utf-8")
    report, clean = book_film(FILM)
    assert clean is True
    assert _rows(report, "exists") == []
    assert _manifest(film)["pdf"] == "test-film.pdf"
    assert (film / "book/test-film.pdf").is_file()


def test_stale_pdfs_removed(vault):
    film = _film(vault)
    _valid_book(film)
    _write_script(film, [_scene(_panel("p1"), _panel("p2"))], title="New")
    book_dir = film / "book"
    (book_dir / "book.pdf").write_bytes(b"legacy")
    (book_dir / "old.pdf").write_bytes(b"old")
    (book_dir / "book.json").write_text(json.dumps({"pdf": "old.pdf"}), encoding="utf-8")
    report, clean = book_film(FILM)
    assert clean is True
    assert (book_dir / "new.pdf").is_file()
    assert not (book_dir / "old.pdf").exists()
    assert not (book_dir / "book.pdf").exists()


def test_unreadable_manifest_removes_legacy_book_pdf(vault):
    film = _film(vault)
    _valid_book(film)
    book_dir = film / "book"
    (book_dir / "book.pdf").write_bytes(b"legacy")
    (book_dir / "book.json").write_text("{not json", encoding="utf-8")
    report, clean = book_film(FILM)
    assert clean is True
    assert (book_dir / "test-film.pdf").is_file()
    assert not (book_dir / "book.pdf").exists()


def test_manifest_pdf_outside_book_folder_is_never_deleted(vault):
    film = _film(vault)
    _valid_book(film)
    outside = film / "keep.pdf"
    outside.write_bytes(b"keep")
    (film / "book/book.json").write_text(json.dumps({"pdf": "../keep.pdf"}), encoding="utf-8")
    report, clean = book_film(FILM)
    assert clean is True
    assert outside.read_bytes() == b"keep"
    assert (film / "book/test-film.pdf").is_file()


from vdlc.book import _font_for, _write_pdf


def test_title_page_draw_text_layout(vault, monkeypatch):
    film = _film(vault)
    calls = _record_draw_text(monkeypatch)
    title = "W" * 120
    logline = "W" * 80
    pdf_bytes, overflow = _write_pdf(title, logline, {"backend": "sketch", "pages": []}, film)
    assert pdf_bytes.startswith(b"%PDF")
    title_call, logline_call, draft_call = calls
    assert title_call["text"] == title and logline_call["text"] == logline and draft_call["text"] == DRAFT_LINE
    assert title_call["x"] == 36 and title_call["y"] == A5[1] - 120
    assert title_call["font_size"] == 24 and title_call["leading"] == 28
    assert len(_wrap(title, _font_for(title), 24, 348)) > 1
    assert len(_wrap(logline, _font_for(logline), 12, 348)) == 3
    assert logline_call["y"] == title_call["returned"] - 10
    assert draft_call["y"] == logline_call["returned"] - 12
    for call in (logline_call, draft_call):
        assert call["y"] not in (A5[1] - 150, A5[1] - 180)
    assert title_call["returned"] + 28 >= 36
    assert logline_call["returned"] + 15 >= 36
    assert draft_call["returned"] + 14 >= 36
    assert "title" not in overflow


def test_one_line_title_page_positions(vault, monkeypatch):
    film = _film(vault)
    calls = _record_draw_text(monkeypatch)
    _write_pdf("Title", "Logline", {"backend": "sketch", "pages": []}, film)
    assert [call["y"] for call in calls] == [A5[1] - 120, A5[1] - 158, A5[1] - 185]


def test_gemini_title_page_has_no_draft_line(vault, monkeypatch):
    film = _film(vault)
    calls = _record_draw_text(monkeypatch)
    _write_pdf("Title", "Logline", {"backend": "gemini", "pages": []}, film)
    assert not any(call["text"] == DRAFT_LINE for call in calls)


def test_write_pdf_returns_title_and_panel_overflow(vault, monkeypatch):
    film = _film(vault)
    monkeypatch.setattr(vdlc.book, "_draw_text", lambda *args, **kwargs: 0.0)
    manifest = {"backend": "gemini",
                "pages": [{"panel": "p1", "picture": "", "narration": "N", "dialogue": []}]}
    _, overflow = _write_pdf("Title", "Logline", manifest, film)
    assert overflow == ["title", "p1"]


def test_book_film_adds_layout_warnings(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    _, clean_without = book_film(FILM, force=True)
    monkeypatch.setattr(vdlc.book, "_write_pdf", lambda *args: (b"%PDF-1.4\n", ["title", "p1"]))
    report, clean = book_film(FILM, force=True)
    assert clean is clean_without is True
    layout = [row for row in report.rows if row.item.endswith("layout")]
    assert [(row.status, row.item, row.note) for row in layout] == [
        ("warn", "title page layout", "text runs past the bottom margin"),
        ("warn", "panel p1 layout", "text runs past the bottom margin"),
    ]


def _long_dialogue_script(film):
    panel = _panel("p1")
    panel["dialogue"] = [{"speaker": "Dad", "line": f"Line number {n} of a long talk",
                          "gloss": f"gloss {n}"} for n in range(60)]
    _write_script(film, [_scene(panel)])


def test_panel_overflow_warns_and_exits_0(vault, capsys):
    film = _film(vault)
    _valid_book(film, panels=("p1",))
    _long_dialogue_script(film)
    assert main(["book", str(film), "--force"]) == 0
    out = capsys.readouterr().out
    assert "panel p1 layout" in out and "text runs past the bottom margin" in out
    report, clean = book_film(FILM, force=True)
    assert clean is True
    rows = _rows(report, "panel p1 layout")
    assert len(rows) == 1 and rows[0].status == "warn"
    assert rows[0].note == "text runs past the bottom margin"


def test_short_panel_has_no_layout_warning(vault):
    film = _film(vault)
    _valid_book(film)
    report, clean = book_film(FILM)
    assert clean is True
    assert not any(row.item.endswith("layout") for row in report.rows)


VALID_ILLUSTRATION = (
    "<svg xmlns='http://www.w3.org/2000/svg' width='400' height='300'>"
    "<rect width='400' height='300' fill='#336699'/></svg>"
)


def _write_illustration(film: Path, panel_id: str, content: str | bytes = VALID_ILLUSTRATION) -> Path:
    path = film / "book" / "illustrations" / f"{panel_id}.svg"
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content, encoding="utf-8")
    return path


def test_requirements_lists_svglib():
    lines = (Path(__file__).resolve().parents[1] / "requirements.txt").read_text(encoding="utf-8").splitlines()
    assert "svglib>=2.6.0" in lines


def test_manifest_records_illustration_and_summary(vault):
    film = _film(vault)
    _valid_book(film, panels=("p1",))
    _write_illustration(film, "p1")
    report, _ = book_film(film)
    assert _manifest(film)["pages"][0]["illustration"] == "films/001-walter-dad/book/illustrations/p1.svg"
    rows = _rows(report, "illustrations")
    assert len(rows) == 1 and rows[0].status == "ok" and rows[0].note == "1 of 1 panels illustrated"
    assert _rows(report, "panel p1 illustration") == []


def test_manifest_illustration_null_without_svg(vault):
    film = _film(vault)
    _valid_book(film, panels=("p1",))
    report, _ = book_film(film)
    assert _manifest(film)["pages"][0]["illustration"] is None
    assert _rows(report, "panel p1 illustration") == []
    assert _rows(report, "illustrations") == []


@pytest.mark.parametrize("content", [
    b"<svg><not-closed",
    b"<svg xmlns='http://www.w3.org/2000/svg'><rect width='10' height='10'/></svg>",
    b"<svg xmlns='http://www.w3.org/2000/svg' width='400' height='300'>" + b" " * 1_000_000 + b"</svg>",
], ids=["malformed", "size-less", "over-1-mb"])
def test_unreadable_illustration_warns_and_keeps_book(vault, content):
    film = _film(vault)
    _valid_book(film, panels=("p1",))
    _write_illustration(film, "p1", content)
    report, _ = book_film(film)
    assert _manifest(film)["pages"][0]["illustration"] is None
    rows = _rows(report, "panel p1 illustration")
    assert len(rows) == 1
    assert rows[0].status == "warn" and rows[0].note == "unreadable SVG, page drawn without it"
    assert _rows(report, "illustrations") == []
    assert all(path.exists() for path in _outputs(film))


from reportlab.pdfgen import canvas as pdfcanvas

import vdlc.book as book_module


def _write_sized_picture(film: Path, panel_id: str, size: tuple[int, int] = (100, 80)) -> Path:
    path = film / "book" / "pictures" / f"{panel_id}.jpg"
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, (120, 90, 60)).save(path)
    return path


def _record_svg_draws(monkeypatch):
    calls = []
    monkeypatch.setattr(book_module.renderPDF, "draw", lambda d, c, x, y: calls.append((d, x, y)))
    return calls


def _record_texts(monkeypatch):
    texts = []
    original = book_module._draw_text

    def recording(c, text, x, y, font_size=11, *args, **kwargs):
        texts.append((text, x, y, font_size, kwargs.get("leading", 14)))
        return original(c, text, x, y, font_size, *args, **kwargs)

    monkeypatch.setattr(book_module, "_draw_text", recording)
    return texts


A5_WIDTH, A5_HEIGHT = A5
TEXT_WIDTH = A5_WIDTH - 2 * 36


def test_illustrated_page_draws_sketch_svg_and_caption(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film, panels=("p1",))
    _write_sized_picture(film, "p1", (100, 80))
    _write_illustration(film, "p1")
    draws = _record_svg_draws(monkeypatch)
    rects, fills = [], []
    original_rect = pdfcanvas.Canvas.rect
    original_fill = pdfcanvas.Canvas.setFillColorRGB

    def rect(self, x, y, width, height, stroke=1, fill=0):
        rects.append((x, y, width, height, stroke, fill))
        return original_rect(self, x, y, width, height, stroke=stroke, fill=fill)

    def set_fill(self, r, g, b, *args, **kwargs):
        fills.append((r, g, b))
        return original_fill(self, r, g, b, *args, **kwargs)

    monkeypatch.setattr(pdfcanvas.Canvas, "rect", rect)
    monkeypatch.setattr(pdfcanvas.Canvas, "setFillColorRGB", set_fill)
    texts = _record_texts(monkeypatch)
    report, clean = book_film(film)
    assert clean is True
    expected_s = min(TEXT_WIDTH / 300, 220 / 225)
    assert len(draws) == 1
    d, x, y = draws[0]
    assert d.width == pytest.approx(300 * expected_s)
    assert d.height == pytest.approx(225 * expected_s)
    assert x == pytest.approx((A5_WIDTH - d.width) / 2)
    assert y == pytest.approx(A5_HEIGHT - 36 - 140 - 10 - d.height)
    assert len(rects) == 1
    rx, ry, rw, rh, stroke, fill = rects[0]
    assert rx == 32 and ry == pytest.approx(A5_HEIGHT - 444)
    assert rw == pytest.approx(TEXT_WIDTH + 8) and rh == 26
    assert stroke == 1 and fill == 1
    assert (1, 1, 1) in fills and (0, 0, 0) in fills
    assert fills.index((1, 1, 1)) < fills.index((0, 0, 0))
    narration = [entry for entry in texts if entry[0] == "Narration."]
    assert len(narration) == 1
    _, nx, ny, size, leading = narration[0]
    assert nx == 36 and ny == pytest.approx(A5_HEIGHT - 434)
    assert size == 11 and leading == 14


def test_no_illustration_page_keeps_piece_one_layout(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film, panels=("p1",))
    _write_sized_picture(film, "p1", (100, 80))
    draws = _record_svg_draws(monkeypatch)
    texts = _record_texts(monkeypatch)
    book_film(film)
    assert draws == []
    assert _manifest(film)["pages"][0]["illustration"] is None
    narration = [entry for entry in texts if entry[0] == "Narration."]
    assert len(narration) == 1
    assert narration[0][2] == pytest.approx(A5_HEIGHT - 36 - _fit_size(100, 80, TEXT_WIDTH, 300)[1] - 18)


def test_small_illustration_scales_up_and_no_sketch_starts_at_top(vault, monkeypatch):
    film = _film(vault)
    _write_illustration(film, "p1", "<svg xmlns='http://www.w3.org/2000/svg' width='100' height='50'>"
                                    "<rect width='100' height='50' fill='#336699'/></svg>")
    manifest = {"backend": "sketch", "pages": [{
        "panel": "p1", "picture": "films/001-walter-dad/book/pictures/p1.jpg", "narration": "Narration.",
        "dialogue": [], "illustration": "films/001-walter-dad/book/illustrations/p1.svg"}]}
    draws = _record_svg_draws(monkeypatch)
    _write_pdf("Test Film", "A logline.", manifest, film)
    assert len(draws) == 1
    d, _, y = draws[0]
    assert d.width == pytest.approx(TEXT_WIDTH)
    assert d.height == pytest.approx(37.5 * TEXT_WIDTH / 75)
    assert y == pytest.approx(A5_HEIGHT - 36 - d.height)


def test_unreadable_illustration_never_calls_renderpdf(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film, panels=("p1",))
    _write_illustration(film, "p1", b"<svg><not-closed")
    draws = _record_svg_draws(monkeypatch)
    book_film(film)
    assert draws == []
    assert _manifest(film)["pages"][0]["illustration"] is None


def test_force_rebuilds_to_include_new_illustration(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film, panels=("p1",))
    book_film(film)
    pdf_before = _outputs(film)[0].read_bytes()
    json_before = _outputs(film)[1].read_bytes()
    _write_illustration(film, "p1")
    draws = _record_svg_draws(monkeypatch)
    report, clean = book_film(film)
    assert clean is True
    exists = _rows(report, "exists")
    assert len(exists) == 1 and exists[0].status == "ok"
    assert _manifest(film)["pages"][0]["illustration"] is None
    assert _outputs(film)[0].read_bytes() == pdf_before
    assert _outputs(film)[1].read_bytes() == json_before
    report_force, clean = book_film(film, force=True)
    assert clean is True
    assert _manifest(film)["pages"][0]["illustration"] == "films/001-walter-dad/book/illustrations/p1.svg"
    assert _rows(report_force, "illustrations")[0].note == "1 of 1 panels illustrated"
    assert len(draws) == 1


def test_illustrated_page_first_dialogue_is_18_pt_below_caption_box(vault, monkeypatch):
    film = _film(vault)
    dialogue = [
        {"speaker": "Dad", "line": "Hi", "gloss": ""},
        {"speaker": "Mia", "line": "Yo", "gloss": "hello"},
    ]
    _write_script(film, [_scene(_panel("p1", "Narration.", dialogue))])
    _write_picture(film, "p1")
    _write_checks(film, {"p1": dict(PASSED)})
    _write_illustration(film, "p1", SIMPLE_ILLUSTRATION)
    calls = _record_draw_text(monkeypatch)
    boxes = _record_caption_box(monkeypatch)
    assert book_film(FILM, force=True)[1] is True
    narration = next(call for call in calls if call["text"] == "Narration.")
    first = next(call for call in calls if call["text"] == "Dad: Hi")
    second = next(call for call in calls if call["text"] == "Mia: Yo")
    gloss = next(call for call in calls if call["text"] == "hello")
    expected_box_h = len(_wrap("Narration.", "Helvetica", 11, A5[0] - 72)) * 14 + 12
    box = next(box for box in boxes if box["height"] == pytest.approx(expected_box_h))
    assert box["x"] == pytest.approx(36 - 4)
    assert box["width"] == pytest.approx(A5[0] - 2 * 36 + 8)
    assert box["height"] == pytest.approx(expected_box_h)
    assert box["fill_arg"] == 1 and box["stroke_arg"] == 1
    assert box["fill"] == (1, 1, 1)
    assert box["stroke"] == (0, 0, 0)
    assert box["line_width"] == pytest.approx(0.75)
    assert narration["y"] == pytest.approx(box["y"] + box["height"] - 16)
    assert narration["leading"] == 14
    assert first["y"] == pytest.approx(box["y"] - 18)
    assert first["leading"] == 14
    assert second["y"] == pytest.approx(first["returned"])
    assert second["leading"] == 14
    assert gloss["y"] == pytest.approx(second["returned"])
    assert gloss["leading"] == 13


def test_unillustrated_page_keeps_dialogue_offset_after_narration(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film, panels=("p1",))
    calls = _record_draw_text(monkeypatch)
    boxes = _record_caption_box(monkeypatch)
    assert book_film(FILM, force=True)[1] is True
    narration = next(call for call in calls if call["text"] == "Narration.")
    dialogue = next(call for call in calls if call["text"] == "Dad: Hi")
    assert boxes == []
    assert dialogue["y"] == pytest.approx(narration["returned"] - 4)


def test_illustrated_page_with_empty_dialogue_draws_no_dialogue_lines(vault, monkeypatch):
    film = _film(vault)
    _write_script(film, [_scene(_panel("p1", "Narration.", []))])
    _write_picture(film, "p1")
    _write_checks(film, {"p1": dict(PASSED)})
    _write_illustration(film, "p1", SIMPLE_ILLUSTRATION)
    calls = _record_draw_text(monkeypatch)
    assert book_film(FILM, force=True)[1] is True
    assert _manifest(film)["pages"][0]["illustration"] is not None
    assert not any(": " in call["text"] for call in calls)


@pytest.mark.parametrize("content", [None, "not an svg"])
def test_missing_or_unreadable_illustration_leaves_manifest_illustration_none(vault, content):
    film = _film(vault)
    _valid_book(film, panels=("p1",))
    if content is not None:
        _write_illustration(film, "p1", content)
    assert book_film(FILM, force=True)[1] is True
    assert _manifest(film)["pages"][0]["illustration"] is None


from io import BytesIO

from vdlc.book import _draw_text


def _layout_rows(report):
    return [row for row in report.rows if row.status == "warn" and row.item.endswith(" layout")]


def _illustrated_chinese_dialogue_book(film, gloss="Hello."):
    _valid_book(film, panels=("p1",))
    _write_script(film, [_scene(_panel("p1", narration="Narration.",
                                       dialogue=[{"speaker": "Dad", "line": "你好", "gloss": gloss}]))])
    _write_picture(film, "p1")
    _write_illustration(film, "p1", SIMPLE_ILLUSTRATION)


def test_draw_text_appends_one_box_per_drawn_line():
    boxes = []
    c = pdfcanvas.Canvas(BytesIO())
    _draw_text(c, "word " * 30, 36, 500, max_width=80, boxes=boxes, label="narration")
    # The trailing space wraps to a final empty line, which draws nothing and so has no box.
    assert len(boxes) == len([line for line in _wrap("word " * 30, "Helvetica", 11, 80) if line])
    assert all(box.kind == "text" and box.label == "narration" for box in boxes)


def test_write_pdf_records_all_box_kinds(vault, monkeypatch):
    film = _film(vault)
    _illustrated_chinese_dialogue_book(film)
    captured = []

    def fake_layout(boxes):
        captured.extend(boxes)
        return []

    monkeypatch.setattr(vdlc.book, "layout_problems", fake_layout)
    report, ok = book_film(film, force=True)
    assert ok is True
    assert {"text", "picture", "illustration", "caption"} <= {box.kind for box in captured}


def test_book_film_has_no_layout_warnings_for_fixture(vault):
    film = _film(vault)
    _valid_book(film, panels=("p1",))
    _write_picture(film, "p1")
    report, ok = book_film(film, force=True)
    assert ok is True
    assert _layout_rows(report) == []


def test_book_film_no_panels_has_no_layout_warnings(vault):
    film = _film(vault)
    _write_script(film, [], title="Empty", logline="A logline.")
    _write_checks(film, {})
    report, ok = book_film(film, force=True)
    assert ok is True
    assert _layout_rows(report) == []


def test_book_film_illustrated_chinese_dialogue_and_gloss_has_no_layout_warnings(vault):
    film = _film(vault)
    _illustrated_chinese_dialogue_book(film)
    report, ok = book_film(film, force=True)
    assert ok is True
    assert _layout_rows(report) == []


def test_book_film_three_line_title_has_no_layout_warnings(vault):
    film = _film(vault)
    _valid_book(film, panels=("p1",))
    long_title = "A Very Long Title That Wraps Across Three Lines In The Book Stage Layout"
    assert len(_wrap(long_title, "Helvetica", 24, A5[0] - 2 * 36)) == 3
    _write_script(film, [_scene(_panel("p1"))], title=long_title)
    _write_picture(film, "p1")
    report, ok = book_film(film, force=True)
    assert ok is True
    assert _layout_rows(report) == []


def test_book_film_caption_dialogue_gap_8_reports_dialogue_border(vault, monkeypatch):
    film = _film(vault)
    _illustrated_chinese_dialogue_book(film, gloss="")
    monkeypatch.setattr(vdlc.book, "CAPTION_DIALOGUE_GAP", 8)
    report, ok = book_film(film, force=True)
    assert ok is True
    assert not any(row.status == "fail" for row in report.rows)
    pdf_path, manifest_path = _outputs(film)
    assert pdf_path.is_file() and manifest_path.is_file()
    assert ("warn", "panel p1 layout", "dialogue crosses the caption box border") in [
        (row.status, row.item, row.note) for row in report.rows
    ]


def _flagged_book(film: Path) -> None:
    _valid_book(film, panels=("p1", "p2"))
    _write_script(film, [_scene(_panel("p1", narration="Title card: Everyone has a dream."), _panel("p2"))])


def test_book_film_warns_about_planning_notes(vault):
    film = _film(vault)
    _flagged_book(film)
    report, ok = book_film(FILM, force=True)
    assert ok is True, report.markdown()
    rows = [(r.status, r.item, r.note) for r in report.rows]
    assert ("warn", "panel p1 narration", "planning note: title card") in rows
    assert not any(item == "panel p2 narration" for _status, item, _note in rows)
    pdf_path, json_path = _outputs(film)
    assert pdf_path.is_file() and json_path.is_file()


def test_book_film_narration_warnings_follow_layout_warnings(vault, monkeypatch):
    film = _film(vault)
    _flagged_book(film)
    monkeypatch.setattr(vdlc.book, "_write_pdf", lambda *args: (b"%PDF-1.4\n", ["title", "p1"]))
    report, ok = book_film(FILM, force=True)
    assert ok is True, report.markdown()
    rows = [(r.status, r.item, r.note) for r in report.rows]
    narration = rows.index(("warn", "panel p1 narration", "planning note: title card"))
    overflow = [i for i, row in enumerate(rows) if row[2] == "text runs past the bottom margin"]
    assert overflow and narration > max(overflow)


KIT_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="120" viewBox="0 0 100 120">'
           '<rect x="0" y="0" width="100" height="120" fill="#fff"/><circle cx="50" cy="40" r="25" fill="#e8c39e"/>'
           '<rect x="25" y="65" width="50" height="50" fill="#5a7"/></svg>')


def _write_kit(vault, card_id: str, text: str = KIT_SVG) -> Path:
    path = vault / "cards/kit" / f"{card_id}.svg"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _select(monkeypatch, characters, props=()):
    monkeypatch.setattr(vdlc.book, "selected_ids", lambda script: (list(characters), list(props)))


def test_cast_manifest_lists_selected_cards(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    _select(monkeypatch, ["dad-v2"], ["bag-chevron"])
    assert book_film(FILM, force=True)[1] is True
    assert _manifest(film)["cast"] == [{"card": "dad-v2", "kit": None}, {"card": "bag-chevron", "kit": None}]


def test_cast_manifest_uses_kit_path_when_file_exists(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    _write_kit(vault, "dad-v2")
    _select(monkeypatch, ["dad-v2"])
    book_film(FILM, force=True)
    assert _manifest(film)["cast"] == [{"card": "dad-v2", "kit": "cards/kit/dad-v2.svg"}]


def test_cast_manifest_from_script_cards(vault):
    film = _film(vault)
    _valid_book(film)
    p1 = _panel("p1")
    p1["characters"] = ["dad-v2"]
    p1["props"] = [{"id": "bag-chevron", "form": "shoulder"}]
    _write_script(film, [_scene(p1, _panel("p2"))])
    book_film(FILM, force=True)
    assert [entry["card"] for entry in _manifest(film)["cast"]] == ["dad-v2", "bag-chevron"]


def test_cast_report_missing_and_bad_kits(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    _write_kit(vault, "dad-v2", '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><foo/></svg>')
    _select(monkeypatch, ["dad-v2"], ["bag-chevron"])
    report, ok = book_film(FILM, force=True)
    assert ok is True
    cast = _rows(report, "cast")
    assert (cast[0].status, cast[0].note) == ("ok", "1 of 2 cards have a kit; missing: bag-chevron")
    assert [(row.status, row.note) for row in _rows(report, "card dad-v2 kit")] == [("warn", "element foo not allowed")]


def test_cast_report_zero_selected_cards(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    _select(monkeypatch, [])
    report, _ = book_film(FILM, force=True)
    assert _rows(report, "cast")[0].note == "0 of 0 cards have a kit"



BAD_KIT = '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><foo/></svg>'


def test_cast_page_after_title_page(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    _write_kit(vault, "dad-v2")
    _select(monkeypatch, ["dad-v2"])
    report, ok = book_film(FILM, force=True)
    assert ok is True
    pdf = _pdf(film)
    assert len(PAGE_RE.findall(pdf)) == 4
    assert b"(Cast)" in pdf
    # The label is the card's front-matter name.
    assert b"(Dad)" in pdf
    assert pdf.index(b"(Cast)") < pdf.index(b"(Narration.)")
    assert not [row for row in report.rows if row.item == "cast page layout"]


def test_cast_page_absent_without_kits(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    _select(monkeypatch, ["dad-v2"])
    book_film(FILM, force=True)
    pdf = _pdf(film)
    assert len(PAGE_RE.findall(pdf)) == 3
    assert b"(Cast)" not in pdf


def test_cast_page_filters_bad_kits(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    _write_kit(vault, "dad-v2")
    _write_kit(vault, "bag-chevron", BAD_KIT)
    _select(monkeypatch, ["dad-v2"], ["bag-chevron"])
    report, _ = book_film(FILM, force=True)
    pdf = _pdf(film)
    assert len(PAGE_RE.findall(pdf)) == 4
    assert b"(Dad)" in pdf
    # A card with no name is labelled by its id, so the bad kit's card would show as bag-chevron.
    assert b"(bag-chevron)" not in pdf
    assert [row.note for row in _rows(report, "card bag-chevron kit")] == ["element foo not allowed"]


def test_cast_page_label_falls_back_to_card_id(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    _write_kit(vault, "bag-chevron")
    _select(monkeypatch, [], ["bag-chevron"])
    book_film(FILM, force=True)
    assert b"(bag-chevron)" in _pdf(film)


def test_cast_pages_shift_panel_page_numbers(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    _select(monkeypatch, ["dad-v2"])
    book_film(FILM, force=True)
    before = {page["panel"]: page["page"] for page in _manifest(film)["pages"]}
    _write_kit(vault, "dad-v2")
    book_film(FILM, force=True)
    after = {page["panel"]: page["page"] for page in _manifest(film)["pages"]}
    assert before == {"p1": 2, "p2": 3}
    assert after == {panel: number + 1 for panel, number in before.items()}


def test_cast_page_holds_six_kits(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    ids = [f"extra-{n}" for n in range(7)]
    for card_id in ids:
        _write_kit(vault, card_id)
    _select(monkeypatch, ids)
    report, _ = book_film(FILM, force=True)
    pdf = _pdf(film)
    # Title, two Cast pages (six kits, then one), then the two panels.
    assert len(PAGE_RE.findall(pdf)) == 5
    assert pdf.count(b"(Cast)") == 2
    assert [page["page"] for page in _manifest(film)["pages"]] == [4, 5]
    assert not [row for row in report.rows if row.item == "cast page layout"]


def test_cast_page_layout_problem_uses_cast_item(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    _write_kit(vault, "dad-v2")
    _select(monkeypatch, ["dad-v2"])
    seen = []

    def fake_layout(boxes):
        seen.append([(box.kind, box.label) for box in boxes])
        return ["words overlap"] if any(box.label == "cast heading" for box in boxes) else []

    monkeypatch.setattr(vdlc.book, "layout_problems", fake_layout)
    report, _ = book_film(FILM, force=True)
    assert [(row.status, row.note) for row in _rows(report, "cast page layout")] == [("warn", "words overlap")]
    assert not _rows(report, "panel cast layout")
    cast_boxes = seen[1]
    assert ("picture", "kit") in cast_boxes
    assert ("text", "cast name") in cast_boxes


def test_cast_page_overflow_uses_cast_item(vault, monkeypatch):
    film = _film(vault)
    _valid_book(film)
    monkeypatch.setattr(vdlc.book, "_write_pdf", lambda *args: (b"%PDF-1.4\n", ["cast"]))
    report, _ = book_film(FILM, force=True)
    assert [row.note for row in _rows(report, "cast page layout")] == ["text runs past the bottom margin"]
    assert not _rows(report, "panel cast layout")
