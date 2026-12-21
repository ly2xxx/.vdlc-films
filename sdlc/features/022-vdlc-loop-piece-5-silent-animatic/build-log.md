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

## Phase 3: Workflow job and PR body

Files changed: `.github/workflows/vdlc-github-book.yml`, `tests/test_workflow.py`.

Verify: `python -m pytest tests/test_workflow.py -v`: 69 passed. `sdlc_stage.py verify --phase 3` exit 0. Full suite: 591 passed.

Deviations:
- `pip install` and `sudo apt-get update` / `sudo apt-get install -y ffmpeg` share the "Install dependencies" step; `shots` and `animatic` are steps of their own with `PYTHONPATH` set, as in the other stage jobs.
- The upload uses `if-no-files-found: error`. The commit step runs when `shots` succeeded (`!cancelled() && steps.shots.outcome == 'success'`), so the shot plan is kept even when the render fails; it adds `films/$FILM` only (the MP4 is ignored by `.gitignore`).
- The pull-request step reads `needs.animatic.result` through an `ANIMATIC` env variable, and the animatic line is its own paragraph after the book line.
- `test_gates_never_resume_after_a_failed_stage_or_gate` now leaves out a failing `animatic`: by design the animatic never blocks the pull request, which `test_failed_animatic_does_not_skip_pull_request` checks instead. `EXPECTED_NAMES`, `test_final_job_opens_pr_and_uploads_artifact` and `test_pull_request_job_follows_qc` name job 8 and its new needs.
- The workflow's header comment names the new stage and says it never blocks the pull request.
- Extra tests: the animatic job's checkouts, and the body-building shell run in bash with `ANIMATIC` = success, failure and skipped.

## Phase 4: README stage and output bullet

Files changed: `README.md`, `tests/test_readme.py`.

Verify: `python -m pytest tests/test_readme.py -v`: 24 passed. `sdlc_stage.py verify --phase 4 --full` exit 0. Full suite: 594 passed.

Deviations:
- Quality control is a sentence in `## What it does`, not a bullet, so jobs 7 and 8 are two bullets after it; job 8's bullet says the body names the `animatic` artifact. The Quality control section names both jobs.
- The Outputs bullet uses the full `films/<film>/book/<story-name>-animatic.mp4` path, like the other bullets.
- The local command list in `## Run it` now names `questions`, `answers`, `shots` and `animatic`, which take `--force`, and that `animatic` needs ffmpeg and `book/shots.json` (new test `test_local_commands_list_shots_and_animatic`).
- `test_stage_display_names` also checks jobs 6, 7 and 8 (each against the workflow); `test_outputs_lists_committed_and_excluded` needed no change.
