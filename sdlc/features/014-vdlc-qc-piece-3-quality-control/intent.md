<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-qc.md#rules-for-every-piece,docs/vdlc-qc.md#facts-the-plan-must-not-guess,docs/vdlc-qc.md#done,docs/vdlc-qc.md#piece-3@17eeee9 -->
# Intent: VDLC QC piece 3 — quality-control wait

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Today a run builds the book and opens the pull request in the same breath, so nobody gets a chance to look at the book before the author is asked to merge it. The driving Claude session is the only one who can fix narration, glosses and illustrations, and it has no window in which to do that or to record findings the author must act on. The result is a pull request that arrives unchecked and a review gate that the author has to do all the checking for.

## Outcome
A run stops after the book is built and waits, for a bounded and configurable number of minutes, for a `book/qc.md` file pushed to `vdlc/<film>`. When that file arrives, the book is rebuilt so it includes any illustrations and text fixes, and the pull request opens with the QC report at the top of its body. When it does not arrive in time, or quality control is turned off, the run still finishes and the pull request body says plainly that the book was not quality-checked. The wait lives in the workflow (`.github/workflows/vdlc-github-book.yml`); the book itself is still built by `vdlc/book.py`, unchanged in what it does.

## Done when
- The workflow has a job `6 · ⏸ Quality control` (id `qc`) between `book` and `pull-request`, needing `resolve` and `book`, with no environment, a 360-minute timeout, outputs `qc` and `minutes`, and `VDLC_QC_MINUTES` accepted only as 0–300 with 60 as the default.
- The `book` job exposes the sha of the commit it pushed, and the `qc` job polls `vdlc/<film>` for `films/<film>/book/qc.md` past that sha, fast-forwards to it, and rebuilds the book with `--force` before pushing.
- A rebuild failure fails the `qc` job and no pull request opens; `qc=timeout` and `qc=skipped` (`VDLC_QC_MINUTES=0`) leave the job successful.
- `pull-request` becomes `7 · ✋ Open the pull request`, needs `resolve` and `qc`, and its body starts with the QC note: the `qc.md` text on `done`, "Not quality-checked: no qc.md arrived within N minutes." on `timeout`, "Quality control skipped (VDLC_QC_MINUTES=0)." on `skipped`; with an open pull request it edits the body instead of only echoing.
- README has a `## Quality control` section after `## Sketch draft` covering the wait, the 0–300/60 setting, the `qc.md` format and what timeout and skip do, and the workflow header comment lists `VDLC_QC_MINUTES`; the workflow tests pin the new job name, needs chain, gate counts and the three PR notes.
- The existing tests still pass.

## Not in scope
- The engine performing quality control itself, or any model call to review, rewrite or draw — the driving session does that and pushes `qc.md`.
- Changing the `vdlc-review` environment, its reviewers, or which jobs pause on it.
- Adding `qc` to `STAGES`/`ALL_STAGES` or letting it be picked as a `start` value.
- Changing the default vision model, the book's layout rules, or the illustration rules from piece 2.
- Video, paid image calls, an `ANTHROPIC_API_KEY`, and anything outside the repo.

## Open questions
- Does anything validate `qc.md` against the documented format? Assumption: no — the `qc` job only waits for the file and the PR job copies its text into the body, so a malformed `qc.md` still ships.
- Where is `VDLC_QC_MINUTES` set? Assumption: a repository variable on the content repo alongside the other `VDLC_*` variables, read by the `qc` job only; the top-level `env` block stays as it is.
- Nothing else changed: this is a new piece 3 intent, so there is no earlier intent document to revise.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-qc.md#rules-for-every-piece`
- `docs/vdlc-qc.md#facts-the-plan-must-not-guess`
- `docs/vdlc-qc.md#done`
- `docs/vdlc-qc.md#piece-3`

