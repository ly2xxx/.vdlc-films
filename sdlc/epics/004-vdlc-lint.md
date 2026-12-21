# VDLC layout check and narration lint: status

Design: [`docs/vdlc-lint.md`](../../docs/vdlc-lint.md) · Base branch: `main` · State: complete

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: Layout check in the book stage | 016-vdlc-lint-piece-1-layout-check | #107 | #111 | merged |
| 2: Planning-note lint for narration | 017-vdlc-lint-piece-2-narration-lint | #113 | #118 | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

Review: Claude reviews and merges the design and piece 1's pull request; Yang
reviews and merges piece 2's (the final) pull request.

## Next

None: both pieces are merged. Full suite on `main` after PR 118: 403 passed.

## Deviations and follow-ups

- Design: Claude's review of PR 106 found that `test_book_film_adds_layout_warnings` stubs `_write_pdf` with a positional-only lambda, so the design now passes `problems` by position.
- Piece 1: deviations: the box-count test counts only non-empty wrapped lines (a trailing space wraps to an empty line, which has no box); `c.showPage()` goes through a local `finish_page`. Checked by hand: films 001–003 rebuild with no layout rows; with the gap set back to 8, film 002 reports "dialogue crosses the caption box border" on 3-p2, 4-p2 and 4-p3, the pages QC found by eye. Ollama review concerns (test gaps, no defects): the fixture-film test uses helper-built films; no title-page layout problem is tested; box coordinates are asserted by kind, not position; no test of a page without a picture. Claude reviewed and merged PR 111.
- Piece 2: deviations: one existing assertion in `test_script_film_writes_valid_outputs_from_fake_replies` now expects `story_action(...)` of the Action, because the fixture's scene 1 has a `[guess:` marker that the prompt now strips (the design's "existing tests unchanged" rule conflicted with its own Piece 2 behaviour); `_flagged` is module level and the limit is `MAX_REWRITES`; the rewrite test reads the prompt from `body["messages"][0]["content"]`; `book.py` got a new `vdlc.lint` import. Ollama review concerns: the edited test; the newline before the rewrite instruction (as the approved plan wrote it); the rewrite test checks a substring, not the exact prompt; the `[guess:` regex stops at the first `]`. Yang reviewed and merged PR 118.
