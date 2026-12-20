import io
import json

from PIL import Image

import vdlc.refs
from vdlc.__main__ import build_parser, main

FILM = "films/001-walter-dad"
PASS = {"matches_card": True, "no_text_artifacts": True, "one_person": True, "reason": ""}
FAIL = {"matches_card": False, "no_text_artifacts": True, "one_person": True, "reason": "bad"}


def _jpeg(size=(300, 200)):
    buffer = io.BytesIO()
    Image.new("RGB", size, (120, 90, 60)).save(buffer, format="JPEG")
    return buffer.getvalue()


def _write_script(vault):
    panel = {"id": "1-p1", "narration": "n", "dialogue": [], "shot": "s",
             "characters": ["dad-v2"], "props": [{"id": "bag-chevron", "form": "Computer bag"}]}
    data = {"film": "001-walter-dad", "title": "T", "logline": "L",
            "scenes": [{"scene": "1", "title": "t", "layer": "reality", "panels": [panel]}]}
    path = vault / FILM / "book/script.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def _fake_models(monkeypatch, reply):
    monkeypatch.setattr(vdlc.refs, "generate", lambda *args, **kwargs: _jpeg())
    monkeypatch.setattr(vdlc.refs, "chat", lambda *args, **kwargs: dict(reply))


def test_build_parser_accepts_refs_and_force():
    args = build_parser().parse_args(["refs", FILM, "--force"])
    assert args.command == "refs"
    assert args.film == FILM
    assert args.force is True


def test_main_refs_returns_0_and_appends_report_to_summary(vault, tmp_path, monkeypatch):
    _write_script(vault)
    _fake_models(monkeypatch, PASS)
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert main(["refs", FILM]) == 0
    assert (vault / "cards/refs/dad-v2.jpg").exists()
    text = summary.read_text(encoding="utf-8")
    assert "VDLC refs" in text
    assert "generated" in text


def test_main_refs_missing_script_returns_2(vault, monkeypatch):
    (vault / FILM / "book/script.json").unlink(missing_ok=True)
    _fake_models(monkeypatch, PASS)
    assert main(["refs", FILM]) == 2
    assert not (vault / "cards/refs").exists()


def test_main_refs_vision_failure_returns_1(vault, monkeypatch):
    _write_script(vault)
    _fake_models(monkeypatch, FAIL)
    assert main(["refs", FILM]) == 1
    assert not (vault / "cards/refs/dad-v2.jpg").exists()
    assert not (vault / "cards/refs/bag-chevron.jpg").exists()
