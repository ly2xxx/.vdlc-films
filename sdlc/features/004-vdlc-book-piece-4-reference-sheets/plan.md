<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-4@daa81fc -->
## Approach
Add `vdlc/gemini.py`, a `vdlc/refs.py` orchestration module, and a `refs` CLI command. The command reads `book/script.json`, plans only selected cards whose reference list is empty and whose sheet is missing or forced, lints every prompt before any write, generates/redraws through Gemini, vision-checks through Ollama, saves a 3:2 JPEG at quality 85, and rewrites only the single `face_refs:` or `refs:` front-matter value.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| Running `python -m vdlc refs films/<film>` creates `cards/refs/<card-id>.jpg` as JPEG quality 85, aspect 3:2, for each character and prop the script uses. | 1, 2, 3, 4, 5, 6, 7, 9, 10, 12, 13, 14, 15, 16, 17 | Phase 3–4 |
| Character sheets show front, three-quarter and side views on a neutral background in the style tokens; prop sheets show each form from the prop table with the emblem visible. | 4, 5 | Phase 2 |
| Each new sheet is checked by the vision model for matching the card text and for no text artefacts, with character sheets showing one person; a failed check allows up to two redraws. | 6, 7, 8 | Phase 3 |
| The generated path is written only into the card’s `face_refs` or `refs` front matter; the rest of the card text remains byte-identical. | 9, 10 | Phase 3 |
| Cards whose `face_refs` or `refs` list is already non-empty are skipped so a person’s own photos win. | 11 | Phase 3 |
| The existing tests still pass. | 18 | Phase 4 / final whole-suite verification |

## Phase 1: Gemini image client
<!-- phase: 1 -->
<!-- targets: vdlc/gemini.py, tests/test_gemini.py -->
<!-- frozen: requirements.txt, tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_report.py, tests/test_script.py, tests/test_vault.py, vdlc/__init__.py, vdlc/__main__.py, vdlc/canvas.py, vdlc/config.py, vdlc/lint.py, vdlc/ollama.py, vdlc/report.py, vdlc/script.py, vdlc/vault.py -->

**Goal:** A reviewer can see one tested function that turns an already-linted prompt into Gemini image bytes using the documented request and response shapes.

**Changes:**
- `vdlc/gemini.py` (new): import `base64`, `Callable` from `collections.abc`, `Path`, `load_config` from `vdlc.config`, and `post_json as default_post_json` from `vdlc.ollama`. Define `GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"`.
- Add exactly:
  ```python
  def generate(
      prompt: str,
      refs: list[tuple[Path, str]],
      aspect: str,
      size: str,
      post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
  ) -> bytes:
  ```
- `generate` body: `cfg = load_config()`; `sender = post_json if post_json is not None else default_post_json`; build `input_blocks: list[dict] = [{"type": "text", "text": prompt}]`; for each `(path, kind)` in `refs`, read `path.read_bytes()`, base64-encode ASCII, append `{"type": "image", "mime_type": "image/jpeg", "data": <base64>}`. The `kind` value is accepted but not sent in the request.
- Request body exactly:
  ```python
  {
      "model": cfg.image_model,
      "input": input_blocks,
      "response_format": {"type": "image", "aspect_ratio": aspect, "image_size": size},
  }
  ```
- Call `sender(GEMINI_URL, {"x-goog-api-key": cfg.gemini_api_key or ""}, body)`. Walk `response.get("steps", [])`, then each `step.get("content", [])`; keep the last block where `block.get("type") == "image"` and `"data"` is present. If none, raise `ValueError("Gemini response has no image block")`. Return `base64.b64decode(last_data)`.

**Definition of done:**
- [ ] `tests/test_gemini.py`, `test_generate_posts_to_gemini_and_returns_last_image_bytes`: fake `post_json(url, headers, body)` captures its arguments and returns `{"steps": [{"content": [{"type": "text", "text": "x"}, {"type": "image", "data": <base64 "one">}, {"type": "image", "data": <base64 "two">}]}]}`. Assert URL is `GEMINI_URL`, `headers["x-goog-api-key"]` exists, `body["response_format"] == {"type": "image", "aspect_ratio": "3:2", "image_size": "1K"}`, `body["input"][0] == {"type": "text", "text": "prompt text"}`, and return value is `b"two"`. Uses `tmp_path` only; no teardown needed.
- [ ] `tests/test_gemini.py`, `test_generate_includes_reference_image_blocks`: write `tmp_path / "ref.jpg"` bytes, call `generate(..., refs=[(path, "character")])`, assert `body["input"]` contains exactly `{"type": "image", "mime_type": "image/jpeg", "data": <base64>}`. Uses `tmp_path`; no teardown needed.
- [ ] `tests/test_gemini.py`, `test_generate_raises_value_error_without_image_block`: fake returns `{"steps": [{"content": [{"type": "text", "text": "no"}]}]}`; use `pytest.raises(ValueError, match="no image")`. No teardown needed.

**Verify:**
```bash
python -m pytest tests/test_gemini.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Refs selection, prompts and preflight
<!-- phase: 2 -->
<!-- targets: vdlc/refs.py, tests/test_refs.py -->
<!-- frozen: requirements.txt, tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_gemini.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_report.py, tests/test_script.py, tests/test_vault.py, vdlc/__init__.py, vdlc/__main__.py, vdlc/canvas.py, vdlc/config.py, vdlc/gemini.py, vdlc/lint.py, vdlc/ollama.py, vdlc/report.py, vdlc/script.py, vdlc/vault.py -->

**Goal:** A reviewer can see the exact selected card ids, style/forms prompt text, lint preflight, skip/exists planning, and front-matter line lookup, with no model calls or writes.

**Changes:**
- `vdlc/refs.py` (new): import `json`, `re`, `dataclass`, `Path`, `Any`, `lint_prompt` from `vdlc.lint`, and `Card`, `Film` from `vdlc.vault`. Define `class RefsInputError(ValueError): pass`.
- Define:
  ```python
  @dataclass(frozen=True)
  class RefPlan:
      card: Card
      key: str
      target: Path
      image_prompt: str
      vision_prompt: str
  ```
- Define exactly:
  ```python
  def read_script(film: Film) -> dict
  def selected_ids(script: dict) -> tuple[list[str], list[str]]
  def resolve_cards(film: Film, character_ids: list[str], prop_ids: list[str]) -> list[Card]
  def scene_style(film: Film, scene_id: str) -> Card
  def style_prompts_for_card(film: Film, script: dict, card_id: str) -> list[str]
  def prop_forms(card: Card) -> list[str]
  def character_image_prompt(card: Card, style_prompts: list[str]) -> str
  def prop_image_prompt(card: Card, forms: list[str]) -> str
  def vision_prompt(card: Card, forms: list[str] | None = None) -> str
  def ref_key(card: Card) -> str
  def ref_values(card: Card) -> list
  def ref_path(film: Film, card: Card) -> Path
  def find_ref_line(card_path: Path, key: str) -> tuple[int, re.Match[str]]
  def build_plan(film: Film, script: dict, force: bool, terms: list[str]) -> tuple[list[RefPlan], list[Card], list[Card]]
  ```
- `read_script`: read `film.path / "book/script.json"`; missing file, `OSError`, `json.JSONDecodeError`, non-dict, or missing `scenes` list raises `RefsInputError`. A valid `{"scenes": []}` returns `{"scenes": []}`.
- `selected_ids`: require each scene to be a dict with a string `"scene"` and list `"panels"`; each panel must be a dict. Read `panel.get("characters", [])` as a list of strings and `panel.get("props", [])` as a list of dicts with string `"id"`. Return unique ids in first-seen order, characters first then props.
- `resolve_cards`: for each character id, `film.cards.get(id)` must exist and have `card.type == "character"`, else `RefsInputError`; for each prop id, must exist and have `card.type == "prop"`, else `RefsInputError`. Return cards in character-then-prop order.
- `scene_style`: find `film.scenes` where `scene.scene == scene_id`; missing, empty `scene.style`, unresolved `film.resolve_link(scene.style)`, or `card.type != "style"` raises `RefsInputError`. Otherwise return the style `Card`.
- `style_prompts_for_card`: for every script scene whose panels use `card_id` in `characters` or `props[*]["id"]`, call `scene_style`, deduplicate by `style.id`, and append `style.prompt_text` in script scene order. If no style prompt results, raise `RefsInputError`.
- `prop_forms`: read `card.path.read_text(encoding="utf-8")`; find the first Markdown table header whose first cell strip lowercases to `"form"`; skip separator cells made only of `-`, `:`, spaces; collect the first cell of each following table row until the table ends. If no rows, raise `RefsInputError`.
- `character_image_prompt`: return text containing `card.prompt_text`, all `style_prompts` joined by newlines under `Style tokens:`, `neutral background`, and the literal phrases `front view`, `three-quarter view`, and `side view`.
- `prop_image_prompt`: include `card.prompt_text` when non-empty, list every form as `- <form>`, and contain `emblem`.
- `vision_prompt`: include the card id/type, card prompt text or prop forms, the phrase `no text artefacts`, and for characters `exactly one person`. End with the exact JSON instruction keys `{"matches_card": true, "no_text_artifacts": true, "one_person": true, "reason": ""}` and note that `one_person` is ignored for props.
- `ref_key`: `"face_refs"` for character cards, `"refs"` for prop cards; any other type raises `RefsInputError`.
- `ref_values`: return `card.face_refs` for characters, `card.refs` for props; non-list values are treated as `[]`.
- `ref_path`: return `film.root / "cards/refs" / f"{card.id}.jpg"`.
- `find_ref_line`: decode `card_path.read_bytes()` as UTF-8; require a front-matter block beginning with `---` and ending at the next `---`; regex-match the exact key line with pattern `^(?P<lead>[ \t]*<key>:[ \t]*)(?P<value>[^#\r\n]*?)(?P<trail>[ \t]*)(?P<comment>#.*)?(?P<newline>\r?\n)?$`; return `(line_index, match)`. Missing front matter, unclosed front matter, or missing key line raises `RefsInputError`.
- `build_plan`: call `selected_ids` and `resolve_cards`; for each card, if `ref_values(card)` is truthy append to `skipped`; else compute `target = ref_path(...)`, and if `target.exists() and not force` append to `exists`; else build the image and vision prompts, call `lint_prompt(image_prompt, terms)` and `lint_prompt(vision_prompt, terms)`, call `find_ref_line(card.path, ref_key(card))`, and append a `RefPlan`. Return `(plans, skipped, exists)`. This function performs no writes.

**Definition of done:**
- [ ] `tests/test_refs.py`, `test_read_script_missing_or_invalid_raises_refs_input_error`: with `vault`, `load_film("films/001-walter-dad")`; missing `book/script.json` and invalid JSON each raise `RefsInputError`; assert no `cards/refs` directory is created.
- [ ] `tests/test_refs.py`, `test_selected_ids_unique_in_panel_order`: feed duplicate character ids and duplicate prop ids across two panels; assert unique characters and props in first-seen order, characters first.
- [ ] `tests/test_refs.py`, `test_character_image_prompt_contains_card_text_style_neutral_and_views`: use the real `dad-v2` card from `vault`; assert `card.prompt_text`, the style token, `neutral background`, `front`, `three-quarter`, and `side` appear.
- [ ] `tests/test_refs.py`, `test_prop_image_prompt_lists_every_form_and_emblem`: use the real `bag-chevron` card; `forms = prop_forms(card)` is non-empty; every form appears in `prop_image_prompt(card, forms)`, and `emblem` appears.
- [ ] `tests/test_refs.py`, `test_style_prompts_for_card_uses_scene_styles_in_order`: a script using `dad-v2` in scenes `1` and `2A` returns `[film.cards["2p5d-ink"].prompt_text]` once.
- [ ] `tests/test_refs.py`, `test_build_plan_builds_plans_and_does_not_write`: create `book/script.json` selecting `dad-v2` and `bag-chevron`; `build_plan(..., force=False, terms=...)` returns two plans, no `cards/refs` directory exists, and both card files are byte-identical to before.
- [ ] `tests/test_refs.py`, `test_build_plan_skips_non_empty_refs_and_existing_sheets`: edit the dad card line to `face_refs: ["personal.jpg"]`; precreate `cards/refs/bag-chevron.jpg`; `build_plan` returns no plans, `skipped == [dad_card]`, `exists == [bag_card]`.
- [ ] `tests/test_refs.py`, `test_build_plan_raises_blocked_term_before_writes`: inject `Ben Stiller` into the dad prompt text; `build_plan` raises `BlockedTerm` with `.term == "Ben Stiller"`; assert no `cards/refs` directory.
- [ ] `tests/test_refs.py`, `test_build_plan_missing_selected_card_raises`: script selects unknown `nobody`; `build_plan` raises `RefsInputError`.
- [ ] `tests/test_refs.py`, `test_build_plan_no_panels_returns_empty`: script `{"scenes": []}` returns `([], [], [])`.
- [ ] All tests use `vault` and `tmp_path`; `monkeypatch.chdir` and env cleanup are provided by `tests/conftest.py`; no background threads or servers.

**Verify:**
```bash
python -m pytest tests/test_refs.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Generate, vision-check, retry and record
<!-- phase: 3 -->
<!-- targets: vdlc/refs.py, tests/test_refs.py -->
<!-- frozen: requirements.txt, tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_gemini.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_report.py, tests/test_script.py, tests/test_vault.py, vdlc/__init__.py, vdlc/__main__.py, vdlc/canvas.py, vdlc/config.py, vdlc/gemini.py, vdlc/lint.py, vdlc/ollama.py, vdlc/report.py, vdlc/script.py, vdlc/vault.py -->

**Goal:** A reviewer can run `refs_film` directly and see generated/retried/failed/skipped/exists/forced cards, exact JPEG output, and byte-identical card text except the one ref line.

**Changes:**
- `vdlc/refs.py`: add imports `base64`, `io`, `os`, `Callable`, `Image`, `ImageOps`, `BlockedTerm, blocklist` from `vdlc.lint`, `load_config` from `vdlc.config`, `generate` from `vdlc.gemini`, `chat` from `vdlc.ollama`, `Report` from `vdlc.report`, and `load_film` from `vdlc.vault`.
- Add exactly:
  ```python
  def vision_passed(card: Card, reply: dict) -> tuple[bool, str]
  def save_sheet_jpeg(raw: bytes, target: Path) -> None
  def set_ref_value(card_path: Path, key: str, value: str) -> None
  def refs_film(
      film_path: str | Path,
      force: bool = False,
      image_post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
      vision_post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
  ) -> tuple[Report, bool]
  ```
- `vision_passed`: reply must be a dict. Pass only when `reply.get("matches_card") is True` and `reply.get("no_text_artifacts") is True`; for `card.type == "character"` also require `reply.get("one_person") is True`. Return `(False, reason)` with `reason = str(reply.get("reason", ""))` when failing. For props, `one_person` is ignored.
- `save_sheet_jpeg`: open `Image.open(io.BytesIO(raw))`, convert to RGB, `ImageOps.fit(image, (1536, 1024), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))`, create `target.parent`, save to `target.with_name(target.name + ".tmp")` with `format="JPEG", quality=85`, then `os.replace(tmp, target)`.
- `set_ref_value`: read `card_path.read_bytes().decode("utf-8")`, split with `splitlines(keepends=True)`, call `find_ref_line(card_path, key)`, replace only that line with `match.group("lead") + '["' + value + '"]' + match.group("trail") + (match.group("comment") or "") + (match.group("newline") or "")`, write bytes with UTF-8. The value passed is `cards/refs/<card.id>.jpg`.
- `refs_film`: create `Report(f"VDLC refs: {film_path}")`; call `load_film(film_path)`; call `read_script`; call `blocklist(film.root)`; call `build_plan(film, script, force, terms)`. Catch only `BlockedTerm`, add `report.add("fail", "ip-blocklist", f"blocked term {exc.term}")`, and return `(report, False)`. Let `RefsInputError` and `FileNotFoundError` propagate to `main`.
- `refs_film` reports each card in `skipped` as `report.add("ok", f"{card.type} {card.id}", "skipped: existing personal refs")`; each card in `exists` as `report.add("ok", f"{card.type} {card.id}", "exists")`.
- For each `RefPlan`: loop `for attempt in range(3)`. Call `raw = generate(plan.image_prompt, [], "3:2", "1K", post_json=image_post_json)`. Encode `base64.b64encode(raw).decode("ascii")`. Call `chat(plan.vision_prompt, cfg.vision_model, images=[encoded], as_json=True)` when `vision_post_json is None`, otherwise pass `post_json=vision_post_json`. Call `vision_passed(plan.card, reply)`. On pass, `save_sheet_jpeg(raw, plan.target)`, `set_ref_value(plan.card.path, plan.key, f"cards/refs/{plan.card.id}.jpg")`, add `report.add("ok", f"{plan.card.type} {plan.card.id}", "generated")`, and break. If all three fail, set `clean = False`, add `report.add("fail", f"{plan.card.type} {plan.card.id}", f"vision check failed after 3 generations: {reason}")`, and leave that card and any previous sheet unchanged.
- Continue processing remaining plans after one card fails; return `(report, clean)` where `clean` is false if any plan failed.

**Definition of done:**
- [ ] `tests/test_refs.py`, `test_refs_film_character_writes_3x2_jpeg_and_only_face_refs_line`: use `vault`, create `book/script.json` with `dad-v2` in one panel; fake `generate` returns a small JPEG; fake `chat` returns `{"matches_card": True, "no_text_artifacts": True, "one_person": True, "reason": ""}`. Monkeypatch `PIL.Image.Image.save` to record `format` and `quality` while calling the real save. Assert `refs_film` returns `clean=True`, `cards/refs/dad-v2.jpg` opens as JPEG, size is `(1536, 1024)`, recorded `format == "JPEG"`, recorded `quality == 85`, the `face_refs:` line now contains `["cards/refs/dad-v2.jpg"]`, any trailing `# comment` is unchanged, and every other line is byte-identical.
- [ ] `tests/test_refs.py`, `test_refs_film_prop_writes_3x2_jpeg_and_only_refs_line`: same pattern with `bag-chevron`; fake vision reply may omit `one_person`. Assert `refs:` line contains `["cards/refs/bag-chevron.jpg"]`, other lines byte-identical, JPEG 3:2 quality 85.
- [ ] `tests/test_refs.py`, `test_refs_film_retries_vision_twice_and_writes_on_third_attempt`: fake vision returns fail, fail, pass; assert `generate` was called 3 times, sheet exists, card updated, `clean=True`.
- [ ] `tests/test_refs.py`, `test_refs_film_fails_after_three_generations_without_writing`: fake vision fails all three; assert `generate` called 3 times, no sheet, card bytes unchanged, `clean=False`, report contains a `fail` row.
- [ ] `tests/test_refs.py`, `test_refs_film_skips_non_empty_refs_even_with_force`: edit dad `face_refs` to `["personal.jpg"]`; script selects dad; fake `generate`/`chat` raise if called; call `refs_film(..., force=True)`; assert `clean=True`, no sheet, card bytes unchanged, report note contains `skipped`.
- [ ] `tests/test_refs.py`, `test_refs_film_reports_exists_without_force`: precreate `cards/refs/dad-v2.jpg`; fake `generate`/`chat` raise if called; call without force; assert `clean=True`, sheet bytes unchanged, card bytes unchanged, report note contains `exists`.
- [ ] `tests/test_refs.py`, `test_refs_film_force_regenerates_and_replaces_after_pass`: precreate old sheet; fake `generate` returns a different JPEG; fake vision passes; call `force=True`; assert sheet bytes differ from old, card updated, `clean=True`.
- [ ] `tests/test_refs.py`, `test_refs_film_no_panels_is_ok_and_writes_nothing`: script `{"scenes": []}`; fake senders raise if called; assert `clean=True`, no `cards/refs` directory, card bytes unchanged.
- [ ] `tests/test_refs.py`, `test_refs_film_missing_or_invalid_script_raises_refs_input_error`: missing `book/script.json` and invalid JSON each raise `RefsInputError`; no sheets.
- [ ] `tests/test_refs.py`, `test_refs_film_blocked_term_writes_no_sheet_or_card_change`: inject `Ben Stiller` into dad prompt text; fake senders raise if called; `refs_film` returns `clean=False`, report mentions `blocked term Ben Stiller`, no `cards/refs` directory, card bytes unchanged.
- [ ] All tests use `vault` and `tmp_path`; fake senders are local functions; no thread, server or temp-file teardown beyond `tmp_path`.

**Verify:**
```bash
python -m pytest tests/test_refs.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: CLI dispatch, summary and integration
<!-- phase: 4 -->
<!-- targets: vdlc/__main__.py, tests/test_refs_cli.py -->
<!-- frozen: requirements.txt, tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_gemini.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_refs.py, tests/test_report.py, tests/test_script.py, tests/test_vault.py, vdlc/__init__.py, vdlc/canvas.py, vdlc/config.py, vdlc/gemini.py, vdlc/lint.py, vdlc/ollama.py, vdlc/refs.py, vdlc/report.py, vdlc/script.py, vdlc/vault.py -->

**Goal:** A reviewer can run the real `python -m vdlc refs films/<film>` command surface and see exit codes 0/1/2 and the appended GitHub summary.

**Changes:**
- `vdlc/__main__.py`: import `RefsInputError, refs_film` from `vdlc.refs`. In `build_parser()`, add `refs = commands.add_parser("refs", help="Draw reference sheets for characters and props used by the script.")`, `refs.add_argument("film")`, and `refs.add_argument("--force", action="store_true")`.
- In `main(argv)`, add `elif args.command == "refs": report, clean = refs_film(args.film, force=args.force)`.
- Extend the existing `except (FileNotFoundError, CanvasInputError)` to also catch `RefsInputError`; keep the existing behavior of building a `Report("VDLC")`, adding `report.add("fail", "input", str(exc))`, calling `report.emit()`, and returning `2`. Keep final `report.emit(); return 0 if clean else 1`.
- `tests/test_refs_cli.py` (new): use `vault`, `tmp_path`, and `monkeypatch`. Use a helper to write `book/script.json` selecting `dad-v2` and `bag-chevron`, and helpers to build small JPEG bytes with Pillow.

**Definition of done:**
- [ ] `tests/test_refs_cli.py`, `test_build_parser_accepts_refs_and_force`: `build_parser().parse_args(["refs", "films/001-walter-dad", "--force"])` has `command == "refs"`, `film == "films/001-walter-dad"`, `force is True`.
- [ ] `tests/test_refs_cli.py`, `test_main_refs_returns_0_and_appends_report_to_summary`: with `vault`, create `book/script.json`; monkeypatch `vdlc.refs.generate` to return a small JPEG and `vdlc.refs.chat` to return `{"matches_card": True, "no_text_artifacts": True, "one_person": True, "reason": ""}`; set `GITHUB_STEP_SUMMARY` to `tmp_path / "summary.md"`; call `main(["refs", "films/001-walter-dad"])`; assert return `0`, sheet exists, summary text contains `VDLC refs` and `generated`.
- [ ] `tests/test_refs_cli.py`, `test_main_refs_missing_script_returns_2`: with `vault`, remove any `book/script.json`; call `main(["refs", "films/001-walter-dad"])`; assert return `2` and no `cards/refs` directory.
- [ ] `tests/test_refs_cli.py`, `test_main_refs_vision_failure_returns_1`: create script and monkeypatch `vdlc.refs.generate` to return a small JPEG and `vdlc.refs.chat` to return `{"matches_card": False, "no_text_artifacts": True, "one_person": True, "reason": "bad"}` for all calls; call `main(["refs", "films/001-walter-dad"])`; assert return `1` and no sheet.
- [ ] `tests/test_main.py` remains unchanged and passes alongside the new CLI tests; `monkeypatch` restores `GITHUB_STEP_SUMMARY` via the existing autouse fixture.

**Verify:**
```bash
python -m pytest tests/test_main.py tests/test_refs_cli.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Front-matter rewriting could alter bytes outside the one ref line; Phase 3’s line-by-line byte comparison catches it.
- Gemini response parsing could miss a valid image block; Phase 1’s multi-image response test catches it.
- JPEG quality/aspect could drift; Phase 3 records the Pillow save kwargs and asserts `(1536, 1024)`.
- Style resolution or script schema could differ from the real files; Phase 2’s real-card and real-scene tests catch it.
- Vision reply keys are an assumption; Phase 3 fakes the exact documented keys and tests both pass/fail paths.
- Blocklist preflight could write earlier cards before a later blocked card; Phase 3’s blocked-term test asserts no writes.
- CLI dispatch could regress existing commands; Phase 4 runs `tests/test_main.py` with the new CLI tests.

## Open questions
- Assumed orchestration module/function names are `vdlc/refs.py` and `refs_film`; the CLI contract remains `python -m vdlc refs films/<film>`.
- Assumed vision reply schema is `{"matches_card": bool, "no_text_artifacts": bool, "one_person": bool, "reason": str}`; props ignore `one_person`.
- Assumed style tokens are the unique style cards linked by scenes whose panels use the selected card, in script scene order; no resolvable style is bad input exit 2.
- Assumed prop forms are read from the first `| Form |` Markdown table; no rows is bad input exit 2.
- Assumed the front-matter value is a double-quoted YAML flow sequence `["cards/refs/<id>.jpg"]`, preserving the trailing comment and newline; missing key line is bad input exit 2.
- Assumed saved sheets are fitted to exactly `1536x1024` (3:2) at JPEG quality 85.
- Assumed a card that still fails after three generations leaves that card and any earlier sheet unchanged, reports `fail`, and the command continues other cards then exits 1.
- Assumed `gemini.generate`’s `kind` value is unused and this stage passes `refs=[]`.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/004-vdlc-book-piece-4-reference-sheets/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/004-vdlc-book-piece-4-reference-sheets`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

