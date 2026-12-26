"""The explain workflow: its jobs, who may start it, who may write, and what it saves."""

import os
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
FLOW = yaml.safe_load((ROOT / ".github/workflows/vdlc-github-explain.yml").read_text(encoding="utf-8"))
CALLER = yaml.safe_load((ROOT / "templates/vdlc-explain.yml").read_text(encoding="utf-8"))
JOBS = FLOW["jobs"]
STEPS = [(name, step) for name, job in JOBS.items() for step in job["steps"]]


def on(flow: dict[Any, Any]) -> dict[str, Any]:
    return flow.get("on", flow.get(True))   # YAML reads a bare "on" as true


def step(job: str, ident: str) -> dict[str, Any]:
    return next(one for one in JOBS[job]["steps"] if one.get("id") == ident)


def test_the_jobs_say_what_they_do() -> None:
    assert [job["name"] for job in JOBS.values()] == [
        "Read the request", "1 · Read the code and draw the map", "2 · Write the words", "3 · Draw the stills", "4 · ✋ Open the pull request",
        "5 · Record the voices", "6 · Mix the sound", "7 · Film", "8 · Link the films", "Say what went wrong"]
    assert all(job["timeout-minutes"] <= 60 for job in JOBS.values())


def test_nothing_is_recorded_before_somebody_replies_film_and_the_quotes_are_checked() -> None:
    assert JOBS["voices"]["if"] == "needs.request.outputs.do == 'film'"
    assert (JOBS["sound"]["needs"], JOBS["film"]["needs"], JOBS["link"]["needs"]) == ("voices", "sound", "film")   # not request too: GitHub would draw a line for it, past the first row
    assert JOBS["link"]["steps"][0]["env"]["NUMBER"] == "${{ github.event.issue.number }}"   # /film is always a comment
    ids = [one.get("id") for one in JOBS["voices"]["steps"]]
    assert ids.index("check") < ids.index("voices") and step("voices", "check")["run"] == "python -m vdlc_explain check"


def test_only_the_job_that_saves_can_write_and_it_never_reads_the_code_or_the_key() -> None:
    assert [name for name, job in JOBS.items() if job["permissions"].get("contents") == "write"] == ["pull"]
    assert {name for name, one in STEPS if "secrets." in str(one)} == {"map", "lines"}
    assert all(set(JOBS[name]["permissions"]) == {"contents"} for name in ("map", "lines", "stills", "voices", "sound", "film"))
    for name, one in STEPS:
        if one.get("uses", "").startswith("actions/checkout") and name != "pull":
            assert one["with"]["persist-credentials"] is False, name
    assert not re.search(r"vdlc_explain (scan|map|check|lines)", str(JOBS["pull"]))


def test_only_people_who_may_write_are_heard() -> None:
    guard = CALLER["jobs"]["explain"]["if"]
    assert """contains(fromJSON('["OWNER", "MEMBER", "COLLABORATOR"]'), github.event.comment.author_association)""" in guard
    assert "github.event.issue.pull_request" in guard and "github.event.label.name == 'vdlc-explain'" in guard
    assert set(on(CALLER)) == {"workflow_dispatch", "issues", "issue_comment"} and set(on(FLOW)) == {"workflow_call"}


def test_the_caller_passes_what_the_workflow_takes() -> None:
    job = CALLER["jobs"]["explain"]
    assert job["uses"] == "ly2xxx/.vdlc-films/.github/workflows/vdlc-github-explain.yml@main"
    assert set(job["with"]) == set(on(FLOW)["workflow_call"]["inputs"]) == set(on(CALLER)["workflow_dispatch"]["inputs"]) | {"private-ok"}
    assert job["with"]["private-ok"] is False and on(FLOW)["workflow_call"]["inputs"]["private-ok"]["default"] is False
    assert set(job["secrets"]) == set(on(FLOW)["workflow_call"]["secrets"]) == {"OLLAMA_API_KEY"}
    order = {"none": 0, "read": 1, "write": 2}
    for name, inner in JOBS.items():
        for what, level in inner["permissions"].items():
            assert order[level] <= order[job["permissions"][what]], name


def test_no_script_holds_an_expression_and_every_script_parses() -> None:
    for name, one in STEPS:
        if "run" in one:
            assert "${{" not in one["run"], (name, one["name"])
            assert subprocess.run(["bash", "-n"], input=one["run"], text=True).returncode == 0, (name, one["name"])


def test_other_peoples_actions_are_pinned_and_the_engine_is_this_files_commit() -> None:
    for name, one in STEPS:
        if "uses" in one:
            assert re.fullmatch(r"\./\.vdlc-engine/\.github/actions/cartoon-prepare|[\w./-]+@[0-9a-f]{40}", one["uses"]), (name, one["uses"])
    for name, job in JOBS.items():
        if name not in ("link", "problem"):
            engine = next(one for one in job["steps"] if one["name"] == "Get the engine")
            assert engine["with"]["ref"] == "${{ job.workflow_sha }}" and engine["with"]["path"] == ".vdlc-engine"


def test_sound_and_video_are_artifacts() -> None:
    kept = {one["with"]["name"]: one["with"]["retention-days"] for _, one in STEPS if "upload-artifact" in one.get("uses", "")}
    assert kept == {"guide-0": 1, "guide-1": 1, "guide-2": 1, "work-voices": 1, "work-sound": 1, "explain-stills": 90,
                    "explain-for-everyone-${{ github.event.repository.name }}": 90, "explain-for-developers-${{ github.event.repository.name }}": 90}


def test_a_failure_says_why_and_every_output_exists() -> None:
    assert set(JOBS["problem"]["needs"]) == set(JOBS) - {"problem"} and JOBS["problem"]["if"] == "failure()"
    for name, job in JOBS.items():
        ids = {one.get("id") for one in job["steps"]}
        assert set(re.findall(r"steps\.(\w+)\.", str(job))) <= ids, name
        for other in re.findall(r"needs\.(\w+)\.", str(job)):
            assert other in job["needs"], (name, other)
        for other, output in re.findall(r"needs\.(\w+)\.outputs\.(\w+)", str(job)):
            assert output in JOBS[other]["outputs"], (name, other, output)
        if name not in ("link", "problem"):
            assert "problem" in job["outputs"]


# ---- the script that saves the guide, run for real ----

def git(where: Path, *words: str) -> str:
    return subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b.c", "-c", "commit.gpgsign=false", *words], cwd=where, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def places(tmp_path: Path) -> dict[str, Path]:
    """A repository on a server, somebody's copy of it, and a new guide."""
    server, mine, temp = tmp_path / "server.git", tmp_path / "mine", tmp_path / "temp"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(server))
    git(tmp_path, "clone", "-q", str(server), str(mine))
    git(mine, "switch", "-q", "-c", "main")
    (mine / "app.py").write_text("one\n")
    (mine / ".gitignore").write_text("*.json\n")   # must not lose the map
    git(mine, "add", "-A")
    git(mine, "commit", "-qm", "one")
    git(mine, "push", "-q", "origin", "main")
    (temp / "guide/docs/explain").mkdir(parents=True)
    return {"server": server, "mine": mine, "temp": temp, "root": tmp_path}


def save(places: dict[str, Path], what: dict[str, str], do: str = "start", before: str | None = None) -> tuple[int, str]:
    guide, work, out = places["temp"] / "guide/docs/explain", places["root"] / f"work{len(list(places['root'].iterdir()))}", places["temp"] / "out"
    for old in guide.iterdir():
        old.unlink()
    for name, text in what.items():
        (guide / name).write_text(text)
    out.write_text("")
    git(places["root"], "clone", "-q", str(places["server"]), str(work))
    if before is None:
        before = git(places["server"], "for-each-ref", "--format=%(objectname)", "refs/heads/explain/guide")
    env = os.environ | {"RUNNER_TEMP": str(places["temp"]), "GITHUB_OUTPUT": str(out), "CODE": git(work, "rev-parse", "origin/main"), "BEFORE": before, "DO": do}
    done = subprocess.run(["bash", "-eo", "pipefail", "-c", step("pull", "save")["run"]], cwd=work, env=env, capture_output=True, text=True)
    return done.returncode, out.read_text() + done.stderr


def on_branch(places: dict[str, Path], path: str) -> str:
    return git(places["server"], "show", f"explain/guide:{path}")


def files(places: dict[str, Path]) -> set[str]:
    return set(git(places["server"], "ls-tree", "-r", "--name-only", "explain/guide").splitlines())


BOTH = {"map.json": "m1", "README.md": "r1", "everyone.json": "e1", "developer.json": "d1"}


def test_the_first_guide_and_one_film_fewer(places: dict[str, Path]) -> None:
    assert save(places, BOTH)[0] == 0
    assert files(places) == {"app.py", ".gitignore"} | {f"docs/explain/{name}" for name in BOTH}
    assert save(places, {"map.json": "m1", "README.md": "r1", "everyone.json": "e2"}, "map")[0] == 0
    assert on_branch(places, "docs/explain/everyone.json") == "e2" and "docs/explain/developer.json" not in files(places)


def test_the_same_again_changes_nothing(places: dict[str, Path]) -> None:
    save(places, BOTH)
    first = git(places["server"], "rev-parse", "explain/guide")
    assert save(places, BOTH, "line")[0] == 0 and git(places["server"], "rev-parse", "explain/guide") == first


def test_a_merged_guide_that_was_changed_on_main_gives_way_to_the_new_one(places: dict[str, Path]) -> None:
    save(places, BOTH)
    mine = places["mine"]
    (mine / "docs/explain").mkdir(parents=True)
    (mine / "docs/explain/README.md").write_text("changed by hand")
    (mine / "docs/explain/picture.txt").write_text("mine")
    (mine / "app.py").write_text("two\n")
    git(mine, "add", "-A")
    git(mine, "commit", "-qm", "two")
    git(mine, "push", "-q", "origin", "main")
    assert save(places, BOTH | {"README.md": "r2"})[0] == 0
    assert on_branch(places, "docs/explain/README.md") == "r2" and on_branch(places, "app.py") == "two" and on_branch(places, "docs/explain/picture.txt") == "mine"
    assert git(places["server"], "merge-base", "main", "explain/guide") == git(places["server"], "rev-parse", "main")


def test_what_somebody_changed_meanwhile_is_not_lost(places: dict[str, Path]) -> None:
    save(places, BOTH)
    code, said = save(places, BOTH | {"map.json": "m2"}, "lines", before="0" * 40)
    assert code == 1 and "was changed while this run worked" in said and on_branch(places, "docs/explain/map.json") == "m1"


def test_a_branch_that_no_longer_fits_stops(places: dict[str, Path]) -> None:
    save(places, BOTH)
    mine = places["mine"]
    git(mine, "fetch", "-q")
    git(mine, "switch", "-q", "explain/guide")
    (mine / "app.py").write_text("guide\n")
    git(mine, "commit", "-qam", "odd")
    git(mine, "push", "-q", "origin", "explain/guide")
    git(mine, "switch", "-q", "main")
    (mine / "app.py").write_text("main\n")
    git(mine, "commit", "-qam", "main")
    git(mine, "push", "-q", "origin", "main")
    code, said = save(places, BOTH)
    assert code == 1 and "does not fit the main branch" in said
