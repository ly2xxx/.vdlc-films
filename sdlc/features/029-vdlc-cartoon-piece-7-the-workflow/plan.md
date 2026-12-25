<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-7@3f82c26 -->
## Approach
Add the request/page/edit code in `vdlc_cartoon/`, then a reusable workflow with its save action, actionlint allowance and caller template under `.github/` and `templates/`, and prove each piece with local pytest checks that parse the YAML and exercise the commands without network access.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `python -m vdlc_cartoon request [--pull FILE]` turns Run-workflow fields, an issue's `film:` line or a reply into `{do, film, words, number}`; strangers, forks and other branches produce `nothing`; `GITHUB_OUTPUT` is written with a random end mark and any failure reason as `problem`. | 1-8 | Phase 1 |
| `python -m vdlc_cartoon page <film> [--address] [--video] [--run]` prints the pull request's text with the replies, the numbered lines and a still of each picture; `lines.edits(script, reply, terms)` applies several `/line` rows from one reply by the numbers the author sees. | 9-14 | Phase 2 |
| `.github/workflows/vdlc-github-cartoon.yml` exposes `workflow_call` with `film`, `step`, `note` and the `OLLAMA_API_KEY` secret, runs **Read the request**, lines jobs **1 · Read the book** through **4 · ✋ Open the pull request** (with job 3 planning the acting with the stills, `/line` starting at 2 and `/acting` at 3), film jobs **5 · Record the voices** through **8 · Link the video** at one commit, and comments **Say what went wrong** after a failure; actions are pinned to full commits, the engine is at `job.workflow_sha`, and no `${{ }}` appears inside a script. | 15-21 | Phase 3 |
| `.github/actions/cartoon-save/action.yml` commits only `films/<film>/cartoon`; `.github/actionlint.yaml` allows the two job fields actionlint doesn't know; `templates/vdlc-cartoon.yml` is the studio caller for Run workflow, the `vdlc-cartoon` label, or `/line`, `/lines`, `/acting`, `/film` on a pull request by an owner, member or collaborator. | 19, 22-23 | Phase 3 (save/actionlint), Phase 4 (template) |
| `tests/cartoon/test_request.py`, `tests/cartoon/test_page.py` and `tests/cartoon/test_cartoon_workflow.py` cover the request, page and workflow checks, including jobs, guards, permissions, pinned actions, every script parsing, and nothing committed but the folder. | 24 | Phase 4 |
| The existing tests still pass. | 25 | Phase 4 |

## Phase 1: Request command
<!-- phase: 1 -->
<!-- targets: vdlc_cartoon/request.py, vdlc_cartoon/__main__.py, tests/cartoon/test_request.py -->
<!-- frozen: tests/cartoon/test_main.py -->

**Goal:** `python -m vdlc_cartoon request` reads fields, an issue body or a reply and writes parseable GitHub outputs.

**Changes:**
- `vdlc_cartoon/request.py` (new): implement exactly:
  ```python
  FIELD_FILM: str = "FIELD_FILM"
  FIELD_STEP: str = "FIELD_STEP"
  FIELD_NOTE: str = "FIELD_NOTE"

  def read_reply(text: str) -> dict[str, Any]
  def read_request(event: dict[str, Any], fields: dict[str, str], pull: str | None) -> dict[str, Any]
  def output(values: dict[str, Any]) -> None
  ```
  `read_reply` returns `{"do": ..., "film": ..., "words": ..., "number": ...}` with `do` in `{"line", "lines", "acting", "film", "nothing"}`, `film` is `None` unless known, `words` is `""` when absent, and `number` is `int | None`.
  Use regex `^\s*/line\s+(\d+)(?:\s+(.*))?\s*$` for `/line N words`; check `/lines`, `/acting`, `/film` on stripped lines. Empty text gives `do="nothing"`.
  `read_request` catches all exceptions and returns `nothing` on failure. It must:
  - reject unauthorized events via `author_association` not in `{"OWNER", "MEMBER", "COLLABORATOR"}`;
  - reject `event["ref"]` when present and not `refs/heads/<repository.default_branch>` (fallback `main`);
  - reject pull requests whose `pull_request.base.ref` differs from the default branch, or whose `pull_request.head.repo.full_name` differs from `repository.full_name`;
  - when `pull is not None`, return `read_reply(pull)` after the guards;
  - else when `fields[FIELD_FILM]` is non-empty and `fields[FIELD_STEP]` is one of `lines`, `line`, `acting`, `film`, return that step with `words=fields[FIELD_NOTE]` and `number=None`;
  - else search `event["issue"]["body"]` with regex `^\s*film\s*:\s*(\S+)\s*$` (case-insensitive, multiline) and return `do="lines", film=<value>, words="", number=None`;
  - otherwise return `nothing`.
  `output` reads `os.environ["GITHUB_OUTPUT"]`, raises `RuntimeError("GITHUB_OUTPUT is not set")` when absent, builds a random mark `EOF_<secrets.token_hex(16)>` that does not occur in any stringified value, and appends each key as:
  ```text
  key<<mark
  value
  mark
  ```
  `None` is written as the empty string.
- `vdlc_cartoon/__main__.py`: add `request` subparser with optional `--pull FILE`. In `main`, add a branch that reads `GITHUB_EVENT_PATH` JSON when set, builds `fields` from `FIELD_FILM`, `FIELD_STEP`, `FIELD_NOTE`, reads `--pull` text when supplied, calls `read_request`, calls `output(values)`, and returns `0`. On any exception in this branch, call `output({"problem": str(exc)})`, return `1`.

**Definition of done:**
- [ ] `tests/cartoon/test_request.py`, `test_run_workflow_fields`: set `fields={FIELD_FILM:"002-field-snail", FIELD_STEP:"lines", FIELD_NOTE:"make it shorter"}`; assert exact dict `{"do":"lines","film":"002-field-snail","words":"make it shorter","number":None}`.
- [ ] `tests/cartoon/test_request.py`, `test_issue_film_line`: event with `repository.default_branch="main"`, `issue.body="hello\nfilm: 002-field-snail\n"`; assert `do="lines"`, `film="002-field-snail"`.
- [ ] `tests/cartoon/test_request.py`, `test_read_reply_line_and_commands`: `/line 3 new words` gives `do="line", number=3, words="new words"`; `/lines`, `/acting`, `/film` give their `do` values.
- [ ] `tests/cartoon/test_request.py`, `test_guards`: stranger (`author_association="NONE"`), fork (`head.repo.full_name != repository.full_name`), and branch (`ref="refs/heads/other"`) each return `do="nothing"`.
- [ ] `tests/cartoon/test_request.py`, `test_missing_input_is_nothing`: `{}`, empty fields, issue without `film:`, and empty reply return `do="nothing"` and do not raise.
- [ ] `tests/cartoon/test_request.py`, `test_output_round_trip`: use `tmp_path` as `GITHUB_OUTPUT`; call `output({"do":"lines","film":"002-field-snail","number":3})`; parse the mark and assert the file contains each key and value, and the mark did not occur in any value.
- [ ] `tests/cartoon/test_request.py`, `test_request_failure_writes_problem`: monkeypatch `vdlc_cartoon.request.read_request` to raise `RuntimeError("boom")`; call `main(["request"])`; assert return code `1` and `GITHUB_OUTPUT` contains `problem` with `boom`.

**Verify:**
```bash
python -m pytest tests/cartoon/test_request.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Page and multiple line edits
<!-- phase: 2 -->
<!-- targets: vdlc_cartoon/page.py, vdlc_cartoon/__main__.py, vdlc_cartoon/lines.py, tests/cartoon/test_page.py -->
<!-- frozen: tests/cartoon/test_main.py, tests/cartoon/test_lines.py -->

**Goal:** `python -m vdlc_cartoon page` prints replies, numbered lines and stills; `lines.edits` applies several `/line` rows against the visible numbering.

**Changes:**
- `vdlc_cartoon/page.py` (new): implement:
  ```python
  def page(film_path: str | Path, address: bool = False, video: bool = False, run: bool = False) -> str
  ```
  Read `films/<film>/cartoon/script.md`; if missing raise `CartoonInputError(f"no script.md in {cartoon}")` using `vdlc_cartoon.book.CartoonInputError`. Read `films/<film>/cartoon/replies.md` when it exists; otherwise print `(none)`. List files under `films/<film>/cartoon/stills/` sorted by name and print each as `![<stem>](stills/<name>)`. Return a string with sections `## Replies`, `## Lines`, `## Stills` in that order. `address`, `video` and `run` are accepted and currently add no required content.
- `vdlc_cartoon/__main__.py`: add `page` subparser with positional `film` and boolean flags `--address`, `--video`, `--run`. In `main`, add a branch that calls `page(args.film, address=args.address, video=args.video, run=args.run)`, prints the returned string, and returns `0`.
- `vdlc_cartoon/lines.py`: add `import copy` and a module regex `_LINE_ROW = re.compile(r"^\s*/line\s+(\d+)(?:\s+(.*))?\s*$")`. Implement:
  ```python
  def edits(script: dict[str, Any], reply: str, terms: list[str] | tuple[str, ...]) -> dict[str, Any]
  ```
  Parse every matching `/line N words` row. If there are no rows, return `script` unchanged. Otherwise deep-copy `script`, sort rows by number descending (stable for equal numbers), and for each row call the existing `edit(out, f"/line {number} {words}".rstrip(), terms)`, assigning the result back to `out`. Let `LinesError` propagate; the deep copy guarantees the original script is unchanged on failure.

**Definition of done:**
- [ ] `tests/cartoon/test_page.py`, `test_page_prints_replies_lines_and_stills`: create temporary `films/002-field-snail/cartoon/` with `script.md` containing `1. Hello\n2. World`, `replies.md` containing `/line 2 changed`, and `stills/1-p1.png`; call `main(["page", str(film)])`; assert return `0`, captured stdout contains `/line 2 changed`, `1. Hello`, `2. World`, and `stills/1-p1.png`.
- [ ] `tests/cartoon/test_page.py`, `test_page_without_replies_or_stills`: only `script.md` exists; assert return `0`, stdout contains the numbered lines, and no exception escapes.
- [ ] `tests/cartoon/test_page.py`, `test_page_flags_keep_required_content`: call `main(["page", str(film), "--address", "--video", "--run"])`; assert return `0` and the same required reply, line and still text is present.
- [ ] `tests/cartoon/test_page.py`, `test_edits_applies_several_rows_by_visible_number`: script lines `["A","B","C"]`; reply `/line 3 C2\n/line 1 A2`; assert final texts are `["A2","B","C2"]`.
- [ ] `tests/cartoon/test_page.py`, `test_edits_returns_unchanged_with_no_rows`: empty reply and `"/lines"` leave the script equal and do not mutate it.
- [ ] `tests/cartoon/test_page.py`, `test_edits_blocked_term_raises_and_keeps_original`: terms `["bad"]`, reply `/line 1 bad`; assert `LinesError` is raised and the original script text is still `"A"`.

**Verify:**
```bash
python -m pytest tests/cartoon/test_page.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Reusable workflow, save action and actionlint allowance
<!-- phase: 3 -->
<!-- targets: .github/workflows/vdlc-github-cartoon.yml, .github/actions/cartoon-save/action.yml, .github/actionlint.yaml, tests/cartoon/test_cartoon_workflow.py -->
<!-- frozen: .github/workflows/cartoon-tests.yml, .github/workflows/vdlc-github-book.yml, templates/vdlc-book.yml, tests/cartoon/test_main.py, tests/cartoon/test_lines.py -->

**Goal:** The reusable workflow exposes the required interface, job names, guards, permissions and pinned actions; the save action commits only the cartoon folder.

**Changes:**
- `.github/workflows/vdlc-github-cartoon.yml` (new): `on: workflow_call` with inputs `film` (string, required `false`, default `""`), `step` (string, required `false`, default `"auto"`), `note` (string, required `false`, default `""`), and secret `OLLAMA_API_KEY`. Set `permissions: contents: write, pull-requests: write, actions: read`. Use exact job names:
  - `Read the request`
  - `1 · Read the book`
  - `2 · Write the lines`
  - `3 · Plan the acting`
  - `4 · ✋ Open the pull request`
  - `5 · Record the voices`
  - `6 · Mix the sound`
  - `7 · Film`
  - `8 · Link the video`
  - `Say what went wrong`
  Use these pinned remote actions exactly:
  - `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0`
  - `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4.6.2`
  - `actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4.3.0`
  Every engine checkout uses `repository: ly2xxx/.vdlc-films` and `ref: ${{ job.workflow_sha }}` into `path: .vdlc-engine`. No `run:` string may contain `${{`; pass values through `env:`.
  **Read the request** checks out content and engine, installs `.vdlc-engine/requirements.txt`, writes `github.event.comment.body` to `pull.txt` when present, sets `PYTHONPATH: .vdlc-engine`, `FIELD_FILM: ${{ inputs.film }}`, `FIELD_STEP: ${{ inputs.step }}`, `FIELD_NOTE: ${{ inputs.note }}`, runs `python -m vdlc_cartoon request --pull pull.txt` when a comment exists else `python -m vdlc_cartoon request`, and exposes job outputs `do`, `film`, `words`, `number`, `problem`.
  **1 · Read the book** runs only for `do` in `lines`, `line`, `acting`; runs `python -m vdlc_cartoon cast "$FILM"`.
  **2 · Write the lines** runs for `do` in `lines`, `line`, `acting`; when `do == "lines"` runs `python -m vdlc_cartoon lines "$FILM" --note "$NOTE" --force`; when `do == "line"` runs `python -m vdlc_cartoon lines "$FILM" --reply "/line $NUMBER $WORDS"`. This is the `/line` handling point.
  **3 · Plan the acting** runs for `do` in `lines`, `line`, `acting`; installs `.vdlc-engine/requirements-cartoon.txt`; runs `python -m vdlc_cartoon film "$FILM" --stills`; then runs `python -m vdlc_cartoon acting "$FILM" --force`. This is the `/acting` handling point with stills available.
  **4 · ✋ Open the pull request** runs for `do` in `lines`, `line`, `acting`; appends the current reply to `films/$FILM/cartoon/replies.md`; runs `python -m vdlc_cartoon page "$FILM" > pr-body.md`; uses `./.vdlc-engine/.github/actions/cartoon-save` with `film`, `message`, `branch: cartoon/${{ needs.read.outputs.film }}`; runs `gh pr create --base "$DEFAULT_BRANCH" --head "$BRANCH" --title "Cartoon: $FILM" --body-file pr-body.md || gh pr edit "$BRANCH" --body-file pr-body.md`.
  **5 · Record the voices** runs only when `do == "film"`; installs `requirements-cartoon.txt`; runs `python -m vdlc_cartoon voices "$FILM" --out cartoon-work`; uploads artifact `voices` from `cartoon-work/$FILM`; does not commit.
  **6 · Mix the sound** needs voices; downloads artifact `voices`; runs `python -m vdlc_cartoon sound "$FILM" --out cartoon-work`; uploads artifact `sound`; does not commit.
  **7 · Film** needs sound; downloads artifact `sound`; runs `python -m vdlc_cartoon film "$FILM" --out cartoon-work`; uploads artifact `film`; does not commit.
  **8 · Link the video** needs film; downloads artifact `film`; runs `python -m vdlc_cartoon film "$FILM" --stills`; uses `cartoon-save` to commit only `films/<film>/cartoon` on `cartoon/<film>`; comments the run URL on the pull request when a PR number exists. This is the single film commit.
  **Say what went wrong** has `if: failure()`, needs all previous jobs, and comments `PROBLEM` from `needs.read.outputs.problem` when present, else the run URL, using `gh pr comment`.
- `.github/actions/cartoon-save/action.yml` (new): composite action with inputs `film` (required), `message` (required `false`, default `"Cartoon save"`), `branch` (required `false`, default `""`). It configures the GitHub Actions bot, runs `git checkout -B "$BRANCH"`, executes exactly `git add -- "films/$FILM/cartoon"`, exits `0` when `git diff --cached --quiet`, commits with `"$MESSAGE"`, and pushes `HEAD:$BRANCH`. It must not use `git add .` or add any other path.
- `.github/actionlint.yaml` (new): YAML allowing the two nonstandard job context names used here:
  ```yaml
  self-hosted-runner:
    labels: []
  config-variables:
    - workflow_sha
    - workflow_repository
  ```

**Definition of done:**
- [ ] `tests/cartoon/test_cartoon_workflow.py`, `test_workflow_interface`: parse YAML with `yaml.safe_load`; assert `on.workflow_call.inputs` keys are exactly `film`, `step`, `note`; assert `on.workflow_call.secrets` contains `OLLAMA_API_KEY`.
- [ ] `tests/cartoon/test_cartoon_workflow.py`, `test_job_names_and_permissions`: assert the ten job names match exactly; assert `permissions.contents == "write"` and `permissions["pull-requests"] == "write"`.
- [ ] `tests/cartoon/test_cartoon_workflow.py`, `test_lines_and_film_paths`: assert lines jobs conditions mention `lines`, `line`, `acting`; assert film jobs 5-8 conditions contain `== 'film'`; assert job 5 needs job 7 chain in order; assert job 3 contains `--stills` and `acting`.
- [ ] `tests/cartoon/test_cartoon_workflow.py`, `test_pinned_actions_engine_ref_and_scripts`: for every `uses` not starting `./`, assert it matches `^[^@]+@[0-9a-f]{40}$`; assert YAML text contains `ref: ${{ job.workflow_sha }}`; for every step containing `run`, assert `"${{" not in run_text` and `subprocess.run(["bash", "-n"], input=run_text, text=True, capture_output=True).returncode == 0`.
- [ ] `tests/cartoon/test_cartoon_workflow.py`, `test_artifacts_and_save_action`: assert jobs 5-7 use `actions/upload-artifact` and contain no `git add`/`git commit`; assert job 8 uses `cartoon-save`; parse action YAML and assert it contains `git add -- "films/$FILM/cartoon"` and not `git add .`.
- [ ] `tests/cartoon/test_cartoon_workflow.py`, `test_actionlint_config`: parse `.github/actionlint.yaml`; assert the file names `workflow_sha` and `workflow_repository`.

**Verify:**
```bash
python -m pytest tests/cartoon/test_cartoon_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Studio caller template and final integration checks
<!-- phase: 4 -->
<!-- targets: templates/vdlc-cartoon.yml, tests/cartoon/test_cartoon_workflow.py -->
<!-- frozen: .github/workflows/vdlc-github-cartoon.yml, .github/actions/cartoon-save/action.yml, .github/actionlint.yaml, tests/cartoon/test_request.py, tests/cartoon/test_page.py -->

**Goal:** The studio caller triggers on the approved events, guards replies by author association, passes inputs and inherits the secret, and the full suite still passes.

**Changes:**
- `templates/vdlc-cartoon.yml` (new): caller workflow named `VDLC Cartoon` with `permissions: contents: write, pull-requests: write`. Triggers:
  - `workflow_dispatch` inputs `film` (required), `step` (default `lines`), `note` (default `""`);
  - `issues: types: [opened, labeled]`;
  - `issue_comment: types: [created]`.
  Job `cartoon` condition must be exactly the OR of:
  - `github.event_name == 'workflow_dispatch'`;
  - `github.event_name == 'issues' && contains(github.event.issue.labels.*.name, 'vdlc-cartoon')`;
  - `github.event_name == 'issue_comment' && github.event.issue.pull_request && (github.event.comment.author_association == 'OWNER' || github.event.comment.author_association == 'MEMBER' || github.event.comment.author_association == 'COLLABORATOR') && (startsWith(github.event.comment.body, '/line') || startsWith(github.event.comment.body, '/lines') || startsWith(github.event.comment.body, '/acting') || startsWith(github.event.comment.body, '/film'))`.
  The job uses `ly2xxx/.vdlc-films/.github/workflows/vdlc-github-cartoon.yml@main` with `film: ${{ inputs.film || '' }}`, `step: ${{ inputs.step || 'auto' }}`, `note: ${{ inputs.note || '' }}`, and `secrets: inherit`.
- `tests/cartoon/test_cartoon_workflow.py`: extend with:
  - `test_template_triggers`: parse template, assert `on.workflow_dispatch`, `on.issues.types` contains `opened` and `labeled`, `on.issue_comment.types` contains `created`, and the condition contains `vdlc-cartoon`.
  - `test_template_guards`: assert the condition contains `author_association == 'OWNER'`, `'MEMBER'`, `'COLLABORATOR'` and each of `/line`, `/lines`, `/acting`, `/film`.
  - `test_template_calls_reusable_workflow`: assert `uses` ends with `vdlc-github-cartoon.yml@main`; assert `with` keys are `film`, `step`, `note`; assert `secrets == "inherit"`.

**Definition of done:**
- [ ] `tests/cartoon/test_cartoon_workflow.py`, `test_template_triggers`: template parses and proves the three triggers and the `vdlc-cartoon` label guard.
- [ ] `tests/cartoon/test_cartoon_workflow.py`, `test_template_guards`: template condition proves owner/member/collaborator replies and all four commands.
- [ ] `tests/cartoon/test_cartoon_workflow.py`, `test_template_calls_reusable_workflow`: template calls the reusable workflow with `film`, `step`, `note` and inherited secret.
- [ ] `tests/cartoon/test_request.py`, `tests/cartoon/test_page.py` and `tests/cartoon/test_cartoon_workflow.py` all pass together, and the existing suite still passes.

**Verify:**
```bash
python -m pytest tests/cartoon/test_cartoon_workflow.py -v
python -m pytest -q
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- `job.workflow_sha` may not be accepted by every actionlint version; the `.github/actionlint.yaml` allowance and phase 3 tests catch the names, and the workflow tests assert the engine ref.
- Local composite actions cannot be SHA-pinned; phase 3 tests exempt `./` paths while requiring every remote action to use a full SHA.
- The page reply source is a convention, not a design-named file; phase 2 tests fix `films/<film>/cartoon/replies.md` so the CLI remains deterministic.
- Multi-row `/line` edits can shift numbering; phase 2 sorts by number descending and tests the visible numbering before and after.
- Film jobs must not commit sound or video; phase 3 tests assert jobs 5-7 only upload artifacts and only job 8 uses `cartoon-save`.

## Open questions
- Assumption: page replies live in `films/<film>/cartoon/replies.md`; when absent, `page` prints `(none)`.
- Assumption: `page --address`, `--video` and `--run` are accepted but add no required content in this piece.
- Assumption: the accepted non-pull-request branch is `event.repository.default_branch`, falling back to `main`.
- Assumption: `cartoon-save` input names are `film`, `message` and `branch`.
- Assumption: `.github/actionlint.yaml` allows the two nonstandard names `workflow_sha` and `workflow_repository`.
- Assumption: the reusable `film` input is optional with default `""` so issue and comment events can be parsed from the event body.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/029-vdlc-cartoon-piece-7-the-workflow/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/029-vdlc-cartoon-piece-7-the-workflow`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

