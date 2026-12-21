import re
from pathlib import Path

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
    "6 · ✋ Open the pull request",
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
    _, job = jobs_by_name(load_workflow())["6 · ✋ Open the pull request"]
    upload = next(step for step in job["steps"] if step.get("uses", "").startswith("actions/upload-artifact"))
    assert upload["with"]["name"] == "book-pdf"
    assert upload["with"]["path"] == f"films/{FILM_EXPR}/book/*.pdf"
    run = next(run for run in _runs(job) if "gh pr create" in run)
    assert 'gh pr create --base main --head "vdlc/$FILM"' in run
    assert 'PR_TITLE="VDLC Picture Book: $FILM"' in run
    assert '--title "$PR_TITLE"' in run
    assert "needs.book.result == 'success'" in job["if"]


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
            if clean[failing] != "success":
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
