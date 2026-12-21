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
