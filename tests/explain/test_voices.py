"""The voices: every line of both films is recorded once, and only when the map still says it. An invented voice, no voice model."""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.explain.test_lines import film
from tests.explain.test_map_check import Model, mapped
from vdlc_explain.__main__ import build_parser
from vdlc_explain.lines import FILMS, lines_repo, read_lines


@pytest.fixture
def sound() -> Any:
    """The module, where its packages are: explain-tests.yml has them all."""
    for package in ("numpy", "scipy", "soundfile", "vdlc_shows"):
        pytest.importorskip(package)
    from vdlc_explain import sound as module
    return module


@pytest.fixture
def root(repository, sound: Any, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository with a map and the words of both films. A voice is a hum, as long as its text."""
    folder = repository()
    mapped(folder)
    assert lines_repo(folder, post_json=Model(film(), film("developer")))[1]
    import numpy as np
    import soundfile as sf
    from vdlc_shows.sfx import RATE as rate

    def record(script: dict[str, Any], voices: dict[str, Any], speak: Any, out: Path) -> dict[str, Any]:
        out.mkdir(parents=True, exist_ok=True)
        found = {}
        for line in script["lines"]:
            assert line["who"] in voices and set(line) == {"id", "who", "text", "mood"}
            t = np.arange(int(rate * max(0.4, 0.05 * len(line["text"])))) / rate
            sf.write(out / f"{line['id']}.wav", (0.3 * np.sin(2 * np.pi * 180 * t)).astype(np.float32), rate)
            found[line["id"]] = {"seconds": len(t) / rate, "parts": [{"text": line["text"], "start": 0.0, "end": len(t) / rate}]}
        return {"lines": found}

    monkeypatch.setattr(sound.cast, "record", record)
    monkeypatch.setattr(sound.cast, "speakers", lambda voices: None)
    return folder


def test_the_command_has_a_folder_for_what_is_never_committed() -> None:
    assert build_parser().parse_args(["voices"]).out == "explain-work" and build_parser().parse_args(["voices", "--out", "x"]).out == "x"


def test_every_line_is_recorded(root: Path, sound: Any, tmp_path: Path) -> None:
    out = tmp_path / "work"
    report, clean = sound.voices_repo(root, out)
    lines = [line for name in FILMS for line in read_lines(root, name)]
    assert clean and {path.stem for path in (out / "voice").glob("*.wav")} == {str(line["id"]) for line in lines}, report.markdown()
    kept = json.loads((out / "voices.json").read_text(encoding="utf-8"))
    assert kept["said"] == {str(line["id"]): line["text"] for line in lines} and set(kept["lines"]) == set(kept["said"])


def test_a_line_that_no_longer_stands_is_not_recorded(root: Path, sound: Any, tmp_path: Path) -> None:
    path = root / "docs/explain/map.json"
    made = json.loads(path.read_text())
    made["decisions"] = []
    path.write_text(json.dumps(made))
    report, clean = sound.voices_repo(root, tmp_path / "work")
    assert not clean and "no scene gate:1 any more" in report.markdown() and not (tmp_path / "work").exists()
