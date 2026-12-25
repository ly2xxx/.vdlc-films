"""Everybody's voice and the mixed sound, with a voice model that only hums. Needs requirements-cartoon.txt and the shows' engine."""

import json
import shutil
from importlib.util import find_spec
from pathlib import Path
from typing import Any

import pytest

from vdlc_cartoon.acting import SOUNDS, acting_film
from vdlc_cartoon.book import CartoonInputError
from vdlc_cartoon.cast import cast_film, read_cast
from vdlc_cartoon.lines import lines_film, read_script

READY = all(find_spec(name) for name in ("numpy", "scipy", "soundfile", "vdlc_shows"))
pytestmark = pytest.mark.skipif(not READY, reason="needs requirements-cartoon.txt and the shows' engine")
if READY:
    import numpy as np
    import soundfile as sf

    from vdlc_cartoon import sound, timeline, voices

STUDIO = Path(__file__).parent / "studio"


def hum(text: str, pace: float) -> tuple[Any, int]:
    seconds = 0.06 * len(text) / pace
    t = np.arange(int(24000 * seconds)) / 24000
    return (0.5 * np.sin(2 * np.pi * 160 * t) * np.minimum(1, np.minimum(t, seconds - t) / 0.02)).astype(np.float32), 24000


def no_model(*_: object) -> dict[str, Any]:
    raise OSError("no network")


@pytest.fixture
def film(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    shutil.copytree(STUDIO, tmp_path, dirs_exist_ok=True)
    monkeypatch.chdir(tmp_path)
    film = Path("films/002-field-snail")
    cast_film(film)
    lines_film(film, post_json=no_model)
    acting_film(film, post_json=no_model)
    return film


def record(film: Path) -> dict[str, Any]:
    voices.voices_film(film, "out", speak=lambda chosen: dict.fromkeys(chosen, hum))
    return json.loads(Path("out/voices.json").read_text(encoding="utf-8"))


def line(who: str, number: int = 1, **change: Any) -> dict[str, Any]:
    return {"id": f"4-p1-{number}", "panel": "4-p1", "who": who, "text": "Who is there? Me.", "mood": "", "added": True} | change


def test_everybody_has_a_voice_of_their_own(film: Path) -> None:
    script = {"lines": [line("narrator"), line("brother+sister"), line("field-snail"), line("mum")]}
    chosen = voices.choose(script, read_cast(film), Path())
    assert list(chosen) == ["narrator", "brother", "sister", "field-snail", "mum"]
    assert len({entry["voice"] for entry in chosen.values()}) == 5
    assert chosen["narrator"] == {"voice": "bm_george", "pace": 0.92, "change": ""}
    assert chosen["brother"]["voice"] in voices.MEN and chosen["sister"]["voice"] in voices.WOMEN
    assert chosen["field-snail"]["change"] == "small" and chosen["mum"]["change"] == "muffled" and chosen["mum"]["voice"] in voices.WOMEN


def test_the_cast_file_decides_a_voice(film: Path) -> None:
    cast = read_cast(film)
    cast["voices"]["brother"] |= {"voice": "am_puck", "pace": 1.1, "change": "deep"}
    assert voices.choose({"lines": [line("brother")]}, cast, Path())["brother"] == {"voice": "am_puck", "pace": 1.1, "change": "deep"}
    cast["voices"]["sister"] |= {"pace": 1.2}   # only the pace: the voice is still chosen
    sister = voices.choose({"lines": [line("sister")]}, cast, Path())["sister"]
    assert sister["pace"] == 1.2 and sister["voice"] in voices.WOMEN
    cast["voices"]["brother"]["change"] = "robot"
    with pytest.raises(CartoonInputError, match="brother's voice"):
        voices.choose({"lines": [line("brother")]}, cast, Path())


def test_every_line_is_recorded_with_its_sentences(film: Path) -> None:
    recorded, script = record(film), read_script(film)
    assert list(recorded["lines"]) == [entry["id"] for entry in script["lines"]]
    for entry in script["lines"]:
        take = recorded["lines"][entry["id"]]
        said, rate = sf.read(f"out/voice/{entry['id']}.wav")
        assert rate == 24000 and len(said) / rate == pytest.approx(take["seconds"], abs=0.002)
        assert " ".join(part["text"] for part in take["parts"]) == entry["text"] and take["parts"][-1]["end"] <= take["seconds"] + 0.01


def test_a_small_voice_is_shorter_and_two_speak_together(tmp_path: Path) -> None:
    plain = {"voice": "x", "pace": 1.0, "change": ""}
    chosen = {"a": plain, "b": plain | {"change": "small"}, "c": plain | {"change": "deep"}, "d": plain | {"change": "muffled"}}
    script = {"lines": [line("a", 1), line("b", 2), line("c", 3), line("a+b", 4), line("d", 5)]}
    takes = voices.record(script, chosen, dict.fromkeys(chosen, hum), tmp_path)["lines"]
    long = {number: takes[f"4-p1-{number}"]["seconds"] for number in range(1, 6)}
    assert long[2] < long[1] < long[3] and long[4] == long[1] == long[5]


def test_the_mix_is_whole_and_never_clips(film: Path) -> None:
    record(film)
    report, clean = sound.sound_film(film, "out")
    plan = json.loads(Path("out/timeline.json").read_text(encoding="utf-8"))
    mixed, rate = sf.read("out/sound.wav", dtype="float32")
    assert clean and rate == 24000 and len(mixed) == plan["frames"] * 1000 and 0.3 < np.abs(mixed).max() <= 1.0
    assert plan["sounds"] and {entry["sound"] for entry in plan["sounds"]} <= set(sound.SOUNDS)
    for entry in plan["lines"]:
        assert max(entry["mouth"]) > 0.5 and entry["first"] == int(entry["start"] * 24)
        assert abs(len(entry["mouth"]) - (entry["end"] - entry["start"]) * 24) <= 2


@pytest.mark.parametrize("name", SOUNDS)
def test_every_sound_is_short_quiet_and_ends(name: str) -> None:
    made = sound.SOUNDS[name]()
    assert made.dtype == np.float32 and 0.3 < len(made) / 24000 < 4 and 0.05 < np.abs(made).max() <= 0.5
    assert np.abs(made[-240:]).max() < 0.12 and np.array_equal(made, sound.SOUNDS[name]())


def test_the_plan_knows_every_sound_and_the_shows_frame_rate() -> None:
    from vdlc_shows import timing
    assert set(SOUNDS) == set(sound.SOUNDS) and timeline.FPS == timing.FPS


def test_sound_without_voices_says_what_to_run(film: Path) -> None:
    with pytest.raises(CartoonInputError, match="run the voices step first"):
        sound.sound_film(film, "nowhere")
