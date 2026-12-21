<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-qc.md#rules-for-every-piece,docs/vdlc-qc.md#facts-the-plan-must-not-guess,docs/vdlc-qc.md#done,docs/vdlc-qc.md#piece-3@2a3c38e -->
## Summary
The VDLC picture-book workflow gains a quality-control wait between the book build and the pull request. After the book is pushed, a new `qc` job waits for up to a configurable 0–300 minutes for `films/<film>/book/qc.md` on `vdlc/<film>`; if it arrives the book is rebuilt with `--force`, and the pull request opens or is edited with the QC report at the top of its body. On timeout or when quality control is disabled, the run still finishes and the pull-request body says the book was not quality-checked.

## Behaviour
1. Given `.github/workflows/vdlc-github-book.yml` is parsed, when jobs are read in order, then a job with id `qc` and name `6 · ⏸ Quality control` appears between `book` (`5 · Book PDF`) and `pull-request`.

2. Given the `qc` job definition, when it is read, then it has `needs: [resolve, book]`, no `environment` key, `timeout-minutes: 360`, and the same `concurrency` block as the other stage jobs: `{group: vdlc-${{ needs.resolve.outputs.film }}, cancel-in-progress: false}`.

3. Given the `qc` job definition, when its `if` is read, then it is exactly `${{ !cancelled() && needs.resolve.result == 'success' && needs.book.result == 'success' }}`.

4. Given the `qc` job definition, when its env and outputs are read, then env contains `VDLC_QC_MINUTES: ${{ vars.VDLC_QC_MINUTES || '60' }}` and `FILM`, and outputs are `qc: ${{ steps.wait.outputs.qc }}` and `minutes: ${{ steps.wait.outputs.minutes }}`.

5. Given `vars.VDLC_QC_MINUTES` is unset or empty, when the `qc` job env is read, then `VDLC_QC_MINUTES` evaluates to the default `60`.

6. Given the `book` job, when its commit-and-push step is read, then that step has id `commit`, ends with `echo "sha=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"`, and the job exposes `outputs.sha: ${{ steps.commit.outputs.sha }}`.

7. Given `VDLC_QC_MINUTES` does not match `^[0-9]+$` or is greater than `300`, when the `wait` step runs, then it writes a `::error::` message naming `VDLC_QC_MINUTES`, exits 1, the `qc` job fails, and `pull-request` does not open a pull request.

8. Given `VDLC_QC_MINUTES` is a valid value `0`–`300`, when the `wait` step runs, then it writes `minutes=N` to `$GITHUB_OUTPUT`.

9. Given `VDLC_QC_MINUTES=0`, when the `wait` step runs, then it writes `qc=skipped` and the `qc` job succeeds without polling.

10. Given `VDLC_QC_MINUTES` is greater than `0`, when the `wait` step runs, then it uses `BOOK_SHA: ${{ needs.book.outputs.sha }}`, appends `Waiting up to N minutes for films/<film>/book/qc.md on vdlc/<film>` to `$GITHUB_STEP_SUMMARY`, fetches `vdlc/$FILM`, and checks `git log --format=%H "$START..FETCH_HEAD" -- "films/$FILM/book/qc.md"`.

11. Given the `wait` step finds a commit after `BOOK_SHA` that changed `films/<film>/book/qc.md`, when it processes that commit, then it runs `git merge --ff-only FETCH_HEAD`, writes `qc=done`, and stops polling.

12. Given `book/qc.md` existed before `BOOK_SHA` or came from an earlier run, when the `wait` step checks history, then that file does not appear in `"$START..FETCH_HEAD"` and does not end the wait.

13. Given no qualifying `book/qc.md` commit appears before `N * 60` seconds, when the wait deadline is reached, then the `wait` step writes `qc=timeout` and the `qc` job succeeds.

14. Given `qc=done`, when the remaining `qc` job steps run, then the Python setup, engine checkout, dependency install, rebuild and commit-and-push steps are conditional on `steps.wait.outputs.qc == 'done'`.

15. Given `qc=done`, when the rebuild step runs, then it executes `python -m vdlc book "films/$FILM" --force` with the same `PYTHONPATH` used by the book job.

16. Given `qc=done` and the rebuild succeeds, when the commit-and-push step runs, then it uses the book job’s commit-and-push script with `STAGE: qc` and pushes to `vdlc/$FILM`.

17. Given the rebuild fails, when the `qc` job finishes, then the `qc` job fails and `pull-request` is skipped, so no pull request opens.

18. Given the `pull-request` job definition, when it is read, then its name is `7 · ✋ Open the pull request`, its needs are `[resolve, qc]`, and its `if` is exactly `${{ !cancelled() && needs.resolve.result == 'success' && needs.qc.result == 'success' }}`.

19. Given the existing `Open pull request` step, when its env is read, then it includes `QC: ${{ needs.qc.outputs.qc }}` and `QC_MINUTES: ${{ needs.qc.outputs.minutes }}`.

20. Given `qc=done`, when the pull-request body is built, then `QC_NOTE` is `"$(cat "films/$FILM/book/qc.md")"` and the body is `QC_NOTE`, a blank line, then the previous pull-request body.

21. Given `qc=timeout`, when the pull-request body is built, then `QC_NOTE` is exactly `Not quality-checked: no qc.md arrived within $QC_MINUTES minutes.`.

22. Given `qc=skipped`, when the pull-request body is built, then `QC_NOTE` is exactly `Quality control skipped (VDLC_QC_MINUTES=0).`.

23. Given a pull request for `vdlc/$FILM` already exists, when the pull-request step runs, then it runs `gh pr edit "vdlc/$FILM" --body "$PR_BODY"` instead of only echoing `Pull request already exists`.

24. Given the workflow jobs with `✋` in their names are counted, when the workflow tests inspect them, then there are exactly four `✋` jobs on `vdlc-review`, and `qc` is not one of them.

25. Given `README.md` is read, when its `##` headings are listed, then `## Quality control` appears after `## Sketch draft`.

26. Given the `## Quality control` README section is read, then it documents the wait, `VDLC_QC_MINUTES` accepted only as `0`–`300` with `60` as the default, the `qc.md` format, and what timeout and skip do.

27. Given the documented `qc.md` format is read, then it is `# Quality control: <film>`, a line `Verdict: ready` or `Verdict: needs author`, `## Changes made`, and `## Findings for the author`.

28. Given the workflow header comment is read, when its optional-variables list is checked, then it includes `VDLC_QC_MINUTES`.

29. Given `tests/test_workflow.py` is read, when workflow expectations are checked, then the expected job names include `6 · ⏸ Quality control` and `7 · ✋ Open the pull request`, the needs chain places `qc` after `book` and `pull-request` after `qc`, and the QC/PR tests pin the `qc` env, outputs, timeout, missing `environment`, poll text, `--force` rebuild, `QC`, the three PR notes, and `gh pr edit`.

30. Given `tests/test_readme.py` is read, when README expectations are checked, then `HEADINGS` includes `Quality control` after `Sketch draft` and the section test reads `_section("Quality control")`.

31. Given the repository test suite, when `pytest` runs without network access, secrets or manual steps, then all tests pass, including existing tests not pinning names changed by this piece.

## Interfaces
No Python function, class, parameter or return type changes. `vdlc/book.py` keeps `book_film(film_path: str | Path, force: bool = False, allow_failed: bool = False) -> tuple[Report, bool]` and the existing CLI command shape `python -m vdlc book "films/$FILM" --force`.

### `.github/workflows/vdlc-github-book.yml`
- New job id `qc`, with:
  - `name: 6 · ⏸ Quality control`
  - `needs: [resolve, book]`
  - no `environment`
  - `timeout-minutes: 360`
  - `if: ${{ !cancelled() && needs.resolve.result == 'success' && needs.book.result == 'success' }}`
  - `concurrency: {group: vdlc-${{ needs.resolve.outputs.film }}, cancel-in-progress: false}`
  - `env.VDLC_QC_MINUTES: ${{ vars.VDLC_QC_MINUTES || '60' }}`
  - `env.FILM`
  - `outputs.qc: ${{ steps.wait.outputs.qc }}`
  - `outputs.minutes: ${{ steps.wait.outputs.minutes }}`
- New step `id: wait` inside `jobs.qc.steps`, with:
  - `shell: bash`
  - `set -euo pipefail`
  - `env.BOOK_SHA: ${{ needs.book.outputs.sha }}`
  - writes `$GITHUB_OUTPUT` keys `minutes` and `qc`
  - writes the wait message to `$GITHUB_STEP_SUMMARY`
- The existing `book` job gains:
  - `outputs.sha: ${{ steps.commit.outputs.sha }}`
  - `id: commit` on its existing commit-and-push step
- The `qc` job’s post-wait Python setup, engine checkout, dependency install and rebuild/commit-and-push steps carry `if: steps.wait.outputs.qc == 'done'`.
- `pull-request` job changes:
  - `name: 7 · ✋ Open the pull request`
  - `needs: [resolve, qc]`
  - `if: ${{ !cancelled() && needs.resolve.result == 'success' && needs.qc.result == 'success' }}`
- The existing `Open pull request` step env gains:
  - `QC: ${{ needs.qc.outputs.qc }}`
  - `QC_MINUTES: ${{ needs.qc.outputs.minutes }}`
- The pull-request step uses script variables `QC_NOTE` and `PR_BODY`; for an existing pull request it runs `gh pr edit "vdlc/$FILM" --body "$PR_BODY"`.
- The workflow header comment’s optional-variables list adds `VDLC_QC_MINUTES`.

### `README.md`
- New section heading `## Quality control`, placed after `## Sketch draft`.

### `tests/test_workflow.py`
- `EXPECTED_NAMES` gains `"6 · ⏸ Quality control"` between `"5 · Book PDF"` and `"7 · ✋ Open the pull request"`, and the old pull-request name is updated.
- The needs-chain, gate-count, `_simulate`, QC and PR body tests are updated for the new names and values listed above.

### `tests/test_readme.py`
- `HEADINGS` gains `"Quality control"` after `"Sketch draft"`.
- Tests use `_section("Quality control")`.

## Out of scope
- The engine performing quality control, or any model call to review, rewrite or draw.
- Changing the `vdlc-review` environment, its reviewers, or which jobs pause on it.
- Adding `qc` to `STAGES`/`ALL_STAGES` or letting it be picked as a `start` value.
- Changing the default vision model, the book’s layout rules, or the illustration rules from piece 2.
- Changing what `vdlc/book.py` does; it is only invoked with `--force` after QC succeeds.
- Changing the top-level `env` block.
- Validating `qc.md` against the documented format.
- Video, paid image calls, an `ANTHROPIC_API_KEY`, and anything outside the repository.

## Open questions
- Where is `VDLC_QC_MINUTES` set? Assumption: a repository variable on the content repository alongside the other `VDLC_*` variables, read only by the `qc` job; the top-level `env` block stays unchanged.
- Does anything validate `qc.md` against the documented format? Assumption: no; the `qc` job only waits for the file and the pull-request job copies its text into the body, so a malformed `qc.md` still ships.
- The quoted facts do not show the right-hand side of the `qc` job’s `FILM` env. Assumption: it is the resolved film expression used by the other stage jobs, `${{ needs.resolve.outputs.film }}`.
