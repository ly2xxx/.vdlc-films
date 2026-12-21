<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea@4159f19 -->
# Intent: Illustrated page dialogue clearance

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
On illustrated book pages, the caption box holding the narration is drawn and the first dialogue line follows just 8 pt below it. The 11 pt glyphs then touch the box border, so the printed page looks cramped and slightly broken to anyone reading the finished PDF.

## Outcome
On illustrated pages the first dialogue line starts 18 pt below the bottom of the caption box, leaving clear space between the border and the text. Pages without an illustration keep exactly the layout they have today. The change belongs in `vdlc/book.py`, with coverage in `tests/test_book.py`.

## Done when
- On a page with an illustration, the first dialogue baseline is 18 pt below the caption box bottom.
- The existing caption box geometry and narration placement on illustrated pages are unchanged.
- Pages without an illustration produce the same layout as before the change.
- A test in `tests/test_book.py` asserts the 18 pt first-dialogue gap and that unillustrated pages keep their layout.
- The existing tests still pass.

## Not in scope
Changing the caption box height, border, fill or narration position; changing dialogue font size, leading or wrapping; changing the layout of pages without illustrations; changing how illustrations or pictures are loaded, scaled or recorded in the manifest.

## Open questions
- Does the 18 pt gap apply only to the first dialogue line, or to every line? Assumed: only the separation after the box; subsequent dialogue lines keep their current 14 pt leading.
- What happens on an illustrated page with no dialogue? Assumed: nothing visible changes; only the starting y for dialogue is affected, so such pages render as they do today.

