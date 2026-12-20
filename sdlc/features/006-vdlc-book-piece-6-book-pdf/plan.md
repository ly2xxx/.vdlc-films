<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-6@907d315 -->
## Approach

Add `vdlc/book.py` to read `book/script.json` and optional `book/checks.json`, build the exact manifest, enforce missing-picture/failed-check and `exists`/`--force` rules, and write both outputs; wire the `book` CLI and `reportlab` dependency first, then replace the initial title-page-only PDF writer with the full A5 title-plus-panel layout and STSong-Light handling.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `python -m vdlc book films/<film>` creates `book/book.pdf`: A5 portrait, a title page with title and logline, then one page per panel with the picture fitted to the top, narration, and dialogue lines formatted `speaker: line` with the gloss in italics; Chinese text uses STSong-Light, so a two-panel book has three PDF pages, and `requirements.txt` lists `reportlab>=5.1.3`. | 1, 2, 3, 4, 5, 20, 23, 24, 25 | 1 (CLI, dependency, bad input/summary), 2 (PDF layout/font/pages) |
| The same command creates `book/book.json` with `{film, title, logline, pages: [{page, panel, scene, layer, picture, narration, dialogue, shot, check}]}`, and each `picture` path is repo-relative. | 1, 6, 7, 8, 9, 10, 22 | 1 |
| In the manifest, `layer` comes from the page's scene in `book/script.json`, and `check` is that panel's entry in `book/checks.json` or `null` when absent. | 11, 12, 21 | 1 |
| The command exits 1 when any panel has no picture or a failed check (a missing check counts as failed), unless `--allow-failed` is passed. | 13, 14, 15, 16, 21 | 1 |
| When `book/book.pdf` and `book/book.json` already exist, the stage skips with `exists` unless `--force` is passed. | 17, 18, 19 | 1 |
| The existing tests still pass. | All pre-existing tests | 2 (final `python -m pytest -q`) |

## Phase 1: Manifest, gating, CLI, and dependency

<!-- phase: 1 -->
<!-- targets: vdlc/book.py, vdlc/__main__.py, requirements.txt, tests/test_book.py -->
<!-- frozen: tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_gemini.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_pictures.py, tests/test_refs.py, tests/test_refs_cli.py, tests/test_report.py, tests/test_script.py, tests/test_vault.py -->

**Goal:** After this phase, `python -m vdlc book films/<film>` writes the exact manifest, enforces `exists`/`--force` and missing-picture/failed-check rules including `--allow-failed`, and writes a valid title-page PDF plus the `reportlab` dependency.

**Changes:**
- `requirements.txt`: append exactly `reportlab>=5.1.3`.
- `vdlc/book.py` (new): module docstring `"""Build book/book.pdf and book/book.json for a film."""` and imports `io`, `json`, `Path`, `Any`, `A5`, `pdfmetrics`, `UnicodeCIDFont`, `canvas`, `Report`, `has_han`.
  - `class BookInputError(ValueError): ...`
  - `def _read_script(film_path: Path) -> dict[str, Any]`: read `film_path / "book" / "script.json"` as UTF-8 JSON. Raise `BookInputError` when missing, unreadable, not a dict, `scenes` is not a list, a scene is not a dict, a scene has no `panels` list, a panel is not a dict, a panel has no non-empty string `id`, `title`/`logline` are not strings, `narration`/`shot` are not strings, or `dialogue` is not a list of dicts with exactly `{"speaker", "line", "gloss"}`.
  - `def _read_checks(film_path: Path) -> dict[str, Any]`: return `{}` when `film_path / "book" / "checks.json"` is absent. Otherwise read UTF-8 JSON; raise `BookInputError` on read/JSON error or when the top-level value is not a dict. Do not validate individual entries: copy them unchanged and treat only `passed is True` as success.
  - `def _scene_id(scene: dict[str, Any]) -> str`: return `scene.get("scene", scene.get("id"))` when it is a non-empty string; otherwise raise `BookInputError("script scene has no scene id")`. This accepts both plausible script-stage scene-id keys.
  - `def _build_pages(script: dict[str, Any], checks: dict[str, Any], film_name: str) -> list[dict[str, Any]]`: iterate `script["scenes"]`, then each `scene["panels"]`. Start `page_no = 1` (title page), increment before each append, and return pages with keys in this exact order: `page` (`int`, first panel is `2`), `panel` (`panel["id"]`), `scene` (`_scene_id(scene)`), `layer` (`scene["layer"]`), `picture` (`_picture_repo_path(film_name, panel_id)`), `narration` (unchanged), `dialogue` (unchanged list), `shot` (unchanged), `check` (`checks.get(panel_id)`). For `scenes: []` return `[]`.
  - `def _picture_repo_path(film_name: str, panel_id: str) -> str`: return `f"films/{film_name}/book/pictures/{panel_id}.jpg"` with `/` separators.
  - `def _picture_target(film_path: Path, panel_id: str) -> Path`: return `film_path / "book" / "pictures" / f"{panel_id}.jpg"`.
  - `def _check_ok(check: Any) -> bool`: return `isinstance(check, dict) and check.get("passed") is True`.
  - `def _font_for(text: str, italic: bool = False) -> str`: return `"STSong-Light"` when `has_han(text)`; otherwise return `"Helvetica-Oblique"` when `italic` else `"Helvetica"`.
  - `def _write_pdf(title: str, logline: str, manifest: dict[str, Any], film_path: Path) -> bytes`: Phase 1 body is a valid A5 title page only: register `UnicodeCIDFont("STSong-Light")` with `pdfmetrics.registerFont`, create `canvas.Canvas(io.BytesIO(), pagesize=A5, pageCompression=0)`, draw `title` with `_font_for(title)` at size `24`, draw `logline` with `_font_for(logline)` at size `12`, call `showPage()` once, `save()`, and return `buffer.getvalue()`. Phase 2 replaces this body with panel pages.
  - `def book_film(film_path: str | Path, force: bool = False, allow_failed: bool = False) -> tuple[Report, bool]`:
    1. `film = Path(film_path)`; `report = Report(f"VDLC book: {film_path}")`.
    2. `pdf_path = film / "book/book.pdf"`; `json_path = film / "book/book.json"`.
    3. If `not force and pdf_path.exists() and json_path.exists()`: `report.add("ok", "exists", "book.pdf and book.json already exist")`; return `(report, True)`. This must happen before reading script/checks.
    4. Read `script = _read_script(film)` and `checks = _read_checks(film)`.
    5. Build `pages = _build_pages(script, checks, film.name)`. For each page, compute `picture_path = _picture_target(film, page["panel"])`. If `not picture_path.is_file()`, add `report.add("fail", f"panel {page['panel']} picture", f"missing {page['picture']}")` when `not allow_failed`, else `report.add("warn", ...)`. If `not _check_ok(page["check"])`, add `report.add("fail", f"panel {page['panel']} check", "missing check" if page["check"] is None else "check did not pass")` when `not allow_failed`, else `report.add("warn", ...)`. Track `blocked`.
    6. If `blocked` and `not allow_failed`: return `(report, False)` before creating `book/` or writing any output.
    7. Build `manifest = {"film": film.name, "title": script["title"], "logline": script["logline"], "pages": pages}`.
    8. `pdf_bytes = _write_pdf(manifest["title"], manifest["logline"], manifest, film)`.
    9. `book_dir = film / "book"`; `book_dir.mkdir(parents=True, exist_ok=True)`; write `json_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")`; write `pdf_path.write_bytes(pdf_bytes)`.
    10. `report.add("ok", "book", f"{len(pages)} panel pages")`; return `(report, True)`.
- `vdlc/__main__.py`:
  - Add import: `from vdlc.book import BookInputError, book_film`.
  - In `build_parser()`, after the `pictures` parser, add:
    ```python
    book = commands.add_parser("book", help="Lay out the film as an A5 PDF and manifest.")
    book.add_argument("film")
    book.add_argument("--force", action="store_true")
    book.add_argument("--allow-failed", dest="allow_failed", action="store_true")
    ```
  - In `main()` dispatch, add:
    ```python
    elif args.command == "book":
        report, clean = book_film(args.film, force=args.force, allow_failed=args.allow_failed)
    ```
  - Add `BookInputError` to the existing `except (FileNotFoundError, CanvasInputError, RefsInputError, PicturesInputError)` tuple so bad script/checks exit `2`.
- `tests/test_book.py` (new): add helpers:
  ```python
  def _write_script(film: Path, scenes: list[dict], title: str = "Test Film", logline: str = "A logline.") -> None
  def _write_checks(film: Path, checks: dict) -> None
  def _write_picture(film: Path, panel_id: str) -> Path
  def _panel(panel_id: str, narration: str = "Narration.", dialogue: list[dict] | None = None) -> dict
  ```
  `_write_picture` uses Pillow `Image.new("RGB", (120, 80), color).save(target, "JPEG")`. Use the existing `vault` fixture (`tmp_path` repo copy, `monkeypatch.chdir`); no threads or servers, so `tmp_path` is the only cleanup.

**Definition of done:**
- [ ] `tests/test_book.py`, `test_requirements_lists_reportlab`: reads `Path(__file__).resolve().parents[1] / "requirements.txt"` and asserts `"reportlab>=5.1.3"` is present. Proves spec 24. No fixture cleanup needed.
- [ ] `tests/test_book.py`, `test_manifest_shape_and_repo_relative_paths`: uses `vault`; writes `films/001-walter-dad/book/script.json` with two scenes, e.g. `scenes: [{"scene": "2A", "layer": "daydream", "panels": [_panel("p1"), _panel("p2")]}]`, writes both JPEGs and checks `{"p1": {"scores": {}, "issues": [], "attempts": 1, "passed": True}, "p2": {...}}`; calls `book_film("films/001-walter-dad")`; asserts `clean is True`, both files exist, parsed top-level keys are exactly `{"film", "title", "logline", "pages"}`, `film == "001-walter-dad"`, `title == "Test Film"`, `logline == "A logline."`, `pages` length `2`, first page keys are exactly `{"page", "panel", "scene", "layer", "picture", "narration", "dialogue", "shot", "check"}`, first page `page == 2`, second `page == 3`, `scene == "2A"`, `layer == "daydream"`, `picture == "films/001-walter-dad/book/pictures/p1.jpg"`, narration/dialogue/shot equal the script values, dialogue item keys exactly `{"speaker", "line", "gloss"}`, and `check` equals the exact `checks["p1"]` dict. Proves spec 6, 7, 8, 9, 10, 11, 12.
- [ ] `tests/test_book.py`, `test_missing_checks_allow_failed_null_check`: uses `vault`; writes script and pictures but no `checks.json`; calls `book_film(..., allow_failed=True)`; asserts `clean is True`, both outputs exist, and every manifest page has `check is None`. Proves spec 21 allow branch.
- [ ] `tests/test_book.py`, `test_missing_picture_refuses_and_writes_nothing`: uses `vault`; writes script/checks but omits one picture; calls `book_film`; asserts `clean is False`, neither `book/book.pdf` nor `book/book.json` exists, and `"missing"` is in `report.markdown()`. Proves spec 13.
- [ ] `tests/test_book.py`, `test_failed_check_refuses_and_writes_nothing`: uses `vault`; writes script/picture and `checks.json` with `{"p1": {"passed": False}}`; calls `book_film`; asserts `clean is False`, no outputs, and `"check"` is in `report.markdown()`. Proves spec 14.
- [ ] `tests/test_book.py`, `test_missing_check_refuses_without_allow_failed`: uses `vault`; writes script/picture but no `checks.json`; calls `book_film`; asserts `clean is False`, no outputs, and `"missing check"` is in `report.markdown()`. Proves spec 21 fail branch.
- [ ] `tests/test_book.py`, `test_allow_failed_writes_both_outputs`: uses `vault`; two panels, first missing picture, second `{"passed": False}`; calls `book_film(..., allow_failed=True)`; asserts `clean is True`, both outputs exist, manifest `pages` length `2`, first page `picture == "films/001-walter-dad/book/pictures/p1.jpg"`. Proves spec 15.
- [ ] `tests/test_book.py`, `test_skip_when_both_outputs_exist`: uses `vault`; writes sentinel bytes to `book/book.pdf` and `book/book.json`, removes `book/script.json`; calls `book_film` without `force`; asserts `clean is True`, `"exists"` in `report.markdown()`, and both sentinel byte strings are unchanged. Proves spec 17 and skip-before-read.
- [ ] `tests/test_book.py`, `test_rebuild_when_one_output_exists`: uses `vault`; writes valid script/pictures/checks and only sentinel `book/book.pdf`; calls `book_film`; asserts `clean is True`, both outputs exist, PDF starts with `b"%PDF"`, and `"exists" not in report.markdown()`. Proves spec 18.
- [ ] `tests/test_book.py`, `test_force_replaces_existing_outputs`: uses `vault`; writes valid inputs and sentinel both outputs; calls `book_film(..., force=True)`; asserts `clean is True`, both sentinels are replaced, and `"exists" not in report.markdown()`. Proves spec 19.
- [ ] `tests/test_book.py`, `test_empty_scenes_writes_empty_pages`: uses `vault`; writes `{"title": "Test Film", "logline": "A logline.", "scenes": []}`; calls `book_film`; asserts `clean is True`, manifest `pages == []`, and `book/book.pdf` exists. Proves spec 22 manifest side.
- [ ] `tests/test_book.py`, `test_bad_script_exits_2`: uses `vault`; parameterised over a missing `book/script.json` and `script.json` containing `[]`; calls `main(["book", str(film)])`; asserts return `2` and neither output exists. Proves spec 20.
- [ ] `tests/test_book.py`, `test_malformed_checks_exits_2`: uses `vault`; writes valid script/picture and `checks.json` containing `[]`; calls `main(["book", str(film)])`; asserts return `2` and neither output exists. Proves spec 23.
- [ ] `tests/test_book.py`, `test_cli_missing_picture_exits_1`: uses `vault`; missing picture; `main(["book", str(film)]) == 1`; no outputs. Proves spec 13 through the CLI.
- [ ] `tests/test_book.py`, `test_cli_allow_failed_exits_0`: uses `vault`; missing picture; `main(["book", str(film), "--allow-failed"]) == 0`; both outputs exist. Proves spec 15 through the CLI.
- [ ] `tests/test_book.py`, `test_summary_appended`: uses `vault` and `monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary_path))`; valid inputs; `main(["book", str(film)]) == 0`; `summary_path.read_text()` contains `"VDLC book:"`. Proves spec 25.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Full A5 PDF layout

<!-- phase: 2 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: tests/conftest.py, tests/test_canvas.py, tests/test_config.py, tests/test_gemini.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_pictures.py, tests/test_refs.py, tests/test_refs_cli.py, tests/test_report.py, tests/test_script.py, tests/test_vault.py -->

**Goal:** After this phase, `book/book.pdf` is the full A5 book: title page, one page per manifest panel with fitted picture, narration and dialogue, and STSong-Light for Han text.

**Changes:**
- `vdlc/book.py`: add imports `from reportlab.lib.utils import ImageReader` and `from reportlab.pdfbase.pdfmetrics import stringWidth`.
  - `def _fit_size(image_width: float, image_height: float, max_width: float, max_height: float) -> tuple[float, float]`: `scale = min(max_width / image_width, max_height / image_height)`; return `(image_width * scale, image_height * scale)`.
  - `def _wrap(text: str, font_name: str, font_size: float, max_width: float) -> list[str]`: split each paragraph on spaces; build lines using `stringWidth(candidate, font_name, font_size) <= max_width`; if a single word is too wide (common for Han text with no spaces), split it character by character using `stringWidth(chunk + ch, font_name, font_size)`. Return `[""]` for empty text.
  - `def _draw_text(c: canvas.Canvas, text: str, x: float, y: float, font_size: float = 11, italic: bool = False, max_width: float = 348, leading: float = 14) -> float`: choose `font_name = _font_for(text, italic)`, `c.setFont(font_name, font_size)`, draw each `_wrap(...)` line with `c.drawString(x, y, line)`, decrement `y` by `leading`, and return the final `y`.
  - Replace `_write_pdf(title: str, logline: str, manifest: dict[str, Any], film_path: Path) -> bytes` body:
    1. `pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))`; `buffer = io.BytesIO()`; `c = canvas.Canvas(buffer, pagesize=A5, pageCompression=0)`; `width, height = A5`; `margin = 36`.
    2. Title page: `c.setFont(_font_for(title), 24)`; `c.drawString(margin, height - 120, title)`; `y = _draw_text(c, logline, margin, height - 150, font_size=12, max_width=width - 2*margin, leading=15)`; `c.showPage()`.
    3. For each `page` in `manifest["pages"]`: `picture_path = film_path / "book" / "pictures" / f"{page['panel']}.jpg"`; `y = height - margin`. If `picture_path.is_file()`, open `img = ImageReader(str(picture_path))`, get `iw, ih = img.getSize()`, call `draw_w, draw_h = _fit_size(iw, ih, width - 2*margin, 300)`, draw centered at top with `c.drawImage(img, (width - draw_w) / 2, y - draw_h, width=draw_w, height=draw_h, preserveAspectRatio=True, mask="auto")`, then set `y = y - draw_h - 18`. If the picture is missing, do not draw an image and keep `y = height - margin`.
    4. Draw narration: `y = _draw_text(c, page["narration"], margin, y, font_size=11, max_width=width - 2*margin, leading=14)`; `y -= 4`.
    5. For each dialogue item: read `speaker = item.get("speaker", "")`, `line = item.get("line", "")`, `gloss = item.get("gloss", "")`; `y = _draw_text(c, f"{speaker}: {line}", margin, y, font_size=11, max_width=width - 2*margin, leading=14)`; if `gloss` is truthy, `y = _draw_text(c, gloss, margin + 12, y, font_size=10, italic=True, max_width=width - 2*margin - 12, leading=13)`.
    6. `c.showPage()` after each panel; `c.save()`; return `buffer.getvalue()`.
- `tests/test_book.py`: extend with the Phase 2 tests below. Keep all Phase 1 tests unchanged.

**Definition of done:**
- [ ] `tests/test_book.py`, `test_fit_size_preserves_aspect_ratio`: no fixture; asserts `_fit_size(200, 100, 100, 100) == (100, 50)` and `_fit_size(100, 200, 100, 100) == (50, 100)`. Proves proportional fitting.
- [ ] `tests/test_book.py`, `test_pdf_has_three_pages_for_two_panels_and_a5_media_box`: uses `vault`; creates two panels with both pictures and passing checks; calls `book_film`; reads `book/book.pdf` bytes; asserts `len(re.findall(rb"/Type\s*/Page\b", data)) == 3` (word boundary avoids counting `/Pages`) and `re.search(rb"/MediaBox\s*\[\s*0(?:\.0)?\s+0(?:\.0)?\s+420(?:\.0)?\s+595(?:\.0)?\s*\]", data) is not None`. Proves spec 2 and A5 portrait.
- [ ] `tests/test_book.py`, `test_pdf_title_and_panel_text_and_images`: uses `vault`; title `"Test Film"`, logline `"A logline."`, narration `"First narration."`, dialogue `[{"speaker": "Alice", "line": "Hello", "gloss": "greeting"}]`, two pictures; calls `book_film`; asserts `b"Test Film"`, `b"A logline."`, `b"First narration."`, `b"Alice: Hello"`, `b"greeting"`, and `b"Helvetica-Oblique"` are in PDF bytes, and `data.count(b"/Subtype /Image") == 2` (one image per panel, none on title page). Proves spec 3 and 4.
- [ ] `tests/test_book.py`, `test_han_text_uses_stsong_light`: uses `vault`; title or narration contains `"你好世界"`; calls `book_film`; asserts `b"STSong-Light"` in PDF bytes. Proves spec 5.
- [ ] `tests/test_book.py`, `test_allow_failed_missing_picture_omits_image_but_keeps_text`: uses `vault`; one panel has no picture, check `{"passed": True}`, `allow_failed=True`, narration `"Narration stays."`, dialogue `[{"speaker": "Bob", "line": "Still here", "gloss": "gloss"}]`; calls `book_film`; asserts PDF page count `2`, `b"/Subtype /Image" not in data`, `b"Narration stays."` and `b"Bob: Still here"` are in PDF bytes, and manifest `picture == "films/001-walter-dad/book/pictures/p1.jpg"`. Proves spec 16.
- [ ] `tests/test_book.py`, `test_empty_scenes_pdf_has_one_title_page`: uses `vault`; `scenes: []`; calls `book_film`; asserts PDF page count `1`, `b"Test Film"` and `b"A logline."` are in bytes. Proves spec 22 PDF side.
- [ ] `tests/test_book.py`, `test_empty_dialogue_adds_no_dialogue_lines`: uses `vault`; one panel with `dialogue: []`, title `"Title"`, logline `"Logline"`, narration `"Narration"`; calls `book_film`; asserts `b"Narration"` is in PDF bytes and `b": " not in data`. Proves spec 4 empty-dialogue case.
- [ ] Full suite: `python -m pytest -q` exits `0` after Phase 2, proving the existing tests still pass.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
python -m pytest -q
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks

- `reportlab` missing from the fresh environment: Phase 1 Verify fails when `vdlc/book.py` imports reportlab; the dependency is added in Phase 1.
- The real `book/script.json` scene key differs from the assumed `scene`/`id` + `panels` shape: Phase 1 tests and the final suite catch this; `_scene_id` accepts both `scene` and `id`, and the fixture uses `scene`.
- PDF page-count tests accidentally count `/Type /Pages`: Phase 2 uses `rb"/Type\s*/Page\b"` with a word boundary.
- CJK text is written with Helvetica or STSong-Light is not registered: Phase 2 `test_han_text_uses_stsong_light` fails if `STSong-Light` is absent from the PDF.
- Missing pictures are still passed to `ImageReader`: Phase 2 `test_allow_failed_missing_picture_omits_image_but_keeps_text` fails if an image XObject is written.
- Outputs are written before gating: Phase 1 refusal tests assert neither file exists, and skip tests assert sentinel bytes are unchanged.
- Adding the `book` subcommand breaks parser expectations in `tests/test_main.py`: Phase 2 full-suite run catches regressions while `tests/test_main.py` stays frozen.

## Open questions

- The exact `book/script.json` scene key is not shown in the supplied facts; only the `scenes` list and panel keys are shown. Assumption: each scene is an object with `panels: list` and its id under `scene` or `id`; `_scene_id` accepts either. If the script stage uses another key, add it in `_scene_id` and the fixture without changing the manifest.
- Individual `book/checks.json` entries are copied unchanged; only a non-object top-level file is bad input (`exit 2`). A non-dict entry, or `passed` other than the literal boolean `true`, is a failed check (`exit 1` unless `--allow-failed`), following spec 12 and 23.
- No other unresolved questions: the spec’s assumptions (film folder name, 1-based page numbers including the title page, missing script exits `2`, one-output rebuild, and `--allow-failed` covering missing pictures) are implemented as stated.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/006-vdlc-book-piece-6-book-pdf/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/006-vdlc-book-piece-6-book-pdf`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

