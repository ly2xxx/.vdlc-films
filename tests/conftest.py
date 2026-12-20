import shutil
from pathlib import Path

import pytest


@pytest.fixture
def vault(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A temporary repository root holding copies of film 001 and cards/."""
    repo = Path(__file__).resolve().parents[1]
    (tmp_path / "films").mkdir()
    shutil.copytree(repo / "films/001-walter-dad", tmp_path / "films/001-walter-dad")
    shutil.copytree(repo / "cards", tmp_path / "cards")
    monkeypatch.chdir(tmp_path)
    return tmp_path
