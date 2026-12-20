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
