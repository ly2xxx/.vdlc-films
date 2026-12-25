"""The commands that need more packages, and the files that bring them."""

import re
import sys
from pathlib import Path

import pytest
import yaml

from vdlc_cartoon.__main__ import build_parser, main

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("name", ["voices", "sound"])
def test_voices_and_sound_take_a_film_and_a_folder(name: str) -> None:
    args = build_parser().parse_args([name, "films/001", "--out", "x"])
    assert (args.command, args.film, args.out) == (name, "films/001", "x")
    assert build_parser().parse_args([name, "films/001"]).out is None


@pytest.mark.parametrize("name", ["voices", "sound"])
def test_without_a_film_or_the_packages_it_says_so(name: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([name, str(tmp_path / "missing"), "--out", str(tmp_path / "out")]) == 2
    said = capsys.readouterr().out
    assert "fail" in said and "input" in said and not list(tmp_path.rglob("*.json")) and not list(tmp_path.rglob("*.wav"))


def test_a_missing_package_names_the_file_to_install(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setitem(sys.modules, "vdlc_cartoon.voices", None)
    assert main(["voices", "films/001"]) == 2 and "install requirements-cartoon.txt" in capsys.readouterr().out


def test_the_packages_are_pinned_and_come_after_the_books() -> None:
    rows = (ROOT / "requirements-cartoon.txt").read_text(encoding="utf-8").splitlines()
    assert "-r requirements.txt" in rows
    for package in ("numpy", "scipy", "soundfile", "kokoro-onnx", "playwright"):
        assert len([row for row in rows if re.fullmatch(rf"{re.escape(package)}==[\d.]+", row)]) == 1, package


def test_the_preparation_names_the_shows_engine_by_its_commit() -> None:
    action = yaml.safe_load((ROOT / ".github/actions/cartoon-prepare/action.yml").read_text(encoding="utf-8"))
    steps = {step["name"]: step for step in action["runs"]["steps"]}
    assert steps["Set up Python"]["with"]["python-version"] == "3.12"
    assert steps["Install ffmpeg"]["if"] == "inputs.tools == 'true'"
    install = steps["Install the packages and the shows' engine"]
    assert re.fullmatch(r"[0-9a-f]{40}", install["env"]["SHOWS"]) and "requirements-cartoon.txt" in install["run"] and "PYTHONPATH=" in install["run"]


def test_the_cartoon_tests_run_on_pull_requests_and_feature_branches() -> None:
    flow = yaml.safe_load((ROOT / ".github/workflows/cartoon-tests.yml").read_text(encoding="utf-8"))
    when = flow.get("on", flow.get(True))   # YAML reads a bare "on" as true
    assert "pull_request" in when and when["push"]["branches"] == ["main", "feature/**"]
    steps = flow["jobs"]["tests"]["steps"]
    assert steps[1]["uses"] == "./.github/actions/cartoon-prepare" and "python -m pytest -q tests/cartoon" in steps[-1]["run"]
