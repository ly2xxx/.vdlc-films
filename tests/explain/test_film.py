"""The films: a few grey pictures instead of drawn ones, but the real renderer and the real checks."""

import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.explain.test_lines import film
from tests.explain.test_map_check import Model
from tests.explain.test_voices import root, sound   # both are fixtures
from vdlc_explain.__main__ import build_parser, main
from vdlc_explain.lines import lines_repo
from vdlc_explain.scan import ExplainInputError

__all__ = ["root", "sound"]


@pytest.fixture
def films(sound: Any) -> Any:
    from vdlc_explain import film as module
    return module


def test_the_command_reads_the_folder_of_the_sound() -> None:
    assert build_parser().parse_args(["film"]).out == build_parser().parse_args(["sound"]).out


@pytest.mark.parametrize(("repository_name", "name"), [("ada/Lunch-Box", "lunch-box-for-everyone.mp4"), ("y/.vdlc-films", "vdlc-films-for-everyone.mp4"), ("a_b/../x$(y)", "x-y-for-everyone.mp4"), ("..", "repository-for-everyone.mp4")])
def test_the_videos_name_is_a_plain_file_name(films: Any, repository_name: str, name: str) -> None:
    assert films.video_name(repository_name, "everyone") == name and films.video_name(repository_name, "developer") == name.replace("everyone", "developers")


def test_no_film_without_its_sound(root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--root", str(root), "film", "--out", str(tmp_path)]) == 2 and "run the sound step first" in capsys.readouterr().out
    assert not list(tmp_path.glob("*.mp4"))


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_a_film_of_grey_pictures(root: Path, sound: Any, films: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from PIL import Image
    grey = tmp_path / "grey.jpg"
    Image.new("RGB", (1280, 720), "#888888").save(grey)
    monkeypatch.setattr(films, "shoot", lambda stage, shots: [shutil.copy(grey, path) for _, path in shots])
    assert lines_repo(root, films_for="everyone", post_json=Model(film()))[1]
    out = tmp_path / "work"
    assert sound.voices_repo(root, out)[1] and sound.sound_repo(root, out)[1]
    report, clean = films.film_repo(root, out)
    videos = [path.name for path in out.glob("*.mp4")]
    assert clean and videos == [row.item for row in report.rows] and len(videos) == 1 and videos[0].endswith("-for-everyone.mp4")
    assert "MB" in report.rows[0].note and "LUFS" in report.rows[0].note and films.look(out / videos[0])[1]
    monkeypatch.setattr(films, "look", lambda video: (3.0, True))
    assert not films.film_repo(root, out)[1]
    monkeypatch.setattr(films, "to_make", lambda root: (_ for _ in ()).throw(ExplainInputError("no lines")))
    with pytest.raises(ExplainInputError):
        films.film_repo(root, out)
