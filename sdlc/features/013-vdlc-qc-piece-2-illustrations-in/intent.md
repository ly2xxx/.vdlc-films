<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-qc.md#rules-for-every-piece,docs/vdlc-qc.md#facts-the-plan-must-not-guess,docs/vdlc-qc.md#done,docs/vdlc-qc.md#piece-2@f8938ce -->
# Intent: Illustrations in the book

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The person assembling a film's picture book can add SVG illustrations, but the book builder currently lays out only the sketch and text, so those illustrations never reach the reader. This costs the book a richer visual layer and leaves the author with a manual, error-prone layout step outside the pipeline. This piece closes that gap by making the book use illustration files that already exist in the film folder.

## Outcome
Once this is done, a film's panel pages can carry both the original sketch and an SVG illustration, with the narration in a comic caption box, and the manifest records which illustration each page used. Pages without illustrations look as they did before, and unreadable SVGs are reported as warnings instead of blocking the book. The change most likely belongs in `vdlc/book.py`.

## Done when
- Every page whose panel has `book/illustrations/<panel>.svg` shows the sketch on top, the SVG illustration fitted below it, and the narration in a comic caption box.
- Pages without an illustration keep the piece-1 layout, and every manifest page records `illustration` as the repo-relative SVG path when used or `null` otherwise.
- An unreadable SVG (malformed, size-less, over 1 MB, or otherwise failing to load) produces a `warn` row `panel <id> illustration` and the page is drawn as before.
- `book_film` adds an `ok` row `illustrations` saying `"N of M panels illustrated"` when N > 0, and adding an illustration to an already built book requires `--force`.
- `requirements.txt` lists `svglib>=2.6.0`, and the new tests cover an illustrated page, the unreadable cases, no-illustration layout, and the requirement.
- The existing tests still pass.

## Not in scope
- Drawing, generating, editing or validating illustration content with any model; the engine only lays out SVG files it finds.
- Converting sketches or other image formats into illustrations, and any changes to panel ids, panel count, script text, or picture files.
- Workflow, job, artifact and pull-request changes, and the standing never-in-scope list: video, paid image calls, an `ANTHROPIC_API_KEY`, engine model calls for QC or drawing, changing the default vision model, and `vdlc-review` reviewer settings.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-qc.md#rules-for-every-piece`
- `docs/vdlc-qc.md#facts-the-plan-must-not-guess`
- `docs/vdlc-qc.md#done`
- `docs/vdlc-qc.md#piece-2`

