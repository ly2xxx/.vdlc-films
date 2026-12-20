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
