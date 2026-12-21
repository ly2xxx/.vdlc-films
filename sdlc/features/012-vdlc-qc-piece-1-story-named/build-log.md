# Build log: 012-vdlc-qc-piece-1-story-named

## Phase 1: Add book_slug

Status: done. Files changed: `vdlc/book.py`, `tests/test_book.py`.

Added `book_slug(title, fallback)` to `vdlc/book.py` exactly as the plan gives it (NFKD, ASCII only, lower case, runs of other characters to `-`, cut to 60, fallback when empty). Added the three plan tests; no output path changes yet.

Commands:
- `python -m pytest tests/test_book.py -v`: 37 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 012-vdlc-qc-piece-1-story-named --phase 1`: exit 0.

Deviations: none.

## Phase 2: Story-named book and stale cleanup

Status: done. Files changed: `vdlc/book.py`, `tests/test_book.py`.

`book_film` now reads the script first, writes `book/<slug>.pdf`, adds `"pdf"` to `book.json`, skips only when the previous manifest's `pdf` equals the new name and that file exists, and afterwards deletes `book/book.pdf` and the previously named PDF when they differ from the new name. Tests that pinned `book/book.pdf` now go through `_outputs`, which derives the slug from `script.json`; the six new plan tests were added.

Commands:
- `python -m pytest tests/test_book.py -v`: 46 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 012-vdlc-qc-piece-1-story-named --phase 2`: exit 0.

Deviations:
- The manifest read is a helper, `_previous_pdf_name(json_path)`, which also accepts only a plain `*.pdf` file name (no `/`, `..`). A hand-edited `book.json` naming `../x.pdf` would otherwise make the cleanup delete a file outside `book/`; the design's rules keep files inside the repo. Extra test: `test_manifest_pdf_outside_book_folder_is_never_deleted`.
- `_outputs` falls back to `<film name>.pdf` when `script.json` is missing or malformed, instead of raising: the bad-script tests call it to assert nothing was written.
- `test_skip_when_both_outputs_exist` now writes a valid book and a manifest naming `test-film.pdf` (the old version deleted `script.json`; the slug now needs the title). The row-lookup helper `_rows(report, item)` follows `_backend_rows`.

## Phase 3: Lay out title text and report overflow

Status: done. Files changed: `vdlc/book.py`, `tests/test_book.py`.

`_write_pdf` now returns `(pdf_bytes, overflow)`: the title wraps at 24 pt from `height - 120`, the logline starts 10 pt below the `y` the title's `_draw_text` returned and the draft line 12 pt below the logline's, and every text call goes through `draw_checked`, which records the page label when the last baseline falls below `margin`. `book_film` adds one `warn` row per overflow label ("title page layout" / "panel <id> layout", "text runs past the bottom margin") without changing the result.

Commands:
- `python -m pytest tests/test_book.py -v`: 53 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 012-vdlc-qc-piece-1-story-named --phase 3`: exit 0.
- Manual check: rebuilt films 002 and 003 from `ly2xxx/yang_film_studio` (`vdlc/<film>` branches) with this engine and rendered page 1 with pymupdf: the wrapped title, logline and draft line no longer overlap; files are `the-field-snail.pdf` and `how-the-f-ck-has-the-banking-job-changed.pdf`; no layout warnings.

Deviations:
- `draw_checked` takes a `max_width` argument (default `text_width`) so the gloss keeps its current `text_width - 12`, as the plan's "preserve the current arguments" requires; the plan's helper fixed `max_width=text_width`.
- `_draw_text` is called with `font_size` as a keyword, and `_record_draw_text` records `leading` and `returned` from that call.
- Extra tests: `test_one_line_title_page_positions` (title, logline, draft at `height - 120`, `- 158`, `- 185`, as the design states) and `test_short_panel_has_no_layout_warning`.

## Phase 4: Workflow and README follow the manifest PDF

Status: done. Files changed: `.github/workflows/vdlc-github-book.yml`, `README.md`, `tests/test_workflow.py`, `tests/test_readme.py`.

The PR job uploads `films/<film>/book/*.pdf` as `book-pdf`, and its body names the file from `book.json`'s `pdf` (`BOOK_JSON`, `BOOK_PDF` read with a one-line Python before `PR_BODY`). README `## Outputs` lists `films/<film>/book/<story-name>.pdf`; the README and workflow tests follow.

Commands:
- `python -m pytest tests/test_workflow.py tests/test_readme.py -v`: 55 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 012-vdlc-qc-piece-1-story-named --phase 4 --full`: exit 0 (every phase's Verify passed; full suite 312 passed).
- Manual check: ran the `BOOK_JSON`/`BOOK_PDF` lines against film 003's rebuilt `book.json`: they print `films/003-banking-job/book/how-the-f-ck-has-the-banking-job-changed.pdf`, which exists.

Deviations:
- README's opening paragraph also said the book is `book.pdf`; it now says `<story-name>.pdf` (one phrase), since the plan's "do not rewrite other sections" would leave it wrong.
- `test_readme.py` also asserts the old `films/<film>/book/book.pdf` bullet is gone; the body test is the new `test_final_pr_body_uses_manifest_pdf` (it also checks `BOOK_PDF` is set before `PR_BODY`); `test_final_pr_title_and_body_for_sketch_backend` needed no change.
