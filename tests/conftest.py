import shutil
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _clear_github_step_summary(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep every test from appending to a real GitHub job summary."""
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)


@pytest.fixture(autouse=True)
def _default_gemini_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Start every test in Gemini mode; sketch-mode tests remove the key."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")


@pytest.fixture
def vault(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A temporary content repository holding copies of film 001 and cards/.

    The sample studio lives in tests/fixtures/studio; the real films are in the
    content repository (ly2xxx/yang_film_studio)."""
    repo = Path(__file__).resolve().parent / "fixtures/studio"
    (tmp_path / "films").mkdir()
    shutil.copytree(repo / "films/001-walter-dad", tmp_path / "films/001-walter-dad")
    shutil.copytree(repo / "cards", tmp_path / "cards")
    monkeypatch.chdir(tmp_path)
    return tmp_path
