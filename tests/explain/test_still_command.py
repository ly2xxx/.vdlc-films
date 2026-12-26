"""The command stills: a picture of each scene, with no voice recorded."""

import os
import shutil
from pathlib import Path

import pytest

from tests.explain.test_lines import film, root   # root is the fixture
from tests.explain.test_map_check import Model
from vdlc_cartoon import frames
from vdlc_explain.__main__ import main
from vdlc_explain.lines import lines_repo

__all__ = ["root"]


@pytest.fixture
def shots(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """No browser: what would be drawn, and an empty file for it."""
    found: list[Path] = []

    def shoot(stage, moments) -> None:
        for at, path in moments:
            assert "<text" in stage.svg(at)
            path.write_bytes(b"")
            found.append(path)
    monkeypatch.setattr(frames, "shoot", shoot)
    return found


def test_both_films_become_pictures(root: Path, shots: list[Path], tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    lines_repo(root, post_json=Model(film(), film("developer")))
    before = sorted(path for path in root.rglob("*") if ".git" not in path.parts)
    assert main(["--root", str(root), "stills", "--out", str(tmp_path / "work")]) == 0
    assert [path.name for path in shots if path.name.startswith("everyone")] == ["everyone-01-door.jpg", "everyone-02-belt1-1.jpg", "everyone-03-gate1.jpg", "everyone-04-rooms-1.jpg", "everyone-05-end.jpg"]
    assert any(path.name.endswith("-desk.jpg") for path in shots) and "seconds" in capsys.readouterr().out
    assert sorted(path for path in root.rglob("*") if ".git" not in path.parts) == before, "nothing beside the guide's own files"


def test_pictures_of_an_earlier_run_go(root: Path, shots: list[Path], tmp_path: Path) -> None:
    lines_repo(root, films_for="everyone", post_json=Model(film()))
    (tmp_path / "stills").mkdir()
    (tmp_path / "stills/developer-01-door.jpg").write_bytes(b"old")
    assert main(["--root", str(root), "stills", "--out", str(tmp_path)]) == 0
    assert {path.name for path in (tmp_path / "stills").iterdir()} == {path.name for path in shots} and all(path.name.startswith("everyone") for path in shots)


def test_it_needs_lines(root: Path, repository, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--root", str(root), "stills", "--out", str(tmp_path / "work")]) == 2 and "write the lines first" in capsys.readouterr().out
    assert main(["--root", str(repository(name="bare")), "stills", "--out", str(tmp_path / "work")]) == 2 and "make the map first" in capsys.readouterr().out


@pytest.mark.skipif(not (os.environ.get("VDLC_CHROME") or shutil.which("google-chrome")), reason="needs Chrome")
def test_a_real_picture(root: Path, tmp_path: Path) -> None:
    pytest.importorskip("playwright")
    from PIL import Image
    lines_repo(root, films_for="everyone", post_json=Model(film()))
    assert main(["--root", str(root), "stills", "--out", str(tmp_path)]) == 0
    with Image.open(tmp_path / "stills/everyone-01-door.jpg") as picture:
        assert picture.size == (1280, 720) and len(picture.convert("RGB").getcolors(1 << 20) or []) > 20
