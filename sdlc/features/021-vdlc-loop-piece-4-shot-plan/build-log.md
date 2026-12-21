# Build log: 021-vdlc-loop-piece-4-shot-plan

## Phase 1: Shot rules, prompt, validation, defaults

Files changed: `vdlc/shots.py`, `tests/test_shots.py`.

Verify: `python -m pytest tests/test_shots.py -v`: 29 passed. `sdlc_stage.py verify --phase 1` exit 0.

Deviations:
- `ShotsValidationError` subclasses `ValueError`, like `ScriptValidationError` in `vdlc/script.py`, not bare `Exception`.
- Each validation error names what is wrong (count, panel, seconds or move), so the retry prompt and the `warn shots` row can say why.
- The prompt adds a hint on choosing seconds; the required lines are as planned.
- Extra tests: a missing shot key, a non-object reply, `None` and `4.0` seconds, more bad moves, the 8-second cap, and that the default plan passes validation.
