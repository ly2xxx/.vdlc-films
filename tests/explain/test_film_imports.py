"""Only the commands for sound and film need their packages; every other one runs without them."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HEAVY = ("numpy", "scipy", "soundfile", "vdlc_shows", "kokoro_onnx", "playwright")


def alone(code: str) -> subprocess.CompletedProcess[str]:
    """In a Python of its own, where none of the packages can be found."""
    block = f"import sys\nfor name in {HEAVY!r}: sys.modules[name] = None\n"
    return subprocess.run([sys.executable, "-c", block + code], capture_output=True, text=True, env=os.environ | {"PYTHONPATH": os.pathsep.join([str(ROOT), os.environ.get("PYTHONPATH", "")])}, timeout=60)


def test_the_command_line_opens_without_them() -> None:
    done = alone("import vdlc_explain.__main__ as main\nmain.build_parser()\nassert not {'vdlc_explain.sound', 'vdlc_explain.film'} & set(sys.modules)\n")
    assert done.returncode == 0, done.stderr


@pytest.mark.parametrize("command", ["page", "stills", "scan"])
def test_the_other_commands_run_without_them(command: str, tmp_path: Path) -> None:
    done = alone(f"from vdlc_explain.__main__ import main\nraise SystemExit(main(['--root', {str(tmp_path)!r}, {command!r}]))\n")
    assert done.returncode == 2 and "Traceback" not in done.stderr, done.stderr


@pytest.mark.parametrize("command", ["voices", "sound", "film"])
def test_these_need_them(command: str, tmp_path: Path) -> None:
    done = alone(f"from vdlc_explain.__main__ import main\nraise SystemExit(main(['--root', {str(tmp_path)!r}, {command!r}]))\n")
    assert done.returncode == 1 and "ModuleNotFoundError" in done.stderr
