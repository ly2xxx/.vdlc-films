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

## Phase 3: Script retries and narration warn rows

Status: built. Files changed: `vdlc/script.py`, `tests/test_script.py`.

After a scene's panels validate, `script_film` checks each narration with `planning_notes`. While any panel is flagged, it asks again with `prompt + "\nRewrite the narration; these panels contain planning notes: " + detail`, at most twice (`MAX_REWRITES = 2`). A retry that fails validation ends the retries and keeps the last valid panels, with no `fail` row. Each panel still flagged gets one `warn` row: `panel <id> narration` / `planning note: …`. The script is written as before.

Commands and results:
- `sdlc_stage.py verify … --phase 3`: Result PASSED, 75 passed, scope: 2 files, all inside the targets.

Deviations:
- `_flagged` is a module-level helper rather than one nested in `script_film`, and the limit of 2 is the constant `MAX_REWRITES`. Behaviour is as the plan gives it.
- The plan's first test checks the request body's `prompt`. The fake sender records the Ollama chat body, where the prompt is `body["messages"][0]["content"]`, so the test reads it there. Same check, right field.

## Phase 4: Book narration warn rows and README

Status: built. Files changed: `vdlc/book.py`, `README.md`, `tests/test_book.py`, `tests/test_readme.py`.

`book_film` checks every script panel's narration with `planning_notes` and adds a `panel <id> narration` / `planning note: …` warn row for each flagged panel, after the overflow and layout rows and before the backend row. The PDF and manifest are still written. README's Quality control section has the **Narration planning notes** paragraph.

Commands and results:
- `sdlc_stage.py verify … --phase 4 --full`: Result PASSED, 403 passed, scope: 4 files, all inside the targets.

Deviations:
- The plan says to add `planning_notes` to "the existing `vdlc.lint` import", but `vdlc/book.py` had no such import. Added `from vdlc.lint import planning_notes`.
- The two book tests share a small `_flagged_book(film)` helper for the setup the plan gives both of them. The first test also checks that clean p2 gets no narration row, as the plan's change notes require.
