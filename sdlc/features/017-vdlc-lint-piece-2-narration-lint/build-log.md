# Build log: 017-vdlc-lint-piece-2-narration-lint

## Phase 1: Planning-note lint

Status: built. Files changed: `vdlc/lint.py`, `tests/test_lint.py`.

`vdlc/lint.py` gains `PLANNING_PHRASES` and `planning_notes(narration)`, which returns the phrases found (whole words, case-insensitive, in tuple order) and then `"quotation marks"` if the text has `"`, `“`, `”`, `「` or `」`. The blocklist functions are unchanged. Tests as the plan lists them; `tests/test_lint.py` now imports `pytest` for the parametrized tests.

Commands and results:
- `python -m pytest tests/test_lint.py -v`: 28 passed.
- `sdlc_stage.py verify … --phase 1`: Result PASSED, scope: 2 files, all inside the targets.

Deviations: none.

## Phase 2: Story action and scene prompt

Status: built. Files changed: `vdlc/script.py`, `tests/test_script.py`.

`story_action(action)` removes `[guess: …]` markers (with the space before them) and any `Card ids for this scene` list line. `scene_prompt` uses it for the Action and ends with the narration rule sentence, held in a module constant `NARRATION_RULE`. Tests as the plan lists them.

Commands and results:
- `python -m pytest tests/test_script.py -v`: 72 passed.
- `sdlc_stage.py verify … --phase 2`: Result PASSED, scope: 2 files, all inside the targets.

Deviations:
- One existing assertion changed. `test_script_film_writes_valid_outputs_from_fake_replies` checked `film.scenes[0].action in first_prompt`, but the fixture's scene 1 Action has a `[guess: …]` marker, which the design now strips from the prompt. It now checks `story_action(film.scenes[0].action) in first_prompt`. The design's rule that existing tests stay unchanged conflicts with its own Piece 2 behaviour here; this is the smallest change that keeps the test's intent.
- `test_scene_prompt_uses_story_action_for_s3_atrium` takes the s3-atrium Action from the loaded fixture film (scene `3`) rather than a copied string, and first asserts it has a `[guess:` marker.
