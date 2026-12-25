"""The command, its report and its exit codes."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from vdlc_explain.__main__ import main
from vdlc_explain.scan import outline, scan

ROOT = Path(__file__).resolve().parents[2]


def test_the_command_says_what_can_be_seen(repository, tmp_path: Path, capsys) -> None:
    root = repository()
    assert main(["--root", str(root), "scan", "--out", str(tmp_path / "o.txt"), "--read", "web/server.js"]) == 0
    said = capsys.readouterr().out
    assert "6 can be read" in said and "node_modules" in said and "0 files are cut, 0 paths not read" in said
    assert (tmp_path / "o.txt").read_text(encoding="utf-8") == outline(root)


def test_what_is_cut_is_counted(repository) -> None:
    root = repository({"README.md": "word " * 20_000, **{f"notes/{n}/story.md": "# A story\n" for n in range(13)}})
    report, clean = scan(root, paths=[f"notes/{n}/story.md" for n in range(13)])
    said = report.markdown()
    assert clean and "10 files are only counted in their folder" in said and "the README is cut" in said and "1 paths not read" in said


def test_the_exit_codes(repository, tmp_path: Path, capsys) -> None:
    root, empty = repository(), repository({}, "empty")
    assert main(["--root", str(root), "scan", "--read", "../x"]) == 1 and "not a file that may be read" in capsys.readouterr().out
    assert main(["--root", str(empty), "scan"]) == 1
    assert main(["--root", str(root), "scan", "--focus", "nowhere"]) == 2 and "no folder nowhere" in capsys.readouterr().out
    assert main(["--root", str(tmp_path / "missing"), "scan"]) == 2
    with pytest.raises(SystemExit) as wrong:
        main([])
    assert wrong.value.code == 2


def test_code_is_read_and_never_run(repository, tmp_path: Path) -> None:
    mark = tmp_path / "ran"
    root = repository({name: f"open({str(mark)!r}, 'w')\n" for name in ("conftest.py", "setup.py", "yaml.py", "vdlc/__init__.py", "main.py")})
    done = subprocess.run([sys.executable, "-P", "-m", "vdlc_explain", "scan"], cwd=root, capture_output=True, text=True,
                          env={**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, [str(ROOT), os.environ.get("PYTHONPATH", "")]))})
    assert done.returncode == 0 and "5 can be read" in done.stdout and not mark.exists(), done.stderr


def test_the_older_packages_know_nothing_of_it() -> None:
    for package in ("vdlc", "vdlc_cartoon"):
        for path in (Path(__import__(package).__file__).parent).glob("*.py"):
            assert "vdlc_explain" not in path.read_text(encoding="utf-8"), path
