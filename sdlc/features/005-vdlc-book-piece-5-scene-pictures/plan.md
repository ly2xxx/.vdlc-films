<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-5@6a56c4a -->
## Approach
Add a single `vdlc/pictures.py` module and one `pictures` CLI command that loads `book/script.json`, validates every panel’s cards and sheets up front, builds image prompts/references, generates pictures with `vdlc.gemini.generate`, scores them with `vdlc.ollama.chat`, redraws failures up to two times, writes `book/checks.json`, and returns a report whose exit code is 0 passed, 1 failed, 2 bad input. The work is split so each phase leaves the existing suite green and proves its slice with fake image/vision callables.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| Running `python -m vdlc pictures films/<film>` writes one JPEG per script panel under `films/<film>/book/pictures/<panel-id>.jpg`, reusing existing pictures unless `--force` or `--panel <id>` is passed. | 1, 2, 3, 8 | Phase 1 writes/saves and honours flags; Phase 3 completes reuse-after-scoring |
| Each drawn panel uses its shot plus linked character and prop prompt text, style tokens, layer palette, negative terms, and reference images made of the panel’s character/prop sheets plus the previous panel’s picture in the same scene; aspect comes from the style card. | 4, 5 | Phase 2 |
| `VDLC_VISION_MODEL` scores each picture as JSON with `face`, `prop`, `style`, `story` (0–10) and `issues`; a panel passes only when every score is at least 7, and a failing picture is redrawn with the issues appended up to 2 times. | 9, 10 | Phase 3 |
| `book/checks.json` records `{panel-id: {scores, issues, attempts, passed}}`, the report has a row per panel, and the command exits 1 if any panel failed. | 11, 12, 16, 17 | Phase 3 |
| The run stops before exceeding `VDLC_MAX_IMAGES` (default 40) image calls; model or generation exceptions count as failed attempts with the error as the issue so the report is always emitted; a panel card with no reference sheet is bad input and exits 2. | 6, 7, 13, 14, 15, 18, 19 | Phase 2 for bad input; Phase 4 for cap, exceptions, blocklist, missing script, and no panels |
| The existing tests still pass. | 20 | Phase 4 |

## Phase 1: CLI, script loading, and JPEG writing
<!-- phase: 1 -->
<!-- targets: vdlc/pictures.py, vdlc/__main__.py, tests/test_pictures.py -->
<!-- frozen: tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_gemini.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_refs.py, tests/test_refs_cli.py, tests/test_report.py, tests/test_script.py, tests/test_vault.py, vdlc/canvas.py, vdlc/config.py, vdlc/gemini.py, vdlc/lint.py, vdlc/ollama.py, vdlc/refs.py, vdlc/report.py, vdlc/script.py, vdlc/vault.py -->

**Goal:** A reviewer can run `python -m vdlc pictures films/001-walter-dad` and see one RGB JPEG per panel, with existing JPEGs reused unless forced or explicitly targeted.

**Changes:**
- `vdlc/pictures.py`: new module. Import `io`, `json`, `os`, `tempfile`, `Callable`, `Path`, `PIL.Image`, `vdlc.config.load_config`, `vdlc.gemini.generate`, `vdlc.ollama.chat`, `vdlc.refs.read_script`, `vdlc.report.Report`, `vdlc.vault.Film`, `vdlc.vault.load_film`.
- Define `class PicturesInputError(ValueError): pass`.
- Define `PANEL_KEYS = ("id", "narration", "dialogue", "shot", "characters", "props")`.
- Define `def _read_panels(film: Film) -> list[tuple[str, dict]]`: require `film.path / "book" / "script.json"` to be a file; call `read_script(film)`; expect `script["scenes"]` to be a list; each scene dict must have `"scene"` as `str` and `"panels"` as a list; each panel dict must have exactly `PANEL_KEYS`; return `(scene_id, panel)` in script order. Raise `PicturesInputError` for every malformed case.
- Define `def _panel_target(film: Film, panel_id: str) -> Path`: return `film.path / "book" / "pictures" / f"{panel_id}.jpg"`.
- Define `def _save_jpeg(raw: bytes, target: Path) -> None`: create `target.parent`; open `raw` with `Image.open(io.BytesIO(raw))`; `convert("RGB")`; save a temp file in `target.parent` with `format="JPEG", quality=85`; `os.replace(temp_name, target)`; remove temp on failure.
- Define `def _write_checks(film: Film, checks: dict[str, dict]) -> None`: create `film.path / "book"`; write `checks.json` atomically with `json.dump(checks, handle, ensure_ascii=False, indent=2, sort_keys=True)`.
- Define `def pictures_film(film_path: str | Path, force: bool = False, panel: str | None = None, image_post_json: Callable[[str, dict[str, str], dict], dict] | None = None, vision_post_json: Callable[[str, dict[str, str], dict], dict] | None = None) -> tuple[Report, bool]`.
- In `pictures_film`: call `load_film(film_path)`, `_read_panels(film)`, and reject a non-`None` `panel` not present in the script with `PicturesInputError(f"panel {panel} not in book/script.json")`. If there are no panels, write `{}` to `book/checks.json` and return `(Report(f"VDLC pictures: {film_path}"), True)`.
- For each panel: `target = _panel_target(...)`; `should_generate = force or panel == panel_id or not target.exists()`; when true call `generate(panel["shot"], [], "9:16", "1K", post_json=image_post_json)` and `_save_jpeg(raw, target)`. Record `checks[panel_id] = {"scores": {}, "issues": [], "attempts": 1, "passed": True}` and `report.add("ok", f"panel {panel_id}", "generated" if should_generate else "exists")`. Write checks and return `(report, all(entry["passed"] for entry in checks.values()))`.
- `vdlc/__main__.py`: import `PicturesInputError, pictures_film`; add to `build_parser()` a `pictures` subparser with positional `film`, `--force` (`action="store_true"`), and `--panel` (`dest="panel_id", default=None`). In `main(argv)`, dispatch `pictures_film(args.film, force=args.force, panel=args.panel_id)`. Add `PicturesInputError` to the existing `except` tuple that emits a failure report and returns 2.

**Definition of done:**
- [ ] `tests/test_pictures.py`, test `test_pictures_writes_one_jpeg_per_panel`: use `vault`, write `films/001-walter-dad/book/script.json` with one scene and two panels, patch `vdlc.pictures.generate` to return a real in-memory RGB JPEG and `vdlc.pictures.chat` to return `{"face": 8, "prop": 8, "style": 8, "story": 8, "issues": []}`; call `main(["pictures", "films/001-walter-dad"])`; assert exit 0, both `book/pictures/<id>.jpg` exist, `Image.open(...).mode == "RGB"`, `generate.call_count == 2`, and `book/checks.json` has both panel ids.
- [ ] `tests/test_pictures.py`, test `test_pictures_reuses_existing_and_honours_force_and_panel`: pre-create `p1.jpg`; run without flags and assert only `p2` is generated; run with `force=True` and assert both are generated; run with `panel="p1"` and pre-created both files, assert only `p1` is generated. Patch both model functions as above; no network.
- [ ] `tests/test_pictures.py`, test `test_pictures_passes_image_post_json`: pass a sentinel `image_post_json` into `pictures_film`; patch `vdlc.pictures.generate` with a fake whose signature is `(prompt, refs, aspect, size, post_json=None)` and assert `post_json is sentinel`.
- [ ] `tests/test_pictures.py`, test `test_pictures_panel_unknown_exits_2`: call `main(["pictures", "films/001-walter-dad", "--panel", "missing"])`; assert exit 2 and both patched model callables were not called.
- [ ] No background threads, servers, or external teardown are needed; `vault` changes directory into `tmp_path`, and `monkeypatch` restores patched `generate`/`chat` automatically.

**Verify:**
```bash
python -m pytest tests/test_pictures.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: prompts, references, and input validation
<!-- phase: 2 -->
<!-- targets: vdlc/pictures.py, tests/test_pictures.py -->
<!-- frozen: vdlc/__main__.py, tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_gemini.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_refs.py, tests/test_refs_cli.py, tests/test_report.py, tests/test_script.py, tests/test_vault.py, vdlc/canvas.py, vdlc/config.py, vdlc/gemini.py, vdlc/lint.py, vdlc/ollama.py, vdlc/refs.py, vdlc/report.py, vdlc/script.py, vdlc/vault.py -->

**Goal:** A reviewer can inspect the captured image prompt and references and see every required card, sheet, layer, aspect, negative term, style token, and previous-panel picture wired in before any model call.

**Changes:**
- `vdlc/pictures.py`: add `from dataclasses import dataclass`, `from vdlc.refs import RefsInputError, prop_forms, scene_style`, and `from vdlc.vault import Card, Scene`.
- Define `@dataclass(frozen=True) class PanelContext` with fields: `panel_id: str`, `scene_id: str`, `scene_layer: str`, `shot: str`, `character_cards: tuple[Card, ...]`, `prop_rows: tuple[str, ...]`, `style_card: Card`, `negative_terms: tuple[str, ...]`, `character_sheet_paths: tuple[Path, ...]`, `prop_sheet_paths: tuple[Path, ...]`, `target: Path`, `prompt: str`.
- Define `def _usable_sheet_paths(film: Film, card: Card, attr: str) -> list[Path]`: read `getattr(card, attr)`; require a non-empty list; for each value use `Path(str(value))`, join to `film.root` when relative, keep only existing files; raise `PicturesInputError(f"card {card.id} has no usable {attr} path")` when no existing file remains.
- Define `def _prop_row(card: Card, form: str) -> str`: iterate `prop_forms(card)`; strip surrounding `|`, split on `|`, strip each cell; return the original row string when `cells[0] == form`; otherwise raise `PicturesInputError(f"prop {card.id} has no form {form}")`.
- Define `def _image_prompt(panel: dict, scene: Scene, character_cards: list[Card], prop_rows: list[str], style_card: Card, negative_terms: list[str]) -> str`: join with `"\n\n"` these exact labelled blocks: `Panel <id> shot:` plus `panel["shot"]`; `Character prompt text:` plus each `card.prompt_text`; `Prop form rows:` plus each row; `Style tokens:` plus `style_card.prompt_text`; `Layer palette:` plus `scene.layer`; `Aspect:` plus `style_card.aspect`; `Negative terms:` plus `", ".join(negative_terms)`.
- Define `def _refs_for_context(ctx: PanelContext, previous: Path | None) -> list[tuple[Path, str]]`: return character sheet paths with kind `"character"`, prop sheet paths with kind `"object"`, and `previous` with kind `"image"` only when `previous is not None and previous.is_file()`.
- Define `def _build_contexts(film: Film, panels: list[tuple[str, dict]]) -> list[PanelContext]`: map `{scene.scene: scene}` from `film.scenes`; for each panel resolve the scene or raise `PicturesInputError`; resolve `scene_style(film, scene_id)` inside `try/except (KeyError, RefsInputError)` and raise `PicturesInputError(f"scene {scene_id} has no style card: {exc}")`; resolve each `panel["characters"]` id from `film.cards` as `type == "character"` or raise; resolve each `panel["props"]` dict with exact keys `{"id", "form"}` from `film.cards` as `type == "prop"` or raise; collect `character_sheet_paths` via `face_refs`, `prop_sheet_paths` via `refs`, prop rows via `_prop_row`, and negative terms from each character card, prop card, and style card, preserving order and removing duplicates. Build `PanelContext` for every panel.
- Modify `pictures_film`: after panel-id validation, call `_build_contexts(film, panels)` before any model call. Iterate contexts in order, maintain `previous_by_scene: dict[str, Path | None]`, pass `_refs_for_context(ctx, previous)` to `generate`, use `ctx.style_card.aspect` as the aspect argument, and set `previous_by_scene[ctx.scene_id] = ctx.target if ctx.target.exists() else None` after each panel. Keep the Phase 1 placeholder checks/report for now; Phase 3 replaces them with vision results.

**Definition of done:**
- [ ] `tests/test_pictures.py`, test `test_image_prompt_contains_shot_cards_style_layer_negative_terms_and_aspect`: load the real `dad-v2`, `bag-chevron`, and `2p5d-ink` cards from the `vault` copy; write a panel using the first bag `prop_forms` row’s first cell as `form`; patch `generate` to capture `(prompt, refs, aspect, size, post_json)` and return an RGB JPEG; patch `chat` to return passing scores; assert the captured prompt contains the panel shot, `dad_card.prompt_text`, the full prop row, `style_card.prompt_text`, `scene.layer`, `style_card.aspect`, and the joined negative terms; assert `aspect == style_card.aspect` and `size == "1K"`.
- [ ] `tests/test_pictures.py`, test `test_reference_images_include_sheets_and_previous_panel`: write two panels in the same scene with empty characters/props; patch `generate` to capture refs and return JPEGs; patch `chat` to pass; run; assert the first call’s refs contain no previous picture and the second call’s refs contain the first panel’s `.jpg` path as an `"image"` reference; assert character/prop sheet paths are present when the panel uses cards.
- [ ] `tests/test_pictures.py`, test `test_missing_sheet_exits_2_without_model_calls`: edit `cards/characters/dad-v2.md` in the `vault` copy, replacing the first `face_refs:` front-matter line with `face_refs: []`; write a panel using `dad-v2`; patch `generate` and `chat` to record calls; call `main([...])`; assert exit 2 and both call lists remain empty.
- [ ] `tests/test_pictures.py`, test `test_unknown_card_or_style_exits_2_without_model_calls`: one case uses `characters: ["missing"]`; another edits `films/001-walter-dad/scenes/s1-dinner.md` so `style:` points to `[[missing-style]]`; both assert exit 2 and no model calls.
- [ ] All fixtures are `tmp_path`/`vault` copies; monkeypatched card and scene edits are discarded with the temporary directory.

**Verify:**
```bash
python -m pytest tests/test_pictures.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: vision scoring, redraws, checks, and report exit
<!-- phase: 3 -->
<!-- targets: vdlc/pictures.py, tests/test_pictures.py -->
<!-- frozen: vdlc/__main__.py, tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_gemini.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_refs.py, tests/test_refs_cli.py, tests/test_report.py, tests/test_script.py, tests/test_vault.py, vdlc/canvas.py, vdlc/config.py, vdlc/gemini.py, vdlc/lint.py, vdlc/ollama.py, vdlc/refs.py, vdlc/report.py, vdlc/script.py, vdlc/vault.py -->

**Goal:** A reviewer can see a passing panel recorded with real scores, a failing panel redrawn with the previous issues in its prompt, and a final report/exit code that matches `book/checks.json`.

**Changes:**
- `vdlc/pictures.py`: add `import base64`, `from typing import Any`, and `from vdlc.config import Config`.
- Add `SCORE_KEYS = ("face", "prop", "style", "story")` and `VISION_PROMPT` asking for JSON only with numeric `face`, `prop`, `style`, `story` scores 0–10 and an `issues` string list.
- Define `def _b64(path: Path) -> str`: base64-encode `path.read_bytes()`.
- Define `def _parse_scores(reply: Any) -> dict`: require a dict; require each key in `SCORE_KEYS` be an `int` or `float` but not `bool`, with `0 <= value <= 10`; require `reply["issues"]` be a list of strings; return `{"scores": {key: value, ...}, "issues": issues}`; otherwise raise `ValueError` with a message naming the invalid field.
- Define `def _scores_pass(scores: dict) -> bool`: `all(scores[key] >= 7 for key in SCORE_KEYS)`.
- Define `def _prompt_with_issues(base: str, issues: list[str]) -> str`: return `base + "\n\nPrevious issues to fix:\n" + "\n".join(f"- {issue}" for issue in issues)`.
- Define `def _score_picture(target: Path, sheet_paths: list[Path], cfg: Config, vision_post_json: Callable[[str, dict[str, str], dict], dict] | None) -> dict`: build `images = [_b64(target), *(_b64(path) for path in sheet_paths)]`; call `chat(VISION_PROMPT, cfg.vision_model, images=images, as_json=True)` when `vision_post_json is None`, otherwise pass `post_json=vision_post_json`; return `_parse_scores(reply)`.
- Define `def _process_context(ctx: PanelContext, cfg: Config, previous: Path | None, must_generate: bool, image_post_json: Callable[[str, dict[str, str], dict], dict] | None, vision_post_json: Callable[[str, dict[str, str], dict], dict] | None) -> dict`: keep `prompt = ctx.prompt`, `attempts = 0`, `last_scores = {}`, `last_issues = []`, `need_generate = must_generate or not ctx.target.exists()`; loop while `attempts < 3`. When generation is needed call `generate(prompt, _refs_for_context(ctx, previous), ctx.style_card.aspect, "1K", post_json=image_post_json)`, save with `_save_jpeg`, and increment `attempts`. When using an existing picture, increment `attempts` without generation. Then call `_score_picture`; on exception set `last_scores = {}` and `last_issues = [str(exc)]`; on success set parsed scores/issues. Return `{"scores": ..., "issues": ..., "attempts": ..., "passed": True}` as soon as `_scores_pass(last_scores)` is true; otherwise set `prompt = _prompt_with_issues(ctx.prompt, last_issues)` and `need_generate = True`. After three evaluations return `passed: False`.
- Modify `pictures_film`: call `cfg = load_config()`; for each context call `_process_context(...)` with `must_generate = force or panel == ctx.panel_id`; store the returned dict directly as `checks[ctx.panel_id]`; add `report.add("ok", f"panel {panel_id}", f"attempts {attempts}")` when passed and `report.add("fail", f"panel {panel_id}", f"attempts {attempts}: {'; '.join(issues) or 'scores below 7'}")` when failed. Return `(report, all(entry["passed"] for entry in checks.values()))`. Write checks before returning.

**Definition of done:**
- [ ] `tests/test_pictures.py`, test `test_vision_pass_first_time_writes_checks_and_exit_0`: one panel, fake `generate` returns JPEG, fake `chat` returns `{"face": 8, "prop": 9, "style": 7, "story": 10, "issues": []}`; call `main`; assert exit 0, `generate.call_count == 1`, and `book/checks.json == {"p1": {"scores": {"face": 8, "prop": 9, "style": 7, "story": 10}, "issues": [], "attempts": 1, "passed": True}}`; `capsys` output contains a row for `p1`.
- [ ] `tests/test_pictures.py`, test `test_fail_then_pass_redraws_with_issues`: fake `chat` raises side effects of one failing reply `{"face": 6, "prop": 8, "style": 8, "story": 8, "issues": ["face drift"]}` then one passing reply; fake `generate` captures prompts; assert exit 0, `generate.call_count == 2`, the second image prompt contains `face drift`, and checks show `attempts: 2`, `passed: True`.
- [ ] `tests/test_pictures.py`, test `test_three_failures_exit_1`: fake `chat` always returns scores below 7 with a non-empty issue; assert exit 1, `generate.call_count == 3`, checks show `attempts: 3`, `passed: False`, and the report contains a fail row for the panel.
- [ ] `tests/test_pictures.py`, test `test_existing_picture_fails_then_redrawn`: pre-create a valid JPEG for `p1`; fake `chat` fails once then passes; assert the first evaluation makes no generation call, the redraw makes one generation call, checks show `attempts: 2`, and the target file is overwritten with the redraw.
- [ ] `tests/test_pictures.py`, test `test_vision_post_json_is_passed_to_chat`: pass a sentinel `vision_post_json` into `pictures_film`; patch `vdlc.pictures.chat` with signature `(prompt, model, images=(), as_json=True, post_json=None)` and assert `post_json is sentinel`.
- [ ] `tests/test_pictures.py`, test `test_report_appends_to_github_step_summary`: `monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary.md"))`; run a passing panel; assert the file contains the panel id row.
- [ ] No servers/threads are started; all model calls are patched and `monkeypatch` restores them.

**Verify:**
```bash
python -m pytest tests/test_pictures.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: limits, model failures, blocklist, and edge cases
<!-- phase: 4 -->
<!-- targets: vdlc/pictures.py, tests/test_pictures.py -->
<!-- frozen: vdlc/__main__.py, tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_gemini.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_refs.py, tests/test_refs_cli.py, tests/test_report.py, tests/test_script.py, tests/test_vault.py, vdlc/canvas.py, vdlc/config.py, vdlc/gemini.py, vdlc/lint.py, vdlc/ollama.py, vdlc/refs.py, vdlc/report.py, vdlc/script.py, vdlc/vault.py -->

**Goal:** A reviewer can run bad input, model exceptions, blocklist hits, and image-cap cases and see exit 2 or exit 1 with `book/checks.json` and a report still emitted, never a traceback.

**Changes:**
- `vdlc/pictures.py`: add `import os` if not already present and `from vdlc.lint import BlockedTerm, blocklist, lint_prompt`.
- Add `MAX_IMAGES_DEFAULT = 40` and `def _max_images() -> int`: read `os.environ.get("VDLC_MAX_IMAGES", str(MAX_IMAGES_DEFAULT))`; parse with `int()`; raise `PicturesInputError("VDLC_MAX_IMAGES must be a non-negative integer")` when parsing fails or the value is negative.
- Harden `_read_panels`: before `read_script(film)`, raise `PicturesInputError(f"missing {path}")` when `film.path / "book" / "script.json"` is not a file; wrap `read_script(film)` in `try/except (FileNotFoundError, OSError, json.JSONDecodeError, ValueError)` and re-raise as `PicturesInputError(f"book/script.json: {exc}")`.
- Add `def _prompt_is_blocked(prompt: str, terms: list[str]) -> str | None`: call `lint_prompt(prompt, terms)`; return `None` on success; catch `BlockedTerm` and return `exc.term`.
- In `pictures_film`: after `_read_panels` and panel-id validation, if there are no panels write `{}` checks, return a report with no rows, and exit 0 before reading `VDLC_MAX_IMAGES`, building contexts, or linting. Otherwise call `max_images = _max_images()`, build contexts, call `terms = blocklist(film.root)`, and lint every `ctx.prompt` plus `VISION_PROMPT` before any model call. On any blocked term write checks for every panel with `{"scores": {}, "issues": [f"blocked term {term}"], "attempts": 0, "passed": False}`, add a `fail` report row naming the panel and term, and return `(report, False)`.
- Change `_process_context` signature to `def _process_context(ctx: PanelContext, *, cfg: Config, previous: Path | None, must_generate: bool, terms: list[str], image_calls: list[int], max_images: int, image_post_json: Callable[[str, dict[str, str], dict], dict] | None, vision_post_json: Callable[[str, dict[str, str], dict], dict] | None) -> dict`.
- Inside `_process_context`: before each `generate`, call `_prompt_is_blocked(prompt, terms)`; if blocked, return `{"scores": last_scores, "issues": last_issues + [f"blocked term {term}"], "attempts": attempts, "passed": False, "blocked_term": term}` without a model call. Then check `if image_calls[0] >= max_images:` and return `{"scores": last_scores, "issues": last_issues + [f"VDLC_MAX_IMAGES={max_images} reached"], "attempts": attempts, "passed": False}` with no generation. Increment `image_calls[0]` immediately before calling `generate`; catch `Exception` around `generate`/`_save_jpeg`, increment `attempts`, set `last_scores = {}`, `last_issues = [str(exc)]`, update `prompt` with issues, and continue. Catch `Exception` around `_score_picture`, increment `attempts` before scoring as in Phase 3, set `last_scores = {}`, `last_issues = [str(exc)]`, and continue/return failed after three evaluations.
- In `pictures_film`: keep `image_calls = [0]`; pass `terms`, `image_calls`, and `max_images` into `_process_context`. If the returned dict has `blocked_term`, set a local `blocked_term` and for every remaining panel store `{"scores": {}, "issues": [f"not run: blocked term {blocked_term}"], "attempts": 0, "passed": False}` and add a fail report row without calling any model. Always call `_write_checks(film, checks)` after the loop.
- Keep `main` unchanged from Phase 1: it already catches `PicturesInputError` and emits the failure report for exit 2; `pictures_film` returns reports for exit 0/1.

**Definition of done:**
- [ ] `tests/test_pictures.py`, test `test_generate_exception_is_failed_attempt_and_report_emitted`: fake `generate` raises `ValueError("no image")` on every call; fake `chat` records calls; run one panel; assert exit 1, `chat` never called, `generate.call_count == 3`, `book/checks.json` exists with `attempts: 3`, `scores: {}`, `passed: False`, and issues contain `"no image"`; `capsys` output contains the panel row.
- [ ] `tests/test_pictures.py`, test `test_chat_exception_is_failed_attempt`: fake `generate` returns JPEG; fake `chat` raises `ValueError("bad json")` on every call; assert exit 1, `generate.call_count == 3`, checks `scores: {}`, `attempts: 3`, `passed: False`, issues contain `"bad json"`.
- [ ] `tests/test_pictures.py`, test `test_max_images_stops_before_exceeding`: set `VDLC_MAX_IMAGES=1`; write two panels; fake `chat` returns passing scores; fake `generate` returns JPEG; run; assert `generate.call_count == 1`, exit 1, `p1` passed, `p2` has `attempts: 0`, `passed: False`, and issues contain `"VDLC_MAX_IMAGES=1"`.
- [ ] `tests/test_pictures.py`, test `test_invalid_max_images_exits_2_without_model_calls`: set `VDLC_MAX_IMAGES="x"` and `VDLC_MAX_IMAGES="-1"` in separate parametrized cases; assert `main` returns 2 and both model callables remain uncalled.
- [ ] `tests/test_pictures.py`, test `test_blocked_term_exits_1_without_model_calls`: set the panel `shot` to `"Walter Mitty walks in"`; run; assert exit 1, `generate`/`chat` uncalled, `book/checks.json` exists with `passed: False`, and output contains `Walter Mitty`.
- [ ] `tests/test_pictures.py`, test `test_missing_script_exits_2_without_model_calls`: delete `films/001-walter-dad/book/script.json`; run; assert exit 2 and both model callables uncalled.
- [ ] `tests/test_pictures.py`, test `test_no_panels_writes_empty_checks_and_exits_0`: write `{"title": "x", "logline": "y", "scenes": []}`; run; assert exit 0, `book/checks.json` reads `{}`, both model callables uncalled, and the report has no `panel` rows.
- [ ] `tests/test_pictures.py` leaves all earlier tests passing; no test starts a process, server, or thread. `monkeypatch` restores environment variables and patched callables automatically.

**Verify:**
```bash
python -m pytest tests/test_pictures.py -v
python -m pytest -q
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- `book/script.json` outer shape is assumed to be `{"title", "logline", "scenes": [{"scene", "title", "layer", "panels": [...]}]}`; if the real writer uses a different scene key, Phase 1 tests fail at `_read_panels`.
- `prop_forms` is assumed to return full table-row strings; if it returns cell lists or header rows, Phase 2 prompt tests fail and `_prop_row` must be adjusted.
- `scene_style` is assumed to raise `KeyError` or `RefsInputError` when no style resolves; Phase 2 unknown-style tests catch this.
- Dynamic blocklist terms coming from vision `issues` are handled by stopping remaining model calls; Phase 4 covers static blocklist, and a reviewer should verify the dynamic branch while reading `_process_context`.
- `VDLC_MAX_IMAGES` reaching zero before a first evaluation records `attempts: 0`; Phase 4 cap tests pin that assumption.

## Open questions
- Assumption: `book/script.json` scene items use a `"scene"` string key; the tests write that shape and `_read_panels` expects it. If the existing writer uses another key, change `_read_panels` and the Phase 1/2 test fixture together.
- Assumption: `refs.prop_forms(card)` returns one full row string per form. If it returns parsed cells, adapt `_prop_row` without changing the contract.
- Assumption: `--panel <id>` still processes every panel, but only the named panel bypasses the existing-JPEG check. If the intended meaning is “run only that panel”, Phase 1’s panel test must be changed.
- Assumption: a panel prop whose `form` does not match any `| Form |` row is bad input and exits 2.
- Assumption: when the cap prevents the first evaluation, `attempts` is `0`; after a reused existing picture is scored and the redraw is capped, `attempts` is `1`.
- Assumption: when a dynamic redraw prompt hits a blocklist term, no further model calls occur for the run and remaining panels are recorded as failed but not run.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/005-vdlc-book-piece-5-scene-pictures/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/005-vdlc-book-piece-5-scene-pictures`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

