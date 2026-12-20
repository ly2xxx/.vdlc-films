# Build log: 006-vdlc-book-piece-6-book-pdf

## Phase 1: Manifest, gating, CLI, and dependency

Status: passed. Files changed: vdlc/book.py, vdlc/__main__.py, requirements.txt, tests/test_book.py.

Added `vdlc/book.py` with `book_film`, which reads `book/script.json` and `book/checks.json`, builds the `book.json` manifest (repo-relative picture paths, layer from the scene, check from checks.json or null), refuses to write anything when a picture is missing or a check did not pass unless `--allow-failed`, skips with `exists` when both outputs exist unless `--force`, and writes a title-page PDF. The CLI gains `book [--force] [--allow-failed]`; `BookInputError` exits 2; `reportlab>=5.1.3` is in requirements.

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 006-vdlc-book-piece-6-book-pdf --phase 1` → Result: PASSED (17 passed).

Deviations:
- `_build_pages` reads `layer` with `scene.get("layer")`, so a scene without a layer gives `null` instead of a KeyError traceback; the script stage always writes it.

## Phase 2: Full A5 PDF layout

Status: passed. Files changed: vdlc/book.py, tests/test_book.py.

`book/book.pdf` is now the full A5 portrait book: a title page with title and wrapped logline, then one page per panel with the picture fitted to the top (aspect kept), wrapped narration, and dialogue lines as `speaker: line` with the gloss in italics. Han text uses STSong-Light, and long Han lines without spaces wrap character by character.

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 006-vdlc-book-piece-6-book-pdf --phase 2 --full` → Result: PASSED (whole suite 174 passed; Verify blocks of phases 1-2 passed).

Deviations:
- The A5 MediaBox test parses the four numbers and compares them with `reportlab`'s `A5` (419.53 x 595.28) to 0.01. The plan's regex expected whole numbers `420 595`, which reportlab 5.1.3 never writes.
- Added `test_long_han_text_wraps_inside_the_page` to pin the character-by-character wrap for Chinese text with no spaces.
