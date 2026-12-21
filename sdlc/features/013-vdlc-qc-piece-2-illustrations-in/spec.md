<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-qc.md#rules-for-every-piece,docs/vdlc-qc.md#facts-the-plan-must-not-guess,docs/vdlc-qc.md#done,docs/vdlc-qc.md#piece-2@6ab8643 -->
## Summary
The book builder will lay out an existing SVG illustration on panel pages that have one, placing it below the sketch and above a comic caption box, and will record the used SVG path in each manifest page. Pages without a usable illustration keep the piece-1 layout, while unreadable SVGs are reported as warnings and never block the book.

## Behaviour
1. Given a panel with `book/illustrations/<panel>.svg` that is at most 1 MB and whose `svg2rlg` result is a `Drawing` with `width > 0` and `height > 0`, when `book_film` builds the book, then that `book.json` page has `"illustration"` equal to `films/<film>/book/illustrations/<panel>.svg`.

2. Given a valid illustration and an existing sketch `book/pictures/<panel>.jpg`, when the panel page is drawn, then the sketch is fitted by `_fit_size(iw, ih, text_width, 140)`, centered horizontally, drawn from `y = height - margin`, and the drawing cursor becomes `y - draw_h - 10`.

3. Given a valid illustration, when the panel page is drawn, then the illustration is scaled by `s = min(text_width / d.width, 220 / d.height)` including when `s > 1`, its width and height are multiplied by `s`, `reportlab.graphics.renderPDF.draw(d, c, (width - d.width) / 2, y - d.height)` is called so it is centered below the sketch, and the cursor becomes `y - d.height - 12`.

4. Given a valid illustration, when the panel page is drawn, then the narration is placed in a comic caption box computed with `lines = _wrap(narration, _font_for(narration), 11, text_width)` and `box_h = len(lines) * 14 + 12`; a rectangle at `(margin - 4, y - box_h)` with width `text_width + 8` and height `box_h` is drawn first with white fill, black stroke and line width 0.75, then narration is drawn via `draw_checked(label, narration, margin, y - 16, font_size=11, leading=14)`, then the cursor becomes `y - box_h - 8`, and dialogue is drawn as today.

5. Given a valid illustration and no sketch file for that panel, when the panel page is drawn, then the illustration starts at `y = height - margin`, and the caption box and dialogue follow as in criteria 3 and 4.

6. Given no `book/illustrations/<panel>.svg` file, when `book_film` builds the book, then that page has `"illustration": null`, no `panel <id> illustration` warning is added for it, and the page is drawn exactly as in piece 1.

7. Given an illustration file that exists but `_load_illustration` returns `None` because the file is over 1 MB, `svg2rlg` returns `None`, the returned `Drawing` has `width` or `height` not greater than 0, or any exception is raised, when `book_film` builds the book, then the report adds a `warn` row with item `panel <id> illustration` and note `unreadable SVG, page drawn without it`, that page's `"illustration"` is `null`, the page is drawn as in piece 1, and the unreadable SVG does not block the book.

8. Given at least one valid illustration is used and there are `M` panel pages, when `book_film` builds the book, then the report adds an `ok` row with item `illustrations` and note exactly `N of M panels illustrated`, where `N` is the number of pages whose `illustration` is non-null.

9. Given no valid illustration is used, when `book_film` builds the book, then no `illustrations` report row is added.

10. Given an already built book and a newly added illustration, when `book_film` runs without `force`, then the existing skip applies with an `ok` row `exists` and the PDF and `book.json` are not rewritten, so the new illustration is not used; given the same state and `force=True`, when `book_film` runs, then it rebuilds and includes the illustration.

11. Given `requirements.txt`, when read, then it contains `svglib>=2.6.0` and still contains `reportlab>=5.1.3`, so `test_requirements_lists_reportlab` and `test_requirements_lists_svglib` both pass.

12. Given the repository test suite, when run in pytest with no network access, secrets or manual steps, then all existing tests and the new tests for an illustrated page, unreadable SVGs, no-illustration layout and the requirement pass.

## Interfaces
All new and changed behaviour belongs in `vdlc/book.py` unless stated otherwise.

```python
def _illustration_target(film_path: Path, panel_id: str) -> Path
```
Returns `film_path / "book" / "illustrations" / f"{panel_id}.svg"`.

```python
def _illustration_repo_path(film_name: str, panel_id: str) -> str
```
Returns `f"films/{film_name}/book/illustrations/{panel_id}.svg"`.

```python
def _load_illustration(path: Path) -> Drawing | None
```
Calls `svg2rlg(str(path))`, where `Drawing` is `reportlab.graphics.shapes.Drawing` as returned by `svglib.svglib.svg2rlg`. Returns `None` when the file is over 1 MB, `svg2rlg` returns `None`, the returned `Drawing` has `width` or `height` not greater than 0, or any exception is raised.

```python
def _build_pages(script: dict[str, Any], checks: dict[str, Any], film_name: str) -> list[dict[str, Any]]
```
Return type and parameters are unchanged. Each returned page dict includes `"illustration"`: `null` unless `book_film` has determined the panel's SVG loads successfully, in which case it is `_illustration_repo_path(film_name, panel_id)`.

```python
def _write_pdf(title: str, logline: str, manifest: dict[str, Any], film_path: Path) -> tuple[bytes, list[str]]
```
Signature and return type are unchanged. When a page's `"illustration"` is non-null, it draws the sketch and illustration and caption box as specified in Behaviour; otherwise it draws the piece-1 layout. Overflow handling via `draw_checked` and the returned overflow list stay as today.

```python
def book_film(film_path: str | Path, force: bool = False, allow_failed: bool = False) -> tuple[Report, bool]
```
Signature and return type are unchanged. It sets each page's `"illustration"` value, adds the `warn` rows for unreadable SVGs, adds the `ok` `illustrations` row when `N > 0`, and keeps the existing `--force` / `exists` behaviour.

`vdlc/book.py` also needs the imports used by these interfaces: `svg2rlg` from `svglib.svglib`, and `renderPDF` from `reportlab.graphics`.

`requirements.txt` adds the line `svglib>=2.6.0`.

## Out of scope
- Drawing, generating, editing or validating illustration content with any model; the engine only lays out SVG files it finds.
- Converting sketches or other image formats into illustrations.
- Changes to panel ids, panel count, script text, or picture files.
- Workflow, job, artifact and pull-request changes.
- Changing pages without illustrations from the piece-1 layout, or changing the title page.
- Adding a new CLI flag; adding an illustration to an existing book uses the existing `--force`.
- The standing never-in-scope list: video, paid image calls, an `ANTHROPIC_API_KEY`, engine model calls for QC or drawing, changing the default vision model, and `vdlc-review` reviewer settings.

## Open questions
None.
