<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-3@bc4b3d5 -->
## Approach
Add a new `vdlc/script.py` stage that loads the film with the existing vault API, asks `VDLC_TEXT_MODEL` once per scene through the injectable `chat(..., post_json=...)` path, builds the exact `script.json` contract, validates structure and content, and writes readable `script.md`; extend `vdlc/__main__.py` with the `script` subcommand.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| Running `python -m vdlc script films/<film>` writes both `book/script.json` and `book/script.md`; `script.md` is readable Markdown with one heading per scene. | 1, 15 | 1, 4 |
| `script.json` matches the required shape with `film`, `title`, `logline`, ordered `scenes`, and panels whose ids are `<scene>-p<n>`; each scene has 1–4 panels and the film has at most 20 panels in all. | 2, 3, 4, 5 | 1, 2 |
| Each scene is generated from one `VDLC_TEXT_MODEL` call using the logline, scene file, its cards’ prompt text, and the previous scene’s panels; narration is English and at most 40 words; dialogue keeps the scene file’s lines, with Chinese staying Chinese and an English `gloss`. | 11, 12, 13, 14 | 1, 3 |
| Each panel’s `shot` describes only framing, action, and setting; character, prop, and style words are not written into `shot`, and every `shot` passes prompt lint. | 9, 10 | 3 |
| Validation rejects unknown card ids, invalid ids or limits, and blocked terms; tests with fake replies cover valid files and those failure cases. | 6, 7, 8, 9, 10, 13, 14 | 2, 3 |
| The existing tests still pass. | 19 | 1–4; final whole-suite run |

## Phase 1: Generate and write the happy-path script

<!-- phase: 1 -->
<!-- targets: vdlc/script.py, vdlc/__main__.py, tests/test_script.py -->
<!-- frozen: tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_report.py, tests/test_vault.py, vdlc/canvas.py, vdlc/config.py, vdlc/lint.py, vdlc/ollama.py, vdlc/report.py, vdlc/vault.py -->

**Goal:** A fake-reply run writes both output files with one panel per scene, six model calls, and every prompt contains the required scene context.

**Changes:**
- `vdlc/script.py`: create the module with:
  - Imports: `json`, `re`, `Path`, `Callable` from `typing`, `load_config` from `vdlc.config`, `BlockedTerm`, `blocklist`, `lint_prompt` from `vdlc.lint`, `chat`, `post_json` from `vdlc.ollama`, `Report` from `vdlc.report`, and `Card`, `Film`, `Scene`, `load_film` from `vdlc.vault`.
  - Constants: `MAX_PANELS_PER_SCENE = 4`, `MAX_PANELS_PER_FILM = 20`, `MAX_NARRATION_WORDS = 40`.
  - `def _link_id(link: str) -> str`: extract the id inside a `[[id]]` wiki link, otherwise return the stripped input.
  - `def _film_meta(film: Film) -> tuple[str, str]`: find the text node with `id == "title"` in `film.canvas`, or the first text node whose text starts with `# `; set `title` to the heading after `# ` up to `·` if present, else `film.path.name`; set `logline` to the first non-empty paragraph after the heading, stopping at a blank line or a line starting with `Status colours`; return `(title, logline)`.
  - `def _prop_forms_text(card: Card) -> str`: read `card.path` text and return rows from the Markdown table whose header starts with `| Form`, joining non-empty cells with `" | "`; return the full card text if no rows are found.
  - `def _card_prompt_text(card: Card) -> str`: return `(card.prompt_text or "").strip()` if non-empty, else `_prop_forms_text(card)`, else `card.id`.
  - `def _linked_cards(film: Film, scene: Scene) -> list[Card]`: resolve `scene.character`, `scene.prop`, and `scene.style` through `_link_id` and `film.cards.get(...)`; return existing cards in that order without duplicates.
  - `def _prompt_for_scene(film: Film, scene: Scene, logline: str, previous_panels: list[dict]) -> str`: join prompt parts with `"\n\n"`; include `Film logline: {logline}`, `Scene file:\n{scene.path.read_text(encoding="utf-8")}`, `Linked cards:\n` plus `### Card {card.id}` and `_card_prompt_text(card)` per linked card; only when `previous_panels` is non-empty add `Previous scene panels:\n` plus `json.dumps(previous_panels, ensure_ascii=False, indent=2)`; finish with instructions requiring JSON `{"panels": [...]}`, 1–4 panels, ids `<scene>-p<n>` with consecutive 1-based `n`, English narration at most 40 words, dialogue lines copied exactly from the scene file with `speaker`, `line`, `gloss`, `shot` limited to framing/action/setting, `characters` as character card ids, and `props` as `{id, form}` prop card ids.
  - `def _reply_panels(reply: dict) -> list[dict]`: raise `ValueError("reply has no panels list")` unless `reply` is a dict and `reply["panels"]` is a list; return only dict items from that list.
  - `def _panel_item(raw: dict) -> dict`: return exactly `{"id": str(raw.get("id") or ""), "narration": str(raw.get("narration") or ""), "dialogue": [...], "shot": str(raw.get("shot") or ""), "characters": [str(item) ...], "props": [{"id": str(...), "form": str(...)} ...]}`; dialogue items are `{"speaker": str(...), "line": str(...), "gloss": str(...)}` and ignore non-dict dialogue/prop entries.
  - `def _script_json(film: Film, title: str, logline: str, scene_panels: list[tuple[Scene, list[dict]]]) -> dict`: return `{"film": film.path.name, "title": title, "logline": logline, "scenes": [{"scene": scene.scene, "title": scene.title, "layer": scene.layer, "panels": panels} ...]}`.
  - `def _markdown(data: dict) -> str`: produce no `#` or `###` headings; use bold title/logline at top, exactly one `## Scene {scene} · {title} ({layer})` heading per scene, and for each panel bold `**Panel {id}**`, narration text, dialogue lines as `- {speaker}: {line}` with `  - Gloss: {gloss}`, and `Shot: {shot}`.
  - `def _validate_structure(report: Report, film: Film, scene_panels: list[tuple[Scene, list[dict]]]) -> bool`: return `True` in this phase.
  - `def _validate_content(report: Report, film: Film, scene_panels: list[tuple[Scene, list[dict]]], terms: list[str]) -> bool`: return `True` in this phase.
  - `def script_film(film_path: str | Path, force: bool = False, post_json: Callable[[str, dict[str, str], dict], dict] | None = None) -> tuple[Report, bool]`: call `load_film(film_path)`, create `Report(f"VDLC script: {film_path}")`, resolve `json_path = film.path / "book/script.json"` and `md_path = film.path / "book/script.md"`, get `title, logline = _film_meta(film)`, fail with `report.add("fail", "logline", "missing film logline")` if `logline.strip()` is empty, sort scenes by `(scene.order, scene.scene)`, fail with `report.add("fail", "scenes", "no scenes")` if empty, get `terms = blocklist(film.root)`, `cfg = load_config()`, and `post_json_fn = post_json if post_json is not None else globals()["post_json"]`; for each scene build the prompt, call `lint_prompt(prompt, terms)` before any request, convert `BlockedTerm` to `report.add("fail", f"scene {scene.scene} prompt", f"blocked term {exc.term}")` and return `(report, False)`, call `chat(prompt, model=cfg.text_model, images=(), as_json=True, post_json=post_json_fn)`, convert `ValueError` from `_reply_panels` to a `scene ...` fail and return `(report, False)`, store `[_panel_item(raw) for raw in raw_panels]`, and pass each scene’s normalised panels as `previous_panels` for the next scene; after the loop call `_validate_structure(...)` and `_validate_content(...)`, return `(report, False)` if either fails; otherwise build `data = _script_json(...)`, `json_path.parent.mkdir(parents=True, exist_ok=True)`, write JSON with `json.dumps(data, ensure_ascii=False, indent=2) + "\n"` and Markdown with `_markdown(data)`, add `report.add("ok", "script", f"{len(scenes)} scenes, {total_panels} panels")`, and return `(report, True)`.
- `vdlc/__main__.py`: import `script_film`; in `build_parser()` add `script = commands.add_parser("script", help="Write book/script.json and book/script.md from scenes.")`, `script.add_argument("film")`, and `script.add_argument("--force", action="store_true")`; in `main()` dispatch `elif args.command == "script": report, clean = script_film(args.film, force=args.force)` before the existing `else: return 2`.
- `tests/test_script.py`: add the Phase 1 tests below and private helpers `_fake_post(replies)` returning `{"message": {"content": json.dumps(reply)}}` while appending `(url, headers, body)` to a list, `_valid_reply(scene, panel_count=1)` building ids `f"{scene.scene}-p{index}"`, English narration `"A quiet morning passes in a few steady moments."`, dialogue from `scene.dialogue` with a non-empty `"English gloss."`, shot `"Static composition of a rectangle and a line."`, and card ids from `_link_id(scene.character)` / `_link_id(scene.prop)`.

**Definition of done:**
- [ ] `tests/test_script.py`, test `test_phase1_valid_run_writes_script_outputs`: monkeypatch `VDLC_TEXT_MODEL` to `fake-text`, call `script_film(film_path, post_json=fake)` with one fake reply per scene, assert `clean is True`, both `book/script.json` and `book/script.md` exist, JSON has `film == "001-walter-dad"`, `title == "001 walter-dad"`, the exact canvas logline, scenes ordered by `order`, one panel per scene with id `<scene>-p1`, dialogue lines equal to `scene.dialogue` in order, each gloss non-empty, and `script.md` contains exactly one line starting with `## Scene` per scene plus every narration, shot, and dialogue line.
- [ ] `tests/test_script.py`, test `test_phase1_prompt_contract_one_call_per_scene_and_previous_panels`: capture fake calls, assert exactly `len(film.scenes)` calls, every URL is `https://ollama.com/api/chat`, every body has `model == "fake-text"`, `stream is False`, `format == "json"`, every prompt contains the logline, the exact `scene.path.read_text(encoding="utf-8")`, and `film.cards["dad-v2"].prompt_text`; assert the first prompt does not contain `"Previous scene panels"` and the second prompt contains the first panel id.

**Verify:**
```bash
python -m pytest tests/test_script.py -v -k "phase1"
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Validate panel structure, ids, limits, and card ids

<!-- phase: 2 -->
<!-- targets: vdlc/script.py, tests/test_script.py -->
<!-- frozen: tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_report.py, tests/test_vault.py, vdlc/__main__.py, vdlc/canvas.py, vdlc/config.py, vdlc/lint.py, vdlc/ollama.py, vdlc/report.py, vdlc/vault.py -->

**Goal:** Invalid panel counts, invalid or duplicate ids, missing card ids, and the 20-panel film cap all fail before any output file is written.

**Changes:**
- `vdlc/script.py`: replace the `_validate_structure` stub with an implementation that returns `False` when any row is added with status `fail`, and otherwise `True`. It must:
  - Accumulate `total = sum(len(panels) for _, panels in scene_panels)`.
  - For each scene, if `len(panels) < 1 or len(panels) > MAX_PANELS_PER_SCENE`, add `report.add("fail", f"scene {scene.scene} panel limit", f"{len(panels)} panels (allowed 1-4)")`.
  - Collect `actual = [str(panel.get("id") or "") for panel in panels]`; for each repeated id add `report.add("fail", f"scene {scene.scene} panel id", f"duplicate {panel_id}")`.
  - For each `index, panel in enumerate(panels, start=1)`, compare `panel.get("id")` to expected `f"{scene.scene}-p{index}"`; on mismatch add `report.add("fail", f"scene {scene.scene} panel id", f"invalid {panel.get('id')} (expected {expected})")`.
  - For each `card_id` in `panel.get("characters", [])`, require `film.cards.get(str(card_id))` exists and has `.type == "character"`; otherwise add `report.add("fail", f"scene {scene.scene} character", f"unknown card id {card_id}")`.
  - For each `prop` in `panel.get("props", [])`, take `prop_id = str(prop.get("id") or "")`, require `film.cards.get(prop_id)` exists and has `.type == "prop"`; otherwise add `report.add("fail", f"scene {scene.scene} prop", f"unknown card id {prop_id}")`.
  - After the loop, if `total > MAX_PANELS_PER_FILM`, add `report.add("fail", "film panel limit", f"{total} panels (max 20)")`.
- `tests/test_script.py`: add the Phase 2 tests below. Reuse the Phase 1 fake helpers; for structural-failure tests use `dialogue=[]` and generic valid card ids so the failure is the structural rule under test.

**Definition of done:**
- [ ] `tests/test_script.py`, test `test_phase2_rejects_zero_panels`: replace the first scene reply with `{"panels": []}`, call `script_film(film_path, post_json=fake)`, assert `clean is False`, `report.markdown().lower()` contains `"panel limit"` and the first scene id, and neither output file exists.
- [ ] `tests/test_script.py`, test `test_phase2_rejects_five_panels`: make the first scene reply have five panels with ids `<scene>-p1` through `<scene>-p5`, assert `clean is False` and the report contains `"panel limit"`.
- [ ] `tests/test_script.py`, test `test_phase2_rejects_more_than_twenty_panels`: build fake replies with panel counts `[4, 4, 4, 4, 4, 1]` across the six scenes, assert `clean is False` and the report contains `"film panel limit"` and `"21"`.
- [ ] `tests/test_script.py`, test `test_phase2_rejects_invalid_panel_id`: set the first panel id to `"bad-id"`, assert `clean is False` and the report contains `"bad-id"`.
- [ ] `tests/test_script.py`, test `test_phase2_rejects_duplicate_panel_id`: make the first scene have two panels both with id `<scene>-p1`, assert `clean is False` and the report contains `"duplicate <scene>-p1"`.
- [ ] `tests/test_script.py`, test `test_phase2_rejects_unknown_character_card_id`: set the first panel characters to `["no-such-character"]`, assert `clean is False` and the report contains `"no-such-character"`.
- [ ] `tests/test_script.py`, test `test_phase2_rejects_unknown_prop_card_id`: set the first panel props to `[{"id": "no-such-prop", "form": "carried"}]`, assert `clean is False` and the report contains `"no-such-prop"`.

**Verify:**
```bash
python -m pytest tests/test_script.py -v -k "phase2"
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Validate shot lint, narration, dialogue, and prompt blocking

<!-- phase: 3 -->
<!-- targets: vdlc/script.py, tests/test_script.py -->
<!-- frozen: tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_report.py, tests/test_vault.py, vdlc/__main__.py, vdlc/canvas.py, vdlc/config.py, vdlc/lint.py, vdlc/ollama.py, vdlc/report.py, vdlc/vault.py -->

**Goal:** Blocked shot terms, linked card words in a shot, narration over 40 words, changed dialogue lines, and blocked prompt terms all fail without writing output files, and a blocked prompt sends no request.

**Changes:**
- `vdlc/script.py`: add `def _normalise(text: str) -> str` returning `re.sub(r"\s+", " ", str(text or "")).strip().lower()`; replace the `_validate_content` stub with an implementation that returns `False` when any row is added with status `fail`, and otherwise `True`. It must iterate each `(scene, panels)` and each `panel`:
  - `panel_id = str(panel.get("id") or "")`, `shot = str(panel.get("shot") or "")`.
  - Call `lint_prompt(shot, terms)`; on `BlockedTerm` add `report.add("fail", f"panel {panel_id} shot", f"blocked term {exc.term}")`.
  - For every card in `_linked_cards(film, scene)`, if `card.id.lower()` appears in `_normalise(shot)`, add `report.add("fail", f"panel {panel_id} shot", f"card word {card.id}")`; if `_normalise(_card_prompt_text(card))` is non-empty and appears in `_normalise(shot)`, add `report.add("fail", f"panel {panel_id} shot", f"card text {card.id}")`.
  - If `len(str(panel.get("narration") or "").split()) > MAX_NARRATION_WORDS`, add `report.add("fail", f"panel {panel_id} narration", f"more than {MAX_NARRATION_WORDS} words")`.
  - Build `actual_lines = [str(item.get("line") or "") for item in panel.get("dialogue", []) if isinstance(item, dict)]`; if `actual_lines != list(scene.dialogue)`, add `report.add("fail", f"panel {panel_id} dialogue", "lines do not match scene file")`.
  - For every dialogue item, if `line` or `gloss` is blank, add `report.add("fail", f"panel {panel_id} dialogue", "missing line or gloss")`.
- `tests/test_script.py`: add the Phase 3 tests below. Keep using valid fake replies and change one field per test.

**Definition of done:**
- [ ] `tests/test_script.py`, test `test_phase3_rejects_blocked_shot_term`: set the first panel shot to `"Ben Stiller walks through a doorway."`, assert `clean is False`, the report contains `"Ben Stiller"`, and neither output file exists.
- [ ] `tests/test_script.py`, test `test_phase3_rejects_character_card_words_in_shot`: set the first panel shot to `"Close shot of dad-v2."`, assert `clean is False` and the report contains `"dad-v2"`.
- [ ] `tests/test_script.py`, test `test_phase3_rejects_narration_over_40_words_and_accepts_40`: first call with the first panel narration set to 41 space-separated words, assert `clean is False` and the report contains `"narration"` and `"40"`; then call again with 40 space-separated words using a fresh fake, assert `clean is True`.
- [ ] `tests/test_script.py`, test `test_phase3_rejects_changed_dialogue_line`: find the first scene with non-empty `scene.dialogue`, replace the first output dialogue `line` with `"a changed line"`, assert `clean is False` and the report contains `"dialogue"` and that panel id.
- [ ] `tests/test_script.py`, test `test_phase3_blocked_prompt_sends_no_request`: append `"\nBen Stiller\n"` to the first scene file in the copied vault, use a fake `post_json` that appends to `calls` and returns a valid reply, call `script_film(film_path, post_json=fake)`, assert `clean is False`, `calls == []`, and the report contains `"Ben Stiller"`.

**Verify:**
```bash
python -m pytest tests/test_script.py -v -k "phase3"
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Skip existing output, honour `--force`, and prove CLI exit codes

<!-- phase: 4 -->
<!-- targets: vdlc/script.py, tests/test_script.py -->
<!-- frozen: tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_report.py, tests/test_vault.py, vdlc/__main__.py, vdlc/canvas.py, vdlc/config.py, vdlc/lint.py, vdlc/ollama.py, vdlc/report.py, vdlc/vault.py -->

**Goal:** Re-running without `--force` skips with `exists` and makes no model calls, `--force` overwrites both files, and missing input or a failed stage maps to exit codes 2 and 1.

**Changes:**
- `vdlc/script.py`: at the start of `script_film`, after `film = load_film(film_path)` and report creation, define `json_path = film.path / "book/script.json"` and `md_path = film.path / "book/script.md"`; if `not force` and either path exists, add `report.add("ok", "script", "exists")` and return `(report, True)` before reading title/logline, blocklist terms, config, or calling `chat`. Keep the existing write path so `force=True` overwrites both files.
- `tests/test_script.py`: add the Phase 4 tests below; import `main` from `vdlc.__main__` and `Report` from `vdlc.report`.

**Definition of done:**
- [ ] `tests/test_script.py`, test `test_phase4_existing_output_skips_without_calls`: run once with valid fake replies, then call `script_film(film_path, post_json=bad_fake)` where `bad_fake` raises if called; assert `clean is True`, `report.markdown().lower()` contains `"exists"`, and `bad_calls == []`.
- [ ] `tests/test_script.py`, test `test_phase4_either_output_exists_skips`: run once, delete `book/script.md`, call again with `bad_fake`, assert `clean is True`, report contains `"exists"`, and `bad_calls == []`.
- [ ] `tests/test_script.py`, test `test_phase4_force_overwrites_both_outputs`: run once, write `"sentinel"` into both output files, call `script_film(film_path, force=True, post_json=valid_fake)`, assert `clean is True`, both files no longer contain `"sentinel"`, and `json.loads(script.json)` has the expected top-level keys.
- [ ] `tests/test_script.py`, test `test_phase4_missing_film_or_scenes_exit_2`: assert `main(["script", str(vault / "films/missing")]) == 2`; create `(vault / "films/empty").mkdir()` and assert `main(["script", str(vault / "films/empty")]) == 2`.
- [ ] `tests/test_script.py`, test `test_phase4_main_maps_script_failure_to_exit_1`: monkeypatch `vdlc.__main__.script_film` to return `(Report("test"), False)`, assert `main(["script", "anything"]) == 1`.

**Verify:**
```bash
python -m pytest tests/test_script.py -v -k "phase4"
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The film title/logline parser depends on the `story.canvas` text node with `id == "title"` and the paragraph before `Status colours`; the Phase 1 valid-run assertion on the exact logline catches a bad parse.
- Validating consecutive 1-based panel ids is stricter than only matching `<scene>-p<n>`; the prompt instructs the model and Phase 2’s invalid/duplicate tests keep the rule visible.
- The prop prompt text is parsed from the card’s `| Form |` table; if the table format changes, Phase 1’s prompt-content assertion for a known linked card may not be enough, so the prompt builder falls back to the whole card text.
- The shot card-word check uses linked card ids and exact card prompt/form text, not a semantic classifier; Phase 3’s `dad-v2` test proves the exact-card-id rule, while the prompt instructs the model not to write card prose.
- Phase 1 and Phase 2 write no files on validation failure; if a later phase accidentally writes before validation, the Phase 2/3 tests asserting `not json_path.exists()` and `not md_path.exists()` catch it.

## Open questions
- Film title/logline source: assumed from `story.canvas` text node `id == "title"`; `title` is the heading before `·` (falling back to the film folder name) and `logline` is the first paragraph after the heading. If missing, `script_film` fails with exit 1 through its report.
- Markdown layout: assumed scene headings `## Scene <scene> · <title> (<layer>)` and bold panel labels, so heading count equals scene count and no panel heading is mistaken for a scene heading.
- Dialogue preservation: assumed `Scene.dialogue` is the ordered list of authored lines after bullet stripping; output dialogue `line` values must match that list in order, while `speaker` and `gloss` remain model-generated fields.
- Panel ids: assumed `<n>` starts at 1 and is consecutive per scene.
- Existing output: assumed either `script.json` or `script.md` existing is enough to skip unless `--force` is passed.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/003-vdlc-book-piece-3-script/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/003-vdlc-book-piece-3-script`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

