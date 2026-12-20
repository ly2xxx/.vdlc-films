# Build log: 007-vdlc-book-piece-7-stepped-workflow

## Phase 1: Workflow skeleton, triggers, and resolve

Status: passed. Files changed: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py.

Added the "VDLC Picture Book" workflow with Run workflow inputs (`film`, `start`, `force`), the `vdlc` issue trigger, write permissions, the shared secrets and model variables, and a `resolve` job that reads the film from the inputs or the issue's `film: <folder>` line and checks out or creates the branch `vdlc/<film>`. Structural tests load the YAML with PyYAML.

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 007-vdlc-book-piece-7-stepped-workflow --phase 1` → Result: PASSED (7 passed).

Deviations:
- `issues:` has `types: [opened, labeled]` instead of no filter, so editing, commenting on or closing a labelled issue does not start another paid run.
- Model variables fall back with `||` to `vdlc/config.py`'s defaults (`'40'` for `VDLC_MAX_IMAGES`). An unset Actions variable is an empty string, which `load_config` would use as the model name and `VDLC_MAX_IMAGES` would reject (exit 2). Added `test_variable_defaults_match_config` to keep the two in step.
- `resolve` also requires the film to match `^[A-Za-z0-9._-]+$` and `films/<film>` to exist on main. The film is pasted into later `run:` lines, so an issue body like `film: $(cmd)` must not get through.
- The issue body is passed through `tr -d '\r'` so a body typed in the browser (CRLF) still matches.

## Phase 2: Canvas, script, reference stages and review gates

Status: passed. Files changed: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py.

Added the canvas, script and reference-sheet stage jobs and their three `vdlc-review` gates. Each stage checks out `vdlc/<film>`, installs requirements, runs `python -m vdlc <command> films/<film>` (with `--force` when asked), then commits and pushes its outputs; `start` skips earlier stages, and each gate tolerates a skipped stage.

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 007-vdlc-book-piece-7-stepped-workflow --phase 2` → Result: PASSED (14 passed).

Deviations:
- Every job's `needs` is a list that includes `resolve` (e.g. `[resolve, canvas]`). GitHub only exposes `needs.<id>` for a job's direct dependencies, so with the plan's single `needs: canvas` the gate's `needs.resolve.outputs.film` would be empty. The tests assert the previous job and `resolve` are both in `needs`.
- The commit step adds `films/<film>` and all of `cards/`, not only `cards/refs`: the refs stage also writes the sheet path into the card's front matter, and the canvas stage can add new cards. Without that the next stage would not see the sheets.
- The commit step runs with `if: !cancelled()`, so a stage that fails (exit 1) still pushes what it finished, such as passing pictures and `checks.json`, for the reviewer to see; the job still fails.
- The gate jobs link to the film folder on the branch in their summary.

## Phase 3: Pictures, book, PR, artifact, and final workflow checks

Status: passed. Files changed: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py.

Added `4 · Scene pictures + consistency check` (with picture thumbnails from `raw.githubusercontent.com` on `vdlc/<film>` in the job summary), `5 · Book PDF`, and the gated `6 · ✋ Open the pull request`, which uploads `book.pdf` as the `book-pdf` artifact and opens a pull request from `vdlc/<film>` into `main`. Tests now pin all ten job names in order, the full `needs` chain, the gates, every `python -m vdlc` call, the thumbnails, the pull request step and concurrency.

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 007-vdlc-book-piece-7-stepped-workflow --phase 3 --full` → Result: PASSED (whole suite 197 passed; Verify blocks of phases 1-3 passed).
- `actionlint 1.7.7 -shellcheck= .github/workflows/vdlc-github-book.yml` → no findings.

Deviations:
- The pull request step looks for an open pull request with `gh pr list --head vdlc/<film> --state open` instead of `gh pr view`, which also finds merged or closed ones and would stop a second book from opening a new pull request. Its body names the PDF, the artifact and `book.json`.
- The thumbnail step runs with `if: !cancelled()`, so the summary shows the pictures that were drawn even when some panels failed.
- `test_existing_suite_unchanged` checks that `requirements.txt` still lists the three dependencies and that the workflow does not call the sdlc workflows or `ly2xxx/.github`; the plan's "no frozen path in any target list" cannot be read from a test.

## Phase 3 fix: gates never resume a failed run

Status: passed. Files changed: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py.

Fixes two problems the pipeline's Ollama review (PR 48) found. A gate (and the book stage) accepted any skipped stage, so after a failed stage the next gate ran and approving it carried on to the pull request; now a skipped stage only counts when `start` skipped it on purpose. And adding any label to an issue already labelled `vdlc` started a new paid run; now an issue starts a run only when it is opened with the label or when the `vdlc` label itself is added.

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 007-vdlc-book-piece-7-stepped-workflow --phase 3 --full` → Result: PASSED (whole suite 199 passed).
- `actionlint 1.7.7 -shellcheck= .github/workflows/vdlc-github-book.yml` → no findings.

Deviations:
- New tests `test_gates_never_resume_after_a_failed_stage` (evaluates each gate's `if:` for every start value and stage result) and `test_issue_runs_only_when_opened_or_labelled_vdlc`.

## Phase 3 fix 2: a rejected gate cannot be bypassed

Status: passed. Files changed: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py.

The re-verified review (PR 48) found that with `start` set to a later stage, a gate that a reviewer rejected was skipped over by the next gate. Each gate that accepts a start-skipped stage (and the book stage) now also needs the previous gate to have passed, and lists it in `needs`. The test now simulates the whole job chain for every `start` value and every job failing, and checks that nothing after a failed stage or rejected gate runs; it fails on the previous workflow.

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 007-vdlc-book-piece-7-stepped-workflow --phase 3 --full` → Result: PASSED (whole suite 199 passed).
- `actionlint 1.7.7 -shellcheck= .github/workflows/vdlc-github-book.yml` → no findings.

Deviations:
- `test_gates_never_resume_after_a_failed_stage` became `test_gates_never_resume_after_a_failed_stage_or_gate` (whole-chain simulation).
- Left as is, by choice: `resolve` for issue runs uses `vdlc-<issue number>` (the film is not known before `resolve`), so two issues for the same film opened at once could race to create `vdlc/<film>`.
