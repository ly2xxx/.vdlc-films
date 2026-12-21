<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-loop.md#rules-for-every-piece,docs/vdlc-loop.md#facts-the-plan-must-not-guess,docs/vdlc-loop.md#done,docs/vdlc-loop.md#piece-4@4b63116 -->
## Summary

Add a shot-planning stage in `vdlc/shots.py` and a `shots` CLI subcommand so each film gets a committed `book/shots.json` with one whole-second duration and one approved camera move per script panel. Ollama supplies the plan when its reply is valid; otherwise a deterministic default keeps the workflow moving, with the same report and exit behavior as the other stages.

## Behaviour

1. Given a script with panels and no existing `book/shots.json`, when `shots_film` or the `shots` CLI runs and Ollama returns a valid reply, then it writes `book/shots.json` with top-level keys exactly `film`, `source`, `seconds`, `shots`, with `source` set to `"ollama"`, one shot object per panel in script order with exact keys `panel`, `seconds`, `move`, every `seconds` an integer 2–8, every `move` in `MOVES`, and `seconds` equal to the sum of the shot seconds.
2. Given a valid Ollama plan is written, when the report is emitted, then it has an `ok shots "<n> shots, <t> s"` row where `<n>` is the panel count and `<t>` is the summed seconds.
3. Given an existing readable `book/shots.json` whose shot panel IDs match the script panel IDs in order, when `shots_film` runs with `force=False`, then `chat` is not called, the file is not rewritten, and the report has an `ok shots "exists"` row.
4. Given an existing `book/shots.json`, when `shots_film` runs with `force=True`, then the existing file is ignored and a new plan is written from Ollama if valid or from the default otherwise.
5. Given an existing `book/shots.json` whose shot panel IDs differ from the script panel IDs, when `shots_film` runs with `force=False`, then the existing file is not reused and a new plan is written.
6. Given an existing `book/shots.json` is unreadable or has no shot panel list, when `shots_film` runs with `force=False`, then it is treated as changed and replanned; if replanning fails, the default plan is written.
7. Given the first `chat` reply is invalid and the second is valid, when `shots_film` runs, then `chat` is called exactly twice, the second reply is written with `source` `"ollama"`, and the report has an `ok shots ...` row, not a `warn` row.
8. Given both the first and second `chat` replies are invalid, when `shots_film` runs, then it writes the default plan with `source` `"default"` and the report has a `warn shots "<reason>; default plan"` row.
9. Given `chat` raises `OSError` or `ValueError`, when `shots_film` runs, then it does not retry and writes the default plan with `source` `"default"` and a `warn shots "<reason>; default plan"` row.
10. Given `default_shots(script)` is called, when each panel has narration, then it returns one shot per panel in script order with `move` `"hold"` and `seconds = min(8, max(3, round(len(narration.split()) / 3)))`.
11. Given a panel has empty or missing narration, when `default_shots(script)` is called, then that shot has `seconds` 3 and `move` `"hold"`.
12. Given `validate_shots(reply, panel_ids)` receives a reply with a top-level key other than `shots`, a shot key other than `panel`, `seconds`, or `move`, a missing or duplicated panel, or a panel order different from `panel_ids`, when called, then it raises `ShotsValidationError`.
13. Given `validate_shots(reply, panel_ids)` receives a shot whose `seconds` is not an integer, is a boolean, or is outside 2–8, when called, then it raises `ShotsValidationError`.
14. Given `validate_shots(reply, panel_ids)` receives a shot whose `move` is not one of `MOVES`, when called, then it raises `ShotsValidationError`.
15. Given a script has zero panels, when `shots_film` runs, then it writes `book/shots.json` with `seconds` 0, `source` `"default"`, `shots` `[]`, and does not call `chat`; the report has `ok shots "0 shots, 0 s"`.
16. Given the film folder, scenes folder, or `book/script.json` is missing, when the `shots` CLI runs, then it emits a fail `input` row, exits 2, and writes no `book/shots.json`.
17. Given a valid film and a run that writes or reuses `book/shots.json` with no fail rows, when the `shots` CLI runs, then it exits 0 even when the default plan produced a `warn` row.
18. Given `shots_prompt(script)` is called, when the script has panels, then the returned prompt contains each panel’s id, narration, shot and dialogue count and asks for the exact shape `{"shots": [{"panel", "seconds", "move"}]}` with seconds 2–8 and moves from `MOVES`.
19. Given the README `## Outputs` section is read, when `tests/test_readme.py` checks it, then it contains a bullet with `films/<film>/book/shots.json` and the README `##` headings are unchanged.
20. Given the test suite is run without network, secrets or manual steps, when it completes, then `tests/test_shots.py` covers the behaviours above and all existing tests still pass.

## Interfaces

### `vdlc/shots.py` (new)

```python
MOVES = ("hold", "zoom-in", "zoom-out", "pan-left", "pan-right")

class ShotsValidationError(Exception): ...

def shots_prompt(script: dict) -> str: ...
def validate_shots(reply: dict, panel_ids: list[str]) -> None: ...
def default_shots(script: dict) -> list[dict]: ...
def shots_film(
    film_path: str | Path,
    force: bool = False,
    post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
) -> tuple[Report, bool]: ...
```

- `shots_prompt` returns a prompt string. The `script` argument is the loaded script object; its panel fields are the existing script fields used by this stage.
- `validate_shots` raises `ShotsValidationError` on invalid output and returns `None` on success. See Open questions for the return-type assumption.
- `default_shots` returns shot objects shaped exactly `{"panel": str, "seconds": int, "move": "hold"}` in script order.
- `shots_film` returns the `Report` and clean flag like other stage runners, and writes `films/<film>/book/shots.json`.

### `vdlc/__main__.py`

- Import `shots_film` from `vdlc.shots`.
- In `build_parser()`, add subcommand `shots` with positional `film` and flag `--force` using `action="store_true"`.
- In `main()`, add `elif args.command == "shots": report, clean = shots_film(args.film, force=args.force)`.
- No new exception class is added to the CLI catch tuple; missing input remains `FileNotFoundError` -> exit 2.

### `README.md`

- In `## Outputs`, add one bullet containing `films/<film>/book/shots.json`.
- Do not add a new `##` heading.

### `tests/test_shots.py` (new)

- New pytest file covering the behaviours above; tests fake Ollama via `post_json` and require no network, secrets or manual steps.

### `tests/test_readme.py`

- Add an assertion for the `films/<film>/book/shots.json` phrase in the `## Outputs` section.

## Out of scope

- Rendering the animatic MP4, any video or audio, or executing camera moves.
- Changing script, pictures, book layout, QC, canvas, refs, or lint behavior beyond reading the script.
- Gemini, drawing SVG in the engine, or the vdlc-plugin skills.
- New README `##` headings or manifest fields outside the shot plan.

## Open questions

- The design does not state `validate_shots`’s success return value. Assumption: it returns `None` and signals invalid output only by raising `ShotsValidationError`.
- The design does not state the value of the `film` key in `book/shots.json`. Assumption: it is the film folder name, for example `001-walter-dad`.
- The design does not state the zero-panel case. Assumption: no `chat` call, `source` is `"default"`, `seconds` is 0, `shots` is `[]`, and the report is `ok shots "0 shots, 0 s"`.
- The design does not state how narration words are counted for the default formula. Assumption: `len(narration.split())`, with Python `round`.
- If `book/shots.json` cannot be read or has no shot panel list, assumption: treat it as changed and replan; if replanning fails, write the default plan.
- If narration changes but panel IDs stay the same, assumption: reuse the existing plan unless `--force` or the panel IDs change.
- The README key phrase is not named. Assumption: use `films/<film>/book/shots.json` in the Outputs bullet and in `tests/test_readme.py`.
