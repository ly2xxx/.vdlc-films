<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-qc.md#rules-for-every-piece,docs/vdlc-qc.md#facts-the-plan-must-not-guess,docs/vdlc-qc.md#done,docs/vdlc-qc.md#piece-2@736d46b -->
## Approach
Add illustration discovery and reporting to `book_film` first, then teach `_write_pdf` to lay out a loaded SVG below the sketch and above a comic caption box, leaving every non-illustrated page on the piece-1 path. The work is split into two reviewable phases: dependency/helper/manifest/report plumbing, then PDF layout and force-rebuild behaviour, with all new tests added to `tests/test_book.py` so each phase’s Verify block proves itself.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| Every page whose panel has `book/illustrations/<panel>.svg` shows the sketch on top, the SVG illustration fitted below it, and the narration in a comic caption box. | 1, 2, 3, 4, 5 | Phase 2 |
| Pages without an illustration keep the piece-1 layout, and every manifest page records `illustration` as the repo-relative SVG path when used or `null` otherwise. | 1, 2, 6 | Phase 1 (manifest path/null), Phase 2 (piece-1 layout) |
| An unreadable SVG (malformed, size-less, over 1 MB, or otherwise failing to load) produces a `warn` row `panel <id> illustration` and the page is drawn as before. | 7 | Phase 1 (warn/null), Phase 2 (drawn as before) |
| `book_film` adds an `ok` row `illustrations` saying `"N of M panels illustrated"` when N > 0, and adding an illustration to an already built book requires `--force`. | 8, 9, 10 | Phase 1 (summary), Phase 2 (`--force` rebuild) |
| `requirements.txt` lists `svglib>=2.6.0`, and the new tests cover an illustrated page, the unreadable cases, no-illustration layout, and the requirement. | 11, 12 | Phase 1 (requirement and unreadable/null tests), Phase 2 (illustrated page and no-illustration layout tests) |
| The existing tests still pass. | 12 | Phase 1 and Phase 2 each run the whole `tests/test_book.py` module |

## Phase 1: Illustration discovery and reporting
<!-- phase: 1 -->
<!-- targets: requirements.txt, vdlc/book.py, tests/test_book.py -->
<!-- frozen: tests/conftest.py, tests/test_readme.py, tests/test_workflow.py -->

**Goal:** `book_film` records a valid illustration path on each manifest page, warns on unreadable SVGs, adds the summary row when any illustration is used, and `requirements.txt` contains `svglib>=2.6.0`, without changing PDF layout.

**Changes:**
- `requirements.txt`: add the exact line `svglib>=2.6.0`. Keep `reportlab>=5.1.3`.
- `vdlc/book.py`:
  - Add imports:
    ```python
    from reportlab.graphics.shapes import Drawing
    from svglib.svglib import svg2rlg
    ```
  - Add module constant:
    ```python
    ILLUSTRATION_MAX_BYTES = 1_000_000
    ```
  - Add these functions exactly:
    ```python
    def _illustration_target(film_path: Path, panel_id: str) -> Path:
        return film_path / "book" / "illustrations" / f"{panel_id}.svg"


    def _illustration_repo_path(film_name: str, panel_id: str) -> str:
        return f"films/{film_name}/book/illustrations/{panel_id}.svg"


    def _load_illustration(path: Path) -> Drawing | None:
        try:
            if path.stat().st_size > ILLUSTRATION_MAX_BYTES:
                return None
            drawing = svg2rlg(str(path))
            if drawing is None or drawing.width <= 0 or drawing.height <= 0:
                return None
            return drawing
        except Exception:
            return None
    ```
  - In `_build_pages`, add `"illustration": None` to every returned page dict, immediately after `"picture": _picture_repo_path(film_name, panel_id),`.
  - In `book_film`, after the existing per-page picture/check validation (after any `return report, False` for missing/failed inputs) and before the manifest is assembled, add:
    ```python
    illustrated = 0
    for page in pages:
        panel_id = page["panel"]
        target = _illustration_target(film_path, panel_id)
        if not target.is_file():
            continue
        if _load_illustration(target) is None:
            report.add(
                "warn",
                f"panel {panel_id} illustration",
                "unreadable SVG, page drawn without it",
            )
            continue
        page["illustration"] = _illustration_repo_path(film_name, panel_id)
        illustrated += 1
    if illustrated > 0:
        report.add(
            "ok",
            "illustrations",
            f"{illustrated} of {len(pages)} panels illustrated",
        )
    ```
    Use the already-normalised `film_path: Path` and existing `film_name` variable in `book_film`.
- `tests/test_book.py`:
  - Add helper near the existing book helpers:
    ```python
    VALID_ILLUSTRATION = (
        "<svg xmlns='http://www.w3.org/2000/svg' width='400' height='300'>"
        "<rect width='400' height='300' fill='#336699'/></svg>"
    )


    def _write_illustration(film: Path, panel_id: str, content: str | bytes = VALID_ILLUSTRATION) -> Path:
        path = film / "book" / "illustrations" / f"{panel_id}.svg"
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        return path
    ```
  - Extend `test_manifest_shape_and_repo_relative_paths` to include `"illustration"` in the expected page keys and assert that a book built without SVGs has `page["illustration"] is None`.
  - Add the tests listed below.

**Definition of done:**
- [ ] `tests/test_book.py`, `test_requirements_lists_svglib`: read `requirements.txt` from the repository root with `Path(__file__).resolve().parents[1] / "requirements.txt"`; assert `"svglib>=2.6.0"` is in the lines. Proves spec behaviour 11.
- [ ] `tests/test_book.py`, `test_manifest_records_illustration_and_summary`: call `_valid_book(film, panels=("p1",))`, then `_write_illustration(film, "p1")`, then `report, _ = book_film(film)`; assert `_manifest(film)["pages"][0]["illustration"] == "films/001-walter-dad/book/illustrations/p1.svg"`, one row from `_rows(report, "illustrations")` with `status == "ok"` and `note == "1 of 1 panels illustrated"`, and no `_rows(report, "panel p1 illustration")`. Proves spec behaviours 1 (manifest) and 8.
- [ ] `tests/test_book.py`, `test_manifest_illustration_null_without_svg`: call `_valid_book(film, panels=("p1",))`, then `report, _ = book_film(film)`; assert `_manifest(film)["pages"][0]["illustration"] is None`, no `panel p1 illustration` row, and no `illustrations` row. Proves spec behaviours 6 (manifest side) and 9.
- [ ] `tests/test_book.py`, `test_unreadable_illustration_warns_and_keeps_book`, parametrised over three byte payloads: malformed `b"<svg><not-closed"`, size-less `b"<svg xmlns='http://www.w3.org/2000/svg'><rect width='10' height='10'/></svg>"`, and a payload longer than `1_000_000` bytes such as `b"<svg xmlns='http://www.w3.org/2000/svg' width='400' height='300'>" + b" " * 1_000_000 + b"</svg>"`. For each: `_valid_book`, `_write_illustration(film, "p1", content)`, `report, _ = book_film(film)`; assert `_manifest(film)["pages"][0]["illustration"] is None`, exactly one `warn` row with item `"panel p1 illustration"` and note `"unreadable SVG, page drawn without it"`, no `illustrations` row, and both `_outputs(film)` paths exist. Proves spec behaviour 7.
- [ ] All tests use the existing `vault` fixture; no server, thread or external process is started, so pytest’s temporary directory is the only cleanup.
- [ ] Any other observable check: none beyond the automated tests; the Verify block runs the full book test module.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Illustrated page layout and force rebuild
<!-- phase: 2 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: requirements.txt, tests/conftest.py, tests/test_readme.py, tests/test_workflow.py -->

**Goal:** Illustrated panel pages draw the sketch, then the scaled SVG, then the comic caption box, while pages without illustrations still draw exactly as piece 1, and a newly added illustration only appears after `book_film(..., force=True)`.

**Changes:**
- `vdlc/book.py`:
  - Add import:
    ```python
    from reportlab.graphics import renderPDF
    ```
  - Replace the panel-page loop in `_write_pdf` with this branch structure. Keep the title-page code and the dialogue rendering behaviour unchanged:
    ```python
    for page in manifest["pages"]:
        label = str(page["panel"])
        picture_path = film_path / "book" / "pictures" / f"{page['panel']}.jpg"
        illustration = None
        if page.get("illustration"):
            illustration = _load_illustration(_illustration_target(film_path, page["panel"]))

        y = height - margin

        if illustration is not None:
            if picture_path.is_file():
                img = ImageReader(str(picture_path))
                iw, ih = img.getSize()
                draw_w, draw_h = _fit_size(iw, ih, text_width, 140)
                c.drawImage(
                    img,
                    (width - draw_w) / 2,
                    y - draw_h,
                    width=draw_w,
                    height=draw_h,
                    preserveAspectRatio=True,
                    mask="auto",
                )
                y = y - draw_h - 10

            d = illustration
            s = min(text_width / d.width, 220 / d.height)
            d.scale(s, s)
            d.width *= s
            d.height *= s
            renderPDF.draw(d, c, (width - d.width) / 2, y - d.height)
            y = y - d.height - 12

            lines = _wrap(page["narration"], _font_for(page["narration"]), 11, text_width)
            box_h = len(lines) * 14 + 12
            c.setFillColorRGB(1, 1, 1)
            c.setStrokeColorRGB(0, 0, 0)
            c.setLineWidth(0.75)
            c.rect(margin - 4, y - box_h, text_width + 8, box_h, stroke=1, fill=1)
            c.setFillColorRGB(0, 0, 0)
            draw_checked(label, page["narration"], margin, y - 16, font_size=11, leading=14)
            y = y - box_h - 8
        else:
            if picture_path.is_file():
                img = ImageReader(str(picture_path))
                iw, ih = img.getSize()
                draw_w, draw_h = _fit_size(iw, ih, text_width, 300)
                c.drawImage(
                    img,
                    (width - draw_w) / 2,
                    y - draw_h,
                    width=draw_w,
                    height=draw_h,
                    preserveAspectRatio=True,
                    mask="auto",
                )
                y = y - draw_h - 18
            y = draw_checked(label, page["narration"], margin, y, font_size=11, leading=14)
            y -= 4

        for item in page["dialogue"]:
            speaker = item.get("speaker", "")
            line = item.get("line", "")
            gloss = item.get("gloss", "")
            y = draw_checked(label, f"{speaker}: {line}", margin, y, font_size=11, leading=14)
            if gloss:
                y = draw_checked(
                    label,
                    gloss,
                    margin + 12,
                    y,
                    font_size=10,
                    italic=True,
                    leading=13,
                    max_width=text_width - 12,
                )
    ```
    If `page["illustration"]` is non-null but `_load_illustration` returns `None` because the file disappeared, the `else` branch draws the piece-1 layout.
- `tests/test_book.py`:
  - Add `from PIL import Image`, `from reportlab.lib.pagesizes import A5`, `from reportlab.pdfgen import canvas as pdfcanvas`, and `import vdlc.book as book_module` if not already present.
  - Add helper:
    ```python
    def _write_sized_picture(film: Path, panel_id: str, size: tuple[int, int] = (100, 80)) -> Path:
        path = film / "book" / "pictures" / f"{panel_id}.jpg"
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", size, (120, 90, 60)).save(path)
        return path
    ```
  - Add the tests listed below.

**Definition of done:**
- [ ] `tests/test_book.py`, `test_illustrated_page_draws_sketch_svg_and_caption`: `film = _film(vault)`, `_valid_book(film, panels=("p1",))`, `_write_sized_picture(film, "p1", (100, 80))`, `_write_illustration(film, "p1")`. Monkeypatch `vdlc.book.renderPDF.draw` with `lambda d, c, x, y: draw_calls.append((d, x, y))`; monkeypatch `pdfcanvas.Canvas.rect` to append `(x, y, width, height, stroke, fill)` and call the original; monkeypatch `pdfcanvas.Canvas.setFillColorRGB` to record `(r, g, b)` and call the original; monkeypatch `book_module._draw_text` with a recorder that appends `(text, x, y, font_size, leading)` and delegates to the original. Call `book_film(film)`. With `width, height = A5`, `margin = 36`, `text_width = width - 2 * margin`, `expected_s = min(text_width / 300, 220 / 225)`, assert: one draw call; `d.width == pytest.approx(300 * expected_s)`; `d.height == pytest.approx(225 * expected_s)`; draw `x == pytest.approx((width - d.width) / 2)`; draw `y == pytest.approx(height - 36 - 140 - 10 - d.height)`; one rect at `x == 32`, `y == pytest.approx(height - 444)`, `width == pytest.approx(text_width + 8)`, `height == 26`, `stroke == 1`, `fill == 1`; `(1, 1, 1)` appears in fill calls before `(0, 0, 0)`; the `"Narration."` text record has `x == 36`, `y == pytest.approx(height - 434)`, `font_size == 11`, `leading == 14`. Proves spec behaviours 2, 3, 4 and the caption box.
- [ ] `tests/test_book.py`, `test_no_illustration_page_keeps_piece_one_layout`: `_valid_book(film, panels=("p1",))`, `_write_sized_picture(film, "p1", (100, 80))`, no SVG; monkeypatch `renderPDF.draw` and `_draw_text` recorders as above; call `book_film(film)`. Assert no `renderPDF.draw` calls, `_manifest(film)["pages"][0]["illustration"] is None`, and the `"Narration."` text record has `y == pytest.approx(height - 36 - _fit_size(100, 80, text_width, 300)[1] - 18)`. Proves spec behaviour 6 (layout side).
- [ ] `tests/test_book.py`, `test_small_illustration_scales_up_and_no_sketch_starts_at_top`: `film = _film(vault)` with no picture file, write a `100` by `50` SVG with `_write_illustration`. Build `manifest = {"backend": "sketch", "pages": [{"panel": "p1", "picture": "films/001-walter-dad/book/pictures/p1.jpg", "narration": "Narration.", "dialogue": [], "illustration": "films/001-walter-dad/book/illustrations/p1.svg"}]}` and call `_write_pdf("Test Film", "A logline.", manifest, film)`. Monkeypatch `renderPDF.draw` to record calls. Assert one call; `d.width == pytest.approx(text_width)` (because the 75 pt wide drawing upscales to the text width), `d.height == pytest.approx(37.5 * text_width / 75)`, and draw `y == pytest.approx(height - 36 - d.height)` (no sketch means it starts at `height - margin`). Proves spec behaviours 3 (upscaling) and 5.
- [ ] `tests/test_book.py`, `test_unreadable_illustration_never_calls_renderpdf`: `_valid_book(film, panels=("p1",))`, `_write_illustration(film, "p1", b"<svg><not-closed")`, monkeypatch `renderPDF.draw` to record, call `book_film(film)`. Assert no draw calls and `_manifest(film)["pages"][0]["illustration"] is None`. Proves spec behaviour 7 (drawn as before).
- [ ] `tests/test_book.py`, `test_force_rebuilds_to_include_new_illustration`: `_valid_book(film, panels=("p1",))`; `book_film(film)` with no SVG; save `pdf_before = _outputs(film)[0].read_bytes()` and `json_before = _outputs(film)[1].read_bytes()`; add `_write_illustration(film, "p1")`; monkeypatch `renderPDF.draw` to record; call `book_film(film)` without force and assert an `ok` `exists` row, page `illustration is None`, and both saved byte strings are unchanged; call `book_film(film, force=True)` and assert page `illustration == "films/001-walter-dad/book/illustrations/p1.svg"`, `_rows(report_force, "illustrations")[0].note == "1 of 1 panels illustrated"`, and exactly one `renderPDF.draw` call. Proves spec behaviours 8 and 10.
- [ ] All monkeypatches are pytest-managed and auto-undone; `vault` uses pytest `tmp_path`, and no server or thread is started, so no manual teardown is needed.
- [ ] Any other observable check: none beyond the automated tests; the tests call `book_film` and `_write_pdf` directly and the Verify block runs the full book test module.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Adding `"illustration"` to every manifest page could break an exact-shape assertion in `test_manifest_shape_and_repo_relative_paths`; Phase 1 updates that test and runs the whole `tests/test_book.py` module.
- `svglib` may fail to import or install; Phase 1 adds the requirement test and imports, and the Verify environment installs `requirements.txt` before running pytest.
- Scaling the `Drawing` in place is easy to get wrong; Phase 2 asserts the recorded drawing’s width, height, centred x and bottom-left y, including an upscaling case.
- The white caption-box fill could leave narration invisible if the fill is not reset; Phase 2’s caption test records `setFillColorRGB` and asserts a black fill follows the white fill.
- The illustrated branch could accidentally change non-illustrated pages; Phase 2’s no-illustration test asserts no `renderPDF.draw` call and the piece-1 narration y.
- The existing skip rule could be bypassed or could read illustrations too early; Phase 2’s force test asserts the no-force call preserves both output files and leaves the manifest null, then `force=True` rebuilds with the illustration.

## Open questions
- “Over 1 MB” is not defined as decimal or binary megabytes. This plan assumes `1_000_000` bytes, uses `1_000_001` bytes in the Phase 1 unreadable test, and stores the limit in `ILLUSTRATION_MAX_BYTES`.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/013-vdlc-qc-piece-2-illustrations-in/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/013-vdlc-qc-piece-2-illustrations-in`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

