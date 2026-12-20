<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-2@142e6a1 -->
## Approach
Add a small `vdlc.canvas` module that reuses the existing `vault`, `ollama`, `lint` and `report` APIs, plus Pillow for crops, then wire it into the existing CLI; first fix the three piece-1 gaps and test isolation, then build scene/crop generation, then card/canvas layout, then the `canvas` command with `--force`, `check` integration and all bad-input exits.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| Running `python -m vdlc canvas films/<film>` on a film with `sources/*.jpg` and no `story.canvas` writes `story.canvas`, scene markdown files, and JPEG sketch crops from the source photos. | 1, 2, 3, 4, 6, 7, 8, 9 | 2, 3, 4 |
| With a fake vision reply for a two-scene page, the command produces valid canvas JSON with the approved Facts ids and positions, scene files that `load_film` reads, and crops of the right size. | 1, 2, 3, 4, 6, 9, 10 | 2, 3, 4 |
| Scene files use the Facts format and mark unreadable text as `[guess: …]`; crops use JPEG quality 85, clamp the bbox, and are omitted when the bbox is missing or smaller than 5 %. | 4, 5, 6, 7, 8 | 2 |
| Missing character and prop cards are created, existing cards with the same id are reused, style `2p5d-ink` and blocklist terms are reused, and prompts pass the lint rule. | 10, 11, 12, 13, 14 | 3, 4 |
| If `story.canvas` already exists, the command reports "exists" and leaves it alone; with `--force` it writes `story.generated.canvas` instead, then runs `check` and fails when `check` fails; piece-1 gaps are fixed so a missing film folder or `scenes/` exits 2, tests do not append to a real `GITHUB_STEP_SUMMARY`, and quoted negative terms are read. | 15, 16, 17, 18, 19, 20, 21, 22, 23 | 1, 4 |
| The existing tests still pass. | all | 1, 2, 3, 4 |

## Phase 1: Fix piece-1 gaps and test isolation
<!-- phase: 1 -->
<!-- targets: vdlc/vault.py, vdlc/__main__.py, tests/conftest.py, tests/test_vault.py, tests/test_main.py -->
<!-- frozen: tests/test_config.py, tests/test_lint.py, tests/test_ollama.py, tests/test_report.py, cards/**, films/** -->

**Goal:** A missing film folder or missing `scenes/` raises `FileNotFoundError` and makes `check` exit 2; `Card.negative_terms` reads the first `> ` quote; and the autouse test fixture keeps `GITHUB_STEP_SUMMARY` out of every test.

**Changes:**
- `vdlc/vault.py`: keep `load_film(path: str | Path) -> Film` signature. At the top of `load_film`, convert `path` to `Path`, and raise `FileNotFoundError(f"film folder or scenes/ not found: {film_dir}")` when `not film_dir.is_dir()` or `not (film_dir / "scenes").is_dir()`.
- `vdlc/vault.py`: change `_negative_terms(section: str) -> list[str]` to first collect existing `- ` bullet terms exactly as today, then append the first `> ` quote from the same section using existing `_first_quote(section)`, split on the exact separator `", "`, strip each part, drop empty strings, and return bullets followed by quote terms.
- `vdlc/__main__.py`: keep `build_parser() -> argparse.ArgumentParser` and `main(argv: list[str] | None = None) -> int`. Wrap the `check` branch in `try/except FileNotFoundError as exc`, emit `Report("VDLC").add("fail", "input", str(exc)).emit()`, and return `2`. Keep passing `check` returning `0` and failing `check` returning `1`.
- `tests/conftest.py`: add an autouse fixture `def _clear_github_step_summary(monkeypatch: pytest.MonkeyPatch) -> None` that calls `monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)` before every test. Keep the existing `vault` fixture unchanged.
- `tests/test_vault.py`: extend existing tests without changing `vault` fixture semantics.
- `tests/test_main.py`: extend existing tests without changing `vault` fixture semantics.

**Definition of done:**
- [ ] `tests/test_vault.py`, test `test_load_film_missing_folder_raises_file_not_found`: create `tmp_path / "films"`, do not create the film folder, call `load_film(tmp_path / "films/missing")` with `pytest.raises(FileNotFoundError)`; assert the message contains `"not found"`.
- [ ] `tests/test_vault.py`, test `test_load_film_missing_scenes_raises_file_not_found`: create `tmp_path / "films/plain"` only, call `load_film(tmp_path / "films/plain")` with `pytest.raises(FileNotFoundError)`; assert the message contains `"scenes/"`.
- [ ] `tests/test_vault.py`, test `test_card_negative_terms_includes_first_quote`: use the existing `vault` fixture, call `film = load_film("films/001-walter-dad")`, read `film.cards["2p5d-ink"].negative_terms`, and assert it equals `["text artifacts", "extra fingers", "logos", "watermark"]`.
- [ ] `tests/test_main.py`, test `test_check_missing_film_exits_2`: call `main(["check", str(tmp_path / "films/missing")])`, assert return value `2`, and assert `capsys.readouterr().out` contains `"not found"`.
- [ ] `tests/test_main.py`, test `test_autouse_fixture_keeps_real_summary_empty`: define a session-scoped fixture `real_summary(tmp_path_factory)` that writes an empty file and sets `os.environ["GITHUB_STEP_SUMMARY"]` to it; in the test, call `main(["check", "films/001-walter-dad"])` from the repository root, then assert `real_summary.read_bytes() == b""`. The function-scoped autouse fixture must clear the variable after the session fixture sets it and before `main()` runs.
- [ ] No existing test in `tests/test_config.py`, `tests/test_lint.py`, `tests/test_ollama.py`, `tests/test_report.py` is modified.

**Verify:**
```bash
python -m pytest tests/test_vault.py tests/test_main.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Vision, scene files and sketch crops
<!-- phase: 2 -->
<!-- targets: vdlc/canvas.py, requirements.txt, tests/test_canvas.py -->
<!-- frozen: vdlc/vault.py, vdlc/__main__.py, tests/conftest.py, tests/test_vault.py, tests/test_main.py, tests/test_config.py, tests/test_lint.py, tests/test_ollama.py, tests/test_report.py, cards/**, films/** -->

**Goal:** A fake vision reply can be parsed into `SceneSpec` objects, written as Facts-format scene files that `load_film` reads, and cropped to JPEG quality-85 sketches with bbox clamping and the 5 % omission rule.

**Changes:**
- `requirements.txt`: add `Pillow>=13.0.0` on its own line after `PyYAML>=6.0.5`.
- `vdlc/canvas.py`: new module. Import `base64`, `json`, `re`, `dataclasses.dataclass`, `pathlib.Path`, `typing.Callable`, `PIL.Image`, `yaml`, `vdlc.config.load_config`, `vdlc.lint.BlockedTerm`, `vdlc.ollama.chat`, `vdlc.ollama.post_json`, and `vdlc.vault.Film`.
- `vdlc/canvas.py`: define `class CanvasInputError(ValueError)` for bad canvas input.
- `vdlc/canvas.py`: define `@dataclass(frozen=True) class SceneSpec` with exact fields `scene: str`, `title: str`, `layer: str`, `action: list[str]`, `dialogue: list[str]`, `transcription: str`, `guesses: list[str]`, `bbox: list[float] | None`.
- `vdlc/canvas.py`: define `def slugify(text: str) -> str` returning lowercased text with every run of non-`[a-z0-9]` replaced by `-`, then stripped of `-`; return `"scene"` if the result is empty.
- `vdlc/canvas.py`: define `def scene_key(scene_id: str) -> str` returning `slugify(scene_id)`.
- `vdlc/canvas.py`: define `def scene_basename(scene_id: str, title: str) -> str` returning `f"{scene_key(scene_id)}-{slugify(title)}"`.
- `vdlc/canvas.py`: define `def vision_prompt() -> str` returning a fixed ASCII prompt that requests only JSON with keys `title`, `logline`, `scenes`, `characters`, `props`; each scene has `scene`, `title`, `layer`, `action`, `dialogue`, `transcription`, `guesses`, `bbox`; each character has `id`, `name`, `look`; each prop has `id`, `forms`; it states `bbox` is `[x0, y0, x1, y1]` normalised 0–1 on this photo and that unreadable words belong in `guesses`.
- `vdlc/canvas.py`: define `def encode_image(path: Path) -> str` returning `base64.b64encode(path.read_bytes()).decode("ascii")`.
- `vdlc/canvas.py`: define `def request_page(source: Path, prompt: str, post_json: Callable[[str, dict[str, str], dict], dict] | None = None) -> dict`. Resolve `post_json_fn = post_json if post_json is not None else globals()["post_json"]`, call `chat(prompt, model=load_config().vision_model, images=[encode_image(source)], as_json=True, post_json=post_json_fn)`, and return the parsed dict.
- `vdlc/canvas.py`: define `def parse_reply(reply: dict) -> tuple[list[SceneSpec], list[dict], list[dict]]`. Read `raw_scenes = reply.get("scenes")`; if not a non-empty list, raise `CanvasInputError("vision reply has no scenes")`. For each scene dict, convert strings with `str(value or "")`, lists with `[str(item) for item in value]` when `value` is a list, and `bbox` only when it is a list of four numbers, else `None`. Return parsed scenes plus `list(reply.get("characters") or [])` and `list(reply.get("props") or [])`.
- `vdlc/canvas.py`: define `def crop_bbox(bbox: list[float] | None, image_size: tuple[int, int]) -> tuple[int, int, int, int] | None`. Return `None` for missing, non-four-item, or invalid bbox. Clamp each coordinate to `[0.0, 1.0]`. Return `None` when `(x1 - x0) * (y1 - y0) < 0.05`. Convert to pixels with `int(round(x * width))` and `int(round(y * height))`; return `None` if `right <= left` or `bottom <= top`.
- `vdlc/canvas.py`: define `def write_crop(source: Path, target: Path, bbox: list[float] | None, force: bool = False) -> bool`. Open with `Image.open(source)`, `convert("RGB")`, call `crop_bbox(bbox, image.size)`; return `False` when `crop_bbox` returns `None`. If `target.exists()` and `not force`, return `True` without writing. Otherwise create `target.parent`, crop, and call `save(target, format="JPEG", quality=85)`; return `True`.
- `vdlc/canvas.py`: define `def write_scene(film: Film, spec: SceneSpec, *, character_id: str | None, prop_id: str | None, sketch_rel: str, order: int, force: bool = False) -> tuple[Path, bool]`. Compute `basename = scene_basename(spec.scene, spec.title)`, `path = film.path / "scenes" / f"{basename}.md"`. If `path.exists()` and `not force`, return `(path, False)`. Build front matter with exact keys and values: `type: scene`, `film: film.path.name`, `scene: spec.scene`, `title: spec.title`, `layer: spec.layer`, `order: order`, `character: f"[[{character_id}]]"` or `""`, `prop: f"[[{prop_id}]]"` or `""`, `style: "[[2p5d-ink]]"`, `sketch: sketch_rel`, `status: "draft"`. Write YAML with `yaml.safe_dump(meta, sort_keys=False, allow_unicode=True)` between `---` lines. Body must have exact headings `## Action`, `## Dialogue`, `## Ad slots`; action lines are `- {line}` for each `spec.action` line plus `- [guess: {guess}]` for each `spec.guesses` entry; dialogue lines are `- {line}` for each `spec.dialogue` entry; end with a trailing newline. Return `(path, True)`.

**Definition of done:**
- [ ] `tests/test_canvas.py`, test `test_request_page_posts_source_image_and_json_body`: set `VDLC_VISION_MODEL=test-vision`, `OLLAMA_HOST=https://ollama.test`, `OLLAMA_API_KEY=test-key` with `monkeypatch.setenv`; create `source = tmp_path / "a.jpg"` with bytes `b"fake-jpeg"`; fake `post_json(url, headers, body)` records the call and returns `{"message": {"content": json.dumps({"scenes": []})}}`; call `request_page(source, "prompt", post_json=fake)`. Assert URL `https://ollama.test/api/chat`, header `Authorization` is `Bearer test-key`, body `model == "test-vision"`, `stream is False`, `format == "json"`, and `body["messages"][0]["images"] == [base64.b64encode(b"fake-jpeg").decode("ascii")]`.
- [ ] `tests/test_canvas.py`, test `test_write_scene_creates_facts_file_and_guess_markers`: create a minimal film at `tmp_path / "films/test"` with empty `scenes/` and `sources/`; create `tmp_path / "cards"`; call `load_film(tmp_path / "films/test")`; call `write_scene` with `SceneSpec(scene="2A", title="Commute", layer="reality", action=["Dad rides"], dialogue=["Hello"], transcription="", guesses=["mumbled"], bbox=[0.1, 0.2, 0.6, 0.7])`, `character_id="dad-v2"`, `prop_id="bag-chevron"`, `sketch_rel="../sketches/2a-commute.jpg"`, `order=1`, `force=True`. Assert `scenes/2a-commute.md` exists; call `load_film` again and assert `type == "scene"`, `film == "test"`, `scene == "2A"`, `title == "Commute"`, `layer == "reality"`, `order == 1`, `character == "[[dad-v2]]"`, `prop == "[[bag-chevron]]"`, `style == "[[2p5d-ink]]"`, `sketch == "../sketches/2a-commute.jpg"`, `status == "draft"`, and body contains `## Action`, `## Dialogue`, `## Ad slots`, and `[guess: mumbled]`. Write a second scene with `guesses=[]` and assert its body does not contain `[guess:`.
- [ ] `tests/test_canvas.py`, test `test_write_crop_uses_jpeg_quality_85_and_clamps_bbox`: create a 1000×800 JPEG with Pillow at `tmp_path / "source.jpg"`; patch `PIL.Image.Image.save` with a wrapper that records `format` and `quality` then calls the original; call `write_crop(source, tmp_path / "sketches/2a-commute.jpg", [0.1, 0.2, 0.6, 0.7], force=True)`. Assert return `True`, recorded `format == "JPEG"`, recorded `quality == 85`, and reopened crop size is `(500, 400)`. Call `write_crop` again with `[-0.2, -0.3, 1.2, 1.4]` to another target and assert reopened size is `(1000, 800)`.
- [ ] `tests/test_canvas.py`, test `test_write_crop_omits_missing_or_small_bbox`: call `write_crop` with `bbox=None` and with `[0.1, 0.1, 0.2, 0.2]`; assert both return `False` and neither target file exists.

**Verify:**
```bash
python -m pytest tests/test_canvas.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Cards and canvas layout
<!-- phase: 3 -->
<!-- targets: vdlc/canvas.py, tests/test_canvas.py -->
<!-- frozen: vdlc/vault.py, vdlc/__main__.py, requirements.txt, tests/conftest.py, tests/test_vault.py, tests/test_main.py, tests/test_config.py, tests/test_lint.py, tests/test_ollama.py, tests/test_report.py, cards/**, films/** -->

**Goal:** Missing character/prop cards are created once, existing cards are reused byte-for-byte, and a two-scene `SceneRecord` list becomes JSON Canvas with the exact Facts ids, positions and edges.

**Changes:**
- `vdlc/canvas.py`: add `@dataclass(frozen=True) class SceneRecord` with exact fields `scene: str`, `title: str`, `layer: str`, `path: Path`, `sketch: Path | None`, `character_id: str | None`, `prop_id: str | None`.
- `vdlc/canvas.py`: add `KNOWN_CARD_NODES: dict[str, tuple[str, int]] = {"dad-v2": ("card-dad", 100), "bag-chevron": ("card-bag", 860), "2p5d-ink": ("card-style", 1620), "ip-blocklist": ("card-ip", 2380)}`.
- `vdlc/canvas.py`: add `def _forms_text(forms) -> str` returning `"; ".join(str(item) for item in forms)` for lists, `"; ".join(f"{key}: {value}" for key, value in forms.items())` for dicts, else `str(forms or "")`; replace `|` with `/` and newlines with spaces.
- `vdlc/canvas.py`: add `def _character_card_text(card_id: str, look: str) -> str` returning exactly a YAML block with `type: character`, `id: {card_id}`, `face_refs: []`, then `# {card_id}`, then `## Prompt text (compiled into every shot)`, then `> {look}`.
- `vdlc/canvas.py`: add `def _prop_card_text(card_id: str, forms_text: str) -> str` returning exactly a YAML block with `type: prop`, `id: {card_id}`, `refs: []`, then `# {card_id}`, then a Markdown table with header `| Form | Where | Description |`, separator `|---|---|---|`, and one row `| {forms_text} |  |  |`.
- `vdlc/canvas.py`: add `def ensure_cards(film: Film, characters: list[dict], props: list[dict], terms: list[str]) -> dict[str, Path]`. Start with `paths = {card_id: card.path for card_id, card in film.cards.items()}`. For each character dict with non-empty `id`, if id already in `paths`, skip without touching the file; otherwise compute `look = str(item.get("look") or "")`, call `lint_prompt(look, terms)` before writing, create `film.root / "cards/characters" / f"{card_id}.md"`, raise `CanvasInputError(f"card path exists without id: {path}")` if that path already exists, write `_character_card_text(card_id, look)`, and add to `paths`. For each prop dict with non-empty `id`, do the same using `_forms_text(item.get("forms"))`, `lint_prompt(forms_text, terms)`, `film.root / "cards/props" / f"{card_id}.md"`, and `_prop_card_text`. After creation, require both `"2p5d-ink"` and `"ip-blocklist"` in `paths`; raise `CanvasInputError` naming the missing required card if either is absent. Return `paths`.
- `vdlc/canvas.py`: add `def build_canvas(film: Film, records: list[SceneRecord], card_paths: dict[str, Path]) -> dict`. Return `{"nodes": nodes, "edges": edges}`. Compute `film_rel = film.path.relative_to(film.root).as_posix()`. For each record index `i`, use `key = scene_key(record.scene)` and `group_x = 520 * i`; append group node `{"id": f"g-{key}", "type": "group", "label": f"Scene {record.scene} · {record.title} ({record.layer})", "x": group_x, "y": 0, "width": 440, "height": 760}`. Append scene file node `{"id": f"sc-{key}", "type": "file", "file": f"{film_rel}/scenes/{record.path.name}", "x": group_x + 20, "y": 300, "width": 400, "height": 440}`. If `record.sketch` is not `None`, append sketch node `{"id": f"sk-{key}", "type": "file", "file": record.sketch.relative_to(film.root).as_posix(), "x": group_x + 20, "y": 40, "width": 400, "height": 220}`. For card nodes, build a deduplicated ordered list from every record’s `character_id`, `prop_id`, then `"2p5d-ink"`, `"ip-blocklist"`; for each id in `card_paths`, use `KNOWN_CARD_NODES` when present, else node id `f"card-{id}"` and `x = 100 + 760 * (4 + new_index)` incrementing `new_index`; append `{"id": node_id, "type": "file", "file": card_paths[id].relative_to(film.root).as_posix(), "x": x, "y": 1000, "width": 520, "height": 420}`. Add scene→scene edges for adjacent records with id `f"flow-{prev_key}-{next_key}"`, `fromNode f"g-{prev_key}"`, `fromSide "right"`, `toNode f"g-{next_key}"`, `toSide "left"`, `toEnd "arrow"`. Add scene→card edges for each record for `(record.character_id, "character")`, `(record.prop_id, "prop")`, `("2p5d-ink", "style")` when the id is in `card_paths`; find the node id from the same known/new mapping, set edge id `f"{key}-{node_id.removeprefix('card-')}"`, `fromNode f"sc-{key}"`, `fromSide "bottom"`, `toNode node_id`, `toSide "top"`, `toEnd "arrow"`, `label` as above. If both `card-style` and `card-ip` exist, add edge `{"id": "style-ip", "fromNode": "card-style", "fromSide": "right", "toNode": "card-ip", "toSide": "left", "toEnd": "arrow", "label": "banned words"}`.
- `tests/test_canvas.py`: extend with the tests below.

**Definition of done:**
- [ ] `tests/test_canvas.py`, test `test_build_canvas_two_scene_layout`: use the `vault` fixture, call `film = load_film("films/001-walter-dad")`, build two `SceneRecord` objects for `2A`/`Commute` and `2B`/`Longboard` with `path=film.path/"scenes/2a-commute.md"` and `path=film.path/"scenes/2b-longboard.md"`, `sketch` set only for `2A` to `film.path/"sketches/2a-commute.jpg"`, `character_id="dad-v2"` and `prop_id="bag-chevron"`. Pass `card_paths` containing `dad-v2`, `bag-chevron`, `2p5d-ink`, `ip-blocklist` from `film.cards`. Parse the result as JSON and assert `g-2a` is `x=0, y=0, width=440, height=760`, `g-2b` is `x=520, y=0, width=440, height=760`, `sc-2a` and `sc-2b` exist, `card-dad` is `x=100, y=1000, width=520, height=420`, `card-bag` is `x=860`, `card-style` is `x=1620`, `card-ip` is `x=2380`, edge `flow-2a-2b` goes from `g-2a` right to `g-2b` left, and edges `2a-dad`, `2a-bag`, `2a-style`, `2b-dad`, `2b-bag`, `2b-style` exist.
- [ ] `tests/test_canvas.py`, test `test_build_canvas_omits_sketch_node_for_missing_bbox`: build one `SceneRecord` with `sketch=None`; assert the returned node ids do not contain `sk-` for that scene.
- [ ] `tests/test_canvas.py`, test `test_ensure_cards_creates_and_reuses`: use `vault`; load `film`; snapshot `film.cards["dad-v2"].path.read_bytes()`, `cards/styles/2p5d-ink.md`, and `cards/rules/ip-blocklist.md`; call `ensure_cards(film, [{"id": "newchar", "name": "New", "look": "a new look"}, {"id": "dad-v2", "name": "Dad", "look": "changed"}], [{"id": "newprop", "forms": ["box"]}], blocklist(film.root))`. Assert `cards/characters/newchar.md` exists and `_read_front_matter` gives `type == "character"`, `id == "newchar"`, `face_refs == []`; assert `cards/props/newprop.md` exists and front matter gives `type == "prop"`, `id == "newprop"`, `refs == []`; assert the dad-v2 snapshot bytes are unchanged, style and blocklist bytes are unchanged, and returned paths for `dad-v2`, `2p5d-ink`, `ip-blocklist` point at the existing files.
- [ ] `tests/test_canvas.py`, test `test_ensure_cards_lints_created_prompt`: use `vault`; call `ensure_cards(film, [{"id": "bad", "name": "Bad", "look": "Walter Mitty"}], [], blocklist(film.root))` inside `pytest.raises(BlockedTerm) as exc`; assert `exc.value.term == "Walter Mitty"` and `cards/characters/bad.md` does not exist.

**Verify:**
```bash
python -m pytest tests/test_canvas.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Canvas command, skip/force and check integration
<!-- phase: 4 -->
<!-- targets: vdlc/canvas.py, vdlc/__main__.py, tests/test_canvas.py -->
<!-- frozen: vdlc/vault.py, requirements.txt, tests/conftest.py, tests/test_vault.py, tests/test_main.py, tests/test_config.py, tests/test_lint.py, tests/test_ollama.py, tests/test_report.py, cards/**, films/** -->

**Goal:** `python -m vdlc canvas films/<film>` generates the complete first draft, skips an existing `story.canvas`, writes `story.generated.canvas` with `--force`, runs `check`, and exits 2 on missing sources or empty scene replies.

**Changes:**
- `vdlc/canvas.py`: add `def canvas_film(film_path: str | Path, force: bool = False, post_json: Callable[[str, dict[str, str], dict], dict] | None = None) -> tuple[Report, bool]`. Import `Report` from `vdlc.report`, `blocklist` and `lint_prompt` from `vdlc.lint`, and `load_film` from `vdlc.vault` at module top. Resolve `post_json_fn = post_json if post_json is not None else globals()["post_json"]`.
- `vdlc/canvas.py`: in `canvas_film`, call `film = load_film(film_path)` and `report = Report(f"VDLC canvas: {film_path}")`. If `film.canvas is not None and not force`, add `report.add("ok", "story.canvas", "exists")` and return `(report, True)`. Load `terms = blocklist(film.root)`; call `lint_prompt(vision_prompt(), terms)` inside `try/except BlockedTerm as exc`; on block, add `report.add("fail", "vision prompt", f"blocked term {exc.term}")` and return `(report, False)`.
- `vdlc/canvas.py`: in `canvas_film`, collect `sources = sorted((film.path / "sources").glob("*.jpg"))`; if empty, raise `CanvasInputError(f"no sources/*.jpg in {film.path / 'sources'}")`. For each source in filename order, call `request_page(source, vision_prompt(), post_json=post_json_fn)`, then `parse_reply(reply)`; if the scene list is empty, raise `CanvasInputError("vision reply has no scenes")`; store `(source, scenes, characters, props)` in a page list.
- `vdlc/canvas.py`: in `canvas_film`, collect all character and prop dicts across pages, call `ensure_cards(film, all_characters, all_props, terms)` inside `try/except BlockedTerm as exc`; on block, add `report.add("fail", "card prompt", f"blocked term {exc.term}")` and return `(report, False)`.
- `vdlc/canvas.py`: in `canvas_film`, create `records: list[SceneRecord] = []` and `order = 1`. For each page in filename order, use `character_id = str(page_characters[0].get("id"))` when the page has at least one character, else `None`; use `prop_id = str(page_props[0].get("id"))` when the page has at least one prop, else `None`. For each scene in that page’s scene list, compute `basename = scene_basename(spec.scene, spec.title)`, `scene_path = film.path / "scenes" / f"{basename}.md"`, `sketch_path = film.path / "sketches" / f"{basename}.jpg"`, call `has_crop = write_crop(page_source, sketch_path, spec.bbox, force=force)`, set `sketch_rel = f"../sketches/{basename}.jpg"` when `has_crop` else `""`, call `write_scene(film, spec, character_id=character_id, prop_id=prop_id, sketch_rel=sketch_rel, order=order, force=force)`, append `SceneRecord(scene=spec.scene, title=spec.title, layer=spec.layer, path=scene_path, sketch=sketch_path if has_crop else None, character_id=character_id, prop_id=prop_id)`, and increment `order`.
- `vdlc/canvas.py`: in `canvas_film`, call `canvas = build_canvas(film, records, card_paths)`. Choose `target = film.path / ("story.generated.canvas" if force and (film.path / "story.canvas").exists() else "story.canvas")`. Write `json.dumps(canvas, indent=1, ensure_ascii=False) + "\n"` with UTF-8. Then lazily import `from vdlc.__main__ import check_film` to avoid a circular import at module import time; call `check_report, clean = check_film(film.path, film.root)`. If not `clean`, add `report.add("fail", "check", "check failed")` and return `(report, False)`. Otherwise add `report.add("ok", "canvas", f"wrote {target.name}")` and return `(report, True)`.
- `vdlc/__main__.py`: import `CanvasInputError` and `canvas_film` from `vdlc.canvas`. In `build_parser()`, add `canvas = commands.add_parser("canvas", help="Build a first-draft canvas from source photos.")`, `canvas.add_argument("film")`, and `canvas.add_argument("--force", action="store_true")`. In `main(argv)`, wrap the existing `check` branch and a new `canvas` branch in `try/except (FileNotFoundError, CanvasInputError) as exc`, emit `Report("VDLC").add("fail", "input", str(exc)).emit()`, and return `2`. The `canvas` branch calls `canvas_film(args.film, force=args.force)`, emits the returned report, and returns `0` when clean else `1`.
- `tests/test_canvas.py`: add the integration tests below. Use `monkeypatch.setattr("vdlc.canvas.post_json", fake_post_json)` when a test calls `main(["canvas", ...])` with fake vision.

**Definition of done:**
- [ ] `tests/test_canvas.py`, test `test_canvas_main_generates_two_scene_page`: use `vault`; delete `films/001-walter-dad/story.canvas`, `scenes/*.md` and `sketches/*.jpg`; replace `sources/` with one 1000×800 RGB JPEG named `page.jpg`. Set `VDLC_VISION_MODEL=test-vision`. Fake `post_json` returns one `{"message": {"content": json.dumps(reply)}}` with two scenes: `2A`/`Commute`/`reality` with `guesses=["mumbled"]`, `bbox=[0.1,0.2,0.6,0.7]`, and `2B`/`Longboard`/`daydream` with `guesses=[]`, `bbox=None`; characters `[{"id":"dad-v2","name":"Dad","look":"office clothes"}]` and props `[{"id":"bag-chevron","forms":["computer bag"]}]`. Call `main(["canvas", "films/001-walter-dad"])`; assert return `0`; assert `story.canvas` exists and parses with `nodes` and `edges`; assert `g-2a` is `x=0, y=0, width=440, height=760`, `g-2b` is `x=520, y=0, width=440, height=760`, `sc-2a` and `sc-2b` exist, `sk-2a` exists, `sk-2b` does not exist, and `card-style`/`card-ip` are at `y=1000`; assert `scenes/2a-commute.md` and `scenes/2b-longboard.md` exist and `load_film("films/001-walter-dad")` reads them with `scene == "2A"`/`"2B"`, `order == 1`/`2`, `style == "[[2p5d-ink]]"`, `status == "draft"`; assert `sketches/2a-commute.jpg` reopens as a 500×400 JPEG; assert the scene body contains `[guess: mumbled]`.
- [ ] `tests/test_canvas.py`, test `test_canvas_skip_existing_canvas`: use `vault`; snapshot bytes of `films/001-walter-dad/story.canvas`, all `scenes/*.md`, all `sketches/*.jpg`, and all `cards/**/*.md`; call `main(["canvas", "films/001-walter-dad"])`; assert return `0`, `capsys.readouterr().out` contains `"exists"`, and every snapshot remains byte-identical.
- [ ] `tests/test_canvas.py`, test `test_canvas_force_writes_generated_canvas`: use `vault`; snapshot `story.canvas`; write `story.generated.canvas` with `b"old"`; install a fake two-scene vision reply as in the generation test; call `main(["canvas", "films/001-walter-dad", "--force"])`; assert return `0`, `story.canvas` bytes are unchanged, `story.generated.canvas` exists and is not `b"old"`, and both scene files from the reply exist.
- [ ] `tests/test_canvas.py`, test `test_canvas_check_failure_exits_1`: use `vault`; delete `story.canvas`; install fake vision; monkeypatch `vdlc.__main__.check_film` to a fake returning `(Report("check"), False)`; call `main(["canvas", "films/001-walter-dad"])`; assert return `1` and output contains `"check failed"`.
- [ ] `tests/test_canvas.py`, test `test_canvas_no_sources_exits_2`: use `vault`; delete `story.canvas` and `sources/*.jpg`; call `main(["canvas", "films/001-walter-dad"])`; assert return `2`, and `story.canvas` does not exist.
- [ ] `tests/test_canvas.py`, test `test_canvas_empty_scenes_exits_2`: use `vault`; delete `story.canvas`; install fake `post_json` returning `{"message": {"content": json.dumps({"scenes": []})}}`; call `main(["canvas", "films/001-walter-dad"])`; assert return `2` and `story.canvas` does not exist.
- [ ] `tests/test_canvas.py`, test `test_canvas_blocked_vision_prompt_is_not_sent`: use `vault`; delete `story.canvas`; monkeypatch `vdlc.canvas.vision_prompt` to return `"Walter Mitty"`; fake `post_json` raises `AssertionError("must not be called")`; call `main(["canvas", "films/001-walter-dad"])`; assert return `1`, output contains `"Walter Mitty"`, and the fake was not called.
- [ ] `tests/test_canvas.py`, test `test_canvas_blocked_card_prompt_exits_1`: use `vault`; delete `story.canvas`; fake vision reply with one scene and character `{"id":"bad","name":"Bad","look":"Walter Mitty"}`; call `main(["canvas", "films/001-walter-dad"])`; assert return `1` and output contains `"Walter Mitty"`.

**Verify:**
```bash
python -m pytest tests/test_canvas.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- `vdlc.canvas` importing `check_film` from `vdlc.__main__` at module top would create a circular import; Phase 4’s lazy import inside `canvas_film` and its `test_canvas_check_failure_exits_1` catch this.
- YAML front matter written by `yaml.safe_dump` may differ from the hand-written shape; Phase 2’s `test_write_scene_creates_facts_file_and_guess_markers` reloads through `load_film`, so any incompatible shape fails there.
- Pillow quality 85 and bbox rounding can produce off-by-one sizes; Phase 2’s `test_write_crop_uses_jpeg_quality_85_and_clamps_bbox` checks both the save kwargs and the reopened 500×400 size.
- Card node ids for known cards are not derivable from the card filename; Phase 3’s `test_build_canvas_two_scene_layout` pins `card-dad`, `card-bag`, `card-style`, `card-ip` and their exact x positions.
- `--force` still runs `check_film`, which reads `story.canvas`, not `story.generated.canvas`; Phase 4’s force test only asserts the generated file exists and `story.canvas` is untouched, matching the current `load_film` API.
- Existing scene/crop files may be skipped without `--force`; Phase 4’s generation test deletes stale generated files first so it proves the write path, while the skip test pins byte-for-byte preservation.
- The autouse `GITHUB_STEP_SUMMARY` fixture must run after a session fixture that sets the variable; Phase 1’s `test_autouse_fixture_keeps_real_summary_empty` is written with a session-scoped fixture to catch ordering mistakes.

## Open questions
- One request per source photo is assumed, in filename order, each with that photo’s base64 in `images`; this follows the design’s “sends each source photo” wording and behaviour 3’s “a reply from each”. If the intended shape is one request carrying all source images, Phase 2’s `request_page` test and Phase 4’s generation fake need revision.
- Scene front matter has singular `character` and `prop` fields; the assumption is to use the first character id and first prop id from that page’s reply. Additional ids still get cards and canvas card nodes, but are not linked from the scene front matter.
- Known card ids are mapped by id: `dad-v2`→`card-dad`, `bag-chevron`→`card-bag`, `2p5d-ink`→`card-style`, `ip-blocklist`→`card-ip`; new cards use `card-<id>` and x positions starting at 3140, stepping 760.
- If a card target path exists but no card with that id is loaded, `ensure_cards` raises `CanvasInputError` rather than overwriting a hand-written file; this exits 2.
- `--force` overwrites generated scene files and crops, but never overwrites existing cards, `story.canvas`, `cards/styles/2p5d-ink.md` or `cards/rules/ip-blocklist.md`.
- `--force` overwrites an existing `story.generated.canvas`, and `check_film` still checks `story.canvas` because `load_film` has no generated-canvas parameter.
- Empty `sources/*.jpg` and any empty `scenes` reply are treated as bad input and exit 2 before writing `story.canvas`.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/002-vdlc-book-piece-2-canvas-from/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/002-vdlc-book-piece-2-canvas-from`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

