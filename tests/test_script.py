import dataclasses
import json

import pytest

from vdlc.lint import BlockedTerm, blocklist
from vdlc.script import (
    ScriptValidationError,
    dialogue_lines,
    extract_title_logline,
    scene_prompt,
    validate_panels,
    validate_static_prompts,
)
from vdlc.vault import load_film

FILM = "films/001-walter-dad"
SHOT_RULE = "Each panel shot must describe only framing, action, and setting."


def _film():
    return load_film(FILM)


def _scene(film, **changes):
    base = dataclasses.replace(
        film.scenes[0], character="[[dad-v2]]", prop="[[bag-chevron]]", style="[[2p5d-ink]]"
    )
    return dataclasses.replace(base, **changes)


def _panel(scene, i, dialogue=(), **changes):
    panel = {
        "id": f"{scene.scene}-p{i}",
        "narration": f"Scene {scene.scene} panel {i}.",
        "dialogue": list(dialogue),
        "shot": f"Wide shot of a table {i}.",
        "characters": ["dad-v2"],
        "props": [{"id": "bag-chevron", "form": "computer bag"}],
    }
    panel.update(changes)
    return panel


def _line(line, gloss="English gloss."):
    return {"speaker": "Dad", "line": line, "gloss": gloss}


def test_extract_title_logline_reads_title_node(vault):
    title, logline = extract_title_logline(_film().canvas)
    assert title == "001 walter-dad"
    assert logline.startswith("Dad goes back to his old company;")


@pytest.mark.parametrize(
    "canvas",
    [
        None,
        {"nodes": [{"id": "other", "type": "text", "text": "# T\n\nLine"}]},
        {"nodes": [{"id": "title", "type": "text", "text": "# T\n\n   \n"}]},
    ],
)
def test_extract_title_logline_rejects_missing_node_and_paragraph(canvas):
    with pytest.raises(ScriptValidationError):
        extract_title_logline(canvas)


def test_dialogue_lines_preserves_bullets():
    assert dialogue_lines("intro\n- 你好\n- 再见\n") == ["你好", "再见"]


def test_scene_prompt_uses_action_dialogue_cards_and_previous_panels(vault):
    film = _film()
    scene = _scene(film, action="ACTION_X", dialogue="- 你好", body="## Other\nOTHER_X", ad_slots="AD_X")
    _, logline = extract_title_logline(film.canvas)
    previous = [{"id": "0-p1", "narration": "PREV_NARRATION", "shot": "PREV_SHOT"}]
    prompt = scene_prompt(scene, film, "T", logline, previous)
    for text in ("ACTION_X", "你好", logline, "0-p1", "PREV_NARRATION", "PREV_SHOT", SHOT_RULE):
        assert text in prompt
    for card_id in ("dad-v2", "bag-chevron", "2p5d-ink"):
        assert film.cards[card_id].prompt_text in prompt
    assert "OTHER_X" not in prompt
    assert "AD_X" not in prompt


def test_scene_prompt_rejects_unresolved_scene_link(vault):
    film = _film()
    scene = _scene(film, character="[[missing-card]]")
    with pytest.raises(ScriptValidationError) as exc:
        scene_prompt(scene, film, "T", "L", [])
    assert "missing-card" in str(exc.value)


@pytest.mark.parametrize("where", ["action", "dialogue", "card"])
def test_validate_static_prompts_lints_action_dialogue_and_cards(vault, where):
    film = _film()
    scene = film.scenes[0]
    if where == "card":
        card_id = scene.character.strip("[]")
        film.cards[card_id] = dataclasses.replace(film.cards[card_id], prompt_text="Ben Stiller")
    else:
        film.scenes[0] = dataclasses.replace(scene, **{where: "Ben Stiller"})
    with pytest.raises(BlockedTerm) as exc:
        validate_static_prompts(film, blocklist(film.root))
    assert exc.value.term == "Ben Stiller"


def test_validate_panels_accepts_valid_reply(vault):
    film = _film()
    scene = _scene(film, dialogue="- 你好\n- 再见")
    panels = [_panel(scene, 1, [_line("你好", "Hello.")]), _panel(scene, 2, [_line("再见", "Goodbye.")])]
    assert validate_panels(scene, {"panels": panels}, film, blocklist(film.root)) == panels


@pytest.mark.parametrize("case", ["bad-id", "zero", "five"])
def test_validate_panels_rejects_invalid_panel_ids_and_counts(vault, case):
    film = _film()
    scene = _scene(film, dialogue="")
    panels = {
        "bad-id": [_panel(scene, 1, id="bad-id")],
        "zero": [],
        "five": [_panel(scene, i) for i in range(1, 6)],
    }[case]
    with pytest.raises(ScriptValidationError):
        validate_panels(scene, {"panels": panels}, film, blocklist(film.root))


@pytest.mark.parametrize(
    "changes", [{"characters": ["missing"]}, {"props": [{"id": "missing", "form": "x"}]}]
)
def test_validate_panels_rejects_unknown_card_ids(vault, changes):
    film = _film()
    scene = _scene(film, dialogue="")
    with pytest.raises(ScriptValidationError) as exc:
        validate_panels(scene, {"panels": [_panel(scene, 1, **changes)]}, film, blocklist(film.root))
    assert "missing" in str(exc.value)


def test_validate_panels_rejects_blocked_shot(vault):
    film = _film()
    scene = _scene(film, dialogue="")
    with pytest.raises(ScriptValidationError) as exc:
        validate_panels(scene, {"panels": [_panel(scene, 1, shot="Walter Mitty enters.")]}, film, blocklist(film.root))
    assert "Walter Mitty" in str(exc.value)


@pytest.mark.parametrize("narration", [" ".join(["word"] * 41), "你好"])
def test_validate_panels_rejects_bad_narration(vault, narration):
    film = _film()
    scene = _scene(film, dialogue="")
    with pytest.raises(ScriptValidationError):
        validate_panels(scene, {"panels": [_panel(scene, 1, narration=narration)]}, film, blocklist(film.root))


@pytest.mark.parametrize(
    "lines",
    [["一"], ["一", "一", "二"], ["二", "一"], ["一", "changed"], ["一", "二", "三"]],
    ids=["dropped", "duplicated", "reordered", "rewritten", "added"],
)
def test_validate_panels_rejects_dialogue_mismatch(vault, lines):
    film = _film()
    scene = _scene(film, dialogue="- 一\n- 二")
    panels = [_panel(scene, 1, [_line(line) for line in lines])]
    with pytest.raises(ScriptValidationError):
        validate_panels(scene, {"panels": panels}, film, blocklist(film.root))


def test_validate_panels_accepts_empty_dialogue(vault):
    film = _film()
    scene = _scene(film, dialogue="")
    panels = [_panel(scene, 1)]
    assert validate_panels(scene, {"panels": panels}, film, blocklist(film.root)) == panels
