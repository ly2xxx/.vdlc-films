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

## Phase 3: vision scoring, redraws, checks, and report exit

Status: passed. Files changed: vdlc/pictures.py, tests/test_pictures.py.

Every panel picture is now scored by the vision model against its reference sheets (`face`, `prop`, `style`, `story`, `issues`); a panel passes when all four scores are at least 7, otherwise it is redrawn with the issues appended, up to three evaluations. `book/checks.json` stores each panel's scores, issues, attempts and result, the report has a row per panel, and any failed panel makes the command exit 1.

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 005-vdlc-book-piece-5-scene-pictures --phase 3` → Result: PASSED (14 passed).

Deviations:
- `VISION_PROMPT` tells the model to score 10 for face or prop when the panel has no character or prop, so empty panels are not failed for nothing to compare.
- A vision reply that cannot be parsed (or a `chat` exception) already counts as a failed attempt in this phase; phase 4 adds the same for `generate`.

## Phase 4: limits, model failures, blocklist, and edge cases

Status: passed. Files changed: vdlc/pictures.py, tests/test_pictures.py.

The run now stops drawing before it would exceed `VDLC_MAX_IMAGES` (default 40; a bad value exits 2), treats a `generate` exception like a failed vision check, and lints every image prompt and the vision prompt against the IP blocklist before any model call. A redraw prompt that picks up a blocked term from the vision issues fails that panel and records the rest as not run; `book/checks.json` and the report are written in every case.

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 005-vdlc-book-piece-5-scene-pictures --phase 4 --full` → Result: PASSED (whole suite 149 passed; Verify blocks of phases 1-4 passed).

Deviations:
- Added `test_blocked_term_in_redraw_issues_stops_remaining_panels` for the dynamic blocklist branch the plan's Risks asked a reviewer to check by reading.
- `_max_images` maps a non-integer value to the same error as a negative one, so both give one message.
