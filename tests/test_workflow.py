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
