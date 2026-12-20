import json
import re

import pytest

from vdlc.__main__ import main
from vdlc.config import ConfigError

FILM = "films/001-walter-dad"
ARGS = ["check", FILM]


def _scene(order_scene_body):
    order, scene, body = order_scene_body
    return (
        "---\ntype: scene\nfilm: 001-walter-dad\n"
        f"scene: \"{scene}\"\ntitle: Test\nlayer: reality\norder: {order}\n"
        "character: \"\"\nprop: \"\"\nstyle: \"\"\nsketch: \"../sketches/s1-dinner.jpg\"\nstatus: draft\n---\n\n"
        f"# Test\n\n## Action\n\n{body}\n"
    )


def test_check_clean_film_001_exits_zero_and_emits_markdown(vault, capsys, monkeypatch):
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    assert main(ARGS) == 0
    out = capsys.readouterr().out
    assert out.startswith("# VDLC check:")
    assert "| fail |" not in out


def test_check_appends_same_markdown_to_summary(vault, capsys, monkeypatch):
    summary = vault / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    main(ARGS)
    assert summary.read_text(encoding="utf-8") == capsys.readouterr().out


def test_missing_card_link_fails(vault, capsys):
    path = vault / FILM / "scenes/s1-dinner.md"
    text = path.read_text(encoding="utf-8")
    new = text.replace("[[dad-v2]]", "[[missing-card]]", 1)
    assert new != text
    path.write_text(new, encoding="utf-8")
    assert main(ARGS) == 1
    out = capsys.readouterr().out
    assert "| fail |" in out
    assert "missing-card" in out
    assert "character" in out


def test_missing_sketch_file_fails(vault, capsys):
    path = vault / FILM / "scenes/s1-dinner.md"
    text = path.read_text(encoding="utf-8")
    new = re.sub(r"^sketch:.*$", 'sketch: "../sketches/missing.jpg"', text, count=1, flags=re.MULTILINE)
    assert new != text
    path.write_text(new, encoding="utf-8")
    assert main(ARGS) == 1
    out = capsys.readouterr().out
    assert "| fail |" in out
    assert "missing.jpg" in out


def test_missing_canvas_file_fails(vault, capsys):
    path = vault / FILM / "story.canvas"
    canvas = json.loads(path.read_text(encoding="utf-8"))
    node = next(n for n in canvas["nodes"] if n["type"] == "file")
    node["file"] = "films/001-walter-dad/sketches/missing.jpg"
    path.write_text(json.dumps(canvas), encoding="utf-8")
    assert main(ARGS) == 1
    out = capsys.readouterr().out
    assert "| fail |" in out
    assert "missing.jpg" in out
    assert node["id"] in out


def test_blocked_term_in_any_card_prompt_fails(vault, capsys):
    (vault / "cards/characters/bad-card.md").write_text(
        "---\ntype: character\nid: bad-card\nface_refs: []\n---\n\n# Bad\n\n"
        "## Prompt text (compiled into every shot)\n\n> Ben Stiller\n",
        encoding="utf-8",
    )
    assert main(ARGS) == 1
    out = capsys.readouterr().out
    assert "| fail |" in out
    assert "bad-card" in out
    assert "Ben Stiller" in out


def test_guess_marker_warns_without_failing(vault, capsys):
    (vault / FILM / "scenes/zz-guess.md").write_text(_scene((99, "ZZ", "Something [guess: test]")), encoding="utf-8")
    assert main(ARGS) == 0
    out = capsys.readouterr().out
    assert "| warn |" in out
    assert "ZZ" in out
    assert "1 guess markers" in out


def test_no_guess_marker_adds_no_warning_row(vault, capsys):
    (vault / FILM / "scenes/zz-no-guess.md").write_text(_scene((99, "ZZ", "Nothing uncertain here.")), encoding="utf-8")
    assert main(ARGS) == 0
    assert "ZZ" not in capsys.readouterr().out


def test_check_without_canvas_does_not_fail_for_absent_canvas(vault, capsys):
    (vault / FILM / "story.canvas").unlink()
    assert main(ARGS) == 0
    assert "| fail |" not in capsys.readouterr().out


def test_check_missing_film_argument_exits_2(vault):
    with pytest.raises(SystemExit) as exc:
        main(["check"])
    assert exc.value.code == 2


def test_check_missing_film_exits_2(tmp_path, capsys):
    assert main(["check", str(tmp_path / "films/missing")]) == 2
    assert "not found" in capsys.readouterr().out


@pytest.fixture(scope="session")
def real_summary(tmp_path_factory):
    import os

    path = tmp_path_factory.mktemp("summary") / "summary.md"
    path.write_bytes(b"")
    old = os.environ.get("GITHUB_STEP_SUMMARY")
    os.environ["GITHUB_STEP_SUMMARY"] = str(path)
    yield path
    if old is None:
        os.environ.pop("GITHUB_STEP_SUMMARY", None)
    else:
        os.environ["GITHUB_STEP_SUMMARY"] = old


def test_autouse_fixture_keeps_real_summary_empty(real_summary):
    main(["check", "films/001-walter-dad"])
    assert real_summary.read_bytes() == b""


def test_main_config_error_exits_2(vault, capsys, monkeypatch):
    import vdlc.__main__ as main_module

    def fail(*args, **kwargs):
        raise ConfigError("VDLC_IMAGE_BACKEND=wat is invalid")

    monkeypatch.setattr(main_module, "refs_film", fail)
    assert main_module.main(["refs", FILM]) == 2
    out = capsys.readouterr().out
    assert "| fail |" in out
    assert "input" in out
    assert "VDLC_IMAGE_BACKEND=wat" in out
