# Build log: 016-vdlc-lint-piece-1-layout-check

## Phase 1: Pure layout module

Status: built. Files changed: `vdlc/layout.py` (new), `tests/test_layout.py` (new).

`vdlc/layout.py` defines `Box`, `TOLERANCE = 0.01`, `text_line_box` (box from the font's ascent and descent) and `layout_problems`, which compares each box with every later one and reports text/text, text/picture, text/illustration and caption-border collisions once each, in first-detection order. The 12 tests are the ones the plan lists.

Commands and results:
- `python -m pytest tests/test_layout.py -v`: 12 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 016-vdlc-lint-piece-1-layout-check --phase 1`: Result PASSED, scope: 2 files, all inside the targets.

Deviations: none. The tolerance test builds its exact-0.01 edges as `10 - 0.01` and asserts the computed intersection is at most 0.01, because decimal values like 9.99 aren't exact in floating point.
