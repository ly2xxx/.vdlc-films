import json
from pathlib import Path

import pytest
from PIL import Image

from vdlc.__main__ import main
from vdlc.book import book_film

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
    return film / "book" / "book.pdf", film / "book" / "book.json"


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
    assert set(manifest) == {"film", "title", "logline", "pages"}
    assert manifest["film"] == "001-walter-dad"
    assert manifest["title"] == "Test Film" and manifest["logline"] == "A logline."
    pages = manifest["pages"]
    assert len(pages) == 2
    first = pages[0]
    assert set(first) == {"page", "panel", "scene", "layer", "picture", "narration", "dialogue", "shot", "check"}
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
    pdf, manifest = _outputs(film)
    pdf.parent.mkdir(parents=True, exist_ok=True)
    pdf.write_bytes(b"sentinel pdf")
    manifest.write_bytes(b"sentinel json")
    (film / "book/script.json").unlink(missing_ok=True)
    report, clean = book_film(FILM)
    assert clean is True
    assert "exists" in report.markdown()
    assert pdf.read_bytes() == b"sentinel pdf"
    assert manifest.read_bytes() == b"sentinel json"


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
    pdf.write_bytes(b"sentinel pdf")
    manifest.write_bytes(b"sentinel json")
    report, clean = book_film(FILM, force=True)
    assert clean is True
    assert pdf.read_bytes() != b"sentinel pdf"
    assert manifest.read_bytes() != b"sentinel json"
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
