<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/usage-tracking.md#rules-for-every-piece,docs/usage-tracking.md#facts-the-plan-must-not-guess,docs/usage-tracking.md#piece-1@6c193f3 -->
## Approach
The smallest change is to add the approved notices to `LICENSING.md`, the README Licence section, and the three templates; insert the same approved report step as the first step of the first job in the three named workflows; and add one focused pytest module that parses those files and executes only the approved script with a stand-in `curl` first in `PATH`. The work splits into three review gates: notices, workflow insertion and structure, then runtime payload/failure proof, with the existing full suite verified at final verification.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `LICENSING.md` is added with the approved Licensing and Usage tracking text, the README’s Licence section gains the single sentence linking to `LICENSING.md#usage-tracking`, and each template’s opening comment names the usage-tracking notice. | 1, 2, 3, 4, 18 | Phase 1 |
| In `vdlc-github-book.yml`, `vdlc-github-cartoon.yml`, and `vdlc-github-explain.yml`, the approved report step is the first step of the first job, before the checkout; the book step supplies `REPO` in its own `env`, while the cartoon and explain steps rely on their workflow-level `REPO`. | 5, 6, 7, 8, 16 | Phase 2 |
| The report step sends only `repository` and `product` (`vdlc`), names no secret, has no `if`, uses one attempt of at most 10 seconds, and on failure prints a warning while the run exits successfully; success prints `Usage ping sent: repository name <owner/repo>`. | 9, 10, 13, 14, 15 | Phase 2–3 |
| The three workflows’ ping scripts and URLs are identical, no other step uses `PING_URL`, and a new `tests/test_usage_ping.py` checks the workflows, docs, and templates using a stand-in `curl` first in `PATH` so tests never send a real ping. | 11, 12, 17, 18 | Phase 2–3 |
| The existing tests still pass. | 19 | Phase 1–3; final verification runs `python -m pytest -q` |

## Phase 1: Notices in docs and templates
<!-- phase: 1 -->
<!-- targets: LICENSING.md, README.md, templates/vdlc-book.yml, templates/vdlc-cartoon.yml, templates/vdlc-explain.yml, tests/test_usage_ping.py -->
<!-- frozen: tests/test_readme.py, tests/test_workflow.py, tests/cartoon/test_cartoon_workflow.py, tests/explain/test_explain_workflow.py, .github/workflows/vdlc-github-book.yml, .github/workflows/vdlc-github-cartoon.yml, .github/workflows/vdlc-github-explain.yml -->

**Goal:** A reviewer can read the three notices in the docs/templates and run the new documentation/template tests without touching any workflow.

**Changes:**
- `LICENSING.md`: create the file with exactly the fenced markdown block from `spec.md` Interfaces, byte-for-byte, including the final newline after `contact [ly2xxx on GitHub](https://github.com/ly2xxx).`
- `README.md`: in the existing `## Licence` section, before the next `## ` heading, append a blank line if needed and then exactly:
  `Each run reports its repository's name: [Usage tracking](LICENSING.md#usage-tracking).`
  Add or change no heading.
- `templates/vdlc-book.yml`, `templates/vdlc-cartoon.yml`, `templates/vdlc-explain.yml`: insert exactly this line as the last line of the opening comment block, directly above `name:` with no blank line between:
  `# Each run reports this repository's name to the engine's author: https://github.com/ly2xxx/.vdlc-films/blob/main/LICENSING.md#usage-tracking`
- `tests/test_usage_ping.py`: create a pytest module with `ROOT = Path(__file__).resolve().parents[1]`, constants `LICENSING_TEXT`, `README_SENTENCE`, `TEMPLATE_NOTICE`, and helper:
  `def _readme_section(heading: str) -> str` — reads `README.md`, finds `## {heading}\n`, returns text up to the next `\n## ` or end of file.
  No dependency changes.

**Definition of done:**
- [ ] `tests/test_usage_ping.py`, test `test_licensing_text_is_exact`: proves spec behaviour 1 and 18; pattern is `(ROOT / "LICENSING.md").read_text(encoding="utf-8") == LICENSING_TEXT`; assertion is exact string equality with the approved text plus final newline. No fixtures beyond `tmp_path` needed.
- [ ] `tests/test_usage_ping.py`, test `test_readme_licence_sentence_and_no_new_heading`: proves spec behaviours 2, 3, and 18; pattern is `_readme_section("Licence")` and heading extraction from README lines; assertions are `README_SENTENCE in section`, `readme.count("## Licence") == 1`, and `"## Usage tracking" not in headings`. Existing `tests/test_readme.py::test_h2_headings_in_order` remains frozen and is run in this phase to prove heading order.
- [ ] `tests/test_usage_ping.py`, test `test_templates_warn_about_usage_tracking`: proves spec behaviour 4 and 18; pattern is read each template, find the first line starting with `name:`, and compare the immediately preceding line; assertions are `lines[index - 1] == TEMPLATE_NOTICE` and exactly one occurrence of `TEMPLATE_NOTICE` per template. No teardown needed.
- [ ] Frozen existing tests still pass: `tests/test_readme.py` and `tests/test_workflow.py`.

**Verify:**
```bash
python -m pytest tests/test_usage_ping.py tests/test_readme.py tests/test_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Report step in the three workflows
<!-- phase: 2 -->
<!-- targets: .github/workflows/vdlc-github-book.yml, .github/workflows/vdlc-github-cartoon.yml, .github/workflows/vdlc-github-explain.yml, tests/test_usage_ping.py -->
<!-- frozen: LICENSING.md, README.md, templates/vdlc-book.yml, templates/vdlc-cartoon.yml, templates/vdlc-explain.yml, tests/test_workflow.py, tests/cartoon/test_cartoon_workflow.py, tests/explain/test_explain_workflow.py, tests/test_readme.py -->

**Goal:** A reviewer can see the report step as the first step of the first job in all three workflows, with the exact env and identical script, and the existing workflow tests still pass.

**Changes:**
- `.github/workflows/vdlc-github-book.yml`: in job `resolve`, insert as the first entry under `steps:`, before the checkout, exactly:
```yaml
- name: Report the run   # the repository's name and "vdlc", nothing else: LICENSING.md
  env:
    REPO: ${{ github.repository }}
    PING_URL: https://nsnarptbfsawlrojltts.supabase.co/functions/v1/ping
  run: |
    if curl -fsS -o /dev/null --max-time 10 -H 'Content-Type: application/json' -d "{\"repository\":\"$REPO\",\"product\":\"vdlc\"}" "$PING_URL"; then
      echo "Usage ping sent: repository name $REPO"
    else
      echo "::warning::The usage ping failed; the run goes on."
    fi
```
  Match the existing `steps` indentation. Do not change workflow-level `env`, triggers, permissions, job order, or other steps.
- `.github/workflows/vdlc-github-cartoon.yml` and `.github/workflows/vdlc-github-explain.yml`: in job `request`, insert as the first entry under `steps:`, before the checkout, exactly:
```yaml
- name: Report the run   # the repository's name and "vdlc", nothing else: LICENSING.md
  env:
    PING_URL: https://nsnarptbfsawlrojltts.supabase.co/functions/v1/ping
  run: |
    if curl -fsS -o /dev/null --max-time 10 -H 'Content-Type: application/json' -d "{\"repository\":\"$REPO\",\"product\":\"vdlc\"}" "$PING_URL"; then
      echo "Usage ping sent: repository name $REPO"
    else
      echo "::warning::The usage ping failed; the run goes on."
    fi
```
  The cartoon/explain steps must not add a `REPO` env entry; they rely on the existing workflow-level `REPO: ${{ github.repository }}`.
- `tests/test_usage_ping.py`: add `import json`, `import yaml`, `from typing import Any`; constants:
  `PING_URL = "https://nsnarptbfsawlrojltts.supabase.co/functions/v1/ping"`;
  `APPROVED_RUN_SCRIPT` set to the exact `run` block above, including the final newline;
  `WORKFLOWS` mapping the three paths to their first-job ids (`resolve`, `request`, `request`).
  Add helpers:
  `def _workflow(path: str) -> dict[str, Any]`
  `def _first_job(flow: dict[str, Any]) -> dict[str, Any]`
  `def _report_step(flow: dict[str, Any]) -> dict[str, Any]`
  `def _all_steps(flow: dict[str, Any]) -> list[dict[str, Any]]`
  using `yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))`.

**Definition of done:**
- [ ] `tests/test_usage_ping.py`, test `test_workflows_put_report_first`: proves spec behaviours 5, 6, and 16; pattern loops over `WORKFLOWS`, parses YAML, asserts the first job id, asserts `job["steps"][0]["name"] == "Report the run"`, asserts a checkout step exists at index `> 0` via `step.get("uses", "").startswith("actions/checkout@")`, and asserts exactly one step named `Report the run` in the whole workflow. No teardown.
- [ ] `tests/test_usage_ping.py`, test `test_report_step_has_exact_env_and_no_secret_or_if`: proves spec behaviours 7, 8, 9, 10, and 12; pattern extracts the report step and all steps. Assertions: book `step["env"] == {"REPO": "${{ github.repository }}", "PING_URL": PING_URL}`; cartoon/explain `step["env"] == {"PING_URL": PING_URL}` and `flow["env"]["REPO"] == "${{ github.repository }}"`; `"if" not in step`; `"secrets." not in json.dumps(step)`; `step["run"].count("curl") == 1`; `"--max-time 10" in step["run"]`; every non-report step has `"PING_URL" not in json.dumps(step)`.
- [ ] `tests/test_usage_ping.py`, test `test_report_scripts_and_urls_are_identical`: proves spec behaviour 11 and 18; pattern collects `_report_step(flow)["run"]` and `_report_step(flow)["env"]["PING_URL"]` for all three workflows; assertions are all three scripts equal `APPROVED_RUN_SCRIPT` and all three URLs equal `PING_URL`.
- [ ] Frozen existing tests still pass: `tests/test_workflow.py`, `tests/cartoon/test_cartoon_workflow.py`, `tests/explain/test_explain_workflow.py`.

**Verify:**
```bash
python -m pytest tests/test_usage_ping.py tests/test_workflow.py tests/cartoon/test_cartoon_workflow.py tests/explain/test_explain_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Ping payload and failure proof
<!-- phase: 3 -->
<!-- targets: tests/test_usage_ping.py -->
<!-- frozen: .github/workflows/vdlc-github-book.yml, .github/workflows/vdlc-github-cartoon.yml, .github/workflows/vdlc-github-explain.yml, LICENSING.md, README.md, templates/vdlc-book.yml, templates/vdlc-cartoon.yml, templates/vdlc-explain.yml, tests/test_workflow.py, tests/cartoon/test_cartoon_workflow.py, tests/explain/test_explain_workflow.py, tests/test_readme.py -->

**Goal:** A reviewer can run the approved script with a stand-in `curl` and see the exact JSON body, success output, and warning-on-failure behavior without network access.

**Changes:**
- `tests/test_usage_ping.py`: add `import os`, `import subprocess`. Add helper:
  `def _run_report_script(tmp_path: Path, *, curl_exit: int) -> tuple[subprocess.CompletedProcess[str], list[str]]`
  It creates `tmp_path / "bin"`, writes `tmp_path / "bin" / "curl"` with:
  `#!/usr/bin/env bash`
  `printf '%s\n' "$@" > "$CURL_LOG"`
  `exit <curl_exit>`
  then `chmod(0o755)`. It builds `env = os.environ.copy()`, prepends the bin dir to `PATH`, sets `REPO="owner/repo"`, `PING_URL=PING_URL`, `CURL_LOG=str(tmp_path / "curl-args.txt")`, and runs:
  `subprocess.run(["bash", "-eo", "pipefail"], input=APPROVED_RUN_SCRIPT, text=True, capture_output=True, env=env, check=False)`.
  It returns the completed process and `CURL_LOG` lines split by newline. `tmp_path` is the teardown; no threads or servers.

**Definition of done:**
- [ ] `tests/test_usage_ping.py`, test `test_report_script_success_payload_and_output`: proves spec behaviours 13, 14, and 17; pattern runs `_run_report_script(tmp_path, curl_exit=0)` with the stand-in first in `PATH`; assertions: `result.returncode == 0`, `result.stdout == "Usage ping sent: repository name owner/repo\n"`, `args[args.index("-d") + 1] == '{"repository":"owner/repo","product":"vdlc"}'`, `json.loads(args[args.index("-d") + 1]) == {"repository": "owner/repo", "product": "vdlc"}`, and `args[args.index("--max-time") + 1] == "10"`.
- [ ] `tests/test_usage_ping.py`, test `test_report_script_failure_warns_and_exits_zero`: proves spec behaviours 15 and 17; pattern runs `_run_report_script(tmp_path, curl_exit=22)` with the stand-in first in `PATH`; assertions: `result.returncode == 0` and `"::warning::The usage ping failed; the run goes on." in result.stdout`.
- [ ] No test starts a server, background thread, or contacts the real endpoint; every execution uses the stand-in `curl` first in `PATH`.

**Verify:**
```bash
python -m pytest tests/test_usage_ping.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The workflow insertion could change first-step assumptions in existing tests; Phase 2 runs `tests/test_workflow.py`, `tests/cartoon/test_cartoon_workflow.py`, and `tests/explain/test_explain_workflow.py`.
- The README sentence could disturb heading order; Phase 1 runs frozen `tests/test_readme.py`.
- A template notice could be inserted with a blank line or not immediately before `name:`; Phase 1’s template test checks the exact preceding line.
- The report script could drift between workflows or carry an extra `PING_URL`/secret; Phase 2 checks exact env, one `curl`, and identical scripts/URLs.
- The runtime tests could accidentally call the real endpoint; Phase 3 puts a stand-in `curl` first in `PATH` and asserts its recorded arguments.
- Existing tests could regress outside the files changed here; final verification runs `python -m pytest -q`.

## Open questions
- The approved licensing text says “book, cartoon, guide or show”; the intent assumes this does not require a fourth workflow in piece 1. This plan follows that assumption and changes only the three named workflows and templates.
- The approved design does not name individual test functions in `tests/test_usage_ping.py`; any pytest test names are acceptable provided the module automates the checks in **Behaviour**.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/038-usage-tracking-piece-1-every-run/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/038-usage-tracking-piece-1-every-run`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

