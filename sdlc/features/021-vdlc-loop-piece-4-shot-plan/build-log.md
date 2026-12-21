# Build log: 021-vdlc-loop-piece-4-shot-plan

## Phase 1: Shot rules, prompt, validation, defaults

Files changed: `vdlc/shots.py`, `tests/test_shots.py`.

Verify: `python -m pytest tests/test_shots.py -v`: 29 passed. `sdlc_stage.py verify --phase 1` exit 0.

Deviations:
- `ShotsValidationError` subclasses `ValueError`, like `ScriptValidationError` in `vdlc/script.py`, not bare `Exception`.
- Each validation error names what is wrong (count, panel, seconds or move), so the retry prompt and the `warn shots` row can say why.
- The prompt adds a hint on choosing seconds; the required lines are as planned.
- Extra tests: a missing shot key, a non-object reply, `None` and `4.0` seconds, more bad moves, the 8-second cap, and that the default plan passes validation.

## Phase 2: Film runner, reuse, retry, and default fallback

Files changed: `vdlc/shots.py`, `tests/test_shots.py`.

Verify: `python -m pytest tests/test_shots.py -v`: 48 passed. `sdlc_stage.py verify --phase 2` exit 0. Full suite: 551 passed.

Deviations:
- Rows go through `Report.add` (rows are `ReportRow` objects, not tuples), with the report titled `VDLC shots: <film>` like the other stages.
- The script is read with `vdlc.book._read_script` after the existence checks, so a malformed `script.json` is a `BookInputError`, which the CLI already turns into exit 2. A missing film, `scenes/` or `script.json` is a `FileNotFoundError` as planned.
- The retry adds the validation reason to the prompt (as `vdlc/answers.py` does), so Ollama knows what to fix.
- An `OSError` or `ValueError` from the second call also ends in the default plan (covered by `test_shots_film_defaults_when_retry_call_fails`).
- `shots.json` is written with `indent=2`, like `book.json`.
- The two `OSError`/`ValueError` tests are one parametrized test.

## Phase 3: Shots CLI subcommand

Files changed: `vdlc/__main__.py`, `tests/test_shots.py`.

Verify: `python -m pytest tests/test_shots.py -v`: 55 passed. `sdlc_stage.py verify --phase 3` exit 0. Full suite: 558 passed.

Deviations: the fake `chat` keeps the real signature (with `images=()`). Extra tests: the plan is reused without `--force` and replaced with it; a missing `script.json` and a malformed one exit 2 and write nothing.

## Phase 4: README Outputs bullet

Files changed: `README.md`, `tests/test_readme.py`.

Verify: `python -m pytest tests/test_readme.py -v`: 21 passed. `sdlc_stage.py verify --phase 4 --full` exit 0. Full suite: 559 passed.

Deviations: the bullet also names the five moves, the `shots` command, the retry, the default plan, reuse and `--force`, and `source`; the test also checks the command is named. No new heading.
