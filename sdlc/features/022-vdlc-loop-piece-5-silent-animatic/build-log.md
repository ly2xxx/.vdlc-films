# Build log: 022-vdlc-loop-piece-5-silent-animatic

## Phase 1: Pure animatic helpers

Files changed: `vdlc/animatic.py`, `tests/test_animatic.py`.

Verify: `python -m pytest tests/test_animatic.py -v`: 10 passed. `sdlc_stage.py verify --phase 1` exit 0.

Deviations (the code and a local ffmpeg 6.1.1 run disagree with the plan):
- Illustrations live at `book/illustrations/<panel>.svg` (`vdlc.book._illustration_target`), not `book/pictures/<panel>.svg`; pictures are JPEG only (`_picture_target`), so there is no PNG step. `_frame_for_panel` uses those helpers.
- The moves are the shot plan's `MOVES`: `pan-left` and `pan-right` (x moving right to left and left to right), not one `pan`. An unknown move holds.
- `n` is put into the expressions as a number (`on/48`): zoompan has no `n` variable.
- The zoompan options are named and quoted (`zoompan=z='min(1+0.15*on/48,1.15)':x='…':y='…'`): an unquoted comma inside `min(…,…)` ends the filter. Tried locally with a JPEG and the white source: 960×720, 48 frames, 2.0 s. The filter is built by a small `segment_filter` helper.
- `srt` strips the narration, and gives an empty string for no shots. Extra tests: an unreadable illustration, every move distinct, `_timestamp`, the empty and unknown-panel SRT cases.
