# VDLC quality control and illustrations: status

Design: [`docs/vdlc-qc.md`](../../docs/vdlc-qc.md) · Base branch: `main` · State: complete

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: Story-named book and a title page that fits | 012-vdlc-qc-piece-1-story-named | #82 (re-planned #84, #85) | #90 | merged |
| 2: Illustrations in the book | 013-vdlc-qc-piece-2-illustrations-in | #92 | #95 | merged |
| 3: Quality-control wait in the workflow | 014-vdlc-qc-piece-3-quality-control | #97 | #101 | merged |
| 4: QC in the vdlc-github-book skill (repo `ly2xxx/vdlc-plugin`, outside the pipeline) | none (outside the pipeline) | none | ly2xxx/vdlc-plugin#4 | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

Epic complete (Dec 21, 2026): 338 tests pass on main (4159f19); plugin CI passes (5 tests). Live run 50763987264 on film 003-banking-job went book → QC commit → rebuild → yang_film_studio PR 7 with `qc.md` first. Open follow-ups are listed below.

## Deviations and follow-ups

- Piece 1: the first plan measured the title-page gaps from a baseline (title and logline would overlap); the design was clarified (#83) and intent, spec and plan were redone (#85). Build deviations: `_previous_pdf_name` accepts only plain `*.pdf` names inside `book/` (a hand-edited `../x.pdf` can't be deleted); `draw_checked` takes `max_width` so the gloss keeps `text_width - 12`; README's opening line also says `<story-name>.pdf`. Ollama review concerns: a book skip now needs a readable `script.json`; the PR step fails if `book.json` has no `pdf`; one overflow test checks bookkeeping only (geometry covered by the long-dialogue test); blank narration could in theory warn (it can't from the lowest start point). Checked by hand: films 002 and 003 page 1 render with no overlap. Film 003's file is `how-the-f-ck-has-the-banking-job-changed.pdf` (follows the title).
- Piece 2: deviations: none of substance (`book_film`'s variables are `film`/`film.name`; test recorders are helpers). Ollama review concerns: illustration rows on a skipped build (not possible: the skip returns before the scan); no test paints a real SVG (checked by hand: film 003 panel 1 rendered with a test SVG); `N of M` only tested with one panel; no test at exactly 1,000,000 bytes. Follow-ups: the last two test gaps.
- Design change before piece 3: QC waits from the book job's final commit (`needs.book.outputs.sha`), not the qc job's checkout, so an early `qc.md` push is not missed.
- Piece 3: build deviations: the plan's `qc` job had no `runs-on` (added `ubuntu-latest`); its commit-and-push script is copied from the book job; the README test splits the workflow header on `"\njobs:"` because an earlier comment says `jobs:`. Checked by hand: the real wait script against a local bare remote (stale `qc.md` → timeout, early push → done, push during the wait → done after 30 s) and the real PR step with a fake `gh` (done, timeout, skipped bodies). Ollama review concerns: a `qc.md` deleted in the QC commit makes the PR step's `cat` fail; the QC rebuild doesn't set `VDLC_IMAGE_BACKEND` (harmless: `--force` keeps the pictures); `git merge --ff-only` fails if someone rewrites `vdlc/<film>` during the wait.
- Piece 4: changed the skill and plugin by hand (outside the pipeline), merged as ly2xxx/vdlc-plugin#4; plugin 0.3.0.
- Live run: film 003's earlier book PR (6) was already merged, so the run opened a new PR (yang_film_studio#7); the `gh pr edit` path was tested only with the fake `gh`. QC found a layout fault the engine must fix: on an illustrated page the first dialogue line's baseline is 8 pt below the caption box, so CJK glyphs touch its bottom border (`y = y - box_h - 8` in `_write_pdf`; needs about 14 pt).
- Follow-ups: the dialogue gap above; guard the PR step against a missing `qc.md`; pass `VDLC_IMAGE_BACKEND` to the QC rebuild; piece 2's test gaps (`N of M` with several panels, an SVG of exactly 1,000,000 bytes).
