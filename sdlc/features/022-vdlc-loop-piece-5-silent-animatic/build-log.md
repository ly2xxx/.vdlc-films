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

## Phase 2: Render and CLI

Files changed: `vdlc/animatic.py`, `vdlc/__main__.py`, `tests/test_animatic.py`.

Verify: `python -m pytest tests/test_animatic.py -v`: 26 passed (with ffmpeg 6.1.1 present, so both real renders ran). `sdlc_stage.py verify --phase 2` exit 0. Full suite: 585 passed. A CLI run on a sample film rendered 960×720 with the narration burned in.

Deviations:
- The slug comes from `book/script.json`'s title (`_read_script`, as the book stage names its PDF), else the folder name; not from the canvas through `load_film`. The animatic is named like the book.
- `shots.json` is checked with `validate_shots` against its own panel ids; an unreadable or invalid plan raises the new `AnimaticInputError(ValueError)`, added to the CLI's input-error tuple (exit 2), instead of a traceback.
- File frames are passed to ffmpeg by full path, because ffmpeg runs inside the temporary folder.
- A failing ffmpeg (`CalledProcessError` or `OSError`) is `fail animatic "ffmpeg failed: …"`, exit 1, and leaves any earlier MP4 in place.
- An empty plan is `warn animatic "no shots; nothing to render"` (nothing for concat to join). An existing MP4 without `--force` reports `<file> exists, <n> shots, <t> s`.
- The real-render test uses three 2-second shots (an illustration, a JPEG, a white frame; zoom-in, pan-left, zoom-out), because the shot plan allows 2–8 seconds a shot; it checks 960×720 and 6.0 s. A second real test renders every move.
- The `main` branch reuses the existing exception handling rather than a branch of its own.
