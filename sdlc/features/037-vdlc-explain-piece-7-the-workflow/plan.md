<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-7@dd39996 -->
## Approach
Add a new `vdlc_explain/request.py` that parses GitHub dispatch, issue, and comment events into the single request dict, expose it through `python -m vdlc_explain request [--pull FILE]`, and add a read-only reusable workflow plus a caller template. Existing explain stages are invoked by command exactly as they already are; no existing stage, workflow, template, requirement, or test is changed.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `.github/workflows/vdlc-github-explain.yml` exists and runs the explain stages named at the top of `docs/vdlc-explain.md`; `templates/vdlc-explain.yml` is the caller for any repository; no existing `vdlc/`, `vdlc_cartoon/`, workflow, template, requirement or show step changes; a run starts from Run workflow or an issue labelled `vdlc-explain` (an empty issue is enough), accepts optional `focus:` and `for:` (`everyone`, `developer`, `both`), and assumes no particular default branch name. | 1–5, 19–24, 29–30 | 3, with event parsing in 1 |
| `python -m vdlc_explain request [--pull FILE]` reads the event and writes the outputs `do` (`start`, `map`, `line`, `lines`, `film` or `nothing`), `words`, `focus`, `for` and `number`; on a failure, `__main__.py` writes the output `problem`. | 1–18 | 1 and 2 |
| Replies `/map note`, `/line`, `/lines note` and `/film` are accepted only on `explain/guide` and only from an owner, member or collaborator; `/map` also writes the lines again. | 6–14, 23 | 1 and 3 |
| The job that reads code and holds the key cannot write to the repository; private repositories are refused unless the caller says `private-ok: true`; secrets are skipped and key-like values hidden; the map is always made from, and checked against, the newest commit of the default branch; `/film` runs `check` first and stops when a quote is gone from the branch's code; a `docs/explain/` without `map.json` stops and says so. | 15–16, 21–22, 24–25 | 1 and 3 |
| Films are artifacts for 90 days or the repository's shorter limit; the final comment says to attach a film to a comment where GitHub plays it; a failure leaves one comment with the stage and reason and changes nothing else. | 26–28 | 3 |
| The existing tests still pass. | 30 | 3 |

## Phase 1: Request parsing

<!-- phase: 1 -->
<!-- targets: vdlc_explain/request.py, tests/explain/test_request.py -->
<!-- frozen: vdlc_explain/__main__.py, vdlc_explain/scan.py, vdlc_explain/map.py, vdlc_explain/page.py, vdlc_explain/lines.py, vdlc_explain/timeline.py, vdlc_explain/stage.py, vdlc_explain/sound.py, vdlc_explain/film.py, vdlc/**, vdlc_cartoon/**, .github/workflows/cartoon-tests.yml, .github/workflows/explain-tests.yml, .github/workflows/sdlc.yml, .github/workflows/sdlc-phase.yml, .github/workflows/vdlc-github-book.yml, .github/workflows/vdlc-github-cartoon.yml, templates/vdlc-book.yml, templates/vdlc-cartoon.yml, requirements.txt, requirements-cartoon.txt, tests/explain/test_map_check.py, tests/explain/test_lines.py, tests/explain/test_timeline.py, tests/explain/test_files.py, tests/explain/test_mask_read.py, tests/test_readme.py -->

**Goal:** `vdlc_explain.request.read_request` starts, reads or ignores dispatch, issue and comment events exactly as the spec describes, and refuses private repositories without `private-ok`.

**Changes:**
- Create `vdlc_explain/request.py` with:
  - Imports: `from __future__ import annotations`, `json`, `os`, `from pathlib import Path`, `from typing import Any`, `from vdlc.report import Report`, `from vdlc_explain.scan import ExplainInputError`.
  - Constants exactly:
    - `HEARD: tuple[str, ...] = ("OWNER", "MEMBER", "COLLABORATOR")`
    - `STEPS: tuple[str, ...] = ("start", "map", "line", "lines", "film")`
    - `REPLIES: dict[str, str] = {"/map": "map", "/line": "line", "/lines": "lines", "/film": "film"}`
  - `def read_reply(text: str) -> tuple[str, str] | None`: strip `text`; split once on whitespace; `head` must be a key of `REPLIES`. For `/map` and `/lines`, a missing or empty note raises `ExplainInputError("/map needs a note")` or `ExplainInputError("/lines needs a note")`. For `/line` and `/film`, return `("line", "")` or `("film", "")` only when no extra text is present; extra text returns `None`. Unknown commands return `None`.
  - `def _nothing() -> dict[str, str]`: returns `{"do": "nothing", "words": "", "focus": "", "for": "", "number": ""}`.
  - `def _check_private(event: dict[str, Any], fields: dict[str, str]) -> None`: if `event.get("repository", {}).get("private") is True` and `fields.get("FIELD_PRIVATE_OK", "") != "true"`, raise `ExplainInputError("private repositories need private-ok: true")`.
  - `def _for(value: str) -> str`: strip `value`; accept only `""`, `"everyone"`, `"developer"`, `"both"`; otherwise raise `ExplainInputError("for must be everyone, developer or both")`.
  - `def _issue_request(issue: dict[str, Any]) -> dict[str, str]`: if no label dict in `issue.get("labels", [])` has `name == "vdlc-explain"`, return `_nothing()`. Read `issue.get("body") or ""` line by line; for a line whose text before the first `:` is `focus` or `for` case-insensitively, set `focus` or `for` to the stripped text after `:`. Validate `for` with `_for`. Return `{"do": "start", "words": "", "focus": focus, "for": audience, "number": str(issue.get("number", ""))}`.
  - `def _comment_request(event: dict[str, Any], pull: dict[str, Any] | None) -> dict[str, str]`: use `event.get("comment") or {}`, `event.get("issue") or {}`, and `pull or event.get("pull_request") or {}`. Return `_nothing()` unless `pull.get("head", {}).get("ref") == "explain/guide"`, unless `pull.get("head", {}).get("repo", {}).get("full_name") == event.get("repository", {}).get("full_name")`, and unless `comment.get("author_association")` is in `HEARD`. Call `read_reply(comment.get("body", ""))`; if `None`, return `_nothing()`. Return `{"do": do, "words": words, "focus": "", "for": "", "number": str(issue.get("number", ""))}`.
  - `def read_request(event: dict[str, Any], fields: dict[str, str], pull: dict[str, Any] | None = None) -> dict[str, str]`: if `event` is not a dict, raise `ExplainInputError("the event must be a JSON object")`; call `_check_private`; if `event.get("comment")` is a dict, return `_comment_request`; if `event.get("issue")` is a dict, return `_issue_request`; otherwise return `{"do": "start", "words": "", "focus": str(fields.get("FIELD_FOCUS", "")).strip(), "for": _for(str(fields.get("FIELD_FOR", ""))), "number": ""}`.
  - `def output(values: dict[str, str]) -> None`: read `GITHUB_OUTPUT` from `os.environ`; if absent, return; append one `key=value\n` line per dict item in insertion order using UTF-8.
  - `def request_run(pull_file: str | None = None) -> tuple[Report, bool]`: read `GITHUB_EVENT_PATH`; missing path or unreadable/invalid JSON raises `ExplainInputError("cannot read event: ...")`. If `pull_file` is given, read and parse it the same way. Build `fields = {"FIELD_FOCUS": os.environ.get("FIELD_FOCUS", ""), "FIELD_FOR": os.environ.get("FIELD_FOR", ""), "FIELD_PRIVATE_OK": os.environ.get("FIELD_PRIVATE_OK", "")}`. Call `read_request(event, fields, pull)`, call `output(values)`, and return `(Report("VDLC explain"), True)`.
- Do not import or call existing explain stage functions from `request.py`; only `Report` and `ExplainInputError` are imported.

**Definition of done:**
- [ ] `tests/explain/test_request.py`, `test_dispatch_starts_with_focus_and_for`: calls `read_request` with `{"repository": {"full_name": "owner/repo", "private": False}}` and fields `FIELD_FOCUS=src`, `FIELD_FOR=developer`; asserts exact dict `{"do": "start", "words": "", "focus": "src", "for": "developer", "number": ""}`.
- [ ] `tests/explain/test_request.py`, `test_dispatch_rejects_unknown_for`: fields `FIELD_FOR=team`; asserts `pytest.raises(ExplainInputError)` and the message contains `for`.
- [ ] `tests/explain/test_request.py`, `test_empty_labelled_issue_starts`: issue dict with `number=12`, `body=""`, `labels=[{"name": "vdlc-explain"}]`; asserts `do=start`, empty words/focus/for, `number="12"`.
- [ ] `tests/explain/test_request.py`, `test_issue_body_has_focus_and_for`: issue body `focus: src/lib\nfor: developer`; asserts `focus="src/lib"`, `for="developer"`.
- [ ] `tests/explain/test_request.py`, `test_issue_without_label_does_nothing`: labels without `vdlc-explain`; asserts every value in the result is the empty string except `do="nothing"`.
- [ ] `tests/explain/test_request.py`, `test_authorized_replies`: parametrized over `/map add tests` -> `("map", "add tests")`, `/line` -> `("line", "")`, `/lines add detail` -> `("lines", "add detail")`, `/film` -> `("film", "")`; builds an `issue_comment` event with `comment.author_association="OWNER"`, `issue.number=7`, `repository.full_name="owner/repo"`, and `pull={"head": {"ref": "explain/guide", "repo": {"full_name": "owner/repo"}}}`; asserts `do`, `words`, and `number="7"`.
- [ ] `tests/explain/test_request.py`, `test_map_and_lines_need_notes`: parametrized `/map` and `/lines`; asserts `ExplainInputError` from `read_reply` and from `read_request` when the comment body is used.
- [ ] `tests/explain/test_request.py`, `test_comment_on_other_branch_does_nothing`: same authorized comment but `pull.head.ref="feature/x"`; asserts `do="nothing"`.
- [ ] `tests/explain/test_request.py`, `test_comment_from_outsider_does_nothing`: `author_association="CONTRIBUTOR"`; asserts `do="nothing"`.
- [ ] `tests/explain/test_request.py`, `test_comment_from_fork_does_nothing`: `pull.head.repo.full_name="someone/else"`; asserts `do="nothing"`.
- [ ] `tests/explain/test_request.py`, `test_unknown_comment_does_nothing`: body `"hello"`; asserts `do="nothing"`.
- [ ] `tests/explain/test_request.py`, `test_private_repository_is_refused`: event with `repository.private=True`, fields without `FIELD_PRIVATE_OK`; asserts `ExplainInputError` whose message contains `private`.
- [ ] `tests/explain/test_request.py`, `test_private_repository_with_private_ok`: same event with `FIELD_PRIVATE_OK="true"`; asserts no privacy raise and `do="start"`.
- [ ] No fixture starts a server, thread, network request, model call, browser, or subprocess; all tests are pure in-process calls and need no teardown.

**Verify:**
```bash
python -m pytest tests/explain/test_request.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Request command

<!-- phase: 2 -->
<!-- targets: vdlc_explain/__main__.py, tests/explain/test_request_command.py -->
<!-- frozen: tests/explain/test_request.py, vdlc_explain/request.py, vdlc_explain/scan.py, vdlc_explain/map.py, vdlc_explain/page.py, vdlc_explain/lines.py, vdlc_explain/timeline.py, vdlc_explain/stage.py, vdlc_explain/sound.py, vdlc_explain/film.py, vdlc/**, vdlc_cartoon/**, .github/workflows/cartoon-tests.yml, .github/workflows/explain-tests.yml, .github/workflows/sdlc.yml, .github/workflows/sdlc-phase.yml, .github/workflows/vdlc-github-book.yml, .github/workflows/vdlc-github-cartoon.yml, templates/vdlc-book.yml, templates/vdlc-cartoon.yml, requirements.txt, requirements-cartoon.txt -->

**Goal:** `python -m vdlc_explain request [--pull FILE]` writes the request outputs on success and writes only `problem` and exits 2 on `ExplainInputError`.

**Changes:**
- In `vdlc_explain/__main__.py`:
  - Import `from vdlc_explain import request as explain_request` and keep any existing `ExplainInputError` import.
  - In `build_parser()`, add a subparser named `"request"` with `help="Read the GitHub event"` and `request_parser.add_argument("--pull", metavar="FILE", default=None)`.
  - In `run(args)`, before existing command branches, add:
    ```python
    if args.command == "request":
        return explain_request.request_run(args.pull)
    ```
    Keep `run`'s existing `tuple[Report, bool]` return shape for every command.
  - In `main(argv)` keep the existing signature. Wrap the call to `run(args)` so `ExplainInputError` from a `request` command calls `explain_request.output({"problem": str(error)})` and returns `2`. For non-request commands preserve the existing error handling and return code. After `run` returns, if `args.command == "request"` return `0` when the boolean is true and `2` when it is false; otherwise keep the existing `report.emit()` and `0 if ok else 1` behavior.
- The `request` command must not print a traceback for `ExplainInputError`; it must write the single `problem` output and exit 2.

**Definition of done:**
- [ ] `tests/explain/test_request_command.py`, helper `run_request(tmp_path, monkeypatch, event, fields=None, pull=None)`: writes JSON to `tmp_path/event.json`, writes an empty `tmp_path/out`, sets `GITHUB_EVENT_PATH` and `GITHUB_OUTPUT`, sets each supplied `FIELD_*` environment variable, calls `main(["request"] + (["--pull", str(pull_path)] if pull else []))`, and returns `(code, output_text)`.
- [ ] `tests/explain/test_request_command.py`, `test_request_writes_every_output`: valid dispatch event, fields `FIELD_FOCUS=src`, `FIELD_FOR=developer`; asserts `code == 0`; parses output lines into a dict; asserts exact `{"do": "start", "words": "", "focus": "src", "for": "developer", "number": ""}`.
- [ ] `tests/explain/test_request_command.py`, `test_request_failure_writes_only_problem`: event with `repository.private=True`, no `FIELD_PRIVATE_OK`; asserts `code == 2`; parses output into a dict; asserts `list(result) == ["problem"]` and `"private" in result["problem"].lower()`.
- [ ] `tests/explain/test_request_command.py`, `test_request_reads_pull_file`: event with `issue.number=9`, `comment.body="/map add tests"`, `comment.author_association="MEMBER"`, `repository.full_name="owner/repo"`, and a PR JSON file containing `{"head": {"ref": "explain/guide", "repo": {"full_name": "owner/repo"}}}`; asserts `code == 0`, `do="map"`, `words="add tests"`, `number="9"`.
- [ ] No fixture starts a server, thread, network request, model call, browser, or subprocess; tests use `monkeypatch.chdir` only if needed, and no teardown is required beyond `tmp_path`.

**Verify:**
```bash
python -m pytest tests/explain/test_request_command.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Workflow and caller template

<!-- phase: 3 -->
<!-- targets: .github/workflows/vdlc-github-explain.yml, templates/vdlc-explain.yml, tests/explain/test_explain_workflow.py -->
<!-- frozen: vdlc_explain/request.py, vdlc_explain/__main__.py, vdlc_explain/scan.py, vdlc_explain/map.py, vdlc_explain/page.py, vdlc_explain/lines.py, vdlc_explain/timeline.py, vdlc_explain/stage.py, vdlc_explain/sound.py, vdlc_explain/film.py, vdlc/**, vdlc_cartoon/**, .github/workflows/cartoon-tests.yml, .github/workflows/explain-tests.yml, .github/workflows/sdlc.yml, .github/workflows/sdlc-phase.yml, .github/workflows/vdlc-github-book.yml, .github/workflows/vdlc-github-cartoon.yml, templates/vdlc-book.yml, templates/vdlc-cartoon.yml, requirements.txt, requirements-cartoon.txt, tests/explain/test_request.py, tests/explain/test_request_command.py, tests/explain/test_map_check.py, tests/explain/test_lines.py, tests/explain/test_timeline.py, tests/test_readme.py -->

**Goal:** A caller can start, revise and film an explain guide from GitHub; code-reading and key-holding jobs are contents-read-only; map always uses the newest default branch; `/film` checks first; films are 90-day artifacts; failures post one stage-and-reason comment and push only to `explain/guide`.

**Changes:**
- Create `.github/workflows/vdlc-github-explain.yml`:
  - `name: vdlc-github-explain`.
  - Triggers:
    - `workflow_dispatch` with string inputs `focus` (default `""`) and `for` (default `""`).
    - `workflow_call` with string inputs `focus` and `for`, and boolean input `private-ok` default `false`.
    - `issues: types: [opened, labeled]`.
    - `issue_comment: types: [created]`.
  - Top-level `permissions: contents: read`.
  - Job `request`, `runs-on: ubuntu-latest`, permissions `contents: read`, `issues: read`, `pull-requests: read`. Outputs `do`, `words`, `focus`, `for`, `number`, `problem` from a step `id: request`. Steps: checkout; setup Python; install `requirements.txt`; if `github.event_name == 'issue_comment'` and `github.event.issue.pull_request`, run `gh api "repos/${{ github.repository }}/pulls/${{ github.event.issue.number }}" > pull.json` with `GH_TOKEN: ${{ github.token }}`; then `id: request`, `continue-on-error: true`, env `FIELD_FOCUS: ${{ inputs.focus || '' }}`, `FIELD_FOR: ${{ inputs.for || '' }}`, `FIELD_PRIVATE_OK: ${{ inputs.private-ok && 'true' || 'false' }}`, run `python -m vdlc_explain request` or `python -m vdlc_explain request --pull pull.json` when that file exists.
  - Job `problem`, `needs: request`, `if: needs.request.outputs.problem != '' && needs.request.outputs.number != ''`, permissions `issues: write` and `pull-requests: write`; one step runs `gh issue comment "${{ needs.request.outputs.number }}" --body "Explain request failed: ${{ needs.request.outputs.problem }}"`.
  - Job `guide`, `needs: request`, `if: needs.request.outputs.problem == '' && (needs.request.outputs.do == 'start' || needs.request.outputs.do == 'map' || needs.request.outputs.do == 'line' || needs.request.outputs.do == 'lines')`, permissions `contents: read`, `issues: write`, `pull-requests: write`, env `OLLAMA_API_KEY: ${{ secrets.OLLAMA_API_KEY }}`.
    - Step `checkout-default`, `if: needs.request.outputs.do == 'start' || needs.request.outputs.do == 'map'`, `uses: actions/checkout@v4`, `with: {ref: "${{ github.event.repository.default_branch }}", fetch-depth: 0}`.
    - Step `checkout-guide`, `if: needs.request.outputs.do == 'line' || needs.request.outputs.do == 'lines'`, `uses: actions/checkout@v4`, `with: {ref: "explain/guide", fetch-depth: 0}`.
    - Setup Python and install `requirements.txt`.
    - Step `id: start`, `if: needs.request.outputs.do == 'start'`, `continue-on-error: true`, run `python -m vdlc_explain scan --focus "${{ needs.request.outputs.focus }}"`, then `python -m vdlc_explain map --focus "${{ needs.request.outputs.focus }}" --note ""`, then `python -m vdlc_explain lines --note "" --for "${{ needs.request.outputs.for }}"`, then `python -m vdlc_explain page`, all with `2>&1 | tee start.log`.
    - Step `id: map`, `if: needs.request.outputs.do == 'map'`, `continue-on-error: true`, run `python -m vdlc_explain map --focus "${{ needs.request.outputs.focus }}" --note "${{ needs.request.outputs.words }}"`, then `python -m vdlc_explain lines --note "${{ needs.request.outputs.words }}" --for "${{ needs.request.outputs.for }}"`, then `python -m vdlc_explain page`, all with `2>&1 | tee map.log`.
    - Step `id: revise`, `if: needs.request.outputs.do == 'line' || needs.request.outputs.do == 'lines'`, `continue-on-error: true`, run `python -m vdlc_explain lines --reply "${{ github.event.comment.body }}" --for "${{ needs.request.outputs.for }}"`, then `python -m vdlc_explain page`, all with `2>&1 | tee revise.log`.
    - Upload artifact `explain-guide`, path `docs/explain`, `retention-days: 90`, only when the corresponding `start`, `map`, or `revise` step outcome is `success`.
    - Failure step `if: steps.start.outcome == 'failure' || steps.map.outcome == 'failure' || steps.revise.outcome == 'failure'`, with `GH_TOKEN`, stage outcomes in env, a shell block choosing `stage=start`/`map`/`lines` and the matching log, `reason=$(tail -n 1 "$log" 2>/dev/null || true)`, `gh issue comment "${{ needs.request.outputs.number }}" --body "Explain ${stage} failed: ${reason}"`, then `exit 1`.
  - Job `film`, `needs: request`, `if: needs.request.outputs.problem == '' && needs.request.outputs.do == 'film'`, permissions `contents: read`, `issues: write`, `pull-requests: write`, env `OLLAMA_API_KEY: ${{ secrets.OLLAMA_API_KEY }}`.
    - Checkout `explain/guide` with `fetch-depth: 0`; setup Python; install `requirements.txt`.
    - Step `id: check`, `continue-on-error: true`, run `python -m vdlc_explain check 2>&1 | tee check.log`.
    - Step `id: voices`, `if: steps.check.outcome == 'success'`, `continue-on-error: true`, run `python -m vdlc_explain voices --out explain-work 2>&1 | tee voices.log`.
    - Step `id: sound`, `if: steps.voices.outcome == 'success'`, `continue-on-error: true`, run `python -m vdlc_explain sound --out explain-work 2>&1 | tee sound.log`.
    - Step `id: film`, `if: steps.check.outcome == 'success' && steps.sound.outcome == 'success'`, `continue-on-error: true`, run `python -m vdlc_explain film --out explain-work 2>&1 | tee film.log`.
    - Upload artifact `explain-films`, path `explain-work/*.mp4`, `retention-days: 90`, only when `steps.film.outcome == 'success'`.
    - Success comment step `if: steps.film.outcome == 'success'`, run `gh issue comment "${{ needs.request.outputs.number }}" --body "The films are in the explain-films artifact for 90 days. Attach a film to a comment where GitHub plays it."`.
    - Failure step `if: steps.check.outcome == 'failure' || steps.voices.outcome == 'failure' || steps.sound.outcome == 'failure' || steps.film.outcome == 'failure'`, choose `stage=check`/`voices`/`sound`/`film` and matching log, `reason=$(tail -n 1 "$log" 2>/dev/null || true)`, run `gh issue comment "${{ needs.request.outputs.number }}" --body "Explain ${stage} failed: ${reason}"`, then `exit 1`.
  - Job `save`, `needs: [request, guide]`, `if: needs.request.outputs.problem == '' && needs.guide.result == 'success' && (needs.request.outputs.do == 'start' || needs.request.outputs.do == 'map' || needs.request.outputs.do == 'line' || needs.request.outputs.do == 'lines')`, permissions `contents: write`, `pull-requests: write`, `issues: write`. Steps: checkout `${{ github.event.repository.default_branch }}` with `fetch-depth: 0`; `git fetch origin explain/guide || true`; if `git rev-parse --verify origin/explain/guide` succeeds, `git checkout -B explain/guide origin/explain/guide`, else `git checkout -B explain/guide`; download artifact `explain-guide` to `.`; set `git config user.name` and `user.email`; `git add docs/explain`; commit only if `git diff --cached --quiet` is false; run exactly `git push origin HEAD:explain/guide`; then with `GH_TOKEN` run `number=$(gh pr list --head explain/guide --json number --jq '.[0].number')` and if empty run `gh pr create --base "${{ github.event.repository.default_branch }}" --head explain/guide --title "Explain guide" --body "Generated by the VDLC explain workflow."`.
  - The workflow text must contain the exact guidance sentence `Attach a film to a comment where GitHub plays it.` and must not contain `ref: main` or `ref: master`.
- Create `templates/vdlc-explain.yml`:
  - Triggers matching the reusable caller surface: `workflow_dispatch` with string `focus`, string `for`, and boolean `private-ok` default `false`; `issues: types: [opened, labeled]`; `issue_comment: types: [created]`.
  - One job with `uses:` copied from `templates/vdlc-cartoon.yml`'s reusable-workflow repository/ref prefix, with the filename changed to `.github/workflows/vdlc-github-explain.yml`; `with: focus: ${{ inputs.focus || '' }}`, `for: ${{ inputs.for || '' }}`, `private-ok: ${{ inputs.private-ok || false }}`; `secrets: inherit`.

**Definition of done:**
- [ ] `tests/explain/test_explain_workflow.py`, `test_workflow_triggers_and_inputs`: loads the workflow with `yaml.safe_load`, handles both `workflow.get("on")` and `workflow.get(True)`, asserts `workflow_dispatch` exists, its `focus` and `for` inputs have `type: string`, and `issues` and `issue_comment` exist. Reads the text and asserts `vdlc-explain` appears.
- [ ] `tests/explain/test_explain_workflow.py`, `test_no_hard_coded_default_branch`: reads the workflow text; asserts `github.event.repository.default_branch` appears and `re.search(r"ref:\s*(main|master)\b", text)` is `None`.
- [ ] `tests/explain/test_explain_workflow.py`, `test_key_jobs_have_read_only_contents`: iterates jobs; for any job whose serialized JSON contains `OLLAMA_API_KEY` or whose step runs contain `vdlc_explain scan` or `vdlc_explain map`, asserts `job["permissions"]["contents"] == "read"` and there is no `contents: write`.
- [ ] `tests/explain/test_explain_workflow.py`, `test_map_job_checks_out_default_branch`: finds every job with a step run containing `vdlc_explain map`; asserts at least one checkout step in that job has `with.ref` containing `github.event.repository.default_branch`.
- [ ] `tests/explain/test_explain_workflow.py`, `test_map_step_runs_lines`: finds the step whose run contains `vdlc_explain map`; asserts the same run contains `vdlc_explain lines` after the map command and the step condition contains `needs.request.outputs.do == 'map'`.
- [ ] `tests/explain/test_explain_workflow.py`, `test_check_precedes_film`: flattens all steps; finds the first step run containing `vdlc_explain check` and the first containing `vdlc_explain film`; asserts check comes first and the film step condition contains `steps.check.outcome == 'success'`.
- [ ] `tests/explain/test_explain_workflow.py`, `test_film_artifact_retention`: finds an `actions/upload-artifact` step whose `with.path` contains `explain-work`; asserts its `with.retention-days == 90`.
- [ ] `tests/explain/test_explain_workflow.py`, `test_film_comment_guidance`: reads the workflow text; asserts `Attach a film to a comment where GitHub plays it.` is present.
- [ ] `tests/explain/test_explain_workflow.py`, `test_failure_comment_and_push_branch`: asserts `gh issue comment` appears, a failure condition using `outcome == 'failure'` appears, every step run containing `git push` contains `explain/guide`, and there is no other `git push` target.
- [ ] `tests/explain/test_explain_workflow.py`, `test_template_calls_workflow_with_private_ok`: loads `templates/vdlc-explain.yml`; finds the reusable-workflow job; asserts its `uses` contains `vdlc-github-explain.yml`, its `with` contains `private-ok`, and the template `workflow_dispatch` input `private-ok` has `type: boolean` and default `False`.
- [ ] `tests/explain/test_explain_workflow.py`, `test_check_stops_when_map_is_missing`: creates `tmp_path/docs/explain/` with no `map.json`, monkeypatches cwd to `tmp_path`, calls `main(["check"])`, asserts return code `2`, and asserts `"map.json"` appears in the combined captured stdout and stderr.
- [ ] `tests/explain/test_explain_workflow.py`, `test_existing_vdlc_files_are_byte_identical`: uses `TAG = "sdlc/037-vdlc-explain-piece-7-the-workflow/approved"`; runs `git ls-tree -r --name-only TAG -- vdlc vdlc_cartoon .github/workflows templates requirements.txt requirements-cartoon.txt`; asserts the list is non-empty; for each path compares `Path(path).read_bytes()` with `subprocess.check_output(["git", "show", f"{TAG}:{path}"])`; no network, server, or thread teardown is needed.
- [ ] `tests/explain/test_explain_workflow.py` uses pytest and `yaml.safe_load`; no test starts a server or model and no fixture needs cleanup beyond `tmp_path`.

**Verify:**
```bash
python -m pytest tests/explain/test_explain_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The request event-shape assumptions could miss a GitHub payload variation. Phase 1’s event-shape tests and Phase 2’s `--pull` test catch dispatch, issue, comment, and fork cases; the workflow itself only passes real GitHub payloads.
- The exact stage order at the top of `docs/vdlc-explain.md` may differ from the order used in the plan. Phase 3’s `test_map_step_runs_lines` and `test_check_precedes_film` pin the specified map/lines/check/film ordering; if the guide order differs, only step order changes, not the request module.
- `run(args)` is typed as `tuple[Report, bool]` in `Facts from the code`, while the spec interface says it returns `2` for a bad request. Phase 2 keeps the factual signature and places the exit-code 2 mapping in `main`, with a Phase 2 test proving `python -m vdlc_explain request` exits 2 and writes only `problem`.
- The template’s reusable-workflow repository and ref are not shown in the supplied facts. Phase 3 says to copy the prefix from `templates/vdlc-cartoon.yml`; `test_template_calls_workflow_with_private_ok` checks only the filename and the boolean `private-ok` input.
- The workflow static tests are structural, not a GitHub Actions execution. Phase 3’s checks prove the required YAML shape, permissions, checkout refs, artifact retention, failure-comment presence, and push target; a real run is outside the unit-test budget.

## Open questions
- The design names the stages only as “the stages at the top of this page.” This plan assumes the existing command order `scan`, `map`, `page`, `lines`, `voices`, `sound`, `film`, with `check` before `film`. If `docs/vdlc-explain.md` lists a different order, use that order and keep the same commands.
- The spec does not show the reusable-workflow repository/ref used by existing templates. The plan assumes `templates/vdlc-explain.yml` should copy that prefix from `templates/vdlc-cartoon.yml` and change only the workflow filename.
- The spec says replies happen on a pull request whose head branch is `explain/guide`. This plan assumes the save job creates that pull request when it does not already exist, because otherwise owners could not reply on it.
- The spec interface says `run(args)` returns `2` on a bad request, while `Facts from the code` says `run(args) -> tuple[Report, bool]`. The plan follows the factual signature and puts the exit-code 2 mapping in `main`; the observable command behavior still writes `problem` and exits 2.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/037-vdlc-explain-piece-7-the-workflow/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/037-vdlc-explain-piece-7-the-workflow`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

