# Build log: 014-vdlc-qc-piece-3-quality-control

## Phase 1: Quality-control documentation and header

Status: done. Files changed: `README.md`, `.github/workflows/vdlc-github-book.yml` (header comment only), `tests/test_readme.py`.

README gains `## Quality control` between `## Sketch draft` and `## Outputs` (the wait, `VDLC_QC_MINUTES` 0–300 default 60, the `qc.md` format, timeout and skip), a `VDLC_QC_MINUTES` row in the setup table, and "What it does" now names `6 · ⏸ Quality control` and `7 · ✋ Open the pull request`. The workflow header lists `VDLC_QC_MINUTES` among the optional variables.

Commands:
- `python -m pytest tests/test_readme.py -v`: 14 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 014-vdlc-qc-piece-3-quality-control --phase 1`: exit 0.

Deviations:
- `test_workflow_header_lists_qc_minutes` splits the workflow at `"\njobs:"`, not `"jobs:"`: the header comment's caller example already contains `#   jobs:`, so the plan's split stopped before the optional-variables line and the test failed against correct code.
- The README section adds two sentences beyond the plan's text: who writes the report (the `vdlc-github-book` skill, what it may change), and that a failed rebuild fails the job with no pull request (spec behaviour 9).

## Phase 2: Quality-control job and pull-request wiring

Status: done. Files changed: `.github/workflows/vdlc-github-book.yml`, `tests/test_workflow.py`.

The book job's "Commit and push" step has `id: commit` and writes `sha=$(git rev-parse HEAD)`; the job exposes it as `outputs.sha`. New job `qc` ("6 · ⏸ Quality control") validates `VDLC_QC_MINUTES` (0–300), skips on 0, else polls `vdlc/<film>` every 30 s for a commit after `BOOK_SHA` that touches `films/<film>/book/qc.md`, fast-forwards, and only then sets up Python, checks out the engine, rebuilds with `--force` and commits with `STAGE: qc`. `pull-request` is now "7 · ✋ Open the pull request", needing `resolve` and `qc`.

Commands:
- `python -m pytest tests/test_workflow.py -v`: 55 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 014-vdlc-qc-piece-3-quality-control --phase 2`: exit 0.
- Manual check: ran the real `wait` script (extracted from the YAML) against a local bare git remote with `VDLC_QC_MINUTES=1`: only a stale `qc.md` from before the book commit → `qc=timeout` after 61 s; `qc.md` pushed before the job → `qc=done` at once and HEAD at the report commit; `qc.md` pushed 8 s into the wait → `qc=done` after 30 s.

Deviations:
- The `qc` job has `runs-on: ubuntu-latest`: GitHub requires it and the plan's YAML left it out.
- The qc "Commit and push" step copies the book job's script verbatim (as the plan says to), so it keeps `set -euo pipefail`, the `github-actions[bot]` identity and pushes only when there is a commit, not the plan's `vdlc-bot` sketch.
- Steps have names ("Wait for qc.md", "Check out the vdlc engine", "Install dependencies", "Rebuild book") and the wait writes a summary line on skip and timeout too.
- Extra tests run the `wait` script's validation in bash: `test_qc_wait_rejects_bad_minutes` (`abc`, `-5`, `301`, `1.5`, empty → exit 1, no `qc=`) and `test_qc_wait_zero_skips` (`0`, `00` → `minutes=0`, `qc=skipped`). `tests/test_workflow.py` now imports `pytest`. `test_gates_never_resume_after_a_failed_stage_or_gate` walks the workflow's jobs, so it covers `qc` unchanged.

## Phase 3: Pull-request quality-control note

Status: done. Files changed: `.github/workflows/vdlc-github-book.yml`, `tests/test_workflow.py`.

The "Open pull request" step gets `QC` and `QC_MINUTES` from the qc job's outputs and puts the QC note first in the body: the text of `qc.md` on `done`, "Not quality-checked: no qc.md arrived within N minutes." on `timeout`, "Quality control skipped (VDLC_QC_MINUTES=0)." on `skipped`. When a pull request is already open, it now runs `gh pr edit "vdlc/$FILM" --body "$PR_BODY"`.

Commands:
- `python -m pytest tests/test_workflow.py -v`: 56 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 014-vdlc-qc-piece-3-quality-control --phase 3 --full`: exit 0 (all three phases' Verify blocks and the whole suite).
- Manual check: ran the step's real script (from the YAML, with the `${{ }}` expressions substituted) with a stand-in `gh`: `done` → `gh pr create` with `qc.md` first, then the sketch note and the body naming `the-story.pdf`; `timeout` with an open PR → `gh pr edit` with the timeout note; `skipped` → the skip note.

Deviations:
- The echo for an existing pull request now says "…; updating its description" before `gh pr edit`.
