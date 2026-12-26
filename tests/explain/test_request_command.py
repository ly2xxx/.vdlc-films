"""The command request, as a workflow runs it: an event file in, outputs for the jobs that follow out."""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.explain.test_request import PULL, comment, issue
from vdlc_explain.__main__ import main


def run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, event: dict[str, Any], pull: dict[str, Any] | None = None) -> tuple[int, str]:
    for name, value in (("event.json", event), ("pull.json", pull)):
        (tmp_path / name).write_text(json.dumps(value))
    out = tmp_path / "out"
    out.write_text("")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(tmp_path / "event.json"))
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    monkeypatch.delenv("PRIVATE_OK", raising=False)
    root = tmp_path / "root"
    root.mkdir(exist_ok=True)
    return main(["--root", str(root), "request", "--pull", str(tmp_path / "pull.json")]), out.read_text()


def test_the_answer_goes_to_the_jobs_that_follow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    code, out = run(tmp_path, monkeypatch, issue("focus: web"))
    assert code == 0 and "\nstart\n" in out and "\nweb\n" in out and "\n3\n" in out
    code, out = run(tmp_path, monkeypatch, comment("/film"), PULL)
    assert code == 2 and "start a new guide" in out and "\n7\n" in out   # the branch has no map
    (tmp_path / "root/docs/explain").mkdir(parents=True)
    (tmp_path / "root/docs/explain/map.json").write_text("{}")
    code, out = run(tmp_path, monkeypatch, comment("/line 1 a\n/line 2 b"), PULL)
    assert code == 0 and "\n/line 1 a\n/line 2 b\n" in out


def test_a_refusal_has_a_number_to_answer_only_when_the_reply_is_ours(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    code, out = run(tmp_path, monkeypatch, comment("/lines"), PULL)
    assert code == 2 and "problem<<" in out and "\n7\n" in out
    code, out = run(tmp_path, monkeypatch, comment("/lines", "NONE"), PULL)
    assert code == 0 and "\nnothing\n" in out and "\n7\n" not in out
    code, out = run(tmp_path, monkeypatch, issue("") | {"repository": {"private": True}})
    assert code == 2 and "private-ok" in out and "\nstart\n" not in out
