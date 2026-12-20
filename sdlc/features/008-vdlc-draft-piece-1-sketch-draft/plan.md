<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-draft.md#rules-for-every-piece,docs/vdlc-draft.md#facts-the-plan-must-not-guess,docs/vdlc-draft.md#piece-1@350d6dc -->
## Approach
Add a resolved image-backend setting to `Config` (`load_config` + `resolve_backend` + `ConfigError`), teach `main` to turn `ConfigError` into the existing fail-`input` exit-2 path, then branch each stage: `refs` emits report rows with no model calls in sketch mode, `pictures` copies/resizes scene sketch crops into RGB JPEG q85 while recording `backend` markers in checks, and `book` derives `backend` from page checks and adds the sketch-draft line/warning. Gemini paths stay unchanged apart from checks entries gaining `"backend": "gemini"`, and a `conftest` autouse key fixture keeps the already-passing Gemini tests green.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `VDLC_IMAGE_BACKEND` defaults to `auto`, resolves to `gemini` only when `GEMINI_API_KEY` is set and non-empty and otherwise to `sketch`, accepts explicit `sketch`, and makes both `gemini` without a key and any unknown value exit 2 with a message naming `GEMINI_API_KEY` or the invalid setting. | 1–10 | 1, 2, 3, 4 |
| In sketch mode, `refs` emits the sketch-draft `backend` warning and one `ok` row per selected card with note "sketch draft: no sheet", makes no `generate`/`chat` call, leaves card files byte-identical, and still exits 2 when `book/script.json` is missing. | 11–16 | 2 |
| In sketch mode, `pictures` reads each panel's scene sketch crop in script order and writes `book/pictures/<panel-id>.jpg` as RGB JPEG q85, keeping aspect ratio and scaling down only so the longer side is at most 1536 px; panels in one scene share that scene's crop, the crop is never modified, no model is called, missing or absent scene sketches fail that panel with issue "no sketch for scene <id>" and exit 1, existing pictures are kept unless `--force` or `--panel` names them, new checks entries are `{"scores": {}, "issues": [], "attempts": 0, "passed": true, "backend": "sketch"}`, and a kept picture keeps its previous `checks.json` entry when present and otherwise gets `"backend": "existing"` with `passed` true. | 17–26 | 3 |
| In gemini mode, `pictures` behavior is unchanged except every checks entry gains `"backend": "gemini"`; `book` records top-level `"backend"` as `gemini`, `sketch` or `mixed` from the page checks (a missing backend counts as `gemini`) and adds the title-page line "Sketch draft: pictures are the notebook sketches" and a report warning whenever the value is not `gemini`. | 27–32 | 3, 4 |
| Tests in `tests/` cover config, refs, pictures, book and main with the `vault` fixture and `monkeypatch` for keys/backend, no network, no keys, and no additional image-model cost; tests that expect Gemini calls set `GEMINI_API_KEY` or the backend first. | 33 | 1–4 |
| The existing tests still pass. | 33 | 1–4 |

## Phase 1: Config backend resolution and main error path
<!-- phase: 1 -->
<!-- targets: vdlc/config.py, vdlc/__main__.py, tests/test_config.py, tests/test_main.py -->
<!-- frozen: tests/conftest.py, tests/test_refs.py, tests/test_pictures.py, tests/test_book.py, tests/test_refs_cli.py -->

**Goal:** `load_config()` exposes a normalized `image_backend`, `resolve_backend()` enforces the backend rules, and `main()` turns `ConfigError` into a one-row fail `input` exit-2 report.

**Changes:**
- `vdlc/config.py`: add `class ConfigError(ValueError): pass`. Add `image_backend: str` as the last field of the frozen `Config` dataclass (no default). In `load_config()`, set `image_backend=os.environ.get("VDLC_IMAGE_BACKEND", "auto").strip().lower()`. Add:
  ```python
  def resolve_backend(cfg: Config) -> str:
      if cfg.image_backend == "auto":
          return "gemini" if cfg.gemini_api_key else "sketch"
      if cfg.image_backend == "gemini":
          if not cfg.gemini_api_key:
              raise ConfigError("VDLC_IMAGE_BACKEND=gemini requires GEMINI_API_KEY")
          return "gemini"
      if cfg.image_backend == "sketch":
          return "sketch"
      raise ConfigError(
          f"invalid VDLC_IMAGE_BACKEND={cfg.image_backend!r}; expected auto, gemini or sketch"
      )
  ```
- `vdlc/__main__.py`: add `from vdlc.config import ConfigError`; append `ConfigError` to the existing `except (FileNotFoundError, CanvasInputError, RefsInputError, PicturesInputError, BookInputError)` tuple so it emits `fail` `input` and returns `2`. No parser or public signature changes.
- `tests/test_config.py`: add `"VDLC_IMAGE_BACKEND"` to `VARS`. In `test_config_defaults`, after deleting `VARS`, assert `cfg.image_backend == "auto"`. In `test_config_reads_environment`, assert `cfg.image_backend == values["VDLC_IMAGE_BACKEND"]` (it is `value-6` after `.strip().lower()` is a no-op). Add the new tests listed below.
- `tests/test_main.py`: add the new test listed below. Import `ConfigError` from `vdlc.config`.

**Definition of done:**
- [ ] `tests/test_config.py`, updated `test_config_defaults`: with `VDLC_IMAGE_BACKEND` removed, `cfg.image_backend == "auto"`.
- [ ] `tests/test_config.py`, `test_image_backend_strips_and_lowercases`: `monkeypatch.setenv("VDLC_IMAGE_BACKEND", "  SkEtCh  ")`; `load_config().image_backend == "sketch"`.
- [ ] `tests/test_config.py`, `test_resolve_backend_auto_with_key`: set `VDLC_IMAGE_BACKEND=auto` and `GEMINI_API_KEY=test-key`; `resolve_backend(load_config()) == "gemini"`.
- [ ] `tests/test_config.py`, `test_resolve_backend_auto_without_key`: remove `GEMINI_API_KEY`; `resolve_backend(load_config()) == "sketch"`.
- [ ] `tests/test_config.py`, `test_resolve_backend_auto_with_empty_key`: set `GEMINI_API_KEY=""`; `resolve_backend(load_config()) == "sketch"`.
- [ ] `tests/test_config.py`, `test_resolve_backend_explicit_sketch`: set backend `sketch`, both with and without a key; returns `"sketch"` in both.
- [ ] `tests/test_config.py`, `test_resolve_backend_gemini_with_key`: set backend `gemini` and non-empty key; returns `"gemini"`.
- [ ] `tests/test_config.py`, `test_resolve_backend_gemini_without_key_raises`: `pytest.raises(ConfigError, match="GEMINI_API_KEY")`.
- [ ] `tests/test_config.py`, `test_resolve_backend_unknown_raises`: `monkeypatch.setenv("VDLC_IMAGE_BACKEND", "wat")`; `pytest.raises(ConfigError, match="VDLC_IMAGE_BACKEND")`.
- [ ] `tests/test_config.py`, `test_resolve_backend_set_but_empty_raises`: `monkeypatch.setenv("VDLC_IMAGE_BACKEND", "")`; `pytest.raises(ConfigError, match="VDLC_IMAGE_BACKEND")`.
- [ ] `tests/test_main.py`, `test_main_config_error_exits_2(vault, capsys, monkeypatch)`: `import vdlc.__main__ as main_module`, `monkeypatch.setattr(main_module, "refs_film", lambda *a, **k: (_ for _ in ()).throw(ConfigError("VDLC_IMAGE_BACKEND=wat is invalid")))`, call `main_module.main(["refs", "films/001-walter-dad"])`; assert return `2`, captured output contains `| fail |` and `input` and `VDLC_IMAGE_BACKEND=wat`.

**Verify:**
```bash
python -m pytest tests/test_config.py tests/test_main.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Sketch mode for refs
<!-- phase: 2 -->
<!-- targets: vdlc/refs.py, tests/test_refs.py, tests/conftest.py -->
<!-- frozen: vdlc/config.py, vdlc/__main__.py, tests/test_config.py, tests/test_main.py, tests/test_pictures.py, tests/test_book.py, tests/test_refs_cli.py -->

**Goal:** In sketch mode `refs` reports one backend warning and one `ok` row per script-selected card without calling `generate`/`chat`, changing cards, or writing sheets; existing Gemini tests keep a key so they still use the Gemini path.

**Changes:**
- `vdlc/refs.py`: `from vdlc.config import Config, load_config, resolve_backend`. Add:
  ```python
  def _sketch_note(cfg: Config) -> str:
      if cfg.image_backend == "sketch":
          return "sketch draft: VDLC_IMAGE_BACKEND=sketch"
      return "sketch draft: no GEMINI_API_KEY, no reference sheets"
  ```
  In `refs_film`, after `film = load_film(film_path)` and before `read_script(film)`, set `cfg = load_config()` and `backend = resolve_backend(cfg)` (this raises `ConfigError` for bad settings). When `backend == "sketch"`: call `script = read_script(film)` (preserves missing-script `RefsInputError`), build `report = Report(f"VDLC refs: {film_path}")`, call `report.add("warn", "backend", _sketch_note(cfg))`, then for each card id in `selected_ids(script)` (the same helper `build_plan` uses) call `report.add("ok", card_id, "sketch draft: no sheet")`. Return `(report, True)` and do not call `build_plan`, `generate`, `chat`, or save any sheet. Leave the existing Gemini path below unchanged.
- `tests/conftest.py`: add an autouse fixture so every test starts in Gemini mode. Keep the existing `_clear_github_step_summary` fixture:
  ```python
  @pytest.fixture(autouse=True)
  def _default_gemini_key(monkeypatch: pytest.MonkeyPatch) -> None:
      monkeypatch.setenv("GEMINI_API_KEY", "test-key")
  ```
  The existing `test_config_defaults` deletes `GEMINI_API_KEY` explicitly, so it still passes.
- `tests/test_refs.py`: import `ConfigError` from `vdlc.config` and `main` from `vdlc.__main__`. Sketch tests override with `monkeypatch.delenv("GEMINI_API_KEY", raising=False)` and/or `monkeypatch.setenv("VDLC_IMAGE_BACKEND", "sketch")`. Use existing helpers `_script`, `_write_script`, `_card_bytes`, `_panel`, and the constant `"films/001-walter-dad"`.

**Definition of done:**
- [ ] `tests/test_refs.py`, `test_refs_sketch_auto_reports_warning_and_ok_rows_without_calls(vault, monkeypatch)`: remove `GEMINI_API_KEY` and `VDLC_IMAGE_BACKEND`, write a valid script selecting at least one card, monkeypatch `vdlc.refs.generate` and `vdlc.refs.chat` to append to a `calls` list, capture `_card_bytes(vault)` before, call `refs_film("films/001-walter-dad")`, assert `clean is True`, `calls == []`, card bytes unchanged, first row `status == "warn"` `item == "backend"` `note == "sketch draft: no GEMINI_API_KEY, no reference sheets"`, and every later row `status == "ok"` with `note == "sketch draft: no sheet"`.
- [ ] `tests/test_refs.py`, `test_refs_sketch_explicit_warning(vault, monkeypatch)`: set `VDLC_IMAGE_BACKEND=sketch`; assert the first backend row note is `"sketch draft: VDLC_IMAGE_BACKEND=sketch"`.
- [ ] `tests/test_refs.py`, `test_refs_sketch_missing_script_exits_2(vault, capsys, monkeypatch)`: backend `sketch`, remove `films/001-walter-dad/book/script.json`, call `main(["refs", "films/001-walter-dad"])`; assert return `2`, output contains `| fail |`, `input`, `script.json`.
- [ ] `tests/test_refs.py`, `test_refs_bad_backend_main_exits_2(vault, capsys, monkeypatch)`: set `VDLC_IMAGE_BACKEND=wat`, call `main(["refs", "films/001-walter-dad"])`; assert return `2` and output contains `| fail |`, `input`, `VDLC_IMAGE_BACKEND`.
- [ ] `tests/test_refs.py`, `test_refs_gemini_without_key_main_exits_2(vault, capsys, monkeypatch)`: `monkeypatch.delenv("GEMINI_API_KEY", raising=False)`, set `VDLC_IMAGE_BACKEND=gemini`, call `main(["refs", "films/001-walter-dad"])`; assert return `2` and output contains `GEMINI_API_KEY`.
- [ ] Existing Gemini tests in `tests/test_refs.py` still pass because the `conftest` autouse key keeps auto → Gemini; no network is used.

**Verify:**
```bash
python -m pytest tests/test_refs.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Sketch pictures and gemini backend marker
<!-- phase: 3 -->
<!-- targets: vdlc/pictures.py, tests/test_pictures.py -->
<!-- frozen: vdlc/config.py, vdlc/__main__.py, vdlc/refs.py, tests/conftest.py, tests/test_config.py, tests/test_main.py, tests/test_refs.py, tests/test_book.py, tests/test_refs_cli.py -->

**Goal:** In sketch mode `pictures` writes each panel picture from its scene sketch crop and records sketch/existing checks without model calls; in gemini mode new or rewritten checks carry `"backend": "gemini"`.

**Changes:**
- `vdlc/pictures.py`: `from vdlc.config import Config, load_config, resolve_backend`. Reuse the existing `Image` (PIL) and `json` if present. Add helpers:
  ```python
  def _read_checks(film: Film) -> dict[str, dict]:
      path = film.path / "book" / "checks.json"
      if not path.exists():
          return {}
      try:
          checks = json.loads(path.read_text(encoding="utf-8"))
      except (OSError, json.JSONDecodeError) as exc:
          raise PicturesInputError(f"cannot read {path}: {exc}") from None
      if not isinstance(checks, dict):
          raise PicturesInputError(f"{path} must be a JSON object")
      return checks

  def _sketch_note(cfg: Config) -> str:
      if cfg.image_backend == "sketch":
          return "sketch draft: VDLC_IMAGE_BACKEND=sketch"
      return "sketch draft: no GEMINI_API_KEY, no reference sheets"

  def _scene_for(film: Film, scene_id: str) -> Scene | None:
      for scene in film.scenes:
          if scene.scene == scene_id:
              return scene
      return None

  def _sketch_source(film: Film, scene_id: str) -> Path | None:
      scene = _scene_for(film, scene_id)
      if scene is None or not scene.sketch:
          return None
      source = scene.path.parent / scene.sketch
      if not source.is_file() or source.stat().st_size == 0:
          return None
      return source

  def _save_sketch_jpeg(source: Path, target: Path) -> None:
      target.parent.mkdir(parents=True, exist_ok=True)
      with Image.open(source) as image:
          rgb = image.convert("RGB")
          rgb.thumbnail((1536, 1536), Image.Resampling.LANCZOS)
          rgb.save(target, format="JPEG", quality=85)

  def _sketch_entry() -> dict:
      return {"scores": {}, "issues": [], "attempts": 0, "passed": True, "backend": "sketch"}

  def _existing_entry() -> dict:
      return {"scores": {}, "issues": [], "attempts": 0, "passed": True, "backend": "existing"}

  def _failed_sketch_entry(scene_id: str) -> dict:
      return {"scores": {}, "issues": [f"no sketch for scene {scene_id}"], "attempts": 0, "passed": False, "backend": "sketch"}
  ```
  Add:
  ```python
  def _pictures_sketch(film: Film, cfg: Config, panels: list[tuple[str, dict]], force: bool, panel: str | None) -> tuple[Report, bool]:
      report = Report(f"VDLC pictures: {film.path}")
      report.add("warn", "backend", _sketch_note(cfg))
      if panel is not None and not any(p["id"] == panel for _, p in panels):
          raise PicturesInputError(f"unknown panel {panel}")
      selected = [(scene_id, p) for scene_id, p in panels if panel is None or p["id"] == panel]
      checks = _read_checks(film)
      if not selected:
          _write_checks(film, {})
          return report, True
      failed = False
      for scene_id, panel_dict in selected:
          panel_id = panel_dict["id"]
          target = _panel_target(film, panel_id)
          keep = target.exists() and not force and panel != panel_id
          if keep:
              if panel_id not in checks:
                  checks[panel_id] = _existing_entry()
              report.add("exists", f"panel {panel_id}", "existing picture kept")
              continue
          source = _sketch_source(film, scene_id)
          if source is None:
              checks[panel_id] = _failed_sketch_entry(scene_id)
              report.add("fail", f"panel {panel_id}", f"no sketch for scene {scene_id}")
              failed = True
              continue
          _save_sketch_jpeg(source, target)
          checks[panel_id] = _sketch_entry()
          try:
              rel = source.relative_to(Path.cwd()).as_posix()
          except ValueError:
              rel = source.as_posix()
          report.add("ok", f"panel {panel_id}", f"sketch draft from {rel}")
      _write_checks(film, checks)
      return report, not failed
  ```
- In `pictures_film`, after `film = load_film(film_path)`, set `cfg = load_config()` and `backend = resolve_backend(cfg)`. If `backend == "sketch"`, `return _pictures_sketch(film, cfg, _read_panels(film), force, panel)` before `_build_contexts` and `_max_images`. Leave the existing Gemini path unchanged except for the marker below.
- Gemini marker: in `_process_context`, add `"backend": "gemini"` to every check dict it creates or rewrites for generated or failed panels. Do not touch the early keep path for existing pictures, so previously kept Gemini entries follow the existing keep rule.
- `tests/test_pictures.py`: import `ConfigError` from `vdlc.config`, `main` from `vdlc.__main__`, and `Image` from `PIL.Image`. Sketch tests override backend/key with `monkeypatch.setenv("VDLC_IMAGE_BACKEND", "sketch")` and `monkeypatch.delenv("GEMINI_API_KEY", raising=False)`. Update exact Gemini checks assertions to include `"backend": "gemini"` where the Gemini path writes or rewrites entries.

**Definition of done:**
- [ ] `tests/test_pictures.py`, `test_pictures_sketch_writes_rgb_jpeg_and_sketch_entry(vault, monkeypatch)`: backend `sketch`, no key, `VDLC_MAX_IMAGES=0`; write two panels in scene `2A`; run `pictures_film("films/001-walter-dad")`; assert both `book/pictures/<id>.jpg` exist, `Image.open(...).mode == "RGB"`, max side `<= 1536`, source sketch bytes unchanged, both checks entries equal `_sketch_entry()`, and installed fake `generate`/`chat` were never called.
- [ ] `tests/test_pictures.py`, `test_pictures_sketch_keeps_existing_picture_and_previous_check(vault, monkeypatch)`: precreate target bytes and a custom previous check; run sketch mode; assert target bytes unchanged and previous entry unchanged.
- [ ] `tests/test_pictures.py`, `test_pictures_sketch_kept_picture_without_check_gets_existing_backend(vault, monkeypatch)`: precreate target, no checks entry; run sketch mode; assert target unchanged and entry equals `_existing_entry()`.
- [ ] `tests/test_pictures.py`, `test_pictures_sketch_force_and_panel_regenerate(vault, monkeypatch)`: with an existing target and previous check, run with `force=True` and again with `panel=<id>`; assert the entry becomes `_sketch_entry()` both times.
- [ ] `tests/test_pictures.py`, `test_pictures_sketch_missing_sketch_exits_1(vault, monkeypatch, capsys)`: point scene `2A` `sketch` at a missing file, run `main(["pictures", "films/001-walter-dad"])`; assert return `1`, captured output contains `| fail |` and `no sketch for scene 2A`, and the panel check equals `_failed_sketch_entry("2A")`.
- [ ] `tests/test_pictures.py`, `test_pictures_sketch_no_panels_writes_empty_checks(vault, monkeypatch)`: script with no panels; run sketch mode; assert `_checks(vault) == {}` and clean return.
- [ ] `tests/test_pictures.py`, `test_pictures_gemini_entries_gain_backend(vault, monkeypatch)`: Gemini key set, use `_fakes` to pass vision; run `pictures_film`; assert every processed checks entry includes `"backend": "gemini"`.
- [ ] `tests/test_pictures.py`, `test_pictures_bad_backend_main_exits_2(vault, capsys, monkeypatch)`: set `VDLC_IMAGE_BACKEND=wat`, call `main(["pictures", "films/001-walter-dad"])`; assert return `2` and output contains `| fail |`, `input`, `VDLC_IMAGE_BACKEND`.
- [ ] `tests/test_pictures.py`, `test_pictures_gemini_without_key_main_exits_2(vault, capsys, monkeypatch)`: delete `GEMINI_API_KEY`, set `VDLC_IMAGE_BACKEND=gemini`, call `main(["pictures", "films/001-walter-dad"])`; assert return `2` and output contains `GEMINI_API_KEY`.
- [ ] Existing Gemini tests still pass because the `conftest` autouse key keeps auto → Gemini; no network.

**Verify:**
```bash
python -m pytest tests/test_pictures.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Book backend metadata and sketch-draft title page
<!-- phase: 4 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: vdlc/config.py, vdlc/__main__.py, vdlc/refs.py, vdlc/pictures.py, tests/conftest.py, tests/test_config.py, tests/test_main.py, tests/test_refs.py, tests/test_pictures.py, tests/test_refs_cli.py -->

**Goal:** `book` records `book.json["backend"]`, adds the title-page sketch-draft line and report warning when that backend is not `gemini`, and `main` rejects bad backend settings for `book`.

**Changes:**
- `vdlc/book.py`: `from vdlc.config import load_config, resolve_backend`. Add:
  ```python
  def _check_backend(check: Any) -> str:
      if isinstance(check, dict) and isinstance(check.get("backend"), str):
          return check["backend"]
      return "gemini"

  def _manifest_backend(script: dict[str, Any], checks: dict[str, Any]) -> str:
      backends = [
          _check_backend(checks.get(panel["id"]))
          for scene in script["scenes"]
          for panel in scene["panels"]
      ]
      if not backends or all(b == "gemini" for b in backends):
          return "gemini"
      if all(b == "sketch" for b in backends):
          return "sketch"
      return "mixed"
  ```
- In `book_film`, immediately after `film_path = Path(film_path)`, call `resolve_backend(load_config())` so bad settings raise `ConfigError` before any skip/read. After `script` and `checks` are read and the manifest dict is built, set `manifest["backend"] = _manifest_backend(script, checks)` before `_write_pdf(...)` and before writing `book.json`. After the existing report rows are added and before returning, if `manifest["backend"] != "gemini"` call `report.add("warn", "backend", manifest["backend"])`.
- In `_write_pdf(title: str, logline: str, manifest: dict[str, Any], film_path: Path) -> bytes`, after the logline draw and before pictures, when `manifest.get("backend", "gemini") != "gemini"` call the existing `_draw_text` helper exactly as `_draw_text(c, "Sketch draft: pictures are the notebook sketches", <same x as the logline>, <A5 height> - 180, 11)` (use the same left margin and text-width variables already used for the logline; do not use `c.drawString` directly). Leave everything else in `_write_pdf` unchanged.
- `tests/test_book.py`: import `A5` from `reportlab.lib.pagesizes`, `main` from `vdlc.__main__`, and `ConfigError` from `vdlc.config`. Sketch tests use `monkeypatch.setenv("VDLC_IMAGE_BACKEND", "sketch")` and delete the key; Gemini tests rely on the `conftest` key. Update `test_manifest_shape_and_repo_relative_paths` (and any exact manifest assertion) so old checks with no backend produce `"backend": "gemini"`.

**Definition of done:**
- [ ] `tests/test_book.py`, `test_manifest_backend_sketch_and_draft_line(vault, monkeypatch)`: `_valid_book`, write checks for both panels with `"backend": "sketch"`, set `VDLC_IMAGE_BACKEND=sketch` and delete `GEMINI_API_KEY`, wrap `vdlc.book._draw_text` to record calls and delegate to the original; run `book_film(..., force=True)`; assert manifest `backend == "sketch"`, report contains `warn` `item == "backend"` `note == "sketch"`, and recorded `_draw_text` calls include one with `text == "Sketch draft: pictures are the notebook sketches"`, `font_size == 11`, `y == A5[1] - 180`.
- [ ] `tests/test_book.py`, `test_manifest_backend_mixed_and_draft_line(vault, monkeypatch)`: checks with one `sketch` and one `gemini` entry; assert manifest `backend == "mixed"`, report warn note `"mixed"`, and the draft line was drawn.
- [ ] `tests/test_book.py`, `test_manifest_backend_missing_counts_as_gemini(vault, monkeypatch)`: checks entries without `backend`; assert manifest `backend == "gemini"`, no backend warn row, and no draft-line `_draw_text` call with the sketch text.
- [ ] `tests/test_book.py`, updated `test_manifest_shape_and_repo_relative_paths`: manifest includes `"backend": "gemini"` for old checks with no backend.
- [ ] `tests/test_book.py`, `test_book_bad_backend_main_exits_2(vault, capsys, monkeypatch)`: set `VDLC_IMAGE_BACKEND=wat`, call `main(["book", "films/001-walter-dad"])`; assert return `2` and output contains `| fail |`, `input`, `VDLC_IMAGE_BACKEND`.
- [ ] `tests/test_book.py`, `test_book_gemini_without_key_main_exits_2(vault, capsys, monkeypatch)`: delete `GEMINI_API_KEY`, set `VDLC_IMAGE_BACKEND=gemini`, call `main(["book", "films/001-walter-dad"])`; assert return `2` and output contains `GEMINI_API_KEY`.
- [ ] Existing `tests/test_book.py` tests still pass; the `conftest` autouse key keeps auto → Gemini so `test_han_text_uses_stsong_light`, `test_pdf_has_three_pages...`, and the rest stay green.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Existing Gemini tests may resolve to sketch because they do not set `GEMINI_API_KEY`; the Phase 2 `conftest` autouse key keeps auto → Gemini for every test, caught by Phase 2–4 Verify.
- Sketch JPEG conversion could accidentally upscale or lose RGB mode; Phase 3 tests assert `mode == "RGB"`, max side `<= 1536`, and unchanged source crop bytes.
- Kept pictures could rewrite checks or lose previous entries; Phase 3 tests cover the preserved-previous-entry and `"backend": "existing"` fallbacks.
- Book backend derivation could mishandle missing backend or `"existing"` entries; Phase 4 tests cover missing → Gemini, all-sketch, and mixed, plus the exact title-page `_draw_text` call (text, `font_size=11`, `y=A5[1]-180`).
- Invalid backend handling could remain command-specific; Phase 1, 2, 3 and 4 each add a `main(["<cmd>", ...])` exit-2 test, plus a `ConfigError` unit test in Phase 1.
- `_write_pdf` might draw the line with `c.drawString` instead of `_draw_text`, hiding it from the Phase 4 test; the plan explicitly requires `_draw_text` for that line so the test pins the behaviour.

## Open questions
- The refs sketch `ok` row item is assumed to be the card id, and "selected card" is read as every id returned by `selected_ids(script)` (the same helper `build_plan` uses). `selected_ids` is assumed importable from `vdlc.refs`; if it lives in `vdlc.script`, import it from there.
- Pictures sketch mode uses the same two `backend` warning notes as refs (`auto` → "sketch draft: no GEMINI_API_KEY, no reference sheets", explicit `sketch` → "sketch draft: VDLC_IMAGE_BACKEND=sketch"). The spec leaves this text open for pictures.
- Kept sketch pictures emit an `exists` row `panel <id>` note `"existing picture kept"`; the spec is silent on this row.
- A failed sketch entry uses the standard entry shape with `"backend": "sketch"`, `"passed": false`, `"issues": ["no sketch for scene <id>"]`, empty scores, and `0` attempts.
- A kept picture with no previous check uses the standard entry shape with `"backend": "existing"`, `"passed": true`, empty scores, no issues, and `0` attempts; `book` treats any non-`gemini`/non-`sketch` backend (including `"existing"`) as `"mixed"` when combined with another value.
- Gemini keep paths do not rewrite prior checks entries, so their `backend` may stay missing or `"existing"` until the picture is regenerated; `book` still counts a missing backend as `"gemini"`.
- Zero-page books record backend `"gemini"` because the every-page rule is vacuous.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/008-vdlc-draft-piece-1-sketch-draft/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/008-vdlc-draft-piece-1-sketch-draft`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

