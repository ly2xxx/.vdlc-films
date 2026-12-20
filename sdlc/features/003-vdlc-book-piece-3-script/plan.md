<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-3@218bcb6 -->
## Approach
Add a self-contained `vdlc/script.py` that reuses the existing vault, config, ollama, lint and report APIs, plus a `script` subcommand. Build pure helpers and validators first, then wire `script_film` to make one fake-injectable text-model call per scene and write both outputs only after every scene validates, then dispatch through `main` with the existing exit-code mapping.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| Running `python -m vdlc script films/<film>` writes both `book/script.json` and `book/script.md`; `script.md` is readable Markdown with one heading per scene. | 1, 2, 3, 4, 29, 30, 31 | Phase 2 for output/skip/force/zero-scene logic; Phase 3 for CLI dispatch and exit codes |
| `script.json` matches the required shape with `film`, `title`, `logline`, ordered `scenes`, and panels whose ids are `<scene>-p<n>`; each scene has 1–4 panels and the film has at most 20 panels in all. | 5, 6, 7, 8, 9, 10, 12, 13, 30 | Phase 1 validators; Phase 2 generation and writes |
| Each scene is generated from one `VDLC_TEXT_MODEL` call whose prompt uses the scene’s `## Action` and `## Dialogue` sections (not the raw scene file text), the logline, its cards’ prompt text, and the previous scene’s panels; narration is English and at most 40 words; dialogue comes from the scene file’s Dialogue bullets, is spread across the scene’s panels, keeps Chinese as Chinese, and has an English `gloss`. | 18, 19, 20, 21, 22, 23, 24, 25, 26, 28 | Phase 1 prompt/validators; Phase 2 calls and output |
| Each panel’s `shot` describes only framing, action, and setting; character, prop, and style words are not written into `shot`, and every `shot` passes prompt lint. | 16, 27 | Phase 1 instruction/validator; Phase 2 lint before write |
| Validation rejects unknown card ids, invalid ids or limits, and blocked terms; tests with fake replies cover valid files and those failure cases. | 8, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21 | Phase 1 validators; Phase 2 no-write orchestration |
| The existing tests still pass. | 32 | Phase 3 and final verification |

## Phase 1: Script inputs, prompt, and reply validation
<!-- phase: 1 -->
<!-- targets: vdlc/script.py, tests/test_script.py -->
<!-- frozen: tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_report.py, tests/test_vault.py, vdlc/__main__.py, vdlc/vault.py, cards/**, films/** -->

**Goal:** A reviewer can call the new pure helpers and see that title/logline extraction, scene-prompt construction, and per-scene reply validation match the spec.

**Changes:**
- `vdlc/script.py` (new): add these imports and constants:
  - `import json`, `import re`, `from pathlib import Path`, `from collections.abc import Callable`, `from typing import Any`.
  - `from vdlc.config import load_config`
  - `from vdlc.lint import BlockedTerm, blocklist, lint_prompt`
  - `from vdlc.ollama import chat, post_json`
  - `from vdlc.report import Report`
  - `from vdlc.vault import Card, Film, Scene, load_film`
  - `MAX_PANELS = 20`, `MAX_SCENE_PANELS = 4`, `MAX_NARRATION_WORDS = 40`.
  - `HAN_PATTERN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")`.
  - `PANEL_KEYS = ("id", "narration", "dialogue", "shot", "characters", "props")`, `DIALOGUE_KEYS = ("speaker", "line", "gloss")`, `PROP_KEYS = ("id", "form")`.
- `vdlc/script.py`: add `class ScriptValidationError(ValueError): pass`.
- `vdlc/script.py`: implement `def has_han(text: str) -> bool` returning `bool(HAN_PATTERN.search(text))`.
- `vdlc/script.py`: implement `def _require_exact_keys(value: object, keys: tuple[str, ...], label: str) -> None`; if `value` is not a `dict` or `set(value) != set(keys)`, raise `ScriptValidationError(f"{label} keys must be {', '.join(keys)}")`.
- `vdlc/script.py`: implement `def dialogue_lines(section: str) -> list[str]`: for each line whose `.strip()` starts with `"- "`, take `line.strip()[2:].strip()`; skip empty strings; preserve order.
- `vdlc/script.py`: implement `def extract_title_logline(canvas: dict | None) -> tuple[str, str]`:
  - Require a `dict` with a `nodes` list and a node where `node.get("id") == "title"`; otherwise raise `ScriptValidationError("story.canvas has no title node")`.
  - Read `str(node.get("text", ""))`, find the first line starting with `"# "`; if none raise `ScriptValidationError("title node has no heading")`.
  - `title = heading[2:].strip()`; if `" · "` is in `title`, keep only the part before the first `" · "`.
  - Return the first non-empty stripped line strictly after that heading as `logline`; if none raise `ScriptValidationError("title node has no logline paragraph")`.
- `vdlc/script.py`: implement `def _wiki_id(link: str) -> str` using `re.search(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", link)`; return the captured id stripped, else `link.strip()`.
- `vdlc/script.py`: implement `def scene_cards(scene: Scene, film: Film) -> list[Card]`: for fields `("character", "prop", "style")`, skip empty links; call `film.resolve_link(link)`; on `KeyError` raise `ScriptValidationError(f"scene {scene.scene} {field} unresolved link {link}")`; return cards in that order.
- `vdlc/script.py`: implement `def validate_scene_links(scene: Scene, film: Film) -> None` as `scene_cards(scene, film)` for its validation side effect.
- `vdlc/script.py`: implement `def scene_prompt(scene: Scene, film: Film, title: str, logline: str, previous_panels: list[dict]) -> str`:
  - Call `scene_cards(scene, film)`; include each card as `"{card.type} card {card.id} prompt text:\n{card.prompt_text}"`.
  - Include `title`, `logline`, `scene.scene`, `scene.title`, `scene.layer`, `scene.action`, `scene.dialogue`, and `json.dumps(previous_panels, ensure_ascii=False, indent=2)`.
  - Do not use `scene.body`, `scene.prompt_text`, or `scene.ad_slots`.
  - Include exact instructions that the reply is `{"panels": [...]}`, each scene has 1–4 panels, ids are `"{scene.scene}-p<n>"`, narration is English at most 40 words, dialogue lines must match the Dialogue bullets exactly in order, each gloss is English, and: `"Each panel shot must describe only framing, action, and setting. Do not write character, prop, or style words in shot; those are added later from the cards."`
- `vdlc/script.py`: implement `def validate_static_prompts(film: Film, terms: list[str]) -> None`: for each scene, call `validate_scene_links(scene, film)`, then `lint_prompt("\n".join([scene.action, scene.dialogue] + [card.prompt_text for card in scene_cards(scene, film)]), terms)`.
- `vdlc/script.py`: implement `def validate_panels(scene: Scene, reply: dict, film: Film, terms: list[str]) -> list[dict]`:
  - Require `reply` dict and `reply.get("panels")` list; require `1 <= len(panels) <= MAX_SCENE_PANELS`, else raise `ScriptValidationError(f"scene {scene.scene} has {len(panels)} panels; expected 1-4")`.
  - For each panel `i` from 1, require exact `PANEL_KEYS`; require `id == f"{scene.scene}-p{i}"`, else raise `ScriptValidationError(f"panel id {panel.get('id')!r} for scene {scene.scene} must be {expected}")`.
  - Require `narration` non-empty `str`; if `has_han(narration)` raise `ScriptValidationError(f"panel {panel_id} narration contains Han characters")`; if `len(narration.split()) > 40` raise `ScriptValidationError(f"panel {panel_id} narration has {words} words; maximum 40")`.
  - Require `shot` non-empty `str`; call `lint_prompt(shot, terms)` in `try/except BlockedTerm` and re-raise as `ScriptValidationError(f"panel {panel_id} shot contains blocked term {exc.term}")`.
  - Require `characters` is a list of `str`; each id must exist in `film.cards` with `film.cards[id].type == "character"`, else raise `ScriptValidationError(f"unknown character card id: {id}")`.
  - Require `props` is a list of dicts with exact `PROP_KEYS`; each `id` must exist in `film.cards` with `film.cards[id].type == "prop"`, else raise `ScriptValidationError(f"unknown prop card id: {id}")`; require `form` is a `str`.
  - Require `dialogue` is a list of dicts with exact `DIALOGUE_KEYS`; `speaker` and `line` are `str`; `gloss` is a non-empty `str` with no Han character, else raise `ScriptValidationError(f"panel {panel_id} dialogue gloss must be non-empty English")`.
  - Flatten `dialogue[*]["line"]` in panel order and compare to `dialogue_lines(scene.dialogue)`; on mismatch raise `ScriptValidationError(f"scene {scene.scene} dialogue lines do not match Dialogue bullets")`.
  - Return the validated panels unchanged.
- `tests/test_script.py` (new): use the `vault` fixture, `load_film`, `dataclasses.replace`, and `pytest.raises`. Construct pure `Scene`/`Card`/`Film` copies only from real dataclasses and real card ids shown above.

**Definition of done:**
- [ ] `tests/test_script.py`, `test_extract_title_logline_reads_title_node`: `extract_title_logline(load_film(...).canvas)` returns `("001-walter-dad"`-style title from the real title node and the real first paragraph; assert title is `"001-walter-dad"` or `"001 walter-dad"` exactly as ` · story board` is removed.
- [ ] `tests/test_script.py`, `test_extract_title_logline_rejects_missing_node_and_paragraph`: parametrise `canvas=None`, a canvas with no `id == "title"`, and a title node with no following non-empty paragraph; each raises `ScriptValidationError`.
- [ ] `tests/test_script.py`, `test_dialogue_lines_preserves_bullets`: `dialogue_lines("intro\n- 你好\n- 再见\n") == ["你好", "再见"]`.
- [ ] `tests/test_script.py`, `test_scene_prompt_uses_action_dialogue_cards_and_previous_panels`: replace a real scene with `action="ACTION_X"`, `dialogue="- 你好"`, `body="## Other\nOTHER_X"`, `ad_slots="AD_X"`, links `[[dad-v2]]`, `[[bag-chevron]]`, `[[2p5d-ink]]`; assert the prompt contains `ACTION_X`, `你好`, the actual `film.cards["dad-v2"].prompt_text`, `film.cards["bag-chevron"].prompt_text`, `film.cards["2p5d-ink"].prompt_text`, the logline, previous panel id/narration/shot, and the framing/action/setting instruction; assert it does not contain `OTHER_X` or `AD_X`.
- [ ] `tests/test_script.py`, `test_scene_prompt_rejects_unresolved_scene_link`: replace a real scene link with `[[missing-card]]`; `scene_prompt` raises `ScriptValidationError` whose message contains `missing-card`.
- [ ] `tests/test_script.py`, `test_validate_static_prompts_lints_action_dialogue_and_cards`: parametrise blocked text in `scene.action`, `scene.dialogue`, and a linked `Card.prompt_text`; each raises `BlockedTerm` with term `"Ben Stiller"`.
- [ ] `tests/test_script.py`, `test_validate_panels_accepts_valid_reply`: scene dialogue `"- 你好\n- 再见"`; two panels each with one matching dialogue entry and glosses `"Hello."` / `"Goodbye."`; `validate_panels` returns the two panels.
- [ ] `tests/test_script.py`, `test_validate_panels_rejects_invalid_panel_ids_and_counts`: parametrise a bad id, `panels: []`, and five panels; each raises `ScriptValidationError`.
- [ ] `tests/test_script.py`, `test_validate_panels_rejects_unknown_card_ids`: parametrise `characters=["missing"]` and `props=[{"id": "missing", "form": "x"}]`; each raises `ScriptValidationError` naming `missing`.
- [ ] `tests/test_script.py`, `test_validate_panels_rejects_blocked_shot`: shot `"Walter Mitty enters."` raises `ScriptValidationError` containing `"Walter Mitty"`.
- [ ] `tests/test_script.py`, `test_validate_panels_rejects_bad_narration`: parametrise 41 whitespace-separated words and narration `"你好"`; each raises `ScriptValidationError`.
- [ ] `tests/test_script.py`, `test_validate_panels_rejects_dialogue_mismatch`: parametrise dropped, duplicated, reordered, rewritten, and added dialogue lines against `"- 一\n- 二"`; each raises `ScriptValidationError`.
- [ ] `tests/test_script.py`, `test_validate_panels_accepts_empty_dialogue`: scene dialogue `""` with panel `dialogue: []` returns the panel.

**Verify:**
```bash
python -m pytest tests/test_script.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: `script_film` generation and book outputs
<!-- phase: 2 -->
<!-- targets: vdlc/script.py, tests/test_script.py -->
<!-- frozen: tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_report.py, tests/test_vault.py, vdlc/__main__.py, vdlc/vault.py, cards/**, films/** -->

**Goal:** A reviewer can run `script_film` with fake Ollama replies and see valid `book/script.json` and `book/script.md`, while every validation failure returns `ok=False` and writes neither file.

**Changes:**
- `vdlc/script.py`: add `def _render_markdown(title: str, logline: str, scenes: list[dict]) -> str`:
  - Start with `f"# {title}\n\n{logline}\n\n"`.
  - For each scene append `f"## {scene['scene']} · {scene['title']}\n\n"`.
  - For each panel append `f"**{panel['id']}**\n\n"`, `f"Narration: {panel['narration']}\n\n"`, `f"Shot: {panel['shot']}\n\n"`, then `"Dialogue:\n"` with one `- {speaker}: {line} ({gloss})` line per dialogue entry or `"Dialogue: _(none)_\n\n"` when empty.
  - Panel ids must not be Markdown headings.
- `vdlc/script.py`: add `def script_film(film_path: str | Path, force: bool = False, post_json: Callable[[str, dict[str, str], dict], dict] | None = None) -> tuple[Report, bool]`:
  - `report = Report(f"VDLC script: {film_path}")`.
  - Call `film = load_film(film_path)`; let `FileNotFoundError` propagate.
  - Set `json_path = film.path / "book/script.json"` and `md_path = film.path / "book/script.md"`.
  - If `not force and json_path.is_file() and md_path.is_file()`: `report.add("ok", "script", "exists")`; return `(report, True)` without any model call or title extraction.
  - In `try`: `title, logline = extract_title_logline(film.canvas)`, `terms = blocklist(film.root)`, then `validate_static_prompts(film, terms)` before any model call.
  - Resolve the sender as `sender = post_json if post_json is not None else globals()["post_json"]`; use `cfg = load_config()`.
  - Loop `film.scenes` in order: build `prompt = scene_prompt(scene, film, title, logline, previous_panels)`; call `lint_prompt(prompt, terms)` before each call; call `reply = chat(prompt, cfg.text_model, as_json=True, post_json=sender)`; call `panels = validate_panels(scene, reply, film, terms)`; add `len(panels)` to a total and raise `ScriptValidationError(f"film has {total} panels; maximum 20")` when it exceeds `MAX_PANELS`; append exactly `{"scene": scene.scene, "title": scene.title, "layer": scene.layer, "panels": panels}`; set `previous_panels = panels`.
  - Build exactly `data = {"film": film.path.name, "title": title, "logline": logline, "scenes": scenes_out}`.
  - After all scenes validate, `book_dir = film.path / "book"`; `book_dir.mkdir(parents=True, exist_ok=True)`; write `json.dumps(data, ensure_ascii=False, indent=2) + "\n"` as UTF-8 to `json_path`; write `_render_markdown(title, logline, scenes_out)` as UTF-8 to `md_path`.
  - On success add `report.add("ok", "script", f"{len(scenes_out)} scenes, {total} panels")` and return `(report, True)`.
  - Catch only `ScriptValidationError` and `BlockedTerm`; for `BlockedTerm` use note `f"blocked term {exc.term}"`, otherwise `str(exc)`; add `report.add("fail", "script", note)` and return `(report, False)`. Do not create `book/` before all validation passes.
- `tests/test_script.py`: add helpers in the test file:
  - `_wiki_id(link)` with the same regex.
  - `_reply_for(scene, panel_count=1, spread=False)` returns `{"panels": [...]}` with unique narration `f"Scene {scene.scene} panel {i}."`, shot `f"Shot {scene.scene} {i}."`, exact panel keys, ids, empty dialogue by default, known linked character/prop ids on panel 1 when the scene links them, and only contiguous dialogue assignment when `spread=True`.
  - `_fake_post(replies)` returns an Ollama envelope `{"message": {"content": json.dumps(reply, ensure_ascii=False)}}`, records `(url, headers, body)`, and asserts `body["format"] == "json"`.
  - `_set_section(path, heading, text)` rewrites a temp scene file’s section between `## {heading}` and the next `## ` heading, for temp-copy tests.

**Definition of done:**
- [ ] `tests/test_script.py`, `test_script_film_writes_valid_outputs_from_fake_replies`: in `tmp_path`, rewrite the first scene’s `## Dialogue` to `- 你好\n- 再见` and append `## Other\nOTHER_TEXT`; load the film; use `_fake_post` with one reply per scene and `spread=True` for the first scene; call `script_film(film_path, post_json=fake)`; assert `ok is True`, exactly N calls, every call URL ends `/api/chat`, every body has `format == "json"` and `model == load_config().text_model`; load JSON as UTF-8 and assert top-level keys exactly `{"film","title","logline","scenes"}`, `film == "001-walter-dad"`, title/logline from the real canvas, `scenes` order equals `film.scenes`, every scene object keys `{"scene","title","layer","panels"}`, every panel keys `{"id","narration","dialogue","shot","characters","props"}`, ids `f"{scene}-p{n}"`, 1–4 panels per scene, total <=20, dialogue flattening equals `["你好","再见"]`, `"你好"` appears literally in the JSON text; assert the first prompt contains `ACTION`/`Dialogue`/logline/linked card prompt text/instruction text and does not contain `OTHER_TEXT`; assert the second prompt contains the first scene’s panel id/narration/shot; assert Markdown contains `# {title}`, logline, exactly one `## {scene} · {title}` per scene, every panel id in a non-heading block.
- [ ] `tests/test_script.py`, `test_script_film_skips_existing_pair_without_model_call`: precreate both `book/script.json` and `book/script.md`; fake post raises if called; call `script_film(force=False, post_json=fake)`; assert `ok is True`, both files unchanged, and `report.rows` contains status `ok`, item `script`, note `exists`.
- [ ] `tests/test_script.py`, `test_script_film_force_regenerates_pair`: precreate both files with old text; call `script_film(force=True, post_json=fake)`; assert both files changed and calls equal N.
- [ ] `tests/test_script.py`, `test_script_film_regenerates_when_one_output_missing`: precreate only `script.json`; call with `force=False`; assert both files exist, JSON was replaced, Markdown was created, calls equal N.
- [ ] `tests/test_script.py`, `test_script_film_missing_film_raises_file_not_found`: `script_film(tmp_path / "films/nope")` raises `FileNotFoundError`.
- [ ] `tests/test_script.py`, `test_script_film_rejects_missing_title_or_logline_without_writing`: parametrise a canvas with no title node and a title node with no following non-empty paragraph; fake post raises if called; assert `ok is False`, neither output exists, report note names title/logline.
- [ ] `tests/test_script.py`, `test_script_film_zero_scenes_writes_empty_scenes_without_model_call`: delete every `scenes/*.md`; fake post raises if called; assert `ok is True`, calls `0`, JSON has `scenes == []`, Markdown has no lines starting `## `.
- [ ] `tests/test_script.py`, `test_script_film_rejects_unresolved_scene_link_before_model_call`: replace one real scene’s character/prop/style link with `[[missing-card]]`; fake post raises if called; assert `ok is False`, no output files, report note contains `missing-card`.
- [ ] `tests/test_script.py`, `test_script_film_rejects_blocked_static_prompt_before_model_call`: insert `Ben Stiller` into a temp scene’s Action section; fake post raises if called; assert `ok is False`, no output files, report note contains `Ben Stiller`.
- [ ] `tests/test_script.py`, `test_script_film_accepts_scene_without_dialogue`: rewrite the first scene’s Dialogue section empty; fake reply has no dialogue for it; assert `ok is True`, JSON dialogue arrays are empty.
- [ ] `tests/test_script.py`, `test_script_film_reports_invalid_fake_replies_without_writing`: parametrise invalid first-scene replies covering bad id, zero panels, five panels, unknown character id, unknown prop id, blocked shot `Walter Mitty`, 41-word narration, Han narration, and a dialogue-line mismatch; each call returns `ok is False`, writes neither output, and the report note contains the expected id/term/limit/dialogue marker.
- [ ] `tests/test_script.py`, `test_script_film_rejects_more_than_20_panels`: use valid replies with panel counts `[4, 4, 4, 4, 4, 1]` across the six scenes; assert `ok is False`, neither output exists, report note contains `20`.

**Verify:**
```bash
python -m pytest tests/test_script.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: CLI dispatch and regression
<!-- phase: 3 -->
<!-- targets: vdlc/__main__.py, tests/test_script.py -->
<!-- frozen: tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_report.py, tests/test_vault.py, vdlc/script.py, vdlc/vault.py, cards/**, films/** -->

**Goal:** A reviewer can run `python -m vdlc script films/<film>` and see exit 0 with both files on success, exit 2 for missing film input, and exit 1 for validation failure.

**Changes:**
- `vdlc/__main__.py`: import `from vdlc.script import script_film`.
- `vdlc/__main__.py`, `build_parser()`: add
  - `script = commands.add_parser("script", help="Build the panel-by-panel script for a film.")`
  - `script.add_argument("film")`
  - `script.add_argument("--force", action="store_true")`
- `vdlc/__main__.py`, `main(argv)`: add `elif args.command == "script": report, clean = script_film(args.film, force=args.force)`. Keep the existing `except (FileNotFoundError, CanvasInputError)` block mapping missing input to exit 2. Return `0 if clean else 1`.
- `tests/test_script.py`: add CLI tests that call `build_parser()` and `main()` directly. Use `monkeypatch.setattr("vdlc.script.post_json", fake)` when proving the default module-level hook is honoured.

**Definition of done:**
- [ ] `tests/test_script.py`, `test_build_parser_adds_script_command`: `build_parser().parse_args(["script", "films/x", "--force"])` has `command == "script"`, `film == "films/x"`, `force is True`.
- [ ] `tests/test_script.py`, `test_main_script_writes_outputs_and_exits_zero`: in `vault`, monkeypatch `vdlc.script.post_json` with `_fake_post` replies for every scene; call `main(["script", str(film_path)])`; assert return `0`, both output files exist, and captured stdout contains `VDLC script` and `| ok | script |`.
- [ ] `tests/test_script.py`, `test_main_script_missing_film_exits_two`: call `main(["script", str(tmp_path / "films/nope")])`; assert return `2`, no output files, captured stdout contains `| fail | input |`.
- [ ] `tests/test_script.py`, `test_main_script_validation_failure_exits_one`: monkeypatch `vdlc.script.post_json` with an invalid first reply; call `main(["script", str(film_path)])`; assert return `1`, neither output file exists, captured stdout contains `| fail | script |`.
- [ ] Existing frozen `tests/test_main.py` still passes under the Phase 3 Verify command.

**Verify:**
```bash
python -m pytest tests/test_script.py tests/test_main.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Prompt preflight must run before any model call. Phase 2’s static-blocked test uses a fake that raises on call, so a missed preflight fails visibly.
- Outputs must not be written on validation failure. Phase 2 failure tests assert both files are absent, and the implementation writes only after every scene validates.
- The module-level `post_json` can be shadowed by the `script_film` parameter. Phase 3 monkeypatches `vdlc.script.post_json`, so using `globals()["post_json"]` when the parameter is `None` is checked.
- Dialogue and Chinese-literal tests should not depend on hidden vault content; Phase 2 rewrites the temp first scene with known `- 你好` / `- 再见` bullets.
- Markdown heading count can drift if panel ids become headings; Phase 2 checks scene `##` headings and asserts panel ids appear outside headings.
- The 20-panel film limit is only visible after all scenes; Phase 2’s `[4,4,4,4,4,1]` fake reply case catches an off-by-one.
- Existing CLI tests are preserved by freezing `tests/test_main.py` and running it in Phase 3, while full regression is re-run by the final verification.

## Open questions
None. The plan adopts the spec’s approved assumptions for title extraction from the `story.canvas` `title` node, the per-scene `{"panels": [...]}` reply shape, `- ` dialogue bullet syntax, and the Markdown layout beyond scene headings.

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

