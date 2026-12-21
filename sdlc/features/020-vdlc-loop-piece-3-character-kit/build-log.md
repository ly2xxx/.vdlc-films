# Build log: 020-vdlc-loop-piece-3-character-kit

## Phase 1: Kit validator

Status: built. Files changed: `vdlc/kit.py`, `tests/test_kit.py`. `requirements.txt` unchanged: `svglib>=2.6.0` is already listed.

`kit_path(root, card_id)`, `KIT_MAX_BYTES`, `ALLOWED_TAGS` and `svg_problems(path)`: "larger than 200 KB", "entities are not allowed", "not readable SVG" (missing file, parse error, root not `svg`, `svg2rlg` raising, None or no size), `element <tag> not allowed` sorted once, "links are not allowed" once. `vdlc/kit.py` imports nothing from `vdlc/book.py`.

Commands and results:
- `sdlc_stage.py verify … --phase 1`: Result PASSED, 20 passed, scope: 2 files, all inside the targets.

Deviations:
- A file with `<!DOCTYPE` or `<!ENTITY` is not parsed at all: after "entities are not allowed" (and the size problem, if any) `svg_problems` returns. Parsing a document that declares entities risks entity expansion, and the kit is refused either way. So the plan's order test is split: `test_problem_order_no_duplicates` checks size, element and link problems in order without entities, and `test_entities_stop_before_parsing` checks entities stop the checks.
- Extra tests: a good kit has no problems, `svg2rlg` raising, `<text>` reported as not allowed.
