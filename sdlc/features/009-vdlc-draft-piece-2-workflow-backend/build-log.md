## Phase 1: Fix sketch-draft defects

Status: passed. Files: `vdlc/pictures.py`, `vdlc/book.py`, `tests/test_pictures.py`, `tests/test_book.py`.

An `OSError` from `_save_sketch_jpeg` (an unreadable sketch) now fails only that panel with issue "unreadable sketch for scene <id>" and the run carries on; `_manifest_backend` counts `existing` as `gemini`.

Commands: `python -m pytest tests/test_pictures.py tests/test_book.py -v` → 67 passed (phase check exit 0).

Deviations: the failed entry reuses `_failed_sketch_entry` and replaces its issue text; the report row is `fail` `panel <id>` with the same issue.

## Phase 2: Add workflow image-backend resolution

Status: passed. Files: `.github/workflows/vdlc-github-book.yml`, `tests/test_workflow.py`.

Added the `image_backend` Run-workflow input (auto, gemini, sketch; default auto) and a `backend` output on `resolve`. The resolve step reads an optional first `image_backend:` line from an issue body, resolves `auto` from `GEMINI_API_KEY`, fails for `gemini` without the key or an unknown value, and writes one "Image backend: ..." summary line.

Commands: `python -m pytest tests/test_workflow.py -v` → 35 passed (phase check exit 0); `actionlint 1.7.9` on the workflow → no findings.

Deviations: the step still reads the issue body with `jq` from `$GITHUB_EVENT_PATH` (an existing test pins `jq -r '.issue.body`), falling back to `ISSUE_BODY` when that is empty; the test helper therefore also writes an event file with the `vdlc` label and sets `GITHUB_EVENT_NAME`/`GITHUB_EVENT_PATH`, and runs from the repo root so `films/001-walter-dad` exists.

## Phase 3: Pass backend to jobs and mark sketch PRs

Status: passed. Files: `.github/workflows/vdlc-github-book.yml`, `tests/test_workflow.py`.

Jobs `refs`, `pictures` and `book` get `VDLC_IMAGE_BACKEND: ${{ needs.resolve.outputs.backend }}` in their job env. The final job builds `PR_TITLE` and `PR_BODY` in shell: with backend `sketch` the title is "VDLC Picture Book (sketch draft): $FILM" and the body starts with "The pictures are the notebook sketches.".

Commands: `python -m pytest tests/test_workflow.py -v` → 38 passed (phase check exit 0); `actionlint 1.7.9` → no findings.

Deviations: the existing `test_final_job_opens_pr_and_uploads_artifact` asserted the literal `--title "VDLC Picture Book: $FILM"`, which this phase replaces with `--title "$PR_TITLE"` as the plan requires; that test now asserts `PR_TITLE="VDLC Picture Book: $FILM"` and `--title "$PR_TITLE"` instead (same title, now set through the variable). The job env block sits before `concurrency`.

## Phase 4: Rewrite README

Status: passed. Files: `README.md`, `tests/test_readme.py`.

README rewritten with the seven `##` sections in order: stages by job name, one-time setup (secrets, `vdlc-review`, the Actions PR setting, the `vdlc` label, a table of every `VDLC_*` variable and default), the run inputs, issue lines and local commands, the sketch draft, committed outputs and git exclusions, exit codes and costs, and the vault. The wrong "no full-size images" sentence is gone.

Commands: `python -m pytest tests/test_readme.py -v` → 10 passed; `verify --full` → whole suite 256 passed, Verify blocks of phases 1–4 passed (exit 0).

Deviations: none from the plan. The tests read README sections by heading, and also check the stage names against the workflow and the exclusions against `.gitignore`.

