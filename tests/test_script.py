import dataclasses
import json
import re

import pytest

from vdlc.config import load_config
from vdlc.lint import BlockedTerm, blocklist
from vdlc.script import (
    ScriptValidationError,
    dialogue_lines,
    extract_title_logline,
    scene_prompt,
    script_film,
    story_action,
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


def test_dialogue_lines_parses_speaker_line_and_gloss():
    assert dialogue_lines("- Dad: 你好 (Hello.)") == ["你好"]
    assert dialogue_lines("- Dad: 你好 (Hello.)\n- Mum: 再见 (Goodbye.)") == ["你好", "再见"]


def test_dialogue_lines_omits_stage_direction_bullets():
    assert dialogue_lines("- (Dad turns to camera)") == []
    assert dialogue_lines("- (Dad turns to camera)\n- Dad: 你好 (Hello.)") == ["你好"]


def test_dialogue_lines_keeps_plain_and_malformed_bullets():
    assert dialogue_lines("- 你好") == ["你好"]
    assert dialogue_lines("- Dad: 你好") == ["Dad: 你好"]
    assert dialogue_lines("") == []
    assert dialogue_lines("intro\n- \n") == []


def test_scene_prompt_bullets_use_parsed_spoken_lines(vault):
    film = _film()
    scene = _scene(film, dialogue="- (Dad turns to camera)\n- Dad: 你好 (Hello.)")
    prompt = scene_prompt(scene, film, "T", "L", [])
    match = re.search(r"\(the bullets are: (\[.*?\])\)", prompt)
    assert match is not None
    assert json.loads(match.group(1)) == ["你好"]
    assert "Dad" not in match.group(1)
    assert "Hello." not in match.group(1)
    assert "(Dad turns to camera)" not in match.group(1)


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


@pytest.mark.parametrize(
    "dialogue",
    [
        "- Dad: 你好 (Hello.)\n- Mum: 再见 (Goodbye.)",
        "- Dad: 你好 (Hello.)\n- (Dad turns to camera)\n- Mum: 再见 (Goodbye.)",
    ],
)
def test_validate_panels_accepts_parsed_spoken_lines_in_order(vault, dialogue):
    film = _film()
    scene = _scene(film, dialogue=dialogue)
    panels = [
        _panel(scene, 1, [{"speaker": "Dad", "line": "你好", "gloss": "Hello."}]),
        _panel(scene, 2, [{"speaker": "Mum", "line": "再见", "gloss": "Goodbye."}]),
    ]
    assert validate_panels(scene, {"panels": panels}, film, blocklist(film.root)) == panels


def test_validate_panels_accepts_empty_dialogue_when_only_stage_direction(vault):
    film = _film()
    scene = _scene(film, dialogue="- (Dad turns to camera)")
    panels = [_panel(scene, 1)]
    assert validate_panels(scene, {"panels": panels}, film, blocklist(film.root)) == panels


def test_validate_panels_rejects_dialogue_when_only_stage_direction(vault):
    film = _film()
    scene = _scene(film, dialogue="- (Dad turns to camera)")
    panels = [_panel(scene, 1, [{"speaker": "Dad", "line": "你好", "gloss": "Hello."}])]
    with pytest.raises(ScriptValidationError):
        validate_panels(scene, {"panels": panels}, film, blocklist(film.root))


@pytest.mark.parametrize("line", ["Dad: 你好", "你好 (Hello.)"])
def test_validate_panels_rejects_speaker_or_gloss_in_spoken_line(vault, line):
    film = _film()
    scene = _scene(film, dialogue="- Dad: 你好 (Hello.)")
    panels = [_panel(scene, 1, [{"speaker": "Dad", "line": line, "gloss": "Hello."}])]
    with pytest.raises(ScriptValidationError):
        validate_panels(scene, {"panels": panels}, film, blocklist(film.root))


def test_validate_panels_rejects_parsed_spoken_line_order_mismatch(vault):
    film = _film()
    scene = _scene(film, dialogue="- Dad: 你好 (Hello.)\n- Mum: 再见 (Goodbye.)")
    panels = [
        _panel(
            scene,
            1,
            [
                {"speaker": "Mum", "line": "再见", "gloss": "Goodbye."},
                {"speaker": "Dad", "line": "你好", "gloss": "Hello."},
            ],
        )
    ]
    with pytest.raises(ScriptValidationError):
        validate_panels(scene, {"panels": panels}, film, blocklist(film.root))


def test_validate_panels_ignores_speaker_label_for_matching(vault):
    film = _film()
    scene = _scene(film, dialogue="- Dad: 你好 (Hello.)")
    panels = [_panel(scene, 1, [{"speaker": "Mum", "line": "你好", "gloss": "Hello."}])]
    assert validate_panels(scene, {"panels": panels}, film, blocklist(film.root)) == panels


def test_validate_panels_accepts_empty_dialogue(vault):
    film = _film()
    scene = _scene(film, dialogue="")
    panels = [_panel(scene, 1)]
    assert validate_panels(scene, {"panels": panels}, film, blocklist(film.root)) == panels


# ---- script_film -------------------------------------------------------------


def _wiki_id(link):
    match = re.search(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", link)
    return match.group(1).strip() if match else link.strip()


def _reply_for(scene, panel_count=1, spread=False):
    lines = dialogue_lines(scene.dialogue)
    panels = []
    for i in range(1, panel_count + 1):
        panels.append({
            "id": f"{scene.scene}-p{i}",
            "narration": f"Scene {scene.scene} panel {i}.",
            "dialogue": [],
            "shot": f"Shot {scene.scene} {i}.",
            "characters": [_wiki_id(scene.character)] if i == 1 and scene.character else [],
            "props": [{"id": _wiki_id(scene.prop), "form": "carried"}] if i == 1 and scene.prop else [],
        })
    if spread:
        for i, line in enumerate(lines):
            panels[min(i, panel_count - 1)]["dialogue"].append({"speaker": "Dad", "line": line, "gloss": "English gloss."})
    else:
        panels[0]["dialogue"] = [{"speaker": "Dad", "line": line, "gloss": "English gloss."} for line in lines]
    return {"panels": panels}


def _fake_post(replies, calls):
    queue = list(replies)

    def fake(url, headers, body):
        assert body["format"] == "json"
        calls.append((url, headers, body))
        return {"message": {"content": json.dumps(queue.pop(0), ensure_ascii=False)}}

    return fake


def _raising_post(url, headers, body):
    raise AssertionError("model must not be called")


def _set_section(path, heading, text):
    content = path.read_text(encoding="utf-8")
    pattern = re.compile(rf"(^## {re.escape(heading)}\n)(.*?)(?=^## |\Z)", re.S | re.M)
    new, count = pattern.subn(lambda m: m.group(1) + "\n" + text + "\n\n", content, count=1)
    assert count == 1
    path.write_text(new, encoding="utf-8")


def _outputs(vault):
    return vault / FILM / "book/script.json", vault / FILM / "book/script.md"


def _first_scene_path(vault):
    return load_film(FILM).scenes[0].path


def test_script_film_writes_valid_outputs_from_fake_replies(vault):
    first = _first_scene_path(vault)
    _set_section(first, "Dialogue", "- 你好\n- 再见")
    first.write_text(first.read_text(encoding="utf-8") + "\n## Other\nOTHER_TEXT\n", encoding="utf-8")
    film = load_film(FILM)
    replies = [_reply_for(film.scenes[0], 2, spread=True)] + [_reply_for(s) for s in film.scenes[1:]]
    calls = []
    report, ok = script_film(FILM, post_json=_fake_post(replies, calls))
    assert ok is True, report.markdown()
    assert len(calls) == len(film.scenes)
    for url, _headers, body in calls:
        assert url.endswith("/api/chat")
        assert body["format"] == "json"
        assert body["model"] == load_config().text_model
    json_path, md_path = _outputs(vault)
    text = json_path.read_text(encoding="utf-8")
    data = json.loads(text)
    title, logline = extract_title_logline(film.canvas)
    assert set(data) == {"film", "title", "logline", "scenes"}
    assert (data["film"], data["title"], data["logline"]) == ("001-walter-dad", title, logline)
    assert [s["scene"] for s in data["scenes"]] == [s.scene for s in film.scenes]
    total = 0
    for scene in data["scenes"]:
        assert set(scene) == {"scene", "title", "layer", "panels"}
        assert 1 <= len(scene["panels"]) <= 4
        for n, panel in enumerate(scene["panels"], start=1):
            assert set(panel) == {"id", "narration", "dialogue", "shot", "characters", "props"}
            assert panel["id"] == f"{scene['scene']}-p{n}"
            total += 1
    assert total <= 20
    assert [d["line"] for p in data["scenes"][0]["panels"] for d in p["dialogue"]] == ["你好", "再见"]
    assert "你好" in text
    first_prompt = calls[0][2]["messages"][0]["content"]
    # The prompt carries the Action without its [guess: …] markers (story_action).
    assert story_action(film.scenes[0].action) in first_prompt
    assert "Dialogue" in first_prompt
    assert logline in first_prompt
    assert film.cards["dad-v2"].prompt_text in first_prompt
    assert "Each panel shot must describe only framing, action, and setting." in first_prompt
    assert "OTHER_TEXT" not in first_prompt
    second_prompt = calls[1][2]["messages"][0]["content"]
    for key in ("id", "narration", "shot"):
        assert data["scenes"][0]["panels"][-1][key] in second_prompt
    md = md_path.read_text(encoding="utf-8")
    assert f"# {title}" in md
    assert logline in md
    for scene in data["scenes"]:
        assert md.count(f"## {scene['scene']} · {scene['title']}\n") == 1
        for panel in scene["panels"]:
            assert f"**{panel['id']}**" in md
            assert not re.search(rf"^#+ .*{re.escape(panel['id'])}", md, re.M)
    assert len([l for l in md.splitlines() if l.startswith("## ")]) == len(data["scenes"])


def test_script_film_skips_existing_pair_without_model_call(vault):
    json_path, md_path = _outputs(vault)
    json_path.parent.mkdir(parents=True)
    json_path.write_text("old json", encoding="utf-8")
    md_path.write_text("old md", encoding="utf-8")
    report, ok = script_film(FILM, force=False, post_json=_raising_post)
    assert ok is True
    assert json_path.read_text(encoding="utf-8") == "old json"
    assert md_path.read_text(encoding="utf-8") == "old md"
    assert any((r.status, r.item, r.note) == ("ok", "script", "exists") for r in report.rows)


def test_script_film_force_regenerates_pair(vault):
    json_path, md_path = _outputs(vault)
    json_path.parent.mkdir(parents=True)
    json_path.write_text("old json", encoding="utf-8")
    md_path.write_text("old md", encoding="utf-8")
    film = load_film(FILM)
    calls = []
    report, ok = script_film(FILM, force=True, post_json=_fake_post([_reply_for(s) for s in film.scenes], calls))
    assert ok is True, report.markdown()
    assert json_path.read_text(encoding="utf-8") != "old json"
    assert md_path.read_text(encoding="utf-8") != "old md"
    assert len(calls) == len(film.scenes)


def test_script_film_regenerates_when_one_output_missing(vault):
    json_path, md_path = _outputs(vault)
    json_path.parent.mkdir(parents=True)
    json_path.write_text("old json", encoding="utf-8")
    film = load_film(FILM)
    calls = []
    report, ok = script_film(FILM, post_json=_fake_post([_reply_for(s) for s in film.scenes], calls))
    assert ok is True, report.markdown()
    assert json_path.read_text(encoding="utf-8") != "old json"
    assert md_path.exists()
    assert len(calls) == len(film.scenes)


def test_script_film_missing_film_raises_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        script_film(tmp_path / "films/nope")


@pytest.mark.parametrize(
    "nodes, marker",
    [
        ([{"id": "other", "type": "text", "text": "# T\n\nLine"}], "title"),
        ([{"id": "title", "type": "text", "text": "# T\n\n"}], "logline"),
    ],
)
def test_script_film_rejects_missing_title_or_logline_without_writing(vault, nodes, marker):
    (vault / FILM / "story.canvas").write_text(json.dumps({"nodes": nodes, "edges": []}), encoding="utf-8")
    report, ok = script_film(FILM, post_json=_raising_post)
    assert ok is False
    assert not any(p.exists() for p in _outputs(vault))
    assert marker in report.markdown()


def test_script_film_zero_scenes_writes_empty_scenes_without_model_call(vault):
    for path in (vault / FILM / "scenes").glob("*.md"):
        path.unlink()
    report, ok = script_film(FILM, post_json=_raising_post)
    assert ok is True, report.markdown()
    json_path, md_path = _outputs(vault)
    assert json.loads(json_path.read_text(encoding="utf-8"))["scenes"] == []
    assert not [l for l in md_path.read_text(encoding="utf-8").splitlines() if l.startswith("## ")]


def test_script_film_rejects_unresolved_scene_link_before_model_call(vault):
    path = _first_scene_path(vault)
    path.write_text(path.read_text(encoding="utf-8").replace("[[dad-v2]]", "[[missing-card]]", 1), encoding="utf-8")
    report, ok = script_film(FILM, post_json=_raising_post)
    assert ok is False
    assert not any(p.exists() for p in _outputs(vault))
    assert "missing-card" in report.markdown()


def test_script_film_rejects_blocked_static_prompt_before_model_call(vault):
    path = _first_scene_path(vault)
    _set_section(path, "Action", "- Ben Stiller walks in.")
    report, ok = script_film(FILM, post_json=_raising_post)
    assert ok is False
    assert not any(p.exists() for p in _outputs(vault))
    assert "Ben Stiller" in report.markdown()


def test_script_film_accepts_scene_without_dialogue(vault):
    _set_section(_first_scene_path(vault), "Dialogue", "None.")
    film = load_film(FILM)
    calls = []
    report, ok = script_film(FILM, post_json=_fake_post([_reply_for(s) for s in film.scenes], calls))
    assert ok is True, report.markdown()
    data = json.loads(_outputs(vault)[0].read_text(encoding="utf-8"))
    assert all(p["dialogue"] == [] for p in data["scenes"][0]["panels"])


def _bad_first(scene, case):
    reply = _reply_for(scene, spread=True)
    panel = reply["panels"][0]
    if case == "bad-id":
        panel["id"] = "bad-id"
    elif case == "zero":
        reply["panels"] = []
    elif case == "five":
        reply = _reply_for(scene, 5, spread=True)
    elif case == "character":
        panel["characters"] = ["no-such-character"]
    elif case == "prop":
        panel["props"] = [{"id": "no-such-prop", "form": "x"}]
    elif case == "blocked":
        panel["shot"] = "Walter Mitty rides."
    elif case == "long":
        panel["narration"] = " ".join(["word"] * 41)
    elif case == "han":
        panel["narration"] = "你好"
    elif case == "dialogue":
        panel["dialogue"] = [{"speaker": "Dad", "line": "changed", "gloss": "Changed."}]
    return reply


@pytest.mark.parametrize(
    "case, marker",
    [
        ("bad-id", "bad-id"),
        ("zero", "0 panels"),
        ("five", "5 panels"),
        ("character", "no-such-character"),
        ("prop", "no-such-prop"),
        ("blocked", "Walter Mitty"),
        ("long", "41 words"),
        ("han", "Han"),
        ("dialogue", "dialogue"),
    ],
)
def test_script_film_reports_invalid_fake_replies_without_writing(vault, case, marker):
    film = load_film(FILM)
    replies = [_bad_first(film.scenes[0], case)] + [_reply_for(s) for s in film.scenes[1:]]
    report, ok = script_film(FILM, post_json=_fake_post(replies, []))
    assert ok is False
    assert not any(p.exists() for p in _outputs(vault))
    assert marker in report.markdown()


def test_script_film_rejects_more_than_20_panels(vault):
    film = load_film(FILM)
    counts = [4, 4, 4, 4, 4, 1]
    assert len(film.scenes) == len(counts)
    replies = [_reply_for(s, n, spread=True) for s, n in zip(film.scenes, counts)]
    report, ok = script_film(FILM, post_json=_fake_post(replies, []))
    assert ok is False
    assert not any(p.exists() for p in _outputs(vault))
    assert "20" in report.markdown()


# ---- CLI ---------------------------------------------------------------------


def test_build_parser_adds_script_command():
    from vdlc.__main__ import build_parser

    args = build_parser().parse_args(["script", "films/x", "--force"])
    assert (args.command, args.film, args.force) == ("script", "films/x", True)


def test_main_script_writes_outputs_and_exits_zero(vault, monkeypatch, capsys):
    from vdlc.__main__ import main

    film = load_film(FILM)
    monkeypatch.setattr("vdlc.script.post_json", _fake_post([_reply_for(s) for s in film.scenes], []))
    assert main(["script", str(vault / FILM)]) == 0
    assert all(p.exists() for p in _outputs(vault))
    out = capsys.readouterr().out
    assert "VDLC script" in out
    assert "| ok | script |" in out


def test_main_script_missing_film_exits_two(tmp_path, capsys):
    from vdlc.__main__ import main

    assert main(["script", str(tmp_path / "films/nope")]) == 2
    assert not (tmp_path / "films/nope/book").exists()
    assert "| fail | input |" in capsys.readouterr().out


def test_main_script_validation_failure_exits_one(vault, monkeypatch, capsys):
    from vdlc.__main__ import main

    film = load_film(FILM)
    replies = [_bad_first(film.scenes[0], "bad-id")] + [_reply_for(s) for s in film.scenes[1:]]
    monkeypatch.setattr("vdlc.script.post_json", _fake_post(replies, []))
    assert main(["script", str(vault / FILM)]) == 1
    assert not any(p.exists() for p in _outputs(vault))
    assert "| fail | script |" in capsys.readouterr().out


NARRATION_SENTENCE = (
    "Narration tells only the story: never mention the notebook, the sketch, labels, guesses or open "
    "questions, and never use quotation marks."
)


def test_story_action_removes_guess_marker_in_place():
    assert story_action("a [guess: near-miss] b") == "a b"


def test_story_action_removes_guess_marker_at_start():
    assert story_action("[guess: x] text") == " text"


@pytest.mark.parametrize("line", [
    "- Card ids for this scene: p1",
    "* Card ids for this scene",
    "  1. Card ids for this scene: p1",
])
def test_story_action_removes_card_ids_lines(line):
    assert story_action(f"first\n{line}\nlast") == "first\nlast"


@pytest.mark.parametrize("action", ["", "plain action\nsecond line", "- not a card id line"])
def test_story_action_leaves_clean_action_unchanged(action):
    assert story_action(action) == action


def test_scene_prompt_uses_story_action_for_s3_atrium(vault):
    film = _film()
    atrium = next(s for s in film.scenes if s.scene == "3")
    assert "[guess:" in atrium.action
    scene = _scene(film, action=atrium.action)
    prompt = scene_prompt(scene, film, "Title", "Logline.", [])
    assert story_action(scene.action) in prompt
    assert "[guess:" not in prompt
    assert NARRATION_SENTENCE in prompt


def test_scene_prompt_omits_card_ids_line(vault):
    film = _film()
    scene = _scene(film, action="First\n- Card ids for this scene: p1\nLast")
    prompt = scene_prompt(scene, film, "Title", "Logline.", [])
    assert "Card ids for this scene" not in prompt
    assert "First" in prompt
    assert "Last" in prompt


TITLE_CARD = "Title card: Everyone has a dream."


def _flagged_reply(scene):
    reply = _reply_for(scene)
    reply["panels"][0]["narration"] = TITLE_CARD
    return reply


def _narration_rows(report):
    return [(row.status, row.item, row.note) for row in report.rows if row.item.endswith(" narration")]


def test_script_film_retries_flagged_narration_once(vault):
    film = load_film(FILM)
    scene = film.scenes[0]
    panel_id = f"{scene.scene}-p1"
    replies = [_flagged_reply(scene), _reply_for(scene)] + [_reply_for(s) for s in film.scenes[1:]]
    calls = []
    report, ok = script_film(FILM, force=True, post_json=_fake_post(replies, calls))
    assert ok is True, report.markdown()
    json_path, md_path = _outputs(vault)
    assert json_path.is_file() and md_path.is_file()
    assert len(calls) == len(film.scenes) + 1
    assert _narration_rows(report) == []
    prompts = [body["messages"][0]["content"] for _url, _headers, body in calls]
    expected = f"Rewrite the narration; these panels contain planning notes: {panel_id}: title card"
    assert any(expected in prompt for prompt in prompts)


def test_script_film_stops_after_two_flagged_retries(vault):
    film = load_film(FILM)
    scene = film.scenes[0]
    panel_id = f"{scene.scene}-p1"
    replies = [_flagged_reply(scene) for _ in range(3)] + [_reply_for(s) for s in film.scenes[1:]]
    calls = []
    report, ok = script_film(FILM, force=True, post_json=_fake_post(replies, calls))
    assert ok is True, report.markdown()
    assert len(calls) == len(film.scenes) + 2
    assert _narration_rows(report) == [("warn", f"panel {panel_id} narration", "planning note: title card")]
    json_path, md_path = _outputs(vault)
    assert json_path.is_file() and md_path.is_file()


def test_script_film_keeps_last_valid_panels_when_retry_invalid(vault):
    film = load_film(FILM)
    scene = film.scenes[0]
    panel_id = f"{scene.scene}-p1"
    invalid = _reply_for(scene)
    invalid["panels"][0]["id"] = "not-a-panel"
    replies = [_flagged_reply(scene), invalid] + [_reply_for(s) for s in film.scenes[1:]]
    calls = []
    report, ok = script_film(FILM, force=True, post_json=_fake_post(replies, calls))
    assert ok is True, report.markdown()
    assert len(calls) == len(film.scenes) + 1
    assert ("warn", f"panel {panel_id} narration", "planning note: title card") in _narration_rows(report)
    json_path, _md_path = _outputs(vault)
    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert data["scenes"][0]["panels"][0]["narration"] == TITLE_CARD


def test_scene_prompt_includes_author_notes_when_section_exists(vault):
    film = _film()
    path = film.scenes[0].path
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n\n## Author notes\n\nOld.\n", encoding="utf-8")
    _set_section(path, "Author notes", "Keep the elevator silent.")
    film = _film()
    scene = film.scenes[0]
    title, logline = extract_title_logline(film.canvas)
    prompt = scene_prompt(scene, film, title, logline, [])
    assert "Author notes (follow them):\nKeep the elevator silent." in prompt
    assert prompt.endswith("\n" + NARRATION_SENTENCE)


def test_scene_prompt_omits_author_notes_when_section_absent(vault):
    film = _film()
    title, logline = extract_title_logline(film.canvas)
    prompt = scene_prompt(film.scenes[0], film, title, logline, [])
    assert "Author notes (follow them):" not in prompt

