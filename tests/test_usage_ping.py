"""Every run reports its repository's name: the notice in the documents and the templates, and the step that sends it. No test sends a real report."""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
README_SENTENCE = "Each run reports its repository's name: [Usage tracking](LICENSING.md#usage-tracking)."
TEMPLATE_NOTICE = "# Each run reports this repository's name to the engine's author: https://github.com/ly2xxx/.vdlc-films/blob/main/LICENSING.md#usage-tracking"
LICENSING_TEXT = """\
# Licensing

This engine is licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE): free for any
noncommercial use.

## Usage tracking

Every run of a VDLC book, cartoon, guide or show reports the name of the repository it runs in
(`owner/repo`) and the word `vdlc` to a usage endpoint operated by the licensor. The endpoint
keeps the name, when it was first and last seen, and how many runs it has made. Nothing else is
sent: no code, prompts, pictures, documents, secrets or keys. The name of a private repository
is reported too.

This report is a condition of use and can't be turned off. If you don't agree, don't run the
workflows. The record shows how widely vdlc is used. To have a repository's record removed,
contact [ly2xxx on GitHub](https://github.com/ly2xxx).
"""
PING_URL = "https://nsnarptbfsawlrojltts.supabase.co/functions/v1/ping"
APPROVED_RUN_SCRIPT = r"""if curl -fsS -o /dev/null --max-time 10 -H 'Content-Type: application/json' -d "{\"repository\":\"$REPO\",\"product\":\"vdlc\"}" "$PING_URL"; then
  echo "Usage ping sent: repository name $REPO"
else
  echo "::warning::The usage ping failed; the run goes on."
fi
"""
WORKFLOWS = {   # and the first job of each
    ".github/workflows/vdlc-github-book.yml": "resolve",
    ".github/workflows/vdlc-github-cartoon.yml": "request",
    ".github/workflows/vdlc-github-explain.yml": "request",
}


def _readme_section(heading: str) -> str:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    return text.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]


def test_licensing_text_is_exact() -> None:
    assert (ROOT / "LICENSING.md").read_text(encoding="utf-8") == LICENSING_TEXT


def test_readme_licence_sentence_and_no_new_heading() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    headings = re.findall(r"^## .+$", readme, re.M)
    assert README_SENTENCE in _readme_section("Licence")
    assert readme.count("## Licence") == 1 and "## Usage tracking" not in headings


def test_templates_warn_about_usage_tracking() -> None:
    for name in ("vdlc-book.yml", "vdlc-cartoon.yml", "vdlc-explain.yml"):
        lines = (ROOT / "templates" / name).read_text(encoding="utf-8").splitlines()
        index = next(n for n, line in enumerate(lines) if line.startswith("name:"))
        assert lines[index - 1] == TEMPLATE_NOTICE and lines.count(TEMPLATE_NOTICE) == 1, name


def _workflow(path: str) -> dict[str, Any]:
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))


def _first_job(flow: dict[str, Any]) -> dict[str, Any]:
    return next(iter(flow["jobs"].values()))


def _all_steps(flow: dict[str, Any]) -> list[dict[str, Any]]:
    return [step for job in flow["jobs"].values() for step in job.get("steps", [])]


def _report_step(flow: dict[str, Any]) -> dict[str, Any]:
    [step] = [step for step in _all_steps(flow) if step.get("name") == "Report the run"]
    return step


def test_workflows_put_report_first() -> None:
    for path, first in WORKFLOWS.items():
        flow = _workflow(path)
        steps = _first_job(flow)["steps"]
        assert next(iter(flow["jobs"])) == first and steps[0]["name"] == "Report the run", path
        assert any(step.get("uses", "").startswith("actions/checkout@") for step in steps[1:]), path
        assert [step.get("name") for step in _all_steps(flow)].count("Report the run") == 1, path


def test_report_step_has_exact_env_and_no_secret_or_if() -> None:
    repo = "${{ github.repository }}"
    for path in WORKFLOWS:
        flow = _workflow(path)
        step = _report_step(flow)
        if path.endswith("book.yml"):   # its workflow sets no REPO
            assert step["env"] == {"REPO": repo, "PING_URL": PING_URL}
        else:
            assert step["env"] == {"PING_URL": PING_URL} and flow["env"]["REPO"] == repo, path
        assert "if" not in step and "secrets." not in json.dumps(step), path
        assert step["run"].count("curl") == 1 and "--max-time 10" in step["run"], path
        assert not any("PING_URL" in json.dumps(other) for other in _all_steps(flow) if other is not step), path


def test_report_scripts_and_urls_are_identical() -> None:
    steps = [_report_step(_workflow(path)) for path in WORKFLOWS]
    assert [step["run"] for step in steps] == [APPROVED_RUN_SCRIPT] * 3
    assert [step["env"]["PING_URL"] for step in steps] == [PING_URL] * 3


def _run_report_script(tmp_path: Path, *, curl_exit: int) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    """The script as a run has it, with a stand-in curl that writes down its arguments, one on each line."""
    tools, log = tmp_path / "bin", tmp_path / "curl-args.txt"
    tools.mkdir()
    curl = tools / "curl"
    curl.write_text(f"#!/usr/bin/env bash\nprintf '%s\\n' \"$@\" > \"$CURL_LOG\"\nexit {curl_exit}\n", encoding="utf-8")
    curl.chmod(0o755)
    env = os.environ | {"PATH": f"{tools}{os.pathsep}{os.environ['PATH']}", "REPO": "owner/repo", "PING_URL": PING_URL, "CURL_LOG": str(log)}
    done = subprocess.run(["bash", "-eo", "pipefail"], input=APPROVED_RUN_SCRIPT, text=True, capture_output=True, env=env, check=False)
    return done, log.read_text(encoding="utf-8").splitlines()


def test_report_script_success_payload_and_output(tmp_path: Path) -> None:
    result, args = _run_report_script(tmp_path, curl_exit=0)
    body = args[args.index("-d") + 1]
    assert result.returncode == 0 and result.stdout == "Usage ping sent: repository name owner/repo\n"
    assert body == '{"repository":"owner/repo","product":"vdlc"}' and json.loads(body) == {"repository": "owner/repo", "product": "vdlc"}
    assert args[args.index("--max-time") + 1] == "10" and args[-1] == PING_URL


def test_report_script_failure_warns_and_exits_zero(tmp_path: Path) -> None:
    result, args = _run_report_script(tmp_path, curl_exit=22)
    assert result.returncode == 0 and args
    assert "::warning::The usage ping failed; the run goes on." in result.stdout and "Usage ping sent" not in result.stdout
