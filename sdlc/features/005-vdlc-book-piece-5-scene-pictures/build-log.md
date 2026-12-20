# Build log: 005-vdlc-book-piece-5-scene-pictures

## Phase 1: CLI, script loading, and JPEG writing

Status: passed. Files changed: vdlc/pictures.py, vdlc/__main__.py, tests/test_pictures.py.

Added `vdlc/pictures.py` with script panel loading, atomic RGB JPEG and `checks.json` writing, and a first `pictures_film` that draws each missing panel (or every panel with `--force`, or the one named by `--panel`). The CLI gains `pictures` with `--force` and `--panel`; `PicturesInputError` exits 2.

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 005-vdlc-book-piece-5-scene-pictures --phase 1` → Result: PASSED (4 passed).

Deviations:
- Tests use small recording fakes (`FakeGenerate`, `FakeChat`) with a `call_count` property instead of `unittest.mock`, so later phases can check prompts and refs per call.
- `_read_panels` also requires each panel's `id` and `shot` to be text, so a malformed script exits 2 rather than failing later.

## Phase 2: prompts, references, and input validation

Status: passed. Files changed: vdlc/pictures.py, tests/test_pictures.py.

Each panel now gets a `PanelContext` built before any model call: its characters, props (with the matching Form row), style card, layer, negative terms and the sheet paths from the cards' `face_refs` / `refs`. The image prompt joins the labelled blocks, the aspect comes from the style card, and refs are the sheets plus the previous picture in the same scene; unknown cards, a missing style, or a card without a usable sheet exit 2.

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 005-vdlc-book-piece-5-scene-pictures --phase 2` → Result: PASSED (8 passed).

Deviations:
- `refs.prop_forms` returns form names (`Computer bag`), not table rows, as the plan's open question allowed for. `_prop_row` checks the form is one of `prop_forms(card)` and returns the full `| Form | Where | Description |` row from the card file, so the prompt carries the form's description.
- The reference-image test compares resolved paths, because `film.path` is relative to the working directory.
