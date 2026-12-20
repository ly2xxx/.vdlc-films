import shutil
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _clear_github_step_summary(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep every test from appending to a real GitHub job summary."""
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)


@pytest.fixture
def vault(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A temporary repository root holding copies of film 001 and cards/."""
    repo = Path(__file__).resolve().parents[1]
    (tmp_path / "films").mkdir()
    shutil.copytree(repo / "films/001-walter-dad", tmp_path / "films/001-walter-dad")
    shutil.copytree(repo / "cards", tmp_path / "cards")
    monkeypatch.chdir(tmp_path)
    return tmp_path
