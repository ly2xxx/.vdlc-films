"""The stills. The browser test needs Chrome and requirements-cartoon.txt; the other fakes the drawing."""

import shutil
from pathlib import Path
from typing import Any

import pytest

from vdlc_cartoon import frames
from vdlc_cartoon.acting import acting_film
from vdlc_cartoon.cast import cast_film
from vdlc_cartoon.lines import lines_film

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
    assert frames.stills_film(film)[1] and not old.exists()
    assert [path.stem for _, path in asked][:2] == ["1-p1", "1-p2"] and len(asked) == 14
    assert [t for t, _ in asked] == sorted(t for t, _ in asked)


def test_chrome_draws(film: Path) -> None:
    pytest.importorskip("playwright")
    from PIL import Image
    assert frames.stills_film(film)[1]
    stills = sorted((film / "cartoon/stills").glob("*.jpg"))
    assert len(stills) == 14
    for still in stills:
        with Image.open(still) as image:
            assert image.size == (1280, 720) and len(image.convert("RGB").getcolors(1 << 24)) > 50
