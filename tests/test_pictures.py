import io
import json

import pytest
from PIL import Image

import vdlc.pictures
from vdlc.__main__ import main
from vdlc.pictures import pictures_film

FILM = "films/001-walter-dad"
PASS = {"face": 8, "prop": 8, "style": 8, "story": 8, "issues": []}


def _jpeg(color=(120, 90, 60), size=(90, 160)):
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format="JPEG")
    return buffer.getvalue()


def _panel(pid, shot="Dad at the table", characters=(), props=()):
    return {"id": pid, "narration": "n", "dialogue": [], "shot": shot,
            "characters": list(characters), "props": [dict(p) for p in props]}


def _write_script(vault, *scenes):
    data = {"film": "001-walter-dad", "title": "T", "logline": "L", "scenes": [
        {"scene": sid, "title": "t", "layer": "reality", "panels": panels} for sid, panels in scenes
    ]}
    path = vault / FILM / "book/script.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


class FakeGenerate:
    def __init__(self, raw=None, error=None):
        self.calls = []
        self.raw = raw if raw is not None else _jpeg()
        self.error = error

    @property
    def call_count(self):
        return len(self.calls)

    def __call__(self, prompt, refs, aspect, size, post_json=None):
        self.calls.append({"prompt": prompt, "refs": list(refs), "aspect": aspect,
                           "size": size, "post_json": post_json})
        if self.error is not None:
            raise self.error
        return self.raw


class FakeChat:
    def __init__(self, *replies, error=None):
        self.calls = []
        self.replies = list(replies) or [PASS]
        self.error = error

    @property
    def call_count(self):
        return len(self.calls)

    def __call__(self, prompt, model, images=(), as_json=True, post_json=None):
        self.calls.append({"prompt": prompt, "model": model, "images": list(images),
                           "post_json": post_json})
        if self.error is not None:
            raise self.error
        reply = self.replies[min(len(self.calls), len(self.replies)) - 1]
        return dict(reply)


def _fakes(monkeypatch, gen=None, chat=None):
    gen = gen or FakeGenerate()
    chat = chat or FakeChat()
    monkeypatch.setattr(vdlc.pictures, "generate", gen)
    monkeypatch.setattr(vdlc.pictures, "chat", chat)
    return gen, chat


def _pictures(vault):
    return vault / FILM / "book/pictures"


def _checks(vault):
    return json.loads((vault / FILM / "book/checks.json").read_text(encoding="utf-8"))


def test_pictures_writes_one_jpeg_per_panel(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1"), _panel("p2")]))
    gen, _ = _fakes(monkeypatch)
    assert main(["pictures", FILM]) == 0
    for pid in ("p1", "p2"):
        path = _pictures(vault) / f"{pid}.jpg"
        assert path.exists()
        with Image.open(path) as image:
            assert image.mode == "RGB"
    assert gen.call_count == 2
    assert set(_checks(vault)) == {"p1", "p2"}


def test_pictures_reuses_existing_and_honours_force_and_panel(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1"), _panel("p2")]))
    _pictures(vault).mkdir(parents=True)
    (_pictures(vault) / "p1.jpg").write_bytes(_jpeg())

    gen, _ = _fakes(monkeypatch)
    pictures_film(FILM)
    assert gen.call_count == 1
    assert "Dad at the table" in gen.calls[0]["prompt"]
    assert (_pictures(vault) / "p2.jpg").exists()

    gen, _ = _fakes(monkeypatch)
    pictures_film(FILM, force=True)
    assert gen.call_count == 2

    gen, _ = _fakes(monkeypatch)
    (_pictures(vault) / "p2.jpg").write_bytes(_jpeg((1, 2, 3)))
    before = (_pictures(vault) / "p2.jpg").read_bytes()
    pictures_film(FILM, panel="p1")
    assert gen.call_count == 1
    assert (_pictures(vault) / "p2.jpg").read_bytes() == before


def test_pictures_passes_image_post_json(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1")]))
    gen, _ = _fakes(monkeypatch)
    sentinel = object()
    pictures_film(FILM, image_post_json=sentinel)
    assert gen.calls[0]["post_json"] is sentinel


def test_pictures_panel_unknown_exits_2(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1")]))
    gen, chat = _fakes(monkeypatch)
    assert main(["pictures", FILM, "--panel", "missing"]) == 2
    assert gen.call_count == 0
    assert chat.call_count == 0


def _set_sheet(vault, card_rel, key, card_id, color=(10, 20, 30)):
    from vdlc.refs import set_ref_value

    sheet = vault / "cards/refs" / f"{card_id}.jpg"
    sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.write_bytes(_jpeg(color, (300, 200)))
    set_ref_value(vault / card_rel, key, f"cards/refs/{card_id}.jpg")
    return sheet


def _with_sheets(vault):
    dad = _set_sheet(vault, "cards/characters/dad-v2.md", "face_refs", "dad-v2")
    bag = _set_sheet(vault, "cards/props/bag-chevron.md", "refs", "bag-chevron", (200, 0, 0))
    return dad, bag


def test_image_prompt_contains_shot_cards_style_layer_negative_terms_and_aspect(vault, monkeypatch):
    from vdlc.refs import prop_forms
    from vdlc.vault import load_film

    _with_sheets(vault)
    film = load_film(FILM)
    dad, bag, style = film.cards["dad-v2"], film.cards["bag-chevron"], film.cards["2p5d-ink"]
    form = prop_forms(bag)[0]
    row = next(line.strip() for line in bag.path.read_text(encoding="utf-8").splitlines()
               if line.strip().startswith(f"| {form} |"))
    scene = next(s for s in film.scenes if s.scene == "1")
    _write_script(vault, ("1", [_panel("p1", "Dad sets the bag down", ["dad-v2"],
                                       [{"id": "bag-chevron", "form": form}])]))
    gen, _ = _fakes(monkeypatch)
    pictures_film(FILM)
    call = gen.calls[0]
    for text in ("Dad sets the bag down", dad.prompt_text, row, style.prompt_text, scene.layer,
                 style.aspect, ", ".join(style.negative_terms)):
        assert text in call["prompt"]
    assert call["aspect"] == style.aspect
    assert call["size"] == "1K"


def test_reference_images_include_sheets_and_previous_panel(vault, monkeypatch):
    dad_sheet, bag_sheet = _with_sheets(vault)
    _write_script(vault, ("1", [
        _panel("p1"),
        _panel("p2"),
        _panel("p3", characters=["dad-v2"], props=[{"id": "bag-chevron", "form": "Computer bag"}]),
    ]), ("2A", [_panel("q1")]))
    gen, _ = _fakes(monkeypatch)
    pictures_film(FILM)
    refs = [[(path.resolve(), kind) for path, kind in call["refs"]] for call in gen.calls]
    pictures = _pictures(vault).resolve()
    dad_sheet, bag_sheet = dad_sheet.resolve(), bag_sheet.resolve()
    assert refs[0] == []
    assert refs[1] == [(pictures / "p1.jpg", "image")]
    assert (dad_sheet, "character") in refs[2]
    assert (bag_sheet, "object") in refs[2]
    assert (pictures / "p2.jpg", "image") in refs[2]
    assert refs[3] == []


def test_missing_sheet_exits_2_without_model_calls(vault, monkeypatch):
    card = vault / "cards/characters/dad-v2.md"
    lines = card.read_text(encoding="utf-8").splitlines(keepends=True)
    index = next(i for i, line in enumerate(lines) if line.startswith("face_refs:"))
    lines[index] = "face_refs: []\n"
    card.write_text("".join(lines), encoding="utf-8")
    _write_script(vault, ("1", [_panel("p1", characters=["dad-v2"])]))
    gen, chat = _fakes(monkeypatch)
    assert main(["pictures", FILM]) == 2
    assert gen.call_count == 0 and chat.call_count == 0
    assert not _pictures(vault).exists()


def test_unknown_card_or_style_exits_2_without_model_calls(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1", characters=["missing"])]))
    gen, chat = _fakes(monkeypatch)
    assert main(["pictures", FILM]) == 2
    assert gen.call_count == 0 and chat.call_count == 0

    scene = vault / FILM / "scenes/s1-dinner.md"
    scene.write_text(scene.read_text(encoding="utf-8").replace("[[2p5d-ink]]", "[[missing-style]]", 1),
                     encoding="utf-8")
    _write_script(vault, ("1", [_panel("p1")]))
    gen, chat = _fakes(monkeypatch)
    assert main(["pictures", FILM]) == 2
    assert gen.call_count == 0 and chat.call_count == 0


FAIL_FACE = {"face": 6, "prop": 8, "style": 8, "story": 8, "issues": ["face drift"]}


def test_vision_pass_first_time_writes_checks_and_exit_0(vault, monkeypatch, capsys):
    _write_script(vault, ("1", [_panel("p1")]))
    reply = {"face": 8, "prop": 9, "style": 7, "story": 10, "issues": []}
    gen, chat = _fakes(monkeypatch, chat=FakeChat(reply))
    assert main(["pictures", FILM]) == 0
    assert gen.call_count == 1
    assert _checks(vault) == {"p1": {"scores": {"face": 8, "prop": 9, "style": 7, "story": 10},
                                     "issues": [], "attempts": 1, "passed": True,
                                     "backend": "gemini"}}
    assert "panel p1" in capsys.readouterr().out
    assert chat.calls[0]["images"]


def test_fail_then_pass_redraws_with_issues(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1")]))
    gen, _ = _fakes(monkeypatch, chat=FakeChat(FAIL_FACE, PASS))
    assert main(["pictures", FILM]) == 0
    assert gen.call_count == 2
    assert "face drift" not in gen.calls[0]["prompt"]
    assert "face drift" in gen.calls[1]["prompt"]
    entry = _checks(vault)["p1"]
    assert entry["attempts"] == 2 and entry["passed"] is True


def test_three_failures_exit_1(vault, monkeypatch, capsys):
    _write_script(vault, ("1", [_panel("p1")]))
    gen, _ = _fakes(monkeypatch, chat=FakeChat(FAIL_FACE))
    assert main(["pictures", FILM]) == 1
    assert gen.call_count == 3
    entry = _checks(vault)["p1"]
    assert entry["attempts"] == 3 and entry["passed"] is False
    assert entry["issues"] == ["face drift"]
    out = capsys.readouterr().out
    assert "panel p1" in out and "face drift" in out


def test_existing_picture_fails_then_redrawn(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1")]))
    _pictures(vault).mkdir(parents=True)
    target = _pictures(vault) / "p1.jpg"
    target.write_bytes(_jpeg((0, 0, 0)))
    before = target.read_bytes()
    gen, chat = _fakes(monkeypatch, gen=FakeGenerate(_jpeg((250, 250, 250))), chat=FakeChat(FAIL_FACE, PASS))
    assert main(["pictures", FILM]) == 0
    assert gen.call_count == 1
    assert chat.call_count == 2
    assert _checks(vault)["p1"]["attempts"] == 2
    assert target.read_bytes() != before


def test_vision_post_json_is_passed_to_chat(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1")]))
    _, chat = _fakes(monkeypatch)
    sentinel = object()
    pictures_film(FILM, vision_post_json=sentinel)
    assert chat.calls[0]["post_json"] is sentinel


def test_report_appends_to_github_step_summary(vault, monkeypatch, tmp_path):
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    _write_script(vault, ("1", [_panel("p1")]))
    _fakes(monkeypatch)
    assert main(["pictures", FILM]) == 0
    assert "panel p1" in summary.read_text(encoding="utf-8")


def test_generate_exception_is_failed_attempt_and_report_emitted(vault, monkeypatch, capsys):
    _write_script(vault, ("1", [_panel("p1")]))
    gen, chat = _fakes(monkeypatch, gen=FakeGenerate(error=ValueError("no image")))
    assert main(["pictures", FILM]) == 1
    assert chat.call_count == 0
    assert gen.call_count == 3
    entry = _checks(vault)["p1"]
    assert entry["attempts"] == 3 and entry["scores"] == {} and entry["passed"] is False
    assert any("no image" in issue for issue in entry["issues"])
    assert "panel p1" in capsys.readouterr().out


def test_chat_exception_is_failed_attempt(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1")]))
    gen, _ = _fakes(monkeypatch, chat=FakeChat(error=ValueError("bad json")))
    assert main(["pictures", FILM]) == 1
    assert gen.call_count == 3
    entry = _checks(vault)["p1"]
    assert entry["scores"] == {} and entry["attempts"] == 3 and entry["passed"] is False
    assert any("bad json" in issue for issue in entry["issues"])


def test_max_images_stops_before_exceeding(vault, monkeypatch):
    monkeypatch.setenv("VDLC_MAX_IMAGES", "1")
    _write_script(vault, ("1", [_panel("p1"), _panel("p2")]))
    gen, _ = _fakes(monkeypatch)
    assert main(["pictures", FILM]) == 1
    assert gen.call_count == 1
    checks = _checks(vault)
    assert checks["p1"]["passed"] is True
    assert checks["p2"]["attempts"] == 0 and checks["p2"]["passed"] is False
    assert any("VDLC_MAX_IMAGES=1" in issue for issue in checks["p2"]["issues"])


@pytest.mark.parametrize("value", ["x", "-1"])
def test_invalid_max_images_exits_2_without_model_calls(vault, monkeypatch, value):
    monkeypatch.setenv("VDLC_MAX_IMAGES", value)
    _write_script(vault, ("1", [_panel("p1")]))
    gen, chat = _fakes(monkeypatch)
    assert main(["pictures", FILM]) == 2
    assert gen.call_count == 0 and chat.call_count == 0


def test_blocked_term_exits_1_without_model_calls(vault, monkeypatch, capsys):
    _write_script(vault, ("1", [_panel("p1", shot="Walter Mitty walks in")]))
    gen, chat = _fakes(monkeypatch)
    assert main(["pictures", FILM]) == 1
    assert gen.call_count == 0 and chat.call_count == 0
    assert _checks(vault)["p1"]["passed"] is False
    assert "Walter Mitty" in capsys.readouterr().out


def test_blocked_term_in_redraw_issues_stops_remaining_panels(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1"), _panel("p2")]))
    reply = {"face": 2, "prop": 8, "style": 8, "story": 8, "issues": ["looks like Ben Stiller"]}
    gen, chat = _fakes(monkeypatch, chat=FakeChat(reply))
    assert main(["pictures", FILM]) == 1
    assert gen.call_count == 1 and chat.call_count == 1
    checks = _checks(vault)
    assert checks["p1"]["passed"] is False
    assert checks["p2"]["attempts"] == 0
    assert "not run" in checks["p2"]["issues"][0]


def test_missing_script_exits_2_without_model_calls(vault, monkeypatch):
    (vault / FILM / "book/script.json").unlink(missing_ok=True)
    gen, chat = _fakes(monkeypatch)
    assert main(["pictures", FILM]) == 2
    assert gen.call_count == 0 and chat.call_count == 0


def test_no_panels_writes_empty_checks_and_exits_0(vault, monkeypatch, capsys):
    path = vault / FILM / "book/script.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"title": "x", "logline": "y", "scenes": []}), encoding="utf-8")
    gen, chat = _fakes(monkeypatch)
    assert main(["pictures", FILM]) == 0
    assert _checks(vault) == {}
    assert gen.call_count == 0 and chat.call_count == 0
    assert "panel" not in capsys.readouterr().out


from vdlc.pictures import _existing_entry, _failed_sketch_entry, _sketch_entry

SKETCH = "films/001-walter-dad/sketches/s2a-commute.jpg"


def _sketch_mode(monkeypatch):
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "sketch")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def _write_checks_file(vault, data):
    path = vault / FILM / "book/checks.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_pictures_sketch_writes_rgb_jpeg_and_sketch_entry(vault, monkeypatch):
    _sketch_mode(monkeypatch)
    monkeypatch.setenv("VDLC_MAX_IMAGES", "0")
    _write_script(vault, ("2A", [_panel("2A-p1"), _panel("2A-p2")]))
    gen, chat = _fakes(monkeypatch)
    source = vault / SKETCH
    before = source.read_bytes()
    report, clean = pictures_film(FILM)
    assert clean is True
    for pid in ("2A-p1", "2A-p2"):
        with Image.open(_pictures(vault) / f"{pid}.jpg") as image:
            assert image.mode == "RGB"
            assert max(image.size) <= 1536
            with Image.open(source) as original:
                assert image.size == original.size
    assert source.read_bytes() == before
    assert _checks(vault) == {"2A-p1": _sketch_entry(), "2A-p2": _sketch_entry()}
    assert gen.call_count == 0 and chat.call_count == 0
    assert report.rows[0].item == "backend" and report.rows[0].status == "warn"
    assert report.rows[1].note == f"sketch draft from {SKETCH}"


def test_pictures_sketch_scales_down_large_crop(vault, monkeypatch):
    _sketch_mode(monkeypatch)
    Image.new("RGB", (3000, 1000), (1, 2, 3)).save(vault / SKETCH, format="JPEG")
    _write_script(vault, ("2A", [_panel("2A-p1")]))
    _fakes(monkeypatch)
    pictures_film(FILM)
    with Image.open(_pictures(vault) / "2A-p1.jpg") as image:
        assert image.size == (1536, 512)


def test_pictures_sketch_keeps_existing_picture_and_previous_check(vault, monkeypatch):
    _sketch_mode(monkeypatch)
    _write_script(vault, ("2A", [_panel("2A-p1")]))
    target = _pictures(vault) / "2A-p1.jpg"
    target.parent.mkdir(parents=True)
    target.write_bytes(_jpeg())
    previous = {"scores": {"face": 9}, "issues": [], "attempts": 1, "passed": True, "backend": "gemini"}
    _write_checks_file(vault, {"2A-p1": previous})
    _fakes(monkeypatch)
    _, clean = pictures_film(FILM)
    assert clean is True
    assert target.read_bytes() == _jpeg()
    assert _checks(vault)["2A-p1"] == previous


def test_pictures_sketch_kept_picture_without_check_gets_existing_backend(vault, monkeypatch):
    _sketch_mode(monkeypatch)
    _write_script(vault, ("2A", [_panel("2A-p1")]))
    target = _pictures(vault) / "2A-p1.jpg"
    target.parent.mkdir(parents=True)
    target.write_bytes(_jpeg())
    _fakes(monkeypatch)
    pictures_film(FILM)
    assert target.read_bytes() == _jpeg()
    assert _checks(vault)["2A-p1"] == _existing_entry()


@pytest.mark.parametrize("kwargs", [{"force": True}, {"panel": "2A-p1"}])
def test_pictures_sketch_force_and_panel_regenerate(vault, monkeypatch, kwargs):
    _sketch_mode(monkeypatch)
    _write_script(vault, ("2A", [_panel("2A-p1")]))
    target = _pictures(vault) / "2A-p1.jpg"
    target.parent.mkdir(parents=True)
    target.write_bytes(_jpeg())
    _write_checks_file(vault, {"2A-p1": {"scores": {}, "issues": [], "attempts": 1, "passed": True}})
    _fakes(monkeypatch)
    pictures_film(FILM, **kwargs)
    assert target.read_bytes() != _jpeg()
    assert _checks(vault)["2A-p1"] == _sketch_entry()


def test_pictures_sketch_missing_sketch_exits_1(vault, monkeypatch, capsys):
    _sketch_mode(monkeypatch)
    (vault / SKETCH).unlink()
    _write_script(vault, ("2A", [_panel("2A-p1")]))
    _fakes(monkeypatch)
    assert main(["pictures", FILM]) == 1
    out = capsys.readouterr().out
    assert "| fail |" in out and "no sketch for scene 2A" in out
    assert _checks(vault)["2A-p1"] == _failed_sketch_entry("2A")


def test_pictures_sketch_no_panels_writes_empty_checks(vault, monkeypatch):
    _sketch_mode(monkeypatch)
    _write_script(vault, ("2A", []))
    _fakes(monkeypatch)
    _, clean = pictures_film(FILM)
    assert clean is True
    assert _checks(vault) == {}


def test_pictures_gemini_entries_gain_backend(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1"), _panel("p2")]))
    _fakes(monkeypatch)
    pictures_film(FILM)
    checks = _checks(vault)
    assert checks and all(entry["backend"] == "gemini" for entry in checks.values())


def test_pictures_bad_backend_main_exits_2(vault, capsys, monkeypatch):
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "wat")
    _write_script(vault, ("1", [_panel("p1")]))
    assert main(["pictures", FILM]) == 2
    out = capsys.readouterr().out
    assert "| fail |" in out and "input" in out and "VDLC_IMAGE_BACKEND" in out


def test_pictures_gemini_without_key_main_exits_2(vault, capsys, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "gemini")
    _write_script(vault, ("1", [_panel("p1")]))
    assert main(["pictures", FILM]) == 2
    assert "GEMINI_API_KEY" in capsys.readouterr().out


def test_pictures_sketch_unreadable_sketch_fails_panel_and_continues(vault, monkeypatch):
    _sketch_mode(monkeypatch)
    film = vault / FILM
    _write_script(vault, ("2A", [_panel("p1")]), ("2B", [_panel("p2")]))
    (film / "sketches/s2a-commute.jpg").write_bytes(b"not an image")
    _fakes(monkeypatch)
    assert main(["pictures", FILM]) == 1
    checks = _checks(vault)
    assert checks["p1"]["issues"] == ["unreadable sketch for scene 2A"]
    assert checks["p1"]["passed"] is False
    assert checks["p1"]["backend"] == "sketch"
    assert checks["p2"]["passed"] is True
    assert (film / "book/pictures/p2.jpg").is_file()
