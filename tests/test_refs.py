import json

import pytest

from vdlc.lint import BlockedTerm, blocklist
from vdlc.refs import (
    RefsInputError,
    build_plan,
    character_image_prompt,
    prop_forms,
    prop_image_prompt,
    read_script,
    selected_ids,
    style_prompts_for_card,
)
from vdlc.vault import load_film

FILM = "films/001-walter-dad"


def _panel(pid, characters=(), props=()):
    return {"id": pid, "narration": "n", "dialogue": [], "shot": "s",
            "characters": list(characters), "props": [{"id": p, "form": "f"} for p in props]}


def _script(*scenes):
    return {"film": "001-walter-dad", "title": "T", "logline": "L", "scenes": [
        {"scene": sid, "title": "t", "layer": "reality", "panels": panels} for sid, panels in scenes
    ]}


def _write_script(vault, data):
    path = vault / FILM / "book/script.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data) if not isinstance(data, str) else data, encoding="utf-8")


def _card_bytes(vault):
    return {p: p.read_bytes() for p in (vault / "cards").glob("**/*.md")}


def test_read_script_missing_or_invalid_raises_refs_input_error(vault):
    film = load_film(FILM)
    with pytest.raises(RefsInputError):
        read_script(film)
    _write_script(vault, "{not json")
    with pytest.raises(RefsInputError):
        read_script(film)
    assert not (vault / "cards/refs").exists()


def test_selected_ids_unique_in_panel_order():
    script = _script(
        ("1", [_panel("1-p1", ["b-char", "a-char"], ["y-prop"]), _panel("1-p2", ["a-char"], ["x-prop", "y-prop"])]),
    )
    assert selected_ids(script) == (["b-char", "a-char"], ["y-prop", "x-prop"])


def test_character_image_prompt_contains_card_text_style_neutral_and_views(vault):
    film = load_film(FILM)
    card = film.cards["dad-v2"]
    style = film.cards["2p5d-ink"].prompt_text
    prompt = character_image_prompt(card, [style])
    for text in (card.prompt_text, style, "neutral background", "front", "three-quarter", "side"):
        assert text in prompt


def test_prop_image_prompt_lists_every_form_and_emblem(vault):
    card = load_film(FILM).cards["bag-chevron"]
    forms = prop_forms(card)
    assert forms
    prompt = prop_image_prompt(card, forms)
    assert all(form in prompt for form in forms)
    assert "emblem" in prompt


def test_style_prompts_for_card_uses_scene_styles_in_order(vault):
    film = load_film(FILM)
    script = _script(("1", [_panel("1-p1", ["dad-v2"])]), ("2A", [_panel("2A-p1", ["dad-v2"])]))
    assert style_prompts_for_card(film, script, "dad-v2") == [film.cards["2p5d-ink"].prompt_text]


def test_build_plan_builds_plans_and_does_not_write(vault):
    film = load_film(FILM)
    before = _card_bytes(vault)
    script = _script(("1", [_panel("1-p1", ["dad-v2"], ["bag-chevron"])]))
    plans, skipped, exists = build_plan(film, script, force=False, terms=blocklist(film.root))
    assert [p.card.id for p in plans] == ["dad-v2", "bag-chevron"]
    assert (skipped, exists) == ([], [])
    assert not (vault / "cards/refs").exists()
    assert _card_bytes(vault) == before


def test_build_plan_skips_non_empty_refs_and_existing_sheets(vault):
    dad = vault / "cards/characters/dad-v2.md"
    text = dad.read_text(encoding="utf-8")
    dad.write_text(text.replace("face_refs: []", 'face_refs: ["personal.jpg"]', 1), encoding="utf-8")
    sheet = vault / "cards/refs/bag-chevron.jpg"
    sheet.parent.mkdir(parents=True)
    sheet.write_bytes(b"old")
    film = load_film(FILM)
    script = _script(("1", [_panel("1-p1", ["dad-v2"], ["bag-chevron"])]))
    plans, skipped, exists = build_plan(film, script, force=False, terms=blocklist(film.root))
    assert plans == []
    assert skipped == [film.cards["dad-v2"]]
    assert exists == [film.cards["bag-chevron"]]


def test_build_plan_raises_blocked_term_before_writes(vault):
    dad = vault / "cards/characters/dad-v2.md"
    dad.write_text(dad.read_text(encoding="utf-8").replace("> a Chinese man", "> Ben Stiller, a Chinese man", 1), encoding="utf-8")
    film = load_film(FILM)
    script = _script(("1", [_panel("1-p1", ["dad-v2"])]))
    with pytest.raises(BlockedTerm) as exc:
        build_plan(film, script, force=False, terms=blocklist(film.root))
    assert exc.value.term == "Ben Stiller"
    assert not (vault / "cards/refs").exists()


def test_build_plan_missing_selected_card_raises(vault):
    film = load_film(FILM)
    with pytest.raises(RefsInputError):
        build_plan(film, _script(("1", [_panel("1-p1", ["nobody"])])), force=False, terms=[])


def test_build_plan_no_panels_returns_empty(vault):
    film = load_film(FILM)
    assert build_plan(film, {"scenes": []}, force=False, terms=[]) == ([], [], [])


# ---- refs_film -----------------------------------------------------------------

import io

from PIL import Image

import vdlc.refs as refs
from vdlc.refs import refs_film

PASS = {"matches_card": True, "no_text_artifacts": True, "one_person": True, "reason": ""}
FAIL = {"matches_card": False, "no_text_artifacts": True, "one_person": True, "reason": "wrong face"}


def _jpeg(colour="red", size=(900, 900)):
    buf = io.BytesIO()
    Image.new("RGB", size, colour).save(buf, format="JPEG")
    return buf.getvalue()


def _install(monkeypatch, image=None, replies=None):
    calls = {"generate": 0, "chat": 0}
    queue = list(replies or [])

    def fake_generate(prompt, refs_, aspect, size, post_json=None):
        calls["generate"] += 1
        if image is None:
            raise AssertionError("generate must not be called")
        return image

    def fake_chat(prompt, model, images=(), as_json=True, post_json=None):
        calls["chat"] += 1
        if not queue:
            raise AssertionError("chat must not be called")
        return queue.pop(0) if len(queue) > 1 else queue[0]

    monkeypatch.setattr(refs, "generate", fake_generate)
    monkeypatch.setattr(refs, "chat", fake_chat)
    return calls


def _only_line_changed(before: bytes, after: bytes, key: str):
    old, new = before.decode("utf-8").splitlines(keepends=True), after.decode("utf-8").splitlines(keepends=True)
    assert len(old) == len(new)
    changed = [i for i, (a, b) in enumerate(zip(old, new)) if a != b]
    assert len(changed) == 1
    assert new[changed[0]].lstrip().startswith(f"{key}:")
    return old[changed[0]], new[changed[0]]


def _record_save(monkeypatch):
    recorded = {}
    original = Image.Image.save

    def save(self, fp, format=None, **params):
        recorded["format"], recorded["quality"] = format, params.get("quality")
        return original(self, fp, format=format, **params)

    monkeypatch.setattr(Image.Image, "save", save)
    return recorded


def test_refs_film_character_writes_3x2_jpeg_and_only_face_refs_line(vault, monkeypatch):
    _write_script(vault, _script(("1", [_panel("1-p1", ["dad-v2"])])))
    card = vault / "cards/characters/dad-v2.md"
    before = card.read_bytes()
    _install(monkeypatch, _jpeg(), [PASS])
    recorded = _record_save(monkeypatch)
    report, clean = refs_film(FILM)
    assert clean is True, report.markdown()
    with Image.open(vault / "cards/refs/dad-v2.jpg") as sheet:
        assert sheet.format == "JPEG"
        assert sheet.size == (1536, 1024)
    assert recorded == {"format": "JPEG", "quality": 85}
    old, new = _only_line_changed(before, card.read_bytes(), "face_refs")
    assert '["cards/refs/dad-v2.jpg"]' in new
    assert old[old.index("#"):] == new[new.index("#"):]


def test_refs_film_prop_writes_3x2_jpeg_and_only_refs_line(vault, monkeypatch):
    _write_script(vault, _script(("1", [_panel("1-p1", [], ["bag-chevron"])])))
    card = vault / "cards/props/bag-chevron.md"
    before = card.read_bytes()
    _install(monkeypatch, _jpeg(), [{"matches_card": True, "no_text_artifacts": True, "reason": ""}])
    recorded = _record_save(monkeypatch)
    report, clean = refs_film(FILM)
    assert clean is True, report.markdown()
    with Image.open(vault / "cards/refs/bag-chevron.jpg") as sheet:
        assert sheet.size == (1536, 1024)
    assert recorded == {"format": "JPEG", "quality": 85}
    _, new = _only_line_changed(before, card.read_bytes(), "refs")
    assert '["cards/refs/bag-chevron.jpg"]' in new


def test_refs_film_retries_vision_twice_and_writes_on_third_attempt(vault, monkeypatch):
    _write_script(vault, _script(("1", [_panel("1-p1", ["dad-v2"])])))
    calls = _install(monkeypatch, _jpeg(), [FAIL, FAIL, PASS])
    report, clean = refs_film(FILM)
    assert clean is True, report.markdown()
    assert calls["generate"] == 3
    assert (vault / "cards/refs/dad-v2.jpg").exists()
    assert "cards/refs/dad-v2.jpg" in (vault / "cards/characters/dad-v2.md").read_text(encoding="utf-8")


def test_refs_film_fails_after_three_generations_without_writing(vault, monkeypatch):
    _write_script(vault, _script(("1", [_panel("1-p1", ["dad-v2"])])))
    card = vault / "cards/characters/dad-v2.md"
    before = card.read_bytes()
    calls = _install(monkeypatch, _jpeg(), [FAIL])
    report, clean = refs_film(FILM)
    assert clean is False
    assert calls["generate"] == 3
    assert not (vault / "cards/refs/dad-v2.jpg").exists()
    assert card.read_bytes() == before
    assert any(r.status == "fail" for r in report.rows)


def test_refs_film_skips_non_empty_refs_even_with_force(vault, monkeypatch):
    card = vault / "cards/characters/dad-v2.md"
    card.write_text(card.read_text(encoding="utf-8").replace("face_refs: []", 'face_refs: ["personal.jpg"]', 1), encoding="utf-8")
    before = card.read_bytes()
    _write_script(vault, _script(("1", [_panel("1-p1", ["dad-v2"])])))
    _install(monkeypatch)
    report, clean = refs_film(FILM, force=True)
    assert clean is True
    assert not (vault / "cards/refs/dad-v2.jpg").exists()
    assert card.read_bytes() == before
    assert "skipped" in report.markdown()


def test_refs_film_reports_exists_without_force(vault, monkeypatch):
    sheet = vault / "cards/refs/dad-v2.jpg"
    sheet.parent.mkdir(parents=True)
    sheet.write_bytes(b"old sheet")
    card = vault / "cards/characters/dad-v2.md"
    before = card.read_bytes()
    _write_script(vault, _script(("1", [_panel("1-p1", ["dad-v2"])])))
    _install(monkeypatch)
    report, clean = refs_film(FILM)
    assert clean is True
    assert sheet.read_bytes() == b"old sheet"
    assert card.read_bytes() == before
    assert "exists" in report.markdown()


def test_refs_film_force_regenerates_and_replaces_after_pass(vault, monkeypatch):
    sheet = vault / "cards/refs/dad-v2.jpg"
    sheet.parent.mkdir(parents=True)
    sheet.write_bytes(_jpeg("blue"))
    old = sheet.read_bytes()
    _write_script(vault, _script(("1", [_panel("1-p1", ["dad-v2"])])))
    _install(monkeypatch, _jpeg("green"), [PASS])
    report, clean = refs_film(FILM, force=True)
    assert clean is True, report.markdown()
    assert sheet.read_bytes() != old
    assert "cards/refs/dad-v2.jpg" in (vault / "cards/characters/dad-v2.md").read_text(encoding="utf-8")


def test_refs_film_no_panels_is_ok_and_writes_nothing(vault, monkeypatch):
    before = _card_bytes(vault)
    _write_script(vault, {"scenes": []})
    _install(monkeypatch)
    report, clean = refs_film(FILM)
    assert clean is True
    assert not (vault / "cards/refs").exists()
    assert _card_bytes(vault) == before


def test_refs_film_missing_or_invalid_script_raises_refs_input_error(vault, monkeypatch):
    _install(monkeypatch)
    with pytest.raises(RefsInputError):
        refs_film(FILM)
    _write_script(vault, "not json")
    with pytest.raises(RefsInputError):
        refs_film(FILM)
    assert not (vault / "cards/refs").exists()


def test_refs_film_blocked_term_writes_no_sheet_or_card_change(vault, monkeypatch):
    dad = vault / "cards/characters/dad-v2.md"
    dad.write_text(dad.read_text(encoding="utf-8").replace("> a Chinese man", "> Ben Stiller, a Chinese man", 1), encoding="utf-8")
    before = _card_bytes(vault)
    _write_script(vault, _script(("1", [_panel("1-p1", ["dad-v2"], ["bag-chevron"])])))
    _install(monkeypatch)
    report, clean = refs_film(FILM)
    assert clean is False
    assert "blocked term Ben Stiller" in report.markdown()
    assert not (vault / "cards/refs").exists()
    assert _card_bytes(vault) == before


from vdlc.__main__ import main


def _sketch_script(vault):
    _write_script(vault, _script(("1", [_panel("1-p1", ["dad-v2"], ["bag-chevron"])])))


def test_refs_sketch_auto_reports_warning_and_ok_rows_without_calls(vault, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("VDLC_IMAGE_BACKEND", raising=False)
    _sketch_script(vault)
    calls = _install(monkeypatch)
    before = _card_bytes(vault)
    report, clean = refs_film(FILM)
    assert clean is True
    assert calls == {"generate": 0, "chat": 0}
    assert _card_bytes(vault) == before
    assert not (vault / "cards/refs").exists()
    first = report.rows[0]
    assert (first.status, first.item, first.note) == (
        "warn", "backend", "sketch draft: no GEMINI_API_KEY, no reference sheets")
    rest = report.rows[1:]
    assert [row.item for row in rest] == ["dad-v2", "bag-chevron"]
    assert all(row.status == "ok" and row.note == "sketch draft: no sheet" for row in rest)


def test_refs_sketch_explicit_warning(vault, monkeypatch):
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "sketch")
    _sketch_script(vault)
    calls = _install(monkeypatch)
    report, clean = refs_film(FILM)
    assert clean is True
    assert calls == {"generate": 0, "chat": 0}
    assert report.rows[0].item == "backend"
    assert report.rows[0].note == "sketch draft: VDLC_IMAGE_BACKEND=sketch"


def test_refs_sketch_missing_script_exits_2(vault, capsys, monkeypatch):
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "sketch")
    (vault / FILM / "book/script.json").unlink(missing_ok=True)
    assert main(["refs", FILM]) == 2
    out = capsys.readouterr().out
    assert "| fail |" in out and "input" in out and "script.json" in out


def test_refs_bad_backend_main_exits_2(vault, capsys, monkeypatch):
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "wat")
    _sketch_script(vault)
    assert main(["refs", FILM]) == 2
    out = capsys.readouterr().out
    assert "| fail |" in out and "input" in out and "VDLC_IMAGE_BACKEND" in out


def test_refs_gemini_without_key_main_exits_2(vault, capsys, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("VDLC_IMAGE_BACKEND", "gemini")
    _sketch_script(vault)
    assert main(["refs", FILM]) == 2
    assert "GEMINI_API_KEY" in capsys.readouterr().out
