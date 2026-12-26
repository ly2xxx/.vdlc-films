"""The cartoon's workflow: its jobs, who may start it, and nothing that a person wrote inside a script."""

import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
FLOW = yaml.safe_load((ROOT / ".github/workflows/vdlc-github-cartoon.yml").read_text(encoding="utf-8"))
CALLER = yaml.safe_load((ROOT / "templates/vdlc-cartoon.yml").read_text(encoding="utf-8"))
ACTIONS = {name: yaml.safe_load((ROOT / f".github/actions/{name}/action.yml").read_text(encoding="utf-8")) for name in ("cartoon-prepare", "cartoon-save")}
JOBS = FLOW["jobs"]


def on(flow: dict[Any, Any]) -> dict[str, Any]:
    return flow.get("on", flow.get(True))   # YAML reads a bare "on" as true


def steps() -> list[tuple[str, dict[str, Any]]]:
    return [(name, step) for name, job in JOBS.items() for step in job["steps"]] + [
        (name, step) for name, action in ACTIONS.items() for step in action["runs"]["steps"]]


def test_the_jobs_say_what_they_do() -> None:
    assert [job["name"] for job in JOBS.values()] == [
        "Read the request", "1 · Read the book", "2 · Write the lines", "3 · Plan the acting", "4 · ✋ Open the pull request",
        "5 · Record the voices", "6 · Mix the sound", "7 · Film", "8 · Link the video", "Say what went wrong"]
    assert all(job["timeout-minutes"] <= 45 for job in JOBS.values())


def test_nothing_is_recorded_or_filmed_before_somebody_replies_film() -> None:
    assert JOBS["voices"]["if"] == "needs.request.outputs.do == 'film'"
    assert (JOBS["sound"]["needs"], JOBS["film"]["needs"], JOBS["link"]["needs"]) == ("voices", "sound", "film")   # not request too: GitHub would draw a line for it, past the first row
    assert JOBS["cast"]["if"] == "needs.request.outputs.do == 'lines'"
    assert "== 'line')" in JOBS["lines"]["if"] and "== 'acting')" in JOBS["acting"]["if"]


def test_only_people_who_may_write_are_heard() -> None:
    guard = CALLER["jobs"]["cartoon"]["if"]
    assert """contains(fromJSON('["OWNER", "MEMBER", "COLLABORATOR"]'), github.event.comment.author_association)""" in guard
    assert "github.event.issue.pull_request" in guard and "github.event.label.name == 'vdlc-cartoon'" in guard
    assert set(on(CALLER)) == {"workflow_dispatch", "issues", "issue_comment"} and set(on(FLOW)) == {"workflow_call"}


def test_the_caller_passes_what_the_workflow_takes() -> None:
    job = CALLER["jobs"]["cartoon"]
    assert job["uses"] == "ly2xxx/.vdlc-films/.github/workflows/vdlc-github-cartoon.yml@main"
    assert set(job["with"]) == set(on(FLOW)["workflow_call"]["inputs"]) == set(on(CALLER)["workflow_dispatch"]["inputs"])
    assert set(job["secrets"]) == set(on(FLOW)["workflow_call"]["secrets"]) == {"OLLAMA_API_KEY"}
    order = {"none": 0, "read": 1, "write": 2}
    for name, inner in JOBS.items():
        for what, level in inner["permissions"].items():
            assert order[level] <= order[job["permissions"][what]], name


def test_no_script_holds_an_expression_and_every_script_parses() -> None:
    for name, step in steps():
        if "run" in step:
            assert "${{" not in step["run"], (name, step["name"])
            assert subprocess.run(["bash", "-n"], input=step["run"], text=True).returncode == 0, (name, step["name"])


def test_other_peoples_actions_are_pinned_and_the_engine_is_this_files_commit() -> None:
    for name, step in steps():
        if "uses" in step:
            assert re.fullmatch(r"\./\.vdlc-engine/\.github/actions/cartoon-(prepare|save)|[\w./-]+@[0-9a-f]{40}", step["uses"]), (name, step["uses"])
    for name, job in JOBS.items():
        if name != "problem":
            engine = next(step for step in job["steps"] if step["name"].startswith("Get the engine"))
            assert engine["with"]["ref"] == "${{ job.workflow_sha }}" and engine["with"]["persist-credentials"] is False


def test_sound_and_video_are_artifacts_and_never_committed() -> None:
    kept = {step["with"]["name"]: step["with"]["retention-days"] for _, step in steps() if "upload-artifact" in step.get("uses", "")}
    assert kept == {"work-voices": 1, "work-sound": 1, "cartoon-${{ needs.sound.outputs.film }}": 30}
    save = ACTIONS["cartoon-save"]["runs"]["steps"][0]["run"]
    assert re.findall(r"git add .*", save) == ['git add -A "films/$FILM/cartoon"; fi'] and "--force" not in save


def test_the_secret_reaches_the_two_steps_that_ask_the_model() -> None:
    assert [step["id"] for _, step in steps() if "secrets.OLLAMA_API_KEY" in str(step)] == ["lines", "acting"]


def test_a_failure_says_why() -> None:
    assert set(JOBS["problem"]["needs"]) == set(JOBS) - {"problem"} and JOBS["problem"]["if"] == "failure()"


def test_every_output_that_a_job_reads_exists() -> None:
    for name, job in JOBS.items():
        needs = [job["needs"]] if isinstance(job.get("needs"), str) else job.get("needs", [])
        for other, output in re.findall(r"needs\.(\w+)\.outputs\.(\w+)", str(job)):
            assert other in needs and output in JOBS[other]["outputs"], (name, other, output)


def test_the_film_and_its_branch_go_from_job_to_job() -> None:
    for before, name in (("request", "voices"), ("voices", "sound"), ("sound", "film")):
        assert {key: JOBS[name]["outputs"][key] for key in ("film", "ref")} == {key: f"${{{{ needs.{before}.outputs.{key} }}}}" for key in ("film", "ref")}


@pytest.mark.parametrize("name", ["request", "cast", "lines", "acting", "pull", "voices", "sound", "film"])
def test_each_job_hands_its_reason_on(name: str) -> None:
    ids = {step.get("id") for step in JOBS[name]["steps"]}
    named = set(re.findall(r"steps\.(\w+)\.outputs", str(JOBS[name]["outputs"])))
    assert "problem" in JOBS[name]["outputs"] and named <= ids
