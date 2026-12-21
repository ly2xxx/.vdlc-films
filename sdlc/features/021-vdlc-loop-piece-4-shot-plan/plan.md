<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-loop.md#rules-for-every-piece,docs/vdlc-loop.md#facts-the-plan-must-not-guess,docs/vdlc-loop.md#done,docs/vdlc-loop.md#piece-4@bb1fcfa -->
## Approach
Add one new module, `vdlc/shots.py`, that implements only the shot-planning rules, then wire its runner into the existing CLI and document the new committed output. The plan keeps the pure rules and the film runner in separate review phases, then adds CLI and README coverage, so every phase is independently testable and leaves the repository working.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `vdlc/shots.py` provides the approved shot-planning behavior: the five moves, 2–8 whole seconds, prompt, validation, default plan, and film runner. | 1, 2, 7–15, 18 | 1–3 |
| `python -m vdlc shots films/<film> [--force]` writes or reuses `book/shots.json` with `film`, `source`, total `seconds`, and `shots` in script order; an existing file is reused unless forced or the panel IDs changed. | 1–6, 15–17 | 2–3 |
| A valid Ollama reply gives every panel exactly once in script order with the exact keys, whole seconds 2–8, and an allowed move; invalid output gets one retry. | 1, 7, 12–14 | 1–2 |
| If the reply is still invalid or `chat` raises `OSError`/`ValueError`, the default plan is written and the report has a `warn shots "<reason>; default plan"` row; the default uses `seconds = min(8, max(3, round(words / 3)))` from narration and move `hold`, and a successful plan reports `ok shots "<n> shots, <t> s"`. | 2, 8–11 | 1–2 |
| README Outputs has a bullet for `films/<film>/book/shots.json`, and `tests/test_shots.py` covers this piece. | 19, 20 | 1–4 |
| The existing tests still pass. | 20 | 1–4 (final whole suite) |

## Phase 1: Shot rules, prompt, validation, defaults
<!-- phase: 1 -->
<!-- targets: vdlc/shots.py, tests/test_shots.py -->
<!-- frozen: vdlc/__main__.py, README.md, tests/test_readme.py, tests/test_script.py, tests/test_book.py, tests/test_workflow.py, tests/conftest.py -->

**Goal:** The pure shot-planning rules exist and prove the five moves, exact validation, prompt text, and deterministic default durations without touching the CLI.

**Changes:**
- `vdlc/shots.py`: create the module with:
  - `MOVES = ("hold", "zoom-in", "zoom-out", "pan-left", "pan-right")`.
  - `class ShotsValidationError(Exception): ...`.
  - `def _script_panels(script: dict) -> list[dict]`: return panels in script order by iterating `script.get("scenes", [])`, then each scene’s `scene.get("panels", [])`; include only `dict` panels.
  - `def _panel_id(panel: dict) -> str`: return `str(panel.get("id", ""))`.
  - `def shots_prompt(script: dict) -> str`: join these exact lines with `"\n"`: a planning instruction; `Reply with JSON exactly: {"shots": [{"panel", "seconds", "move"}]}`; `Use every panel exactly once, in script order.`; `seconds must be a whole number from 2 to 8.`; `move must be one of: hold, zoom-in, zoom-out, pan-left, pan-right.`; then one line per panel formatted as `- panel <id>: narration=<repr>; shot=<repr>; dialogue=<len(panel.get("dialogue") or [])>`. End with a trailing newline.
  - `def validate_shots(reply: dict, panel_ids: list[str]) -> None`: raise `ShotsValidationError` unless `reply` is a dict whose only key is `"shots"`; `reply["shots"]` is a list with exactly `len(panel_ids)` entries; each entry is a dict whose keys are exactly `{"panel", "seconds", "move"}`; `shot["panel"] == panel_ids[index]`; `type(shot["seconds"]) is int` and `2 <= shot["seconds"] <= 8`; `shot["move"] in MOVES`. Return `None` on success.
  - `def default_shots(script: dict) -> list[dict]`: for each panel in `_script_panels(script)`, return `{"panel": _panel_id(panel), "seconds": min(8, max(3, round(len(str(panel.get("narration") or "").split()) / 3))), "move": "hold"}` in script order.
- `tests/test_shots.py`: create pytest helpers `_film(vault) -> Path`, `_write_script(film, scenes, title="Test Film", logline="A logline.") -> None`, `_scene(*panels, scene="2A", layer="daydream") -> dict`, `_panel(panel_id, narration="Narration.", shot="wide", dialogue=None) -> dict`, and `_rows(report, item)` filtering `report.rows` on `row[1]`. Write the phase-1 tests listed below.

**Definition of done:**
- [ ] `tests/test_shots.py`, `test_moves_are_the_approved_five`: assert `MOVES == ("hold", "zoom-in", "zoom-out", "pan-left", "pan-right")`.
- [ ] `tests/test_shots.py`, `test_shots_prompt_lists_each_panel_and_required_shape`: build a two-panel script; assert the prompt contains both panel ids, each narration, each shot, each dialogue count, the literal `{"shots": [{"panel", "seconds", "move"}]}`, `seconds must be a whole number from 2 to 8`, and every value in `MOVES`.
- [ ] `tests/test_shots.py`, `test_validate_shots_accepts_exact_panel_order`: call `validate_shots({"shots": [{"panel": "p1", "seconds": 2, "move": "hold"}, {"panel": "p2", "seconds": 8, "move": "pan-right"}]}, ["p1", "p2"])`; assert it returns `None`.
- [ ] `tests/test_shots.py`, `test_validate_shots_rejects_bad_reply`: parametrize extra top-level key, extra shot key, missing panel, duplicate panel, wrong order, wrong count, and non-list `"shots"`; each raises `ShotsValidationError`.
- [ ] `tests/test_shots.py`, `test_validate_shots_rejects_bad_seconds`: parametrize `True`, `1`, `9`, `2.5`, and `"2"`; each raises `ShotsValidationError`.
- [ ] `tests/test_shots.py`, `test_validate_shots_rejects_bad_move`: use `"shake"`; assert `ShotsValidationError`.
- [ ] `tests/test_shots.py`, `test_default_shots_uses_narration_word_count`: panels with narration word counts 0, 3, 12, and 24 produce seconds `3, 3, 4, 8`, all with `move == "hold"`, in script order.
- [ ] `tests/test_shots.py`, `test_default_shots_empty_narration_is_three_seconds`: missing and empty narration both produce `{"panel": ..., "seconds": 3, "move": "hold"}`.

**Verify:**
```bash
python -m pytest tests/test_shots.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Film runner, reuse, retry, and default fallback
<!-- phase: 2 -->
<!-- targets: vdlc/shots.py, tests/test_shots.py -->
<!-- frozen: vdlc/__main__.py, README.md, tests/test_readme.py, tests/test_script.py, tests/test_book.py, tests/test_workflow.py, tests/conftest.py -->

**Goal:** `shots_film` reads a film, reuses a matching plan, asks Ollama once or twice, writes the committed JSON shape, and falls back deterministically with the required report rows.

**Changes:**
- `vdlc/shots.py`: add imports `json`, `Path`, `Callable`, `from vdlc.config import load_config`, `from vdlc.ollama import chat, post_json as ollama_post_json`, and `from vdlc.report import Report`.
- `vdlc/shots.py`: add these private helpers:
  - `def _read_existing(path: Path) -> object | None`: return `json.loads(path.read_text(encoding="utf-8"))`; catch `(OSError, ValueError)` and return `None`.
  - `def _existing_panel_ids(data: object) -> list[str] | None`: if `data` is not a dict, `data.get("shots")` is not a list, or any shot is not a dict with a string `"panel"`, return `None`; otherwise return the panel ids in file order.
  - `def _write_shots(path: Path, data: dict) -> None`: `path.parent.mkdir(parents=True, exist_ok=True)`; write `json.dumps(data, indent=1, ensure_ascii=False) + "\n"` with UTF-8.
  - `def _reason(exc: BaseException) -> str`: return `str(exc) or exc.__class__.__name__`.
- `vdlc/shots.py`: add `def shots_film(film_path: str | Path, force: bool = False, post_json: Callable[[str, dict[str, str], dict], dict] | None = None) -> tuple[Report, bool]:` exactly as follows:
  - `film_dir = Path(film_path)`; require `film_dir.is_dir()`, `(film_dir / "scenes").is_dir()`, and `(film_dir / "book/script.json").is_file()`; raise `FileNotFoundError` with a message naming the missing path otherwise.
  - Load `script = json.loads((film_dir / "book/script.json").read_text(encoding="utf-8"))`; compute `panels = _script_panels(script)` and `panel_ids = [_panel_id(panel) for panel in panels]`.
  - `shots_path = film_dir / "book/shots.json"`; create `report = Report()`.
  - If `force` is `False`, read the existing file with `_read_existing`; if `_existing_panel_ids(existing) == panel_ids`, append `report.rows.append(("ok", "shots", "exists"))`, return `(report, True)`, and do not call `chat`.
  - If `panels` is empty: set `source = "default"`, `shots = []`, append `report.rows.append(("ok", "shots", "0 shots, 0 s"))`, and skip `chat`.
  - Otherwise build `prompt = shots_prompt(script)`, choose `post = ollama_post_json if post_json is None else post_json`, and define an inner `ask()` that calls `chat(prompt, load_config().text_model, as_json=True, post_json=post)`.
  - Call `ask()` once and call `validate_shots(reply, panel_ids)`. If the first validation raises `ShotsValidationError`, call `ask()` a second time and validate again.
  - If the first `ask()` raises `OSError` or `ValueError`, do not retry: use the default. If the second `ask()` or second validation raises `(ShotsValidationError, OSError, ValueError)`, use the default.
  - On valid Ollama output set `source = "ollama"`, `shots = reply["shots"]`, and append `report.rows.append(("ok", "shots", f"{len(shots)} shots, {sum(shot['seconds'] for shot in shots)} s"))`.
  - On fallback set `source = "default"`, `shots = default_shots(script)`, and append `report.rows.append(("warn", "shots", f"{_reason(exc)}; default plan"))`. Do not add an `ok` row for fallback.
  - Compute `seconds = sum(shot["seconds"] for shot in shots) if shots else 0`; write `{"film": film_dir.name, "source": source, "seconds": seconds, "shots": shots}` with `_write_shots`; return `(report, True)`.
- `tests/test_shots.py`: add fake post helpers `_fake_post(replies, calls)` returning `{"message": {"content": json.dumps(replies.pop(0))}}`, `_raising_post(exc)`, and tests below.

**Definition of done:**
- [ ] `tests/test_shots.py`, `test_shots_film_writes_valid_ollama_plan`: fake one valid reply for panels `p1`, `p2`; assert the JSON top-level keys are exactly `{"film", "source", "seconds", "shots"}`, `film == "001-walter-dad"`, `source == "ollama"`, `seconds == sum(shot seconds)`, shot keys exactly `{"panel", "seconds", "move"}`, ids in script order, seconds integers 2–8, moves in `MOVES`, and `_rows(report, "shots") == [("ok", "shots", "2 shots, <t> s")]`.
- [ ] `tests/test_shots.py`, `test_shots_film_reuses_matching_existing_file`: write an existing `book/shots.json` whose shot panel ids match the script; pass a post that raises `AssertionError`; assert `shots_film` does not call it, the file bytes are unchanged, and the row is `("ok", "shots", "exists")`.
- [ ] `tests/test_shots.py`, `test_shots_film_force_replaces_existing_file`: existing matching file, `force=True`, fake valid reply; assert the file is rewritten and `source == "ollama"`.
- [ ] `tests/test_shots.py`, `test_shots_film_replans_when_panel_ids_change`: existing file has different panel ids; fake valid reply; assert the new plan is written with the script ids.
- [ ] `tests/test_shots.py`, `test_shots_film_replans_unreadable_or_missing_shot_list`: parametrize `"not json"`, `{"film": "x"}`, and `{"shots": "bad"}`; fake valid reply; assert replanning writes `source == "ollama"`.
- [ ] `tests/test_shots.py`, `test_shots_film_default_when_replanning_fails_after_bad_existing`: unreadable existing file and two invalid replies; assert default plan, `source == "default"`, warn row contains `; default plan`, and no `ok shots` row.
- [ ] `tests/test_shots.py`, `test_shots_film_retries_once_then_uses_valid_reply`: first reply invalid, second valid; assert `len(calls) == 2`, `source == "ollama"`, and an `ok` row but no `warn` row.
- [ ] `tests/test_shots.py`, `test_shots_film_writes_default_after_two_invalid_replies`: two invalid replies; assert `len(calls) == 2`, `source == "default"`, shots match `default_shots(script)`, and `_rows(report, "shots")[0][0] == "warn"` with `"; default plan"`.
- [ ] `tests/test_shots.py`, `test_shots_film_defaults_without_retry_on_oserror` and `test_shots_film_defaults_without_retry_on_valueerror`: post raises `OSError` / `ValueError`; assert one call, default plan, warn row, and exit-clean `True`.
- [ ] `tests/test_shots.py`, `test_shots_film_zero_panels_writes_empty_default_without_chat`: script with no panels; pass a post that raises `AssertionError`; assert `{"film": "001-walter-dad", "source": "default", "seconds": 0, "shots": []}` and row `("ok", "shots", "0 shots, 0 s")`.
- [ ] `tests/test_shots.py`, `test_shots_film_missing_film_scenes_or_script_raises_file_not_found`: parametrize missing film folder, missing `scenes/`, and missing `book/script.json`; assert `FileNotFoundError` and no `book/shots.json`.

**Verify:**
```bash
python -m pytest tests/test_shots.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Shots CLI subcommand
<!-- phase: 3 -->
<!-- targets: vdlc/__main__.py, tests/test_shots.py -->
<!-- frozen: vdlc/shots.py, README.md, tests/test_readme.py, tests/test_script.py, tests/test_book.py, tests/test_workflow.py, tests/conftest.py -->

**Goal:** `python -m vdlc shots films/<film> [--force]` calls `shots_film`, exits 0 on success or warn, and exits 2 on missing input without writing a plan.

**Changes:**
- `vdlc/__main__.py`: add `from vdlc.shots import shots_film`.
- `vdlc/__main__.py`, `build_parser()`: using the existing `subparsers` object, add a `shots` parser with help text `Plan shot durations and camera moves`, positional `film`, and `--force` with `action="store_true"`.
- `vdlc/__main__.py`, `main()`: add `elif args.command == "shots": report, clean = shots_film(args.film, force=args.force)` before the existing final error handling. Do not add a new exception class and do not change the CLI catch tuple; `FileNotFoundError` must continue to produce an `input` fail row and exit 2.
- `tests/test_shots.py`: add `from vdlc.__main__ import build_parser, main` and tests below. In CLI success/warn tests, monkeypatch `vdlc.shots.chat` with a fake `def fake(prompt, model, as_json=True, post_json=None)` returning the next reply; assert `main(["shots", str(_film(vault))])` returns `0`.

**Definition of done:**
- [ ] `tests/test_shots.py`, `test_build_parser_adds_shots_command`: `build_parser().parse_args(["shots", "films/001-walter-dad", "--force"])` gives `command == "shots"`, `film == "films/001-walter-dad"`, and `force is True`; without `--force`, `force is False`.
- [ ] `tests/test_shots.py`, `test_main_shots_writes_plan_and_exits_zero`: write a script, monkeypatch `vdlc.shots.chat` to one valid reply, assert `main(["shots", str(film)]) == 0` and `book/shots.json` has `source == "ollama"`.
- [ ] `tests/test_shots.py`, `test_main_shots_default_warn_exits_zero`: monkeypatch `vdlc.shots.chat` to return two invalid replies; assert `main(["shots", str(film)]) == 0`, the file has `source == "default"`, and the captured output contains `warn` and `shots`.
- [ ] `tests/test_shots.py`, `test_main_shots_missing_input_exits_two_and_writes_nothing`: call `main(["shots", str(tmp_path / "missing")])`; assert `2`, captured output contains `input`, and `not (tmp_path / "missing/book/shots.json").exists()`.

**Verify:**
```bash
python -m pytest tests/test_shots.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: README Outputs bullet
<!-- phase: 4 -->
<!-- targets: README.md, tests/test_readme.py -->
<!-- frozen: vdlc/shots.py, vdlc/__main__.py, tests/test_shots.py, tests/test_script.py, tests/test_book.py, tests/test_workflow.py, tests/conftest.py -->

**Goal:** The README documents the committed shot plan under `## Outputs`, and the README test locks the path phrase without changing heading order.

**Changes:**
- `README.md`: in the existing `## Outputs` section, add exactly one new bullet containing the path phrase:
  `- \`films/<film>/book/shots.json\`: the committed shot plan, with one whole-second duration (2–8) and one camera move per script panel.`
  Do not add a new `##` heading.
- `tests/test_readme.py`: add `def test_outputs_lists_shot_plan():` using the existing `_section("Outputs")` helper and assert `"films/<film>/book/shots.json" in _section("Outputs")`.

**Definition of done:**
- [ ] `tests/test_readme.py`, `test_outputs_lists_shot_plan`: the `## Outputs` section contains the literal phrase `films/<film>/book/shots.json`.
- [ ] Existing `tests/test_readme.py`, `test_h2_headings_in_order`: still passes; no new `##` heading was added.

**Verify:**
```bash
python -m pytest tests/test_readme.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The script panel shape is assumed to be `script["scenes"][*]["panels"][*]` with `id`, `narration`, `shot`, and `dialogue`; Phase 1 prompt/default tests and Phase 2 runner tests catch a mismatch.
- The report row shape is assumed to be the existing tuple shape `(status, item, message)` in `Report.rows`; Phase 2 tests assert the exact `ok`/`warn` rows.
- Passing `post_json` through to `chat` can accidentally replace the default with `None`; Phase 2 fake-post tests and Phase 3 CLI monkeypatch tests catch this.
- Unreadable existing shot files or missing shot lists must not crash; Phase 2 parametrized tests catch this.
- The CLI must keep `FileNotFoundError` as exit 2 with an `input` fail row; Phase 3 missing-input test catches this.
- README heading order and the Outputs bullet must not regress; Phase 4 readme tests catch this.
- Whole-suite regressions are caught by the final `python -m pytest -q` verification, not by individual phase Verify blocks.

## Open questions
None. The plan adopts the spec’s recorded assumptions: `film` is the film folder name, zero panels write `source: "default"` with `seconds: 0`, narration words use `len(narration.split())`, and an unreadable or shot-list-less existing file is treated as changed.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/021-vdlc-loop-piece-4-shot-plan/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/021-vdlc-loop-piece-4-shot-plan`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

