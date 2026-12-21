# Build log: 016-vdlc-lint-piece-1-layout-check

## Phase 1: Pure layout module

Status: built. Files changed: `vdlc/layout.py` (new), `tests/test_layout.py` (new).

`vdlc/layout.py` defines `Box`, `TOLERANCE = 0.01`, `text_line_box` (box from the font's ascent and descent) and `layout_problems`, which compares each box with every later one and reports text/text, text/picture, text/illustration and caption-border collisions once each, in first-detection order. The 12 tests are the ones the plan lists.

Commands and results:
- `python -m pytest tests/test_layout.py -v`: 12 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 016-vdlc-lint-piece-1-layout-check --phase 1`: Result PASSED, scope: 2 files, all inside the targets.

Deviations: none. The tolerance test builds its exact-0.01 edges as `10 - 0.01` and asserts the computed intersection is at most 0.01, because decimal values like 9.99 aren't exact in floating point.

## Phase 2: Wire layout boxes into the book stage

Status: built. Files changed: `vdlc/book.py`, `tests/test_book.py`.

`_draw_text` records one `text_line_box` per drawn line. `_write_pdf` keeps a per-page box list with labels (title, logline, draft line, narration, dialogue, gloss), records picture, illustration and caption-box rectangles from the numbers used to draw them, and, through a small `finish_page` helper that replaces each `c.showPage()`, appends `(page_label, problem)` to `problems`. `book_film` passes `problems` fifth by position and adds the warn rows after the overflow rows. `CAPTION_DIALOGUE_GAP = 18` names the gap.

Commands and results:
- `python -m pytest tests/test_book.py -v`: 76 passed.
- `sdlc_stage.py verify … --phase 2`: Result PASSED, scope: 2 files, all inside the targets.
- By hand: rebuilt films 001, 002 and 003 (with their illustrations) with this engine: no layout rows. With `CAPTION_DIALOGUE_GAP` set to 8, film 002 reports "dialogue crosses the caption box border" on 3-p2, 4-p2 and 4-p3, the three pages quality control found by eye.

Deviations:
- `test_draw_text_appends_one_box_per_drawn_line` counts only non-empty wrapped lines. `"word " * 30` ends with a space, so `_wrap` returns a final empty line; the design gives an empty line no box, so the plan's count (all wrapped lines) was one too many.
- `c.showPage()` calls go through a local `finish_page(page_label)` that runs `layout_problems` and clears the page's boxes, so the check runs once per page in one place.

## Phase 3: README Quality control paragraph and test

Status: built. Files changed: `README.md`, `tests/test_readme.py`.

The `## Quality control` section gains a **Book layout** paragraph (text checked against text, pictures, the illustration and the caption box; `title page layout` / `panel <id> layout` warn rows; the PDF and manifest are still written). `test_quality_control_mentions_book_layout_warnings` checks the key phrase.

Commands and results:
- `python -m pytest tests/test_readme.py -v`: passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 016-vdlc-lint-piece-1-layout-check --phase 3 --full`: Result PASSED; the whole suite passed (363 tests) and so did the Verify blocks of phases 1–3; scope: 2 files, all inside the targets.

Deviations: none.
