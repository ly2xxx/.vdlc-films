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


# shots_film

from vdlc.shots import shots_film  # noqa: E402


def _fake_post(replies, calls):
    def post(url, headers, body):
        calls.append(body["messages"][0]["content"])
        reply = replies.pop(0)
        return {"message": {"content": reply if isinstance(reply, str) else json.dumps(reply)}}
    return post


def _raising_post(exc, calls):
    def post(url, headers, body):
        calls.append(body)
        raise exc
    return post


def _never_post(url, headers, body):
    raise AssertionError("chat must not be called")


def _two_panels(film):
    _write_script(film, [_scene(_panel("p1", "Dad sits alone among the quiet rows of screens."),
                                _panel("p2", "He looks up."))])


def _plan(film):
    return json.loads((film / "book/shots.json").read_text(encoding="utf-8"))


def test_shots_film_writes_valid_ollama_plan(vault):
    film = _film(vault)
    _two_panels(film)
    calls = []
    reply = {"shots": [{"panel": "p1", "seconds": 5, "move": "zoom-in"},
                       {"panel": "p2", "seconds": 3, "move": "pan-left"}]}
    report, clean = shots_film(FILM, post_json=_fake_post([reply], calls))
    assert clean is True
    assert len(calls) == 1
    plan = _plan(film)
    assert set(plan) == {"film", "source", "seconds", "shots"}
    assert plan == {"film": "001-walter-dad", "source": "ollama", "seconds": 8, "shots": reply["shots"]}
    assert _rows(report, "shots") == [("ok", "shots", "2 shots, 8 s")]


def test_shots_film_reuses_matching_existing_file(vault):
    film = _film(vault)
    _two_panels(film)
    path = film / "book/shots.json"
    path.write_text(json.dumps({"film": "x", "source": "ollama", "seconds": 7,
                                "shots": [{"panel": "p1", "seconds": 4, "move": "hold"},
                                          {"panel": "p2", "seconds": 3, "move": "hold"}]}), encoding="utf-8")
    before = path.read_bytes()
    report, clean = shots_film(FILM, post_json=_never_post)
    assert clean is True
    assert path.read_bytes() == before
    assert _rows(report, "shots") == [("ok", "shots", "exists")]


def test_shots_film_force_replaces_existing_file(vault):
    film = _film(vault)
    _two_panels(film)
    (film / "book/shots.json").write_text(json.dumps({"shots": [{"panel": "p1"}, {"panel": "p2"}]}),
                                          encoding="utf-8")
    calls = []
    shots_film(FILM, force=True, post_json=_fake_post([_valid("p1", "p2", seconds=6)], calls))
    assert len(calls) == 1
    plan = _plan(film)
    assert plan["source"] == "ollama"
    assert plan["seconds"] == 12


def test_shots_film_replans_when_panel_ids_change(vault):
    film = _film(vault)
    _two_panels(film)
    (film / "book/shots.json").write_text(json.dumps({"shots": [{"panel": "p1"}, {"panel": "old"}]}),
                                          encoding="utf-8")
    calls = []
    shots_film(FILM, post_json=_fake_post([_valid("p1", "p2")], calls))
    assert [shot["panel"] for shot in _plan(film)["shots"]] == ["p1", "p2"]
    assert _plan(film)["source"] == "ollama"


@pytest.mark.parametrize("existing", ["not json", json.dumps({"film": "x"}), json.dumps({"shots": "bad"}),
                                      json.dumps(["p1", "p2"]), json.dumps({"shots": [{"panel": 1}, {}]})])
def test_shots_film_replans_unreadable_or_missing_shot_list(vault, existing):
    film = _film(vault)
    _two_panels(film)
    (film / "book/shots.json").write_text(existing, encoding="utf-8")
    calls = []
    shots_film(FILM, post_json=_fake_post([_valid("p1", "p2")], calls))
    assert len(calls) == 1
    assert _plan(film)["source"] == "ollama"


def test_shots_film_default_when_replanning_fails_after_bad_existing(vault):
    film = _film(vault)
    _two_panels(film)
    (film / "book/shots.json").write_text("not json", encoding="utf-8")
    calls = []
    report, clean = shots_film(FILM, post_json=_fake_post([{"shots": []}, {"shots": []}], calls))
    assert clean is True
    assert _plan(film)["source"] == "default"
    rows = _rows(report, "shots")
    assert [row[0] for row in rows] == ["warn"]
    assert rows[0][2].endswith("; default plan")


def test_shots_film_retries_once_then_uses_valid_reply(vault):
    film = _film(vault)
    _two_panels(film)
    calls = []
    bad = _valid("p1", "p2", move="shake")
    report, _ = shots_film(FILM, post_json=_fake_post([bad, _valid("p1", "p2")], calls))
    assert len(calls) == 2
    # The retry tells Ollama what was wrong.
    assert "previous reply was invalid" in calls[1]
    assert "'shake' is not allowed" in calls[1]
    assert _plan(film)["source"] == "ollama"
    assert _rows(report, "shots") == [("ok", "shots", "2 shots, 8 s")]


def test_shots_film_writes_default_after_two_invalid_replies(vault):
    film = _film(vault)
    _two_panels(film)
    calls = []
    report, clean = shots_film(FILM, post_json=_fake_post([_valid("p1"), _valid("p1", "p2", seconds=9)], calls))
    assert clean is True
    assert len(calls) == 2
    plan = _plan(film)
    script = json.loads((film / "book/script.json").read_text(encoding="utf-8"))
    assert plan["source"] == "default"
    assert plan["shots"] == default_shots(script)
    assert plan["seconds"] == sum(shot["seconds"] for shot in plan["shots"])
    rows = _rows(report, "shots")
    assert rows == [("warn", "shots", "invalid shot plan: panel p1: seconds must be a whole number 2-8, got 9; "
                                      "default plan")]


@pytest.mark.parametrize("exc", [OSError("connection refused"), ValueError("bad json")])
def test_shots_film_defaults_without_retry_on_chat_error(vault, exc):
    film = _film(vault)
    _two_panels(film)
    calls = []
    report, clean = shots_film(FILM, post_json=_raising_post(exc, calls))
    assert clean is True
    assert len(calls) == 1
    assert _plan(film)["source"] == "default"
    assert _rows(report, "shots") == [("warn", "shots", f"Ollama call failed: {exc}; default plan")]


def test_shots_film_defaults_when_retry_call_fails(vault):
    film = _film(vault)
    _two_panels(film)
    calls = []
    replies = [_valid("p1")]

    def post(url, headers, body):
        calls.append(body)
        if replies:
            return {"message": {"content": json.dumps(replies.pop(0))}}
        raise OSError("timed out")

    report, _ = shots_film(FILM, post_json=post)
    assert len(calls) == 2
    assert _plan(film)["source"] == "default"
    assert _rows(report, "shots") == [("warn", "shots", "Ollama call failed: timed out; default plan")]


def test_shots_film_zero_panels_writes_empty_default_without_chat(vault):
    film = _film(vault)
    _write_script(film, [_scene()])
    report, clean = shots_film(FILM, post_json=_never_post)
    assert clean is True
    assert _plan(film) == {"film": "001-walter-dad", "source": "default", "seconds": 0, "shots": []}
    assert _rows(report, "shots") == [("ok", "shots", "0 shots, 0 s")]


@pytest.mark.parametrize("missing", ["film", "scenes", "script"])
def test_shots_film_missing_film_scenes_or_script_raises_file_not_found(vault, missing):
    import shutil
    film = _film(vault)
    _two_panels(film)
    if missing == "film":
        film = vault / "films/no-such-film"
    elif missing == "scenes":
        shutil.rmtree(film / "scenes")
    else:
        (film / "book/script.json").unlink()
    with pytest.raises(FileNotFoundError):
        shots_film(film, post_json=_never_post)
    assert not (film / "book/shots.json").exists()


# CLI

from vdlc.__main__ import build_parser, main  # noqa: E402


def _patch_chat(monkeypatch, replies, calls):
    def fake(prompt, model, images=(), as_json=True, post_json=None):
        calls.append(prompt)
        return replies.pop(0)
    monkeypatch.setattr("vdlc.shots.chat", fake)


def test_build_parser_adds_shots_command():
    args = build_parser().parse_args(["shots", "films/001-walter-dad", "--force"])
    assert (args.command, args.film, args.force) == ("shots", "films/001-walter-dad", True)
    assert build_parser().parse_args(["shots", "films/001-walter-dad"]).force is False


def test_main_shots_writes_plan_and_exits_zero(vault, monkeypatch, capsys):
    film = _film(vault)
    _two_panels(film)
    calls = []
    _patch_chat(monkeypatch, [_valid("p1", "p2")], calls)
    assert main(["shots", FILM]) == 0
    assert _plan(film)["source"] == "ollama"
    assert "2 shots, 8 s" in capsys.readouterr().out


def test_main_shots_reuses_plan_without_force(vault, monkeypatch, capsys):
    film = _film(vault)
    _two_panels(film)
    calls = []
    _patch_chat(monkeypatch, [_valid("p1", "p2"), _valid("p1", "p2", seconds=6)], calls)
    assert main(["shots", FILM]) == 0
    assert main(["shots", FILM]) == 0
    assert len(calls) == 1
    assert main(["shots", FILM, "--force"]) == 0
    assert len(calls) == 2
    assert _plan(film)["seconds"] == 12


def test_main_shots_default_warn_exits_zero(vault, monkeypatch, capsys):
    film = _film(vault)
    _two_panels(film)
    calls = []
    _patch_chat(monkeypatch, [{"shots": []}, {"shots": []}], calls)
    assert main(["shots", FILM]) == 0
    assert _plan(film)["source"] == "default"
    out = capsys.readouterr().out
    assert "warn" in out and "shots" in out and "default plan" in out


def test_main_shots_missing_input_exits_two_and_writes_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["shots", str(tmp_path / "missing")]) == 2
    out = capsys.readouterr().out
    assert "input" in out
    assert not (tmp_path / "missing/book/shots.json").exists()


def test_main_shots_missing_script_exits_two(vault, capsys):
    assert main(["shots", FILM]) == 2
    assert "script" in capsys.readouterr().out
    assert not (_film(vault) / "book/shots.json").exists()


def test_main_shots_malformed_script_exits_two(vault, capsys):
    film = _film(vault)
    (film / "book").mkdir(parents=True, exist_ok=True)
    (film / "book/script.json").write_text(json.dumps({"title": "T"}), encoding="utf-8")
    assert main(["shots", FILM]) == 2
    assert not (film / "book/shots.json").exists()
