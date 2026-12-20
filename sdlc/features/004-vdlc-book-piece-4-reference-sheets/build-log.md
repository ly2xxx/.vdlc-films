# Build log: 004-vdlc-book-piece-4-reference-sheets

## Phase 1: Gemini image client

Status: passed. Files: vdlc/gemini.py, tests/test_gemini.py.

Added `vdlc/gemini.py` with `generate(prompt, refs, aspect, size, post_json=None) -> bytes`. It posts the documented interactions body (a text block plus one JPEG block per reference) with `x-goog-api-key`, and returns the last image block in `steps[*].content`. It raises `ValueError` when there is none.

- `sdlc_stage.py verify --feature 004-vdlc-book-piece-4-reference-sheets --phase 1` → passed (`python -m pytest tests/test_gemini.py -v`: 3 passed).

Deviations: none. The response shape follows the Gemini docs as recorded in the design's Facts. A live Gemini call is not covered here; it runs in piece 7's workflow once `GEMINI_API_KEY` is set.

## Phase 2: Refs selection, prompts and preflight

Status: passed. Files: vdlc/refs.py, tests/test_refs.py.

Added `vdlc/refs.py` with script reading, card selection (characters first, in first-seen order), style lookup per scene, prop form parsing from the `| Form |` table, the character, prop and vision prompts, the front-matter key-line finder (which keeps the trailing comment), and `build_plan`. `build_plan` lints every prompt and writes nothing.

- `sdlc_stage.py verify --feature 004-vdlc-book-piece-4-reference-sheets --phase 2` → passed (`python -m pytest tests/test_refs.py -v`: 10 passed).
- On the real vault, `prop_forms(bag-chevron)` gives `['Computer bag', 'Sports bag']`, and `dad-v2`'s `face_refs` line splits into value `[]` plus its `# TODO` comment.

Deviations: none.

## Phase 3: Generate, vision-check, retry and record

Status: passed. Files changed: vdlc/refs.py, tests/test_refs.py.

Added `refs_film`, which generates each planned reference sheet with Gemini, checks it with the Ollama vision model, retries up to 3 times, saves the passing sheet as a 1536x1024 JPEG under cards/refs/ and writes its path into the card's front-matter line (keeping any trailing comment). Blocked terms and failed vision checks become fail rows in the report.

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 004-vdlc-book-piece-4-reference-sheets --phase 3` → Result: PASSED (20 passed).

Deviations:
- The report note on a retried pass reads "generated after N redraw(s)" so a reviewer can see how often the vision check rejected a draw; the plan only said "generated".

## Phase 4: CLI dispatch, summary and integration

Status: passed. Files changed: vdlc/__main__.py, tests/test_refs_cli.py.

Added the `refs` command (`python -m vdlc refs films/<film> [--force]`) that runs `refs_film` and appends its report to the job summary; `RefsInputError` now joins the bad-input errors that exit 2. New CLI tests cover the parser, a passing run (exit 0, sheet saved, summary written), a missing script (exit 2, nothing written) and a vision failure (exit 1, no sheet).

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 004-vdlc-book-piece-4-reference-sheets --phase 4 --full` → Result: PASSED (whole suite 126 passed; Verify blocks of phases 1-4 passed).

Deviations: none.
