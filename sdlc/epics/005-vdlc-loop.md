# VDLC author loop, character kit and animatic: status

Design: [`docs/vdlc-loop.md`](../../docs/vdlc-loop.md) · Base branch: `main` · State: complete

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: Author questions file | 018-vdlc-loop-piece-1-author-questions | #121 | #126 | merged |
| 2: Apply author answers | 019-vdlc-loop-piece-2-apply-answers | #128 | #133 | merged |
| 3: Character kit and cast page | 020-vdlc-loop-piece-3-character-kit | #137 | #142 | merged |
| 4: Shot plan | 021-vdlc-loop-piece-4-shot-plan | #144 | #149 | merged |
| 5: Silent animatic | 022-vdlc-loop-piece-5-silent-animatic | #151 | #156 | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

Review: Yang asked Claude to review and merge every pull request of this epic
when it is green (Dec 21, 2026), the design included.

Decisions (Yang, Dec 21, 2026): answers in `films/<film>/questions.md` on the
branch; the kit shared in `cards/kit/`; the animatic MP4 as a run artifact
only.

## Next

None: the epic is complete (594 tests on `main` after PR 156). See the closing checklist below.

## Deviations and follow-ups

- The vdlc-plugin skills (vdlc-github-book) needed updating outside the pipeline:
  answering questions, drawing kits, the job numbers 7 and 8. Done in
  ly2xxx/vdlc-plugin PR 5 (plugin 0.4.0), merged by Claude.
- Piece 1: deviations: a malformed title node gives no title question (caught `ScriptValidationError`); the PR-body question line is its own paragraph; extra tests (round trip, the PR step's count run in bash). Ollama review concerns (test gaps): guess tests reuse the module's `GUESS`; no test of a QC note plus the question paragraph together; `Status: open` notes untested; README didn't mention that equal lines share a question (piece 2 fixes the wording). Claude reviewed and merged PR 126.
- Piece 2: deviations: the blocklist check covers only the new lines (scene transcriptions quote blocked names on purpose); a note is found by `File:` or else `Scene:`; the line-break title case is tested at helper level; extra report rows per applied question. Review fix (#135): Ollama's review found a note's `File:` could name `story.canvas` or `questions.md`; now only `scenes/*.md`. Accepted concerns: stripped-line matching for simple guesses; the questions.md rewrite is only checked through its own helpers. Claude reviewed and merged PR 133. First real Ollama run of a guess answer still to do.
- Piece 3: deviations: `svg_problems` returns after an entity problem without parsing (safety); `finish_page` is a closure, so the Cast page is tested through `layout_problems` boxes; the page shift is in `book_film` (tests stub `_write_pdf`); names read from card front matter, not `load_film`; the manifest key-set test gained `cast`; extra tests (seven kits, id label, script-derived cast). Accepted review concerns: the entity early stop; `finish_page("cast")` covered indirectly. Claude reviewed and merged PR 142. A real Opus-drawn kit is still to come (vdlc-plugin skill).
- Piece 4: deviations: `ShotsValidationError` subclasses `ValueError`; the script is read with `_read_script` (a malformed script exits 2); the retry prompt says why the first reply was invalid; a failed retry call also gives the default plan; `indent=2`; rows via `Report.add`. Accepted review concerns: zero panels with an existing empty plan reports `exists`; forced fallback and missing `scenes/` through the CLI untested. Claude reviewed and merged PR 149. First real Ollama shot plan still to do.
- Piece 5: deviations: illustrations are read from `book/illustrations/` (no PNG step); the moves are `pan-left`/`pan-right`; `n` is a number and the zoompan options are named and quoted (an unquoted comma ends the filter); the slug comes from `script.json`'s title; an invalid `shots.json` is `AnimaticInputError` (exit 2); a failing ffmpeg is `fail animatic "ffmpeg failed: …"`; an empty plan is a `warn`; job 7 commits `shots.json` even when the render fails; `test_gates_never_resume_after_a_failed_stage_or_gate` leaves out the animatic, which never blocks the pull request; the README also lists the new local commands. Accepted review concerns: the report path is relative to the working folder; the "exists" wording; stripped subtitle text. The real ffmpeg renders are skipped on the runner and pass locally. Claude reviewed and merged PR 156.

## Closing checklist

- [ ] First workflow run with job 7: ffmpeg installs, `book/shots.json` is committed, the `animatic` artifact plays, and the pull request names it.
- [ ] First real Ollama shot plan (`source: "ollama"`), and a check that a `default plan` warn is rare.
- [ ] First real Ollama answer to a guess question (piece 2) and a note answer reaching `## Author notes`.
- [ ] First Opus-drawn kits in `cards/kit/` and a Cast page in a real book (vdlc-github-book skill, QC step 6).
- [ ] Test gaps the reviews named: forced shots fallback; missing `scenes/` through the shots CLI; `finish_page("cast")` covered only through layout boxes.
