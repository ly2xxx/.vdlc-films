# Build log: 015-vdlc-book-py-on-an-illustrated

## Phase 1: Illustrated-page first dialogue clearance

Status: built. Files changed: `vdlc/book.py`, `tests/test_book.py`.

On an illustrated page the dialogue now starts 18 pt below the caption box (`y = y - box_h - 18`), so 11 pt glyphs no longer touch the box border; the unillustrated branch is unchanged. Tests: `SIMPLE_ILLUSTRATION`, the `_record_caption_box` helper, and the four tests the plan names, written as the plan gives them.

Commands and results:
- `python -m pytest tests/test_book.py -v`: 69 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 015-vdlc-book-py-on-an-illustrated --phase 1 --full`: Result PASSED, 343 passed in the whole suite, scope: 2 files, all inside the targets.

Deviations: none.

Found by the live quality-control run on film 003 (yang_film_studio#7, pages 5 and 9), where the dialogue line touched the caption box.
