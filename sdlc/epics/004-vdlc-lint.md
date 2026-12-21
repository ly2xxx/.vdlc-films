# VDLC layout check and narration lint: status

Design: [`docs/vdlc-lint.md`](../../docs/vdlc-lint.md) · Base branch: `main` · State: in progress

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: Layout check in the book stage | 016-vdlc-lint-piece-1-layout-check | #107 | #111 | merged |
| 2: Planning-note lint for narration | | | | planned |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

Review: Claude reviews and merges the design and piece 1's pull request; Yang
reviews and merges piece 2's (the final) pull request.

## Next

Start piece 2 once this record update is merged.

## Deviations and follow-ups

- Design: Claude's review of PR 106 found that `test_book_film_adds_layout_warnings` stubs `_write_pdf` with a positional-only lambda, so the design now passes `problems` by position.
- Piece 1: deviations: the box-count test counts only non-empty wrapped lines (a trailing space wraps to an empty line, which has no box); `c.showPage()` goes through a local `finish_page`. Checked by hand: films 001–003 rebuild with no layout rows; with the gap set back to 8, film 002 reports "dialogue crosses the caption box border" on 3-p2, 4-p2 and 4-p3, the pages QC found by eye. Ollama review concerns (test gaps, no defects): the fixture-film test uses helper-built films; no title-page layout problem is tested; box coordinates are asserted by kind, not position; no test of a page without a picture. Claude reviewed and merged PR 111.
