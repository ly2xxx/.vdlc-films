<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-4@0b8e99c -->
## Approach
Add one module, `vdlc_cartoon/acting.py`, plus the `acting` subcommand. Build the plan in three reviewable slices: validation/file reading first, then the deterministic default, then model retry/keep/fallback plus CLI wiring. Reuse `read_script`, `read_cast`, `CartoonInputError`, and `Report`; do not touch the picture-book flow, shows, or dependencies.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `python -m vdlc_cartoon acting films/<film> [--force]` writes `cartoon/acting.json` with the approved plan shape, and the command reports success or failure with exit 0/1/2. | 1, 37, 38 | 3 |
| Plan validation accepts only playable cues and names, caps each panel at 8 cues, and reports the first unplayable thing as an `ActingError`. | 2–23 | 1 |
| The default plan needs no model, is valid for all three books, makes people look at the speaker or right for an unseen voice, sets faces from moods, chooses sounds from narration words, and follows `book/shots.json` or pushes in when it is absent. | 24–31 | 2 |
| A model plan gets one retry with the reasons; if it still fails, the default is written with a `warn` row; an existing plan is kept while it fits the current lines and made again otherwise. | 32–36 | 3 |
| `read_acting` rechecks an edited plan, and `tests/cartoon/test_acting.py` covers the three-book default, each refusal, the retry, the fallback, and a plan for other lines. | 39–41, plus test coverage from phases 1–3 | 1, 2, 3 |
| The existing tests still pass. | 42 | 1, 2, 3 |

## Phase 1: Validation and file reading
<!-- phase: 1 -->
<!-- targets: vdlc_cartoon/acting.py, tests/cartoon/test_acting.py -->
<!-- frozen: tests/cartoon/__init__.py, tests/cartoon/test_book.py, tests/cartoon/test_cast.py, tests/cartoon/test_figures.py, tests/cartoon/test_imports.py, tests/cartoon/test_lines.py, tests/test_*.py, requirements.txt, vdlc_cartoon/book.py, vdlc_cartoon/cast.py, vdlc_cartoon/lines.py, vdlc_cartoon/__main__.py -->

**Goal:** A reviewer can see that `check(plan, script, cast)` accepts a valid plan and raises `ActingError` with the first unplayable cue, and `read_acting` rechecks a file.

**Changes:**
- `vdlc_cartoon/acting.py`: create the module with these exact public names.
  - `class ActingError(ValueError): ...`
  - `def cast_of(panel: str, cast: dict[str, Any]) -> set[str]`
  - `def check(plan: dict[str, Any], script: dict[str, Any], cast: dict[str, Any]) -> None`
  - `def read_acting(film_path: str | Path, script: dict[str, Any], cast: dict[str, Any]) -> dict[str, Any]`
  - Imports: `json`, `Path` from `pathlib`, `Any` from `typing`, and `CartoonInputError` from `vdlc_cartoon.book`.
  - Constants:
    ```python
    MOVES = ("hold", "push-in", "pull-back", "pan-left", "pan-right", "close-up")
    DIRECTIONS = ("left", "right", "up", "down", "camera")
    FACES = ("calm", "smile", "worried", "scared", "sly")
    PERSON_DO = ("look", "point", "reach", "face", "shake", "walk-in", "walk-out")
    PROP_DO = ("slide", "hop", "shake", "rise", "drop", "appear", "vanish")
    ROOM_SOUNDS = frozenset({
        "knock", "ring", "beep", "click", "creak", "slam", "bang", "crash",
        "thud", "footsteps", "door", "phone", "alarm", "siren", "horn",
        "wind", "rain", "music", "laughter", "applause",
    })
    MAX_CUES = 8
    CUE_KEYS = {"line", "at", "who", "do", "to"}
    ```
  - `_name(entry: Any, fallback: str) -> str`: return `str(entry.get("name") or fallback)` when `entry` is a dict, else `str(fallback or entry)`.
  - `_panel_people(panel: str, cast: dict[str, Any]) -> set[str]`: read `cast["panels"][panel]["people"]` or `cast["panels"][panel]["characters"]` first. Accept a dict of `{key: entry}` or a list of names/entries; use `_name`. If no panel entry exists, fall back to top-level `cast["people"]`, including entries whose `entry.get("panels")` is absent or contains `panel`. Drop empty names and any name/key starting `extra-`.
  - `_panel_props(panel: str, cast: dict[str, Any]) -> set[str]`: same extraction for `cast["panels"][panel]["props"]`, falling back to top-level `cast["props"]`. Do not drop names.
  - `cast_of(panel, cast)` returns `_panel_people(panel, cast)`.
  - `check` must build panel order from `script["lines"]` first occurrence, and line maps keyed by `"panel"` and `"id"`. It must:
    - Raise `ActingError` if `plan` is not a dict, `plan["panels"]` is not a dict, or `set(plan["panels"]) != set(script_panels)`.
    - For every script panel in order, require a dict entry with `camera` dict and `cues` list.
    - Require `camera["move"] in MOVES`; if `move == "close-up"`, require `camera["on"] in cast_of(panel, cast)`; otherwise require `camera["on"] == ""`.
    - Require `len(cues) <= MAX_CUES`; allow `0`.
    - For each cue in list order, raise on the first bad cue. Use `ActingError(f"line {line_value}: ...")` for cue errors so the bad cue's line value is in the message.
    - Require `set(cue) == CUE_KEYS`, types `str` for all five values, `cue["line"]` is an id for that panel, and `cue["at"]` is `"start"`, `"end"`, or exactly one whitespace-delimited token in that line's `text`.
    - Raise if `who` starts with `extra-`.
    - Handle `who == "room"` or `do == "sound"` together: require `who == "room"`, `do == "sound"`, and `to in ROOM_SOUNDS`.
    - If `who in cast_of(panel, cast)`, validate a person cue:
      - `do in PERSON_DO`;
      - `face` requires `to in FACES`;
      - `look`, `point`, `reach` require `to in cast_of(panel, cast) | set(DIRECTIONS)`;
      - `walk-in`, `walk-out` require `to in {"left", "right"}`;
      - `shake` requires `to == ""`.
    - Else if `who in _panel_props(panel, cast) | {"prop-1"}`, validate a prop cue:
      - `do in PROP_DO`;
      - `slide`, `hop` require `to in cast_of(panel, cast) | set(DIRECTIONS)`;
      - `shake`, `rise`, `drop`, `appear`, `vanish` require `to == ""`.
    - Else raise `ActingError` naming the unplayable `who`.
  - `read_acting(film_path, script, cast)` loads `Path(film_path) / "cartoon" / "acting.json"`. On `OSError`, `UnicodeError`, or `json.JSONDecodeError`, raise `CartoonInputError` with the path and reason. If the loaded value is not a dict, raise `ActingError`. Call `check`, then return the plan.

**Definition of done:**
- [ ] `tests/cartoon/test_acting.py`, `test_check_accepts_valid_plan_and_read_acting_round_trip`: build a `tmp_path / "cartoon" / "acting.json"` from a valid plan with one panel, one visible speaker `Alice`, one other person `Bob`, one prop `bag`, and one room-sound cue; assert `check(...) is None`, `read_acting(...) == plan`, and no teardown is needed beyond `tmp_path`.
- [ ] `test_check_reports_first_bad_cue_only`: put two unplayable cues in one panel with distinct `line` values; assert `ActingError` text contains the earlier line id and not the later line id.
- [ ] `test_check_rejects_panel_and_line_mismatches`: assert extra/missing panel ids and a cue whose `line` belongs to another panel raise `ActingError`.
- [ ] `test_check_rejects_bad_at_and_cue_cap`: assert bad `at`, 9 cues, and empty-cue panel behaviour; assert 0 cues is accepted.
- [ ] `test_check_rejects_bad_camera_and_close_up`: assert invalid move, close-up on an unknown name, and non-close-up with non-empty `on` raise.
- [ ] `test_check_rejects_bad_person_actions`: assert bad `face`, bad `look` target, bad `walk-in` target, `shake` with non-empty `to`, and `who: "extra-1"` raise.
- [ ] `test_check_rejects_bad_prop_actions`: assert unknown prop name, bad prop `do`, bad `slide` target, prop `shake` with non-empty `to`; assert `prop-1` with `appear` and empty `to` is accepted.
- [ ] `test_check_rejects_bad_room_sound`: assert `who: "room", do: "look"`, `who: "Bob", do: "sound"`, and unknown sound raise.
- [ ] `test_read_acting_raises_input_error_for_missing_or_unreadable`: assert missing file and malformed JSON raise `CartoonInputError`.
- [ ] `test_read_acting_raises_acting_error_for_edited_bad_cue`: write a valid file, edit one cue to an unplayable `do`, assert `read_acting` raises `ActingError`.

**Verify:**
```bash
python -m pytest tests/cartoon/test_acting.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Deterministic default plan
<!-- phase: 2 -->
<!-- targets: vdlc_cartoon/acting.py, tests/cartoon/test_acting.py -->
<!-- frozen: tests/cartoon/__init__.py, tests/cartoon/test_book.py, tests/cartoon/test_cast.py, tests/cartoon/test_figures.py, tests/cartoon/test_imports.py, tests/cartoon/test_lines.py, tests/test_*.py, requirements.txt, vdlc_cartoon/book.py, vdlc_cartoon/cast.py, vdlc_cartoon/lines.py, vdlc_cartoon/__main__.py -->

**Goal:** A reviewer can see that `default_plan` is valid for all three studio books, caps every panel at 8 cues, and follows shots or falls back to push-in.

**Changes:**
- `vdlc_cartoon/acting.py`: add `def default_plan(script: dict[str, Any], cast: dict[str, Any], shots: dict[str, Any] | None) -> dict[str, Any]`.
  - Add `FACE_FOR_MOOD = {"happy": "smile", "excited": "smile", "shock": "scared", "deadpan": "calm"}` and use `"calm"` for any other non-empty mood.
  - Add `_panel_order(script)` returning panel ids in first occurrence order from `script["lines"]`.
  - Add `_shot_camera(shots, panel) -> dict[str, str]`:
    - If `shots` is not a dict, return `{"move": "push-in", "on": ""}`.
    - Let `source = shots.get("panels", shots)`. If `source` is a dict, take `source.get(panel)`. If `source` is a list, find the item whose `"id"` or `"panel"` equals `panel`.
    - If the item is a dict, use `item["camera"]` when it is a dict, else the item itself.
    - Read `move = camera.get("move")` and `on = camera.get("on") or ""`.
    - If `move not in MOVES`, return push-in. If `move != "close-up"`, force `on = ""`. Return `{"move": move, "on": on}`.
  - Add `_add_cue(cues: list[dict[str, str]], cue: dict[str, str]) -> None`: append only when `len(cues) < MAX_CUES` and the exact cue is not already present.
  - `default_plan` returns:
    ```python
    {"film": script["film"], "source": "default", "panels": {...}}
    ```
    For every panel in `_panel_order(script)`:
    - `camera = _shot_camera(shots, panel)`. If `camera["move"] == "close-up"` and `camera["on"] not in cast_of(panel, cast)`, replace with push-in so the result stays valid.
    - Iterate that panel's script lines in order. For each line:
      - Let `people = cast_of(panel, cast)`.
      - If `line["who"] in people`, add `{"line": id, "at": "start", "who": other, "do": "look", "to": line["who"]}` for each `other in sorted(people - {line["who"]})`.
      - Else if `line["who"] != "narrator"`, add `{"line": id, "at": "start", "who": person, "do": "look", "to": "right"}` for each `person in sorted(people)`.
      - If `line.get("mood")` is non-empty and `line["who"] in people`, add `{"line": id, "at": "start", "who": line["who"], "do": "face", "to": FACE_FOR_MOOD.get(mood, "calm")}`.
      - If `line["who"] == "narrator"`, find the first token in `line["text"].split()` that is in `ROOM_SOUNDS`; if found, add `{"line": id, "at": "start", "who": "room", "do": "sound", "to": token}`. Add at most one sound cue per narrator line.
    - Use `_add_cue` for every append so panels never exceed 8 cues.
  - Return the plan; do not call `check` inside `default_plan`.

**Definition of done:**
- [ ] `tests/cartoon/test_acting.py`, `test_default_plan_valid_for_three_studio_books`: for `tests/cartoon/studio/films/001-walter-dad`, `002-field-snail`, `003-banking-job`, read `book/script.json` via the existing book reader, build a cast fixture from each panel's `characters`/`props` and dialogue speakers using `slug` from `vdlc_cartoon.cast`, build the script lines with `plain_lines(book, cast)`, load `book/shots.json` for 001 and 002, pass `None` for 003; assert `check(plan, script, cast) is None` and every `len(panel["cues"]) <= 8`.
- [ ] `test_default_looks_at_visible_speaker`: synthetic panel with visible `Alice` speaking and `Bob` present; assert `Bob` has a `look` cue to `Alice` for that line.
- [ ] `test_default_unseen_voice_looks_right`: synthetic panel with `line["who"]` not in `cast_of` and not `narrator`; assert every person has a `look` cue to `right`.
- [ ] `test_default_mood_sets_face_and_empty_mood_does_not`: assert non-empty mood produces a `face` cue for the visible speaker with one of the five face values; assert empty mood produces no face cue.
- [ ] `test_default_room_sound_from_narration_word`: narrator line containing `"ring"` or another `ROOM_SOUNDS` token produces `who: "room", do: "sound", to: <token>`.
- [ ] `test_default_camera_uses_shots_or_push_in`: with `shots=None`, every camera is `{"move": "push-in", "on": ""}`; with a shots fixture giving `close-up` and `on: "Alice"`, that panel uses it.

**Verify:**
```bash
python -m pytest tests/cartoon/test_acting.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Model retry, keep, fallback, and command
<!-- phase: 3 -->
<!-- targets: vdlc_cartoon/acting.py, vdlc_cartoon/__main__.py, tests/cartoon/test_acting.py -->
<!-- frozen: tests/cartoon/__init__.py, tests/cartoon/test_book.py, tests/cartoon/test_cast.py, tests/cartoon/test_figures.py, tests/cartoon/test_imports.py, tests/cartoon/test_lines.py, tests/test_*.py, requirements.txt, vdlc_cartoon/book.py, vdlc_cartoon/cast.py, vdlc_cartoon/lines.py -->

**Goal:** A reviewer can run the `acting` command, see a kept plan skip the model, see one retry with the first error, and see default fallback with a `warn` row.

**Changes:**
- `vdlc_cartoon/acting.py`: add `def acting_film(film_path: str | Path, force: bool = False, post_json: Callable[[str, dict[str, str], dict], dict] | None = None) -> tuple[Report, bool]`.
  - Import `Callable` from `typing`, `Report` from `vdlc.report`, `read_script` from `vdlc_cartoon.lines`, and `read_cast` from `vdlc_cartoon.cast`.
  - Add `def _load_shots(film: Path) -> dict[str, Any] | None`: read `film / "book" / "shots.json"` as JSON; return `None` if missing or unreadable.
  - Add `def _write_acting(film: Path, plan: dict[str, Any]) -> None`: create `film / "cartoon"`, write `acting.json` with `json.dumps(plan, ensure_ascii=False, indent=2) + "\n"`.
  - Add `def acting_prompt(script: dict[str, Any], cast: dict[str, Any], retry: str = "") -> str`: a JSON-only prompt describing the exact written plan shape, allowed camera moves, person/prop actions, room sound requirement, the script, and the cast. When `retry` is non-empty, include `f"Your last plan was not playable: {retry}"`.
  - Add `def _default_post(url: str, headers: dict[str, str], body: dict) -> dict`: call `vdlc.ollama.chat` with `body["prompt"]` and request JSON exactly as `vdlc_cartoon/lines.py` does; do not add another HTTP client.
  - Add `def _candidate(reply: Any, script: dict[str, Any]) -> dict[str, Any]`: if `reply` has a dict `"plan"` key, unwrap it; require a dict with `panels`; return `{"film": script["film"], "source": "ollama", "panels": ...}`.
  - `acting_film` logic:
    - `film = Path(film_path)`, `script = read_script(film)`, `cast = read_cast(film)`, `shots = _load_shots(film)`, `path = film / "cartoon" / "acting.json"`, `report = Report("VDLC cartoon")`.
    - If `not force` and `path.exists()`, call `read_acting(film, script, cast)`. On success, set the existing plan's `"film"` to `script["film"]` and `"source"` to `"kept"`, write it, `report.add("ok", "acting", "kept the existing plan")`, return `(report, True)`. On `CartoonInputError` or `ActingError`, add a `warn` row and continue to the model.
    - Let `ask = post_json or _default_post`. Set `first_error = ""`. For exactly two attempts:
      - `reply = ask("", {}, {"prompt": acting_prompt(script, cast, first_error)})`.
      - `candidate = _candidate(reply, script)`.
      - Call `check(candidate, script, cast)`. On success, write `candidate` with `"source": "ollama"`, add an `ok` row, return `(report, True)`.
      - On `ActingError`, set `first_error = str(exc)` and continue.
    - After both failures, `plan = default_plan(script, cast, shots)`, set `"source": "default"`, call `check(plan, script, cast)`, write it, `report.add("warn", "acting", f"model plan failed: {first_error}")`, return `(report, True)`.
- `vdlc_cartoon/__main__.py`: import `acting_film` from `vdlc_cartoon.acting`.
  - In `build_parser`, add exactly:
    ```python
    acting = commands.add_parser("acting", help="Write the film's acting plan.")
    acting.add_argument("film")
    acting.add_argument("--force", action="store_true", help="Write it again.")
    ```
  - In `main`, dispatch:
    ```python
    if args.command == "acting":
        report, clean = acting_film(args.film, force=args.force)
    elif args.command == "cast":
        report, clean = cast_film(args.film)
    else:
        report, clean = lines_film(args.film, note=args.note, reply=args.reply, force=args.force)
    ```
  - Keep the existing `except (BookInputError, CartoonInputError)` block with `fail` row and return `2`; keep `return 0 if clean else 1`.

**Definition of done:**
- [ ] `tests/cartoon/test_acting.py`, `test_retry_uses_first_error_then_writes_ollama`: fake `post_json` returns an unplayable plan once, then a valid plan; capture each `body["prompt"]`; assert two calls, the second prompt contains the first `ActingError` text, the written plan has `source: "ollama"`, and `clean is True`.
- [ ] `test_two_model_failures_write_default_and_warn`: fake `post_json` returns unplayable plans twice; assert the written plan has `source: "default"`, `check` accepts it, `clean is True`, and `report.emit()` output captured with `capsys` contains `warn`.
- [ ] `test_existing_valid_plan_is_kept_without_model`: write a valid `cartoon/acting.json`, pass a fake `post_json` that raises `AssertionError` if called, run `force=False`; assert no model call, `source: "kept"`, same panels/cues as before, `clean is True`, and emitted output contains `ok`.
- [ ] `test_existing_plan_for_other_lines_is_made_again`: write a valid plan for script A, call `acting_film` with script B and a fake `post_json` returning unplayable twice; assert the written plan is the default for B, `source: "default"`, and a `warn` row.
- [ ] `test_force_asks_model_even_when_existing_valid`: write a valid plan, pass a fake `post_json` returning a valid model plan, run `force=True`; assert the fake was called and `source: "ollama"`.
- [ ] `test_missing_script_or_cast_exits_2_without_acting_json`: call `main(["acting", str(tmp_path / "missing")])`, assert return code `2` and `test ! -e tmp_path/"missing"/"cartoon"/"acting.json"` equivalent assertion.
- [ ] `test_cli_exit_codes`: monkeypatch `vdlc_cartoon.__main__.acting_film` to return `(Report("t"), True)` and `(Report("t"), False)`; assert `main(["acting", "x"])` returns `0` and `1`.
- [ ] `test_read_acting_rechecks_edited_plan`: already added in Phase 1; keep it and assert it still passes after `acting_film` writes a plan.

**Verify:**
```bash
python -m pytest tests/cartoon/test_acting.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The real `cast.json` field layout may differ from the planned helper fallbacks. Phase 1's `test_check_accepts...` and Phase 2's three-book test catch a fixture mismatch; production mismatch is isolated to `_panel_people`/`_panel_props`.
- `book/shots.json` may use different keys. Phase 2's shots test and three-book shots test catch unsupported shapes in `_shot_camera`.
- The provisional `ROOM_SOUNDS` set may not match piece 5. Phase 1's room-sound refusal test and Phase 2's narration-sound test catch the current contract; exact vocabulary remains an open question.
- Capping at 8 cues may drop a required-looking cue in crowded panels. Phase 2's visible-speaker test uses a small panel; the three-book test catches invalid output but not whether every crowded panel gets a cue.
- The default `vdlc.ollama.chat` call may not match the repository's current chat signature. Phase 3 tests inject `post_json` and never use the network; the CLI success test uses an existing kept plan, so a bad default post is not exercised. The builder must reuse the existing `lines.py` call pattern.
- A kept plan is rewritten with `source: "kept"`. Phase 3's keep test compares panels/cues, not byte identity, so accidental cue changes are caught.

## Open questions
- The exact `cast.json` keys are not shown. Assumed `cast["panels"][panel]` exposes `people`/`characters` and `props`, with fallback to top-level `people`/`props` entries carrying `name` and `panels`; if `read_cast` uses different keys, only `_panel_people` and `_panel_props` need adjustment.
- The exact `book/shots.json` shape is not shown. Assumed a dict keyed by panel or a list of items with `id`/`panel`, each carrying `camera: {move, on}` or top-level `move`/`on`; confirm before relying on real shots.
- Piece 5's room-sound vocabulary is not shown. Phase 1 uses the provisional `ROOM_SOUNDS` constant; replace it with piece 5's exact names when available.
- `vdlc.ollama.chat`'s exact signature is not in the facts. Use the same call pattern as `vdlc_cartoon/lines.py`; tests inject `post_json`, so no network call is made in the test suite.
- `read_cast`'s exact signature is not shown. Use `read_cast(film_path)` because that matches the existing `lines.py` import and film-path style; adjust only this call if the code shows otherwise.
- `Report`'s internal row storage is not shown. Phase 3 checks the `warn`/`ok` rows through `report.emit()` output captured by `capsys`.
- For an invalid or missing close-up target in `shots`, `default_plan` falls back to `push-in` instead of writing an invalid camera; this keeps the "default is always valid" promise.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/026-vdlc-cartoon-piece-4-the-acting/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/026-vdlc-cartoon-piece-4-the-acting`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

