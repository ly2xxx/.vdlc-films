import json
from pathlib import Path

import pytest

from vdlc.shots import MOVES, ShotsValidationError, default_shots, shots_prompt, validate_shots

FILM = "films/001-walter-dad"


def _film(vault) -> Path:
    return vault / FILM


def _panel(panel_id, narration="Narration.", shot="wide", dialogue=None):
    return {"id": panel_id, "narration": narration, "shot": shot,
            "dialogue": dialogue if dialogue is not None else [], "characters": [], "props": []}


def _scene(*panels, scene="2A", layer="daydream"):
    return {"scene": scene, "title": "t", "layer": layer, "panels": list(panels)}


def _script(*scenes, title="Test Film", logline="A logline."):
    return {"film": "001-walter-dad", "title": title, "logline": logline, "scenes": list(scenes)}


def _write_script(film: Path, scenes, title="Test Film", logline="A logline.") -> None:
    path = film / "book" / "script.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_script(*scenes, title=title, logline=logline), ensure_ascii=False),
                    encoding="utf-8")


def _rows(report, item):
    return [(row.status, row.item, row.note) for row in report.rows if row.item == item]


def _valid(*panel_ids, seconds=4, move="hold"):
    return {"shots": [{"panel": pid, "seconds": seconds, "move": move} for pid in panel_ids]}


def test_moves_are_the_approved_five():
    assert MOVES == ("hold", "zoom-in", "zoom-out", "pan-left", "pan-right")


def test_shots_prompt_lists_each_panel_and_required_shape():
    script = _script(_scene(_panel("p1", "Dad sits alone.", "wide office"),
                            _panel("p2", "He looks up.", "close-up",
                                   [{"speaker": "Dad", "line": "Hi", "gloss": ""},
                                    {"speaker": "Ben", "line": "Yo", "gloss": ""}])))
    prompt = shots_prompt(script)
    assert "panel p1: narration='Dad sits alone.'; shot='wide office'; dialogue=0" in prompt
    assert "panel p2: narration='He looks up.'; shot='close-up'; dialogue=2" in prompt
    assert '{"shots": [{"panel", "seconds", "move"}]}' in prompt
    assert "seconds must be a whole number from 2 to 8" in prompt
    for move in MOVES:
        assert move in prompt
    assert prompt.index("panel p1") < prompt.index("panel p2")


def test_validate_shots_accepts_exact_panel_order():
    reply = {"shots": [{"panel": "p1", "seconds": 2, "move": "hold"},
                       {"panel": "p2", "seconds": 8, "move": "pan-right"}]}
    assert validate_shots(reply, ["p1", "p2"]) is None


@pytest.mark.parametrize("reply", [
    {"shots": [{"panel": "p1", "seconds": 4, "move": "hold"}, {"panel": "p2", "seconds": 4, "move": "hold"}],
     "notes": "x"},
    {"shots": [{"panel": "p1", "seconds": 4, "move": "hold", "why": "x"},
               {"panel": "p2", "seconds": 4, "move": "hold"}]},
    {"shots": [{"panel": "p1", "seconds": 4, "move": "hold"}]},
    {"shots": [{"panel": "p1", "seconds": 4, "move": "hold"}, {"panel": "p1", "seconds": 4, "move": "hold"}]},
    {"shots": [{"panel": "p2", "seconds": 4, "move": "hold"}, {"panel": "p1", "seconds": 4, "move": "hold"}]},
    {"shots": [{"panel": "p1", "seconds": 4, "move": "hold"}, {"panel": "p2", "seconds": 4, "move": "hold"},
               {"panel": "p3", "seconds": 4, "move": "hold"}]},
    {"shots": "p1 p2"},
    {"shots": [{"panel": "p1", "seconds": 4}, {"panel": "p2", "seconds": 4, "move": "hold"}]},
    ["p1", "p2"],
    {},
], ids=["extra-top-key", "extra-shot-key", "missing-panel", "duplicate-panel", "wrong-order", "wrong-count",
        "shots-not-list", "missing-shot-key", "not-object", "empty"])
def test_validate_shots_rejects_bad_reply(reply):
    with pytest.raises(ShotsValidationError):
        validate_shots(reply, ["p1", "p2"])


@pytest.mark.parametrize("seconds", [True, 1, 9, 2.5, "2", None, 4.0])
def test_validate_shots_rejects_bad_seconds(seconds):
    with pytest.raises(ShotsValidationError):
        validate_shots({"shots": [{"panel": "p1", "seconds": seconds, "move": "hold"}]}, ["p1"])


@pytest.mark.parametrize("move", ["shake", "Hold", "", None])
def test_validate_shots_rejects_bad_move(move):
    with pytest.raises(ShotsValidationError):
        validate_shots({"shots": [{"panel": "p1", "seconds": 4, "move": move}]}, ["p1"])


def test_validation_error_is_a_value_error():
    assert issubclass(ShotsValidationError, ValueError)


def test_default_shots_uses_narration_word_count():
    script = _script(_scene(_panel("p1", ""), _panel("p2", "one two three")),
                     _scene(_panel("p3", " ".join(["w"] * 12)), _panel("p4", " ".join(["w"] * 24)), scene="2B"))
    assert default_shots(script) == [
        {"panel": "p1", "seconds": 3, "move": "hold"},
        {"panel": "p2", "seconds": 3, "move": "hold"},
        {"panel": "p3", "seconds": 4, "move": "hold"},
        {"panel": "p4", "seconds": 8, "move": "hold"},
    ]


def test_default_shots_caps_long_narration_at_eight():
    script = _script(_scene(_panel("p1", " ".join(["w"] * 90))))
    assert default_shots(script) == [{"panel": "p1", "seconds": 8, "move": "hold"}]


def test_default_shots_empty_narration_is_three_seconds():
    missing = _panel("p1")
    del missing["narration"]
    script = _script(_scene(missing, _panel("p2", "")))
    assert default_shots(script) == [{"panel": "p1", "seconds": 3, "move": "hold"},
                                     {"panel": "p2", "seconds": 3, "move": "hold"}]


def test_default_shots_pass_validation():
    script = _script(_scene(_panel("p1", "Short."), _panel("p2", " ".join(["w"] * 40))))
    validate_shots({"shots": default_shots(script)}, ["p1", "p2"])
