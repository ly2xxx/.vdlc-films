<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-draft.md#rules-for-every-piece,docs/vdlc-draft.md#facts-the-plan-must-not-guess,docs/vdlc-draft.md#done,docs/vdlc-draft.md#piece-2@ed9419a -->
# Intent: VDLC sketch-draft workflow backend and README

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
People can already run the local sketch backend, but the GitHub Actions workflow and README still behave as if Gemini is always available. A run without `GEMINI_API_KEY` does not clearly finish and announce itself as a sketch draft, and the README gives setup and output guidance that is incomplete or wrong. Piece 1 also left two known defects: an unreadable sketch can crash instead of failing one panel, and a book of only kept pictures is misreported as “mixed”.

## Outcome
The workflow accepts an image backend choice, resolves it per run, passes the resolved backend to the `refs`, `pictures` and `book` jobs, and makes sketch drafts unmistakable in summaries and the pull request. The README becomes the accurate source for setup, running the workflow, sketch-draft behavior, outputs, costs and vault use. The two piece-1 defects in `vdlc/pictures.py` and `vdlc/book.py` are fixed with tests.

## Done when
- Workflow dispatch exposes `image_backend` as a choice of `auto`, `gemini`, `sketch` with default `auto`; issue runs read an optional `image_backend: <value>` body line and otherwise use `auto`; `resolve` outputs `backend`, prints “Image backend: sketch draft (no GEMINI_API_KEY)” or “Image backend: Gemini”, and fails with a message when `gemini` is requested without a key.
- The `refs`, `pictures` and `book` jobs set `VDLC_IMAGE_BACKEND: ${{ needs.resolve.outputs.backend }}` in their job `env`; job names, `needs`, gates and conditions stay unchanged.
- For a sketch run, the final pull request title is “VDLC Picture Book (sketch draft): $FILM” and its body says the pictures are the notebook sketches.
- `README.md` is rewritten with the `##` headings in this order: “What it does”, “One-time setup”, “Run it”, “Sketch draft”, “Outputs”, “Exit codes and costs”, “Obsidian vault”; it lists required and optional setup, committed and excluded outputs, and drops the wrong “no full-size images” sentence.
- Piece 1’s gaps are fixed and covered by tests: an unreadable sketch fails that panel with issue “unreadable sketch for scene <id>”, `passed` false, `backend` `sketch`, continues to the next panel with exit 1; `_manifest_backend` treats `existing` as `gemini`, so all-`existing` is `gemini` and `existing` plus `sketch` is `mixed`.
- The existing tests still pass.

## Not in scope
- Claude-drawn SVG pictures, an `ANTHROPIC_API_KEY`, video, moving the workflow into a reusable workflow, or any call to an sdlc repository.
- Changing workflow job names, `needs`, gates or conditions.
- Redesigning the sketch backend beyond the two named piece-1 fixes, or changing the `canvas` and `script` stages.
- Changing card files or scene files in sketch mode.

## Open questions
- If an issue body contains multiple `image_backend:` lines, the assumption is the first one wins; values are trimmed and treated as `auto` when absent or empty, with invalid values handled as bad input.
- The exact PR body wording is assumed to include a clear sentence that the pictures are the notebook sketches, while preserving the existing PR command structure.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-draft.md#rules-for-every-piece`
- `docs/vdlc-draft.md#facts-the-plan-must-not-guess`
- `docs/vdlc-draft.md#done`
- `docs/vdlc-draft.md#piece-2`

