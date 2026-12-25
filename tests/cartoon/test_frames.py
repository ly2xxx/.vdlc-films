"""Stills and the finished film. The browser test needs Chrome and requirements-cartoon.txt; the others fake the drawing."""

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from vdlc_cartoon import frames
from vdlc_cartoon.__main__ import main
from vdlc_cartoon.acting import acting_film, read_acting
from vdlc_cartoon.cast import cast_film, read_cast
from vdlc_cartoon.lines import lines_film, read_script
from vdlc_cartoon.timeline import silent, timeline

STUDIO = Path(__file__).parent / "studio"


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


def test_a_still_of_every_picture_without_any_sound(film: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    asked = []
    monkeypatch.setattr(frames, "shoot", lambda stage, moments: asked.extend(moments))
    old = film / "cartoon/stills/old.jpg"
    old.parent.mkdir(parents=True)
    old.write_bytes(b"")
    assert main(["film", str(film), "--stills"]) == 0 and not old.exists()
    assert [path.stem for _, path in asked][:2] == ["1-p1", "1-p2"] and len(asked) == 14
    assert [t for t, _ in asked] == sorted(t for t, _ in asked)


def test_the_film_needs_its_sound_first(film: Path, capsys: pytest.CaptureFixture[str]) -> None:
    pytest.importorskip("vdlc_shows.film")
    assert main(["film", str(film)]) == 2 and "run the sound step first" in capsys.readouterr().out


def test_the_film_goes_to_the_work_folder_only(film: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    np, sf = pytest.importorskip("numpy"), pytest.importorskip("soundfile")
    shows_film = pytest.importorskip("vdlc_shows.film")
    script = read_script(film)
    plan = timeline(script, silent(script), read_acting(film, script, read_cast(film)))
    plan["frames"] = 5
    Path("work").mkdir()
    Path("work/timeline.json").write_text(json.dumps(plan), encoding="utf-8")
    sf.write("work/sound.wav", np.zeros(5000, np.float32), 24000)
    drawn, joined = [], []
    monkeypatch.setattr(frames, "shoot", lambda stage, moments: drawn.extend(path.name for _, path in moments))
    monkeypatch.setattr(shows_film, "render", lambda pictures, sound, count, out: (joined.append((len(sound), count)), Path(out).write_bytes(b"mp4")))
    monkeypatch.setattr(shows_film, "loudness", lambda video: "-16 LUFS")
    assert main(["film", str(film), "--out", "work"]) == 0
    assert drawn == [f"{number}.jpg" for number in range(5)] and joined == [(5000, 5)]
    assert Path("work/field-snail-cartoon.mp4").read_bytes() == b"mp4" and sorted(path.name for path in Path("work").iterdir()) == [
        "field-snail-cartoon.mp4", "sound.wav", "timeline.json"]
    assert not [path for path in film.rglob("*") if path.suffix in (".mp4", ".wav")]


def test_stills_of_a_missing_film_leave_nothing(tmp_path: Path) -> None:
    assert main(["film", str(tmp_path / "missing"), "--stills"]) == 2 and not (tmp_path / "missing").exists()


def test_the_video_has_the_film_name() -> None:
    assert frames.video_name("002-field-snail") == "field-snail-cartoon.mp4"


def test_chrome_draws_and_ffmpeg_joins(film: Path) -> None:
    pytest.importorskip("playwright")
    np = pytest.importorskip("numpy")
    shows_film = pytest.importorskip("vdlc_shows.film")
    from PIL import Image
    assert main(["film", str(film), "--stills"]) == 0
    stills = sorted((film / "cartoon/stills").glob("*.jpg"))
    assert len(stills) == 14
    for still in stills:
        with Image.open(still) as image:
            assert image.size == (1280, 720) and len(image.convert("RGB").getcolors(1 << 24)) > 50
            image.convert("RGB").save(f"{stills.index(still)}.jpg")
    shows_film.render(frames._Frames(Path()), np.zeros(14 * 1000, np.float32), 14, Path("short.mp4"))
    assert Path("short.mp4").stat().st_size > 5000
