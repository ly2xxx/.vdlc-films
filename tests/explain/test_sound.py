"""The sound: voices, effects and music of a whole film, as long as its picture."""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.explain.test_voices import root, sound   # both are fixtures
from vdlc_explain.__main__ import build_parser, main
from vdlc_explain.lines import FILMS, read_lines
from vdlc_explain.map import read_map
from vdlc_explain.timeline import silent, timeline

__all__ = ["root", "sound"]


def test_the_command_reads_the_folder_of_the_voices() -> None:
    assert build_parser().parse_args(["sound"]).out == build_parser().parse_args(["voices"]).out


def test_both_films_get_their_sound(root: Path, sound: Any, tmp_path: Path) -> None:
    np, sf, RATE = sound.np, sound.sf, sound.RATE
    out = tmp_path / "work"
    assert sound.voices_repo(root, out)[1]
    report, clean = sound.sound_repo(root, out)
    assert clean and [row.item for row in report.rows] == list(FILMS)
    for name in FILMS:
        plan = json.loads((out / f"{name}.timeline.json").read_text())
        heard, rate = sf.read(out / f"{name}.wav", dtype="float32")
        assert rate == RATE and len(heard) == plan["frames"] * RATE // 24 and 0.2 < np.abs(heard).max() <= 1.0
        for line in plan["lines"]:
            part = heard[int(line["start"] * RATE):int(line["end"] * RATE)]
            assert np.sqrt(np.mean(part ** 2)) > 0.05 and line["mouth"] and max(line["mouth"]) > 0.3 and line["first"] == int(line["start"] * 24)


def test_a_line_changed_after_the_recording_is_noticed(root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "work"
    assert main(["--root", str(root), "sound", "--out", str(out)]) == 2 and "run the voices step first" in capsys.readouterr().out
    assert main(["--root", str(root), "voices", "--out", str(out)]) == 0
    assert main(["--root", str(root), "lines", "--reply", "/line 1 Something else entirely."]) == 0
    assert main(["--root", str(root), "sound", "--out", str(out)]) == 2 and "has changed since it was recorded" in capsys.readouterr().out


def test_the_music_is_softer_under_the_voice(root: Path, sound: Any) -> None:
    np, RATE = sound.np, sound.RATE
    lines = read_lines(root, "everyone")
    plan = timeline(read_map(root), "everyone", lines, silent(lines))
    n = plan["frames"] * RATE // 24
    tune = sound._tune(plan, n)
    assert len(tune) == n and np.isfinite(tune).all() and np.abs(tune[:RATE]).max() > 0.5
    on = np.zeros(n, bool)
    on[2 * RATE:4 * RATE] = True
    smooth = sound._smooth(on)
    assert len(smooth) == n and smooth[3 * RATE] == 1 and smooth[0] == 0 and smooth[5 * RATE] == 0 and np.abs(np.diff(smooth)).max() < 0.001


def test_every_sound_is_short_and_ends(sound: Any) -> None:
    np, RATE = sound.np, sound.RATE
    for name, make in sound.SOUNDS.items():
        made = make()
        assert np.isfinite(made).all() and 0.05 < np.abs(made).max() <= 1.01 and len(made) < 4 * RATE, name
