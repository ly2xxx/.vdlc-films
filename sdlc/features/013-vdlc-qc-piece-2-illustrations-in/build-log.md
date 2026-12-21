# Build log: 013-vdlc-qc-piece-2-illustrations-in

## Phase 1: Illustration discovery and reporting

Status: done. Files changed: `requirements.txt`, `vdlc/book.py`, `tests/test_book.py`.

`requirements.txt` adds `svglib>=2.6.0`. `vdlc/book.py` adds `ILLUSTRATION_MAX_BYTES`, `_illustration_target`, `_illustration_repo_path` and `_load_illustration` exactly as planned. Every manifest page now has `"illustration": None`, and `book_film` sets it for readable SVGs, warns on unreadable ones and adds the `illustrations` summary row. The PDF layout is unchanged in this phase.

Commands:
- `python -m pytest tests/test_book.py -v`: 59 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 013-vdlc-qc-piece-2-illustrations-in --phase 1`: exit 0.

Deviations:
- `book_film` names its `Path` `film` (the plan said `film_path`/`film_name`), so the loop uses `film` and `film.name`, as the plan says to "use the already-normalised" variables.
- The unreadable-SVG test cases have ids (`malformed`, `size-less`, `over-1-mb`), and the manifest-shape test asserts every page's `illustration` is `None`.

## Phase 2: Illustrated page layout and force rebuild

Status: done. Files changed: `vdlc/book.py`, `tests/test_book.py`.

`_write_pdf` now has two branches. When a page's illustration loads, the page shows the sketch fitted to `text_width` × 140, a 10 pt gap, the SVG scaled by `min(text_width / w, 220 / h)` and centred, a 12 pt gap, then a white caption box (`len(lines) * 14 + 12` high, 0.75 pt black stroke) with the narration starting at `box top - 16`, then dialogue. Otherwise the page uses piece 1's layout. The five plan tests cover the illustrated page, the unchanged layout, upscaling with no sketch, an unreadable SVG and the `--force` rebuild.

Commands:
- `python -m pytest tests/test_book.py -v`: 64 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 013-vdlc-qc-piece-2-illustrations-in --phase 2 --full`: exit 0 (both phases' Verify and the whole suite passed).
- Manual check: added a hand-written 800×600 SVG for film 003 panel `1-p1` (from `ly2xxx/yang_film_studio`, `vdlc/003-banking-job`), rebuilt with `--force` and rendered the page with pymupdf. Sketch, illustration and caption box stack without overlap; the report row reads "1 of 13 panels illustrated".

Deviations:
- The tests use local helpers `_record_svg_draws` and `_record_texts` (and the constants `A5_WIDTH`, `A5_HEIGHT`, `TEXT_WIDTH`) for the recorders the plan describes inline; `A5`, `Image` and `_fit_size` were already imported.
