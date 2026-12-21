# Build log: 020-vdlc-loop-piece-3-character-kit

## Phase 1: Kit validator

Status: built. Files changed: `vdlc/kit.py`, `tests/test_kit.py`. `requirements.txt` unchanged: `svglib>=2.6.0` is already listed.

`kit_path(root, card_id)`, `KIT_MAX_BYTES`, `ALLOWED_TAGS` and `svg_problems(path)`: "larger than 200 KB", "entities are not allowed", "not readable SVG" (missing file, parse error, root not `svg`, `svg2rlg` raising, None or no size), `element <tag> not allowed` sorted once, "links are not allowed" once. `vdlc/kit.py` imports nothing from `vdlc/book.py`.

Commands and results:
- `sdlc_stage.py verify … --phase 1`: Result PASSED, 20 passed, scope: 2 files, all inside the targets.

Deviations:
- A file with `<!DOCTYPE` or `<!ENTITY` is not parsed at all: after "entities are not allowed" (and the size problem, if any) `svg_problems` returns. Parsing a document that declares entities risks entity expansion, and the kit is refused either way. So the plan's order test is split: `test_problem_order_no_duplicates` checks size, element and link problems in order without entities, and `test_entities_stop_before_parsing` checks entities stop the checks.
- Extra tests: a good kit has no problems, `svg2rlg` raising, `<text>` reported as not allowed.

## Phase 2: Cast manifest and report rows

Status: built. Files changed: `vdlc/book.py`, `tests/test_book.py`.

`_cast_entries(film_path, script)` lists the script's characters then props (`selected_ids`) with `cards/kit/<id>.svg` or None; `_cast_rows` adds `ok cast "<k> of <n> cards have a kit"` (plus `; missing: …`) and one `warn card <id> kit` row per problem. `book_film` puts the list in `manifest["cast"]` before writing the PDF. No cast page yet.

Commands and results:
- `sdlc_stage.py verify … --phase 2`: Result PASSED, scope: 2 files, all inside the targets.
- `python -m pytest -q tests/test_book.py`: all passed.

Deviations:
- `test_manifest_shape_and_repo_relative_paths` pins the manifest's exact keys; `cast` is added to its set, as the plan allows. The design's Piece 3 section didn't name that test, but the new manifest key can't be added otherwise.
- The tests read `row.note` (the `ReportRow` field) where the plan wrote `.detail`.
- Extra test `test_cast_manifest_from_script_cards`: the cast comes from the script's real `characters` and `props`, not only the stubbed `selected_ids`.

## Phase 3: Cast pages, page shift, and layout warning

Files changed: `vdlc/book.py`, `tests/test_book.py`.

Verify: `python -m pytest tests/test_book.py -v -k 'cast_page'`: 8 passed. `sdlc_stage.py verify --phase 3` exit 0. Full suite: 502 passed.

Deviations:
- `finish_page` is a closure inside `_write_pdf`, so it cannot be monkeypatched. `test_cast_page_layout_problem_uses_cast_item` patches `vdlc.book.layout_problems` instead: it sees the Cast page's boxes (the kit as a `picture` box, each name as a `text` box) and its problem comes back as `cast page layout`, not `panel cast layout`.
- The page numbers live in the `page` key that `_build_pages` writes (there is no `number` key). The shift is done in `book_film` after `manifest["cast"]` is set, not in `_write_pdf`, because tests replace `_write_pdf` with a stub.
- Names come from the front matter of `cards/**/*.md` (`_card_names`), not from `load_film`: tests call `_write_pdf` on films that `load_film` cannot load. A card with no name is labelled by its id.
- The kit is loaded with the existing `_load_illustration` (svg2rlg with errors caught) rather than a bare `svg2rlg`; the heading goes through `draw_checked` so it gets a layout box. The overflow and problem rows share one `_layout_item` helper.
- Extra tests: the id fallback label, and seven kits making two Cast pages.

## Phase 4: README Character kit paragraph

Files changed: `README.md`, `tests/test_readme.py`.

Verify: `python -m pytest tests/test_readme.py -v -k character_kit`: 1 passed. `sdlc_stage.py verify --phase 4 --full` exit 0. Full suite: 503 passed.

Deviations: the paragraph also lists the allowed SVG elements, the 200 KB limit, six kits to a page and the page-number shift, so a reader can draw a kit that passes. No other change.
