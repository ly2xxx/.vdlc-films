import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/vdlc-github-book.yml"


def load_workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def triggers(data: dict) -> dict:
    return data.get("on", data.get(True))


def jobs_by_name(data: dict) -> dict[str, tuple[str, dict]]:
    return {job["name"]: (job_id, job) for job_id, job in data["jobs"].items()}


def needs_of(job: dict) -> list[str]:
    needs = job.get("needs", [])
    return [needs] if isinstance(needs, str) else list(needs)


def step_by_id(job: dict, step_id: str) -> dict:
    return next(step for step in job["steps"] if step.get("id") == step_id)


def test_name_is_vdlc_picture_book():
    assert load_workflow()["name"] == "VDLC Picture Book"


def test_triggers_include_workflow_dispatch_and_issues():
    on = triggers(load_workflow())
    assert set(on) >= {"workflow_dispatch", "issues"}
    assert set(on["issues"]["types"]) == {"opened", "labeled"}


def test_workflow_dispatch_inputs():
    inputs = triggers(load_workflow())["workflow_dispatch"]["inputs"]
    film, start, force = inputs["film"], inputs["start"], inputs["force"]
    assert film["type"] == "string" and film["required"] is True
    assert start["type"] == "choice"
    assert start["options"] == ["auto", "canvas", "script", "refs", "pictures", "book"]
    assert start["default"] == "auto"
    assert force["type"] == "boolean" and force["default"] is False


def test_resolve_job_outputs_and_issue_guard():
    _, resolve = jobs_by_name(load_workflow())["resolve"]
    assert resolve["name"] == "resolve"
    assert "needs" not in resolve
    assert resolve["outputs"]["film"] == "${{ steps.resolve.outputs.film }}"
    assert resolve["outputs"]["start"] == "${{ steps.resolve.outputs.start }}"
    assert resolve["outputs"]["force"] == "${{ steps.resolve.outputs.force }}"
    assert "github.event_name == 'workflow_dispatch'" in resolve["if"]
    assert "contains(github.event.issue.labels.*.name, 'vdlc')" in resolve["if"]
    assert "contains(github.event.issue.body, 'film:')" in resolve["if"]


def test_resolve_script_reads_film_from_issue_body():
    _, resolve = jobs_by_name(load_workflow())["resolve"]
    step = step_by_id(resolve, "resolve")
    assert "jq -r '.issue.body" in step["run"]
    assert "GITHUB_OUTPUT" in step["run"]
    assert "'film=%s\\n'" in step["run"]
    assert "^[A-Za-z0-9._-]+$" in step["run"]
    assert step["env"]["INPUT_FILM"] == "${{ inputs.film }}"


def test_permissions_and_env_references():
    data = load_workflow()
    assert data["permissions"] == {"contents": "write", "pull-requests": "write"}
    assert data["env"] == {
        "OLLAMA_API_KEY": "${{ secrets.OLLAMA_API_KEY }}",
        "GEMINI_API_KEY": "${{ secrets.GEMINI_API_KEY }}",
        "VDLC_TEXT_MODEL": "${{ vars.VDLC_TEXT_MODEL || 'deepseek-v4.1-flash:cloud' }}",
        "VDLC_VISION_MODEL": "${{ vars.VDLC_VISION_MODEL || 'qwen3-vl:235b-cloud' }}",
        "VDLC_IMAGE_MODEL": "${{ vars.VDLC_IMAGE_MODEL || 'gemini-nano-banana-2.1' }}",
        "VDLC_MAX_IMAGES": "${{ vars.VDLC_MAX_IMAGES || '40' }}",
    }


def test_variable_defaults_match_config(monkeypatch):
    from vdlc.config import load_config

    for name in ("VDLC_TEXT_MODEL", "VDLC_VISION_MODEL", "VDLC_IMAGE_MODEL"):
        monkeypatch.delenv(name, raising=False)
    cfg = load_config()
    env = load_workflow()["env"]
    assert f"'{cfg.text_model}'" in env["VDLC_TEXT_MODEL"]
    assert f"'{cfg.vision_model}'" in env["VDLC_VISION_MODEL"]
    assert f"'{cfg.image_model}'" in env["VDLC_IMAGE_MODEL"]


FILM_EXPR = "${{ needs.resolve.outputs.film }}"
FORCE_EXPR = "needs.resolve.outputs.force == 'true' && '--force' || ''"
STAGES = {
    "1 · Canvas from the sketch": "canvas",
    "2 · Ollama writes the script": "script",
    "3 · Reference sheets": "refs",
}
REVIEWS = {"✋ Review canvas": "canvas", "✋ Review script": "script", "✋ Review sheets": "refs"}


def _runs(job: dict) -> list[str]:
    return [step.get("run", "") for step in job["steps"]]


def test_stage_and_review_names_present():
    assert set(STAGES) | set(REVIEWS) <= set(jobs_by_name(load_workflow()))


def test_needs_chain_through_review_sheets():
    jobs = load_workflow()["jobs"]
    chain = ["resolve", "canvas", "review-canvas", "script", "review-script", "refs", "review-refs"]
    for previous, current in zip(chain, chain[1:]):
        assert previous in needs_of(jobs[current])
        # GitHub only exposes needs.<id> for direct dependencies, so every job lists resolve.
        assert "resolve" in needs_of(jobs[current])


def test_review_jobs_use_vdlc_review_environment():
    jobs = jobs_by_name(load_workflow())
    for name in REVIEWS:
        assert jobs[name][1]["environment"] == "vdlc-review"


def test_stage_commands_install_and_force():
    jobs = jobs_by_name(load_workflow())
    for name, command in STAGES.items():
        runs = _runs(jobs[name][1])
        install = next(i for i, run in enumerate(runs) if "pip install -r .vdlc-engine/requirements.txt" in run)
        call = next(i for i, run in enumerate(runs) if f'python -m vdlc {command} "films/{FILM_EXPR}"' in run)
        assert install < call
        assert FORCE_EXPR in runs[call]


def test_stage_checkout_and_commit_push():
    jobs = jobs_by_name(load_workflow())
    for name in STAGES:
        job = jobs[name][1]
        checkout = next(step for step in job["steps"] if step.get("uses", "").startswith("actions/checkout"))
        assert checkout["with"]["ref"] == f"vdlc/{FILM_EXPR}"
        commit = next(run for run in _runs(job) if "git commit" in run)
        assert 'git add -A "films/$FILM" cards' in commit
        assert 'git push origin "HEAD:vdlc/$FILM"' in commit


def test_start_skip_conditions_and_review_skip_tolerance():
    jobs = load_workflow()["jobs"]
    assert "needs.resolve.outputs.start == 'auto'" in jobs["canvas"]["if"]
    assert "needs.resolve.outputs.start == 'canvas'" in jobs["canvas"]["if"]
    for value in ("refs", "pictures", "book"):
        assert f"needs.resolve.outputs.start != '{value}'" in jobs["script"]["if"]
    for value in ("pictures", "book"):
        assert f"needs.resolve.outputs.start != '{value}'" in jobs["refs"]["if"]
    for review, stage in (("review-canvas", "canvas"), ("review-script", "script"), ("review-refs", "refs")):
        assert "!cancelled()" in jobs[review]["if"]
        assert f"needs.{stage}.result == 'skipped'" in jobs[review]["if"]


def test_concurrency_groups_for_stage_jobs():
    jobs = jobs_by_name(load_workflow())
    for name in [*STAGES, *REVIEWS]:
        assert jobs[name][1]["concurrency"]["group"] == f"vdlc-{FILM_EXPR}"


EXPECTED_NAMES = [
    "resolve",
    "1 · Canvas from the sketch",
    "✋ Review canvas",
    "2 · Ollama writes the script",
    "✋ Review script",
    "3 · Reference sheets",
    "✋ Review sheets",
    "4 · Scene pictures + consistency check",
    "5 · Book PDF",
    "6 · ⏸ Quality control",
    "7 · Silent animatic",
    "8 · ✋ Open the pull request",
]
ALL_STAGES = {
    **STAGES,
    "4 · Scene pictures + consistency check": "pictures",
    "5 · Book PDF": "book",
}


def test_exact_job_display_names():
    data = load_workflow()
    assert {job["name"] for job in data["jobs"].values()} == set(EXPECTED_NAMES)
    assert len(data["jobs"]) == len(EXPECTED_NAMES)
    assert [job["name"] for job in data["jobs"].values()] == EXPECTED_NAMES


def test_full_needs_chain():
    jobs = jobs_by_name(load_workflow())
    assert "needs" not in jobs["resolve"][1]
    for previous, current in zip(EXPECTED_NAMES, EXPECTED_NAMES[1:]):
        needs = needs_of(jobs[current][1])
        assert jobs[previous][0] in needs
        assert "resolve" in needs


def test_all_review_and_final_jobs_use_vdlc_review():
    jobs = jobs_by_name(load_workflow())
    gated = [name for name in EXPECTED_NAMES if "✋" in name]
    assert len(gated) == 4
    for name in gated:
        assert jobs[name][1]["environment"] == "vdlc-review"
    for name in ALL_STAGES:
        assert "environment" not in jobs[name][1]


def test_pictures_and_book_commands():
    jobs = jobs_by_name(load_workflow())
    for name, command in (("4 · Scene pictures + consistency check", "pictures"), ("5 · Book PDF", "book")):
        runs = _runs(jobs[name][1])
        install = next(i for i, run in enumerate(runs) if "pip install -r .vdlc-engine/requirements.txt" in run)
        call = next(i for i, run in enumerate(runs) if f'python -m vdlc {command} "films/{FILM_EXPR}"' in run)
        assert install < call
        assert FORCE_EXPR in runs[call]
    assert "needs.resolve.outputs.start != 'book'" in jobs["4 · Scene pictures + consistency check"][1]["if"]
    assert "needs.pictures.result == 'skipped'" in jobs["5 · Book PDF"][1]["if"]


def test_picture_summary_thumbnails():
    _, job = jobs_by_name(load_workflow())["4 · Scene pictures + consistency check"]
    step = next(step for step in job["steps"] if "thumbnails" in step.get("name", ""))
    for text in ("raw.githubusercontent.com", f"vdlc/{FILM_EXPR}", f"films/{FILM_EXPR}/book/pictures/",
                 ".jpg", "GITHUB_STEP_SUMMARY"):
        assert text in step["run"]


def test_final_job_opens_pr_and_uploads_artifact():
    _, job = jobs_by_name(load_workflow())["8 · ✋ Open the pull request"]
    upload = next(step for step in job["steps"] if step.get("uses", "").startswith("actions/upload-artifact"))
    assert upload["with"]["name"] == "book-pdf"
    assert upload["with"]["path"] == f"films/{FILM_EXPR}/book/*.pdf"
    run = next(run for run in _runs(job) if "gh pr create" in run)
    assert 'gh pr create --base main --head "vdlc/$FILM"' in run
    assert 'PR_TITLE="VDLC Picture Book: $FILM"' in run
    assert '--title "$PR_TITLE"' in run
    assert "needs.qc.result == 'success'" in job["if"]
    assert 'gh pr edit "vdlc/$FILM" --body "$PR_BODY"' in run


def test_concurrency_groups():
    for job_id, job in load_workflow()["jobs"].items():
        if job_id == "resolve":
            assert job["concurrency"]["group"].startswith("vdlc-")
        else:
            assert job["concurrency"]["group"] == f"vdlc-{FILM_EXPR}"
        assert job["concurrency"]["cancel-in-progress"] is False


def test_every_stage_calls_python_m_vdlc():
    jobs = jobs_by_name(load_workflow())
    assert sorted(ALL_STAGES.values()) == sorted(["canvas", "script", "refs", "pictures", "book"])
    for name, command in ALL_STAGES.items():
        runs = _runs(jobs[name][1])
        assert any(f'python -m vdlc {command} "films/{FILM_EXPR}"' in run for run in runs)


def test_existing_suite_unchanged():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    for line in ("PyYAML>=6.0.5", "Pillow>=13.0.0", "reportlab>=5.1.3"):
        assert line in requirements
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "sdlc.yml" not in text
    # The engine lives in ly2xxx/.vdlc-films; nothing may point at the sdlc repo ly2xxx/.github.
    assert not re.search(r"ly2xxx/\.github(?![-\w])", text)


def _evaluate(condition: str, results: dict[str, str], start: str) -> bool:
    """Evaluate a job's `if:` given the results of earlier jobs and the start value."""
    expr = condition.removeprefix("${{").removesuffix("}}").strip()
    expr = expr.replace("!cancelled()", "True")
    expr = expr.replace("needs.resolve.outputs.start", repr(start))
    expr = re.sub(r"needs\.([\w-]+)\.result", lambda m: repr(results[m.group(1)]), expr)
    expr = expr.replace("&&", " and ").replace("||", " or ")
    return bool(eval(expr))  # noqa: S307 - our own workflow text: == / != / and / or only


def _simulate(start: str, failing: str | None) -> dict[str, str]:
    """Walk the jobs in order as GitHub would: run a job whose `if:` holds, else skip it."""
    jobs = load_workflow()["jobs"]
    results = {"resolve": "success"}
    for job_id, job in list(jobs.items())[1:]:
        if _evaluate(job["if"], results, start):
            results[job_id] = "failure" if job_id == failing else "success"
        else:
            results[job_id] = "skipped"
    return results


def test_gates_never_resume_after_a_failed_stage_or_gate():
    jobs = list(load_workflow()["jobs"])[1:]
    order = ["canvas", "script", "refs", "pictures", "book"]
    for start in ["auto", *order]:
        clean = _simulate(start, None)
        assert clean["pull-request"] == "success", start
        first = 0 if start == "auto" else order.index(start)
        for stage in order[:first]:
            assert clean[stage] == "skipped", (start, stage)
        for stage in order[first:]:
            assert clean[stage] == "success", (start, stage)
        for failing in jobs:
            # The silent animatic never blocks the pull request (test_failed_animatic_does_not_skip_pull_request).
            if clean[failing] != "success" or failing == "animatic":
                continue
            results = _simulate(start, failing)
            later = jobs[jobs.index(failing) + 1:]
            assert all(results[job] == "skipped" for job in later), (start, failing, results)


def test_issue_runs_only_when_opened_or_labelled_vdlc():
    _, resolve = jobs_by_name(load_workflow())["resolve"]
    assert "github.event.action == 'opened'" in resolve["if"]
    assert "github.event.label.name == 'vdlc'" in resolve["if"]


import json
import os
import subprocess


def test_image_backend_input_is_choice_with_defaults():
    backend = triggers(load_workflow())["workflow_dispatch"]["inputs"]["image_backend"]
    assert backend["type"] == "choice"
    assert backend["options"] == ["auto", "gemini", "sketch"]
    assert backend["default"] == "auto"


def test_resolve_outputs_include_backend():
    _, resolve = jobs_by_name(load_workflow())["resolve"]
    assert resolve["outputs"]["backend"] == "${{ steps.resolve.outputs.backend }}"


def _run_resolve(tmp_path, *, event_name, issue_body="", inputs=None, gemini_key=None):
    _, resolve = jobs_by_name(load_workflow())["resolve"]
    script = step_by_id(resolve, "resolve")["run"]
    inputs = inputs or {}
    output = tmp_path / "output"
    summary = tmp_path / "summary"
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"issue": {"body": issue_body, "labels": [{"name": "vdlc"}]}}),
                     encoding="utf-8")
    env = {
        "PATH": os.environ["PATH"],
        "GITHUB_OUTPUT": str(output),
        "GITHUB_STEP_SUMMARY": str(summary),
        "GITHUB_EVENT_NAME": event_name,
        "GITHUB_EVENT_PATH": str(event),
        "EVENT_NAME": event_name,
        "ISSUE_BODY": issue_body,
        "INPUT_FILM": inputs.get("film", ""),
        "INPUT_START": inputs.get("start", ""),
        "INPUT_FORCE": inputs.get("force", ""),
        "INPUT_IMAGE_BACKEND": inputs.get("image_backend", ""),
    }
    if gemini_key is not None:
        env["GEMINI_API_KEY"] = gemini_key
    result = subprocess.run(["bash", "-e", "-o", "pipefail", "-c", script], env=env, text=True,
                            capture_output=True, cwd=ROOT / "tests/fixtures/studio")
    outputs = {}
    if output.exists():
        for line in output.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            outputs[key] = value
    text = summary.read_text(encoding="utf-8") if summary.exists() else ""
    return result, outputs, text


DISPATCH = {"film": "001-walter-dad", "start": "auto", "force": "false"}
SKETCH_LINE = "Image backend: sketch draft (no GEMINI_API_KEY)"
GEMINI_LINE = "Image backend: Gemini"


def _backend_lines(text):
    return [line for line in text.splitlines() if line.startswith("Image backend:")]


def test_resolve_auto_with_key_uses_gemini(tmp_path):
    result, outputs, text = _run_resolve(tmp_path, event_name="workflow_dispatch",
                                         inputs=dict(DISPATCH, image_backend="auto"), gemini_key="k")
    assert result.returncode == 0, result.stderr
    assert outputs["backend"] == "gemini"
    assert _backend_lines(text) == [GEMINI_LINE]


def test_resolve_auto_without_key_uses_sketch(tmp_path):
    result, outputs, text = _run_resolve(tmp_path, event_name="workflow_dispatch",
                                         inputs=dict(DISPATCH, image_backend="auto"))
    assert result.returncode == 0, result.stderr
    assert outputs["backend"] == "sketch"
    assert _backend_lines(text) == [SKETCH_LINE]


def test_resolve_explicit_gemini_without_key_fails(tmp_path):
    result, outputs, _ = _run_resolve(tmp_path, event_name="workflow_dispatch",
                                      inputs=dict(DISPATCH, image_backend="gemini"), gemini_key="")
    assert result.returncode != 0
    assert "GEMINI_API_KEY" in result.stderr
    assert "backend" not in outputs


def test_resolve_explicit_gemini_with_key_uses_gemini(tmp_path):
    result, outputs, text = _run_resolve(tmp_path, event_name="workflow_dispatch",
                                         inputs=dict(DISPATCH, image_backend="gemini"), gemini_key="k")
    assert result.returncode == 0, result.stderr
    assert outputs["backend"] == "gemini"
    assert _backend_lines(text) == [GEMINI_LINE]


def test_resolve_explicit_sketch_uses_sketch_even_with_key(tmp_path):
    result, outputs, text = _run_resolve(tmp_path, event_name="workflow_dispatch",
                                         inputs=dict(DISPATCH, image_backend="sketch"), gemini_key="k")
    assert result.returncode == 0, result.stderr
    assert outputs["backend"] == "sketch"
    assert _backend_lines(text) == [SKETCH_LINE]


def test_resolve_issue_uses_first_image_backend_line(tmp_path):
    body = "film: 001-walter-dad\r\nimage_backend: sketch\r\nimage_backend: gemini\r\n"
    result, outputs, _ = _run_resolve(tmp_path, event_name="issues", issue_body=body, gemini_key="k")
    assert result.returncode == 0, result.stderr
    assert outputs["film"] == "001-walter-dad"
    assert outputs["backend"] == "sketch"


def test_resolve_issue_empty_image_backend_uses_auto(tmp_path):
    body = "film: 001-walter-dad\nimage_backend:\n"
    result, outputs, _ = _run_resolve(tmp_path, event_name="issues", issue_body=body, gemini_key="k")
    assert result.returncode == 0, result.stderr
    assert outputs["backend"] == "gemini"


def test_resolve_invalid_image_backend_fails(tmp_path):
    result, outputs, _ = _run_resolve(tmp_path, event_name="workflow_dispatch",
                                      inputs=dict(DISPATCH, image_backend="wat"), gemini_key="k")
    assert result.returncode != 0
    assert "Invalid image_backend: wat" in result.stderr
    assert "backend" not in outputs


def _job(job_id):
    return load_workflow()["jobs"][job_id]


def _pr_create_run():
    job = _job("pull-request")
    return next(step["run"] for step in job["steps"] if "gh pr create" in step.get("run", ""))


def test_refs_pictures_book_receive_resolved_backend():
    for job_id in ("refs", "pictures", "book"):
        assert _job(job_id)["env"]["VDLC_IMAGE_BACKEND"] == "${{ needs.resolve.outputs.backend }}"


def test_final_pr_title_and_body_for_sketch_backend():
    run = _pr_create_run()
    assert "VDLC Picture Book (sketch draft): $FILM" in run
    assert "The pictures are the notebook sketches." in run
    assert '--title "$PR_TITLE"' in run
    assert '--body "$PR_BODY"' in run


def test_final_pr_body_uses_manifest_pdf():
    run = _pr_create_run()
    assert f'BOOK_JSON="films/{FILM_EXPR}/book/book.json"' in run
    assert 'BOOK_PDF=$(python -c' in run and '["pdf"]' in run and '"$BOOK_JSON"' in run
    assert "films/$FILM/book/${BOOK_PDF}" in run
    assert run.index("BOOK_PDF=") < run.index("PR_BODY=")
    assert "book.pdf" not in run


def test_final_pr_title_for_gemini_backend():
    assert 'PR_TITLE="VDLC Picture Book: $FILM"' in _pr_create_run()


def test_workflow_call_trigger_for_content_repos():
    call = triggers(load_workflow())["workflow_call"]
    inputs = call["inputs"]
    assert set(inputs) == {"film", "start", "force", "image_backend", "engine_repository", "engine_ref"}
    assert inputs["film"]["required"] is False
    assert inputs["engine_repository"]["default"] == "ly2xxx/.vdlc-films"
    assert inputs["engine_ref"]["default"] == "main"
    assert set(call["secrets"]) == {"OLLAMA_API_KEY", "GEMINI_API_KEY"}
    assert not any(secret["required"] for secret in call["secrets"].values())


def test_stages_run_the_checked_out_engine():
    jobs = jobs_by_name(load_workflow())
    for name, command in ALL_STAGES.items():
        steps = jobs[name][1]["steps"]
        checkouts = [step for step in steps if step.get("uses", "").startswith("actions/checkout")]
        # First the content repository (the caller), then the engine beside it.
        assert "repository" not in checkouts[0]["with"]
        engine = checkouts[1]["with"]
        assert engine["path"] == ".vdlc-engine"
        assert engine["repository"] == "${{ inputs.engine_repository || 'ly2xxx/.vdlc-films' }}"
        assert engine["ref"] == "${{ inputs.engine_ref || 'main' }}"
        run = next(step for step in steps if f"python -m vdlc {command}" in step.get("run", ""))
        assert run["env"]["PYTHONPATH"] == "${{ github.workspace }}/.vdlc-engine"


def test_engine_folder_is_never_committed():
    jobs = jobs_by_name(load_workflow())
    for name in ALL_STAGES:
        commit = next(run for run in _runs(jobs[name][1]) if "git commit" in run)
        assert ".vdlc-engine" not in commit
    assert ".vdlc-engine/" in (ROOT / ".gitignore").read_text(encoding="utf-8")


def test_caller_template_calls_the_engine():
    template = yaml.safe_load((ROOT / "templates/vdlc-book.yml").read_text(encoding="utf-8"))
    on = triggers(template)
    assert set(on) == {"workflow_dispatch", "issues"}
    assert on["workflow_dispatch"]["inputs"] == triggers(load_workflow())["workflow_dispatch"]["inputs"]
    job = template["jobs"]["book"]
    assert job["uses"] == "ly2xxx/.vdlc-films/.github/workflows/vdlc-github-book.yml@main"
    assert job["with"]["engine_ref"] == "main"
    assert job["secrets"] == "inherit"
    assert template["permissions"] == {"contents": "write", "pull-requests": "write"}


def test_qc_job_definition():
    qc = _job("qc")
    assert qc["name"] == "6 · ⏸ Quality control"
    assert needs_of(qc) == ["resolve", "book"]
    assert "environment" not in qc
    assert qc["timeout-minutes"] == 360
    assert qc["if"] == "${{ !cancelled() && needs.resolve.result == 'success' && needs.book.result == 'success' }}"
    assert qc["concurrency"] == {"group": "vdlc-${{ needs.resolve.outputs.film }}", "cancel-in-progress": False}
    assert qc["env"]["VDLC_QC_MINUTES"] == "${{ vars.VDLC_QC_MINUTES || '60' }}"
    assert qc["env"]["FILM"] == "${{ needs.resolve.outputs.film }}"
    assert qc["outputs"] == {"qc": "${{ steps.wait.outputs.qc }}", "minutes": "${{ steps.wait.outputs.minutes }}"}


def test_book_job_exposes_commit_sha():
    book = _job("book")
    assert book["outputs"]["sha"] == "${{ steps.commit.outputs.sha }}"
    step = step_by_id(book, "commit")
    assert step["run"].rstrip().endswith('echo "sha=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"')


def test_qc_wait_script_polls_and_rebuilds():
    qc = _job("qc")
    wait = step_by_id(qc, "wait")
    assert wait["shell"] == "bash"
    assert wait["env"]["BOOK_SHA"] == "${{ needs.book.outputs.sha }}"
    run = wait["run"]
    for fragment in [
        "set -euo pipefail",
        '[[ "$VDLC_QC_MINUTES" =~ ^[0-9]+$ ]]',
        "::error::VDLC_QC_MINUTES",
        'echo "minutes=$MINUTES" >> "$GITHUB_OUTPUT"',
        'echo "qc=skipped" >> "$GITHUB_OUTPUT"',
        "exit 0",
        'echo "qc=timeout" >> "$GITHUB_OUTPUT"',
        'echo "qc=done" >> "$GITHUB_OUTPUT"',
        "Waiting up to $MINUTES minutes for films/$FILM/book/qc.md on vdlc/$FILM",
        'git fetch -q origin "vdlc/$FILM"',
        'git log --format=%H "$START..FETCH_HEAD" -- "films/$FILM/book/qc.md"',
        "git merge --ff-only FETCH_HEAD",
        "sleep 30",
    ]:
        assert fragment in run, fragment
    rebuild = next(s for s in qc["steps"] if "python -m vdlc book" in s.get("run", ""))
    assert rebuild["if"] == "steps.wait.outputs.qc == 'done'"
    assert rebuild["env"]["PYTHONPATH"] == "${{ github.workspace }}/.vdlc-engine"
    assert 'python -m vdlc book "films/$FILM" --force' in rebuild["run"]
    assert "continue-on-error" not in rebuild
    push = next(s for s in qc["steps"] if s.get("env", {}).get("STAGE") == "qc")
    assert push["if"] == "steps.wait.outputs.qc == 'done'"
    assert qc["steps"].index(rebuild) < qc["steps"].index(push)
    setup = next(s for s in qc["steps"] if s.get("uses", "").startswith("actions/setup-python"))
    assert setup["if"] == "steps.wait.outputs.qc == 'done'"
    engine = next(s for s in qc["steps"] if s.get("with", {}).get("path") == ".vdlc-engine")
    assert engine["if"] == "steps.wait.outputs.qc == 'done'"


def test_pull_request_job_follows_qc():
    pr = _job("pull-request")
    assert pr["name"] == "8 · ✋ Open the pull request"
    assert needs_of(pr) == ["resolve", "qc", "animatic"]
    assert pr["if"] == "${{ !cancelled() && needs.resolve.result == 'success' && needs.qc.result == 'success' }}"


def test_failed_qc_skips_pull_request():
    results = _simulate("auto", "qc")
    assert results["qc"] == "failure"
    assert results["pull-request"] == "skipped"


def _run_wait_script(tmp_path, minutes):
    """Run the wait step's validation with a value; the poll never starts for these cases."""
    script = step_by_id(_job("qc"), "wait")["run"]
    output, summary = tmp_path / "output", tmp_path / "summary"
    env = {**os.environ, "VDLC_QC_MINUTES": minutes, "FILM": "f", "BOOK_SHA": "x",
           "GITHUB_OUTPUT": str(output), "GITHUB_STEP_SUMMARY": str(summary)}
    result = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True, timeout=20)
    return result, output.read_text() if output.exists() else ""


@pytest.mark.parametrize("value", ["abc", "-5", "301", "1.5", ""])
def test_qc_wait_rejects_bad_minutes(tmp_path, value):
    result, output = _run_wait_script(tmp_path, value)
    assert result.returncode == 1
    assert "::error::VDLC_QC_MINUTES" in result.stdout
    assert "qc=" not in output


@pytest.mark.parametrize("value", ["0", "00"])
def test_qc_wait_zero_skips(tmp_path, value):
    result, output = _run_wait_script(tmp_path, value)
    assert result.returncode == 0
    assert output.splitlines() == ["minutes=0", "qc=skipped"]


def test_pull_request_body_starts_with_qc_note():
    pr = _job("pull-request")
    step = next(s for s in pr["steps"] if s.get("name") == "Open pull request")
    assert step["env"]["QC"] == "${{ needs.qc.outputs.qc }}"
    assert step["env"]["QC_MINUTES"] == "${{ needs.qc.outputs.minutes }}"
    run = step["run"]
    assert 'QC_NOTE="$(cat "films/$FILM/book/qc.md")"' in run
    assert 'Not quality-checked: no qc.md arrived within $QC_MINUTES minutes.' in run
    assert 'Quality control skipped (VDLC_QC_MINUTES=0).' in run
    assert '''PR_BODY="$(printf '%s\\n\\n%s' "$QC_NOTE" "$PR_BODY")"''' in run
    assert 'gh pr edit "vdlc/$FILM" --body "$PR_BODY"' in run


def test_book_job_runs_questions_after_book_before_commit():
    job = _job("book")
    runs = [step.get("run", "") for step in job["steps"]]
    book_i = next(i for i, run in enumerate(runs) if "python -m vdlc book" in run)
    questions_i = next(i for i, run in enumerate(runs) if "python -m vdlc questions" in run)
    commit_i = next(i for i, run in enumerate(runs) if 'git add -A "films/$FILM" cards' in run)
    assert book_i < questions_i < commit_i
    assert runs[questions_i] == 'python -m vdlc questions "films/${{ needs.resolve.outputs.film }}"'
    assert "force" not in runs[questions_i]
    step = job["steps"][questions_i]
    assert step["env"]["PYTHONPATH"] == "${{ github.workspace }}/.vdlc-engine"


def _pr_body_run() -> str:
    pr = _job("pull-request")
    return next(s for s in pr["steps"] if s.get("name") == "Open pull request")["run"]


def test_pull_request_reports_author_questions():
    run = _pr_body_run()
    grep = """OPEN=$(grep -cE '^Answer:[[:space:]]*$' "films/$FILM/questions.md" 2>/dev/null || true)"""
    assert grep in run
    note = "Questions for the author: $OPEN open in films/$FILM/questions.md."
    assert run.index('if [ "$OPEN" -gt 0 ]; then') < run.index(note)
    assert run.index('QC_NOTE="$(cat "films/$FILM/book/qc.md")"') < run.index(grep)
    assert run.index(grep) < run.index("gh pr create")


def _run_question_count(tmp_path, questions_text):
    """Run the PR step's question-count lines with a questions file (or none)."""
    run = _pr_body_run()
    start = run.index("OPEN=$(grep")
    end = run.index("\nfi", run.index('if [ "$OPEN" -gt 0 ]')) + 3
    film = tmp_path / "films/f"
    film.mkdir(parents=True)
    if questions_text is not None:
        (film / "questions.md").write_text(questions_text, encoding="utf-8")
    script = 'set -euo pipefail\nFILM=f\nPR_BODY="Body."\n' + run[start:end] + '\nprintf "%s" "$PR_BODY"'
    result = subprocess.run(["bash", "-c", script], cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_pull_request_question_count_adds_paragraph(tmp_path):
    text = "## title\n\nAnswer: \n\n## 1-abc\n\nAnswer:\n\n## 2-def\n\nAnswer: yes\n"
    assert _run_question_count(tmp_path, text) == (
        "Body.\n\nQuestions for the author: 2 open in films/f/questions.md.")


@pytest.mark.parametrize("text", [None, "## title\n\nAnswer: Big Day\n"])
def test_pull_request_question_count_silent_without_open_questions(tmp_path, text):
    assert _run_question_count(tmp_path, text) == "Body."


def test_script_job_applies_answers_before_run_script():
    job = _job("script")
    answers = step_by_id(job, "answers")
    run_script = next(s for s in job["steps"] if s.get("name") == "Run script")
    assert job["steps"].index(answers) < job["steps"].index(run_script)
    assert 'python -m vdlc answers "films/${{ needs.resolve.outputs.film }}"' in answers["run"]
    assert 'git diff --quiet -- "films/$FILM/scenes" "films/$FILM/story.canvas"' in answers["run"]
    assert 'echo "flag=--force" >> "$GITHUB_OUTPUT"' in answers["run"]
    assert answers["env"]["PYTHONPATH"] == "${{ github.workspace }}/.vdlc-engine"
    assert answers["env"]["FILM"] == FILM_EXPR
    run = run_script["run"]
    assert run.index(FORCE_EXPR) < run.index("${{ steps.answers.outputs.flag }}")


def _run_answers_flag(tmp_path, change):
    """Run the answers step in a scratch git repo with a fake vdlc that edits (or not) a scene."""
    script = step_by_id(_job("script"), "answers")["run"]
    film = tmp_path / "films/f"
    (film / "scenes").mkdir(parents=True)
    (film / "scenes/s1.md").write_text("Line.\n", encoding="utf-8")
    (film / "story.canvas").write_text("{}\n", encoding="utf-8")
    for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)
    fake = tmp_path / "bin"
    fake.mkdir()
    edit = 'echo "Answered." >> films/f/scenes/s1.md' if change else "true"
    (fake / "python").write_text(f"#!/bin/sh\n{edit}\n", encoding="utf-8")
    (fake / "python").chmod(0o755)
    output = tmp_path / "output"
    env = {**os.environ, "PATH": f"{fake}:{os.environ['PATH']}", "FILM": "f", "GITHUB_OUTPUT": str(output)}
    script = script.replace("${{ needs.resolve.outputs.film }}", "f")
    result = subprocess.run(["bash", "-c", script], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
    return output.read_text() if output.exists() else ""


def test_answers_step_flags_force_only_when_scenes_change(tmp_path):
    assert _run_answers_flag(tmp_path / "a", change=True) == "flag=--force\n"
    assert _run_answers_flag(tmp_path / "b", change=False) == ""



ANIMATIC_IF = "${{ !cancelled() && needs.resolve.result == 'success' && needs.qc.result == 'success' }}"


def test_animatic_job_definition():
    job = _job("animatic")
    assert job["name"] == "7 · Silent animatic"
    assert needs_of(job) == ["resolve", "qc"]
    assert job["if"] == ANIMATIC_IF
    assert "environment" not in job
    assert job["concurrency"] == {"group": f"vdlc-{FILM_EXPR}", "cancel-in-progress": False}
    runs = _runs(job)
    install = next(i for i, run in enumerate(runs) if "sudo apt-get install -y ffmpeg" in run)
    assert "pip install -r .vdlc-engine/requirements.txt" in runs[install]
    shots = next(i for i, run in enumerate(runs) if run == f'python -m vdlc shots "films/{FILM_EXPR}"')
    render = next(i for i, run in enumerate(runs) if run == f'python -m vdlc animatic "films/{FILM_EXPR}" --force')
    assert install < shots < render
    for index in (shots, render):
        assert job["steps"][index]["env"]["PYTHONPATH"] == "${{ github.workspace }}/.vdlc-engine"
    upload = next(i for i, step in enumerate(job["steps"]) if step.get("uses", "").startswith("actions/upload-artifact"))
    assert job["steps"][upload]["with"]["name"] == "animatic"
    assert job["steps"][upload]["with"]["path"] == f"films/{FILM_EXPR}/book/*-animatic.mp4"
    assert render < upload
    commit = next(step for step in job["steps"] if "git commit" in step.get("run", ""))
    assert commit["env"]["STAGE"] == "animatic"
    # The shot plan is committed even when the render fails; the MP4 never is (.gitignore).
    assert commit["if"] == "${{ !cancelled() && steps.shots.outcome == 'success' }}"
    assert 'git push origin "HEAD:vdlc/$FILM"' in commit["run"]
    assert "*.mp4" in (ROOT / ".gitignore").read_text(encoding="utf-8")


def test_animatic_checks_out_branch_and_engine():
    job = _job("animatic")
    checkouts = [step for step in job["steps"] if step.get("uses", "").startswith("actions/checkout")]
    assert checkouts[0]["with"]["ref"] == f"vdlc/{FILM_EXPR}"
    assert checkouts[1]["with"]["path"] == ".vdlc-engine"


def test_pull_request_follows_animatic_and_mentions_artifact():
    pr = _job("pull-request")
    assert pr["name"] == "8 · ✋ Open the pull request"
    assert needs_of(pr) == ["resolve", "qc", "animatic"]
    assert pr["if"] == ANIMATIC_IF
    step = next(step for step in pr["steps"] if "gh pr create" in step.get("run", ""))
    assert step["env"]["ANIMATIC"] == "${{ needs.animatic.result }}"
    run = step["run"]
    guard = run.index('if [ "$ANIMATIC" = "success" ]; then')
    line = run.index("Silent animatic: the animatic artifact of run ${{ github.run_id }}.")
    assert guard < line < run.index("fi", line)


def _pr_body(tmp_path, animatic):
    """Run the body-building part of the Open pull request step, stopping before gh."""
    step = next(step for step in _job("pull-request")["steps"] if "gh pr create" in step.get("run", ""))
    script = step["run"].split('open="$(gh pr list')[0] + 'printf "%s" "$PR_BODY"\n'
    script = script.replace("${{ needs.resolve.outputs.film }}", "f").replace("${{ github.run_id }}", "42")
    book = tmp_path / "films/f/book"
    book.mkdir(parents=True)
    (book / "book.json").write_text('{"pdf": "story.pdf"}', encoding="utf-8")
    env = {"PATH": os.environ["PATH"], "FILM": "f", "BACKEND": "gemini", "QC": "skipped", "QC_MINUTES": "0",
           "ANIMATIC": animatic}
    result = subprocess.run(["bash", "-c", script], cwd=tmp_path, env=env, capture_output=True, text=True,
                            check=True)
    return result.stdout


def test_pull_request_body_names_animatic_only_after_success(tmp_path):
    assert "Silent animatic: the animatic artifact of run 42." in _pr_body(tmp_path / "ok", "success")
    for result in ("failure", "skipped"):
        assert "Silent animatic" not in _pr_body(tmp_path / result, result)


def test_failed_qc_skips_animatic():
    results = _simulate("auto", "qc")
    assert results["animatic"] == "skipped"
    assert results["pull-request"] == "skipped"


def test_failed_animatic_does_not_skip_pull_request():
    for start in ("auto", "book"):
        results = _simulate(start, "animatic")
        assert results["animatic"] == "failure"
        assert results["pull-request"] == "success"
