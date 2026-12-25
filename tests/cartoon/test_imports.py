"""The cartoon uses the book's code, never the reverse, and nothing that needs a browser or a voice model."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def loaded(module: str) -> set[str]:
    run = subprocess.run([sys.executable, "-c", f"import sys, {module}; print(*sys.modules)"], cwd=ROOT,
                         capture_output=True, text=True, check=True)
    return set(run.stdout.split())


def test_vdlc_does_not_import_vdlc_cartoon() -> None:
    assert "vdlc_cartoon" not in loaded("vdlc.__main__")
    assert not [path.name for path in (ROOT / "vdlc").glob("*.py") if "vdlc_cartoon" in path.read_text(encoding="utf-8")]


def test_cartoon_package_imports_without_browser_or_voices() -> None:
    assert not loaded("vdlc_cartoon.cast") & {"playwright", "numpy", "kokoro_onnx", "vdlc_shows"}
