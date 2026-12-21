<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-lint.md#rules-for-every-piece,docs/vdlc-lint.md#facts-the-plan-must-not-guess,docs/vdlc-lint.md#piece-1@a12e6c7 -->
## Approach
Add a pure `vdlc/layout.py` box-and-collision checker, wire the book stage's existing draw calls to record text, picture, illustration and caption boxes, append layout problems to the existing report after overflow warnings without changing PDF/manifest writing or exit codes, and add the README paragraph plus its test.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| The book stage reports text overlapping text, a picture or the illustration, and text overlapping the caption box without lying wholly inside it, as `warn` rows named `title page layout` or `panel <id> layout`. | 4, 6, 7, 8, 9, 10, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22 | Phase 2 |
| Overlap is judged with the 0.01 pt tolerance, and each problem appears once, in order. | 1, 2, 3, 5, 11, 12 | Phase 1 |
| The fixture film, an illustrated page with Chinese dialogue and a gloss, and a three-line title produce no layout warn rows. | 23, 24, 25, 26, 27 | Phase 2 |
| With the caption-to-dialogue gap reduced to 8, an illustrated page containing `Dad: 你好` reports `panel p1 layout` with `dialogue crosses the caption box border`. | 9, 28 | Phase 2 |
| The `## Quality control` section of `README.md` gains its paragraph on the book stage's layout check, and `tests/test_readme.py` checks its key phrase. | 29 | Phase 3 |
| The existing tests still pass. | 30 | Final suite (all phases) |

## Phase 1: Pure layout module
<!-- phase: 1 -->
<!-- targets: vdlc/layout.py, tests/test_layout.py -->
<!-- frozen: vdlc/book.py, tests/test_book.py, tests/test_readme.py, tests/test_script.py -->

**Goal:** `layout_problems` and `text_line_box` implement every collision rule with the 0.01 pt tolerance, first-detection order and no duplicate messages.

**Changes:**
- `vdlc/layout.py` (new): add exactly:
  - `@dataclass(frozen=True) class Box` with fields in this order: `kind: str`, `label: str`, `x0: float`, `y0: float`, `x1: float`, `y1: float`.
  - `TOLERANCE = 0.01`.
  - `def text_line_box(label: str, line: str, x: float, baseline: float, font_name: str, font_size: float) -> Box | None`. Return `None` when `line == ""`; otherwise import `getAscentDescent` and `stringWidth` from `reportlab.pdfbase.pdfmetrics`, compute `ascent, descent = getAscentDescent(font_name, font_size)`, and return `Box(kind="text", label=label, x0=x, y0=baseline + descent, x1=x + stringWidth(line, font_name, font_size), y1=baseline + ascent)`.
  - `def _overlaps(a: Box, b: Box) -> bool` returning `min(a.x1, b.x1) - max(a.x0, b.x0) > TOLERANCE and min(a.y1, b.y1) - max(a.y0, b.y0) > TOLERANCE`.
  - `def _wholly_inside(text: Box, caption: Box) -> bool` returning `text.x0 >= caption.x0 and text.x1 <= caption.x1 and text.y0 >= caption.y0 and text.y1 <= caption.y1`.
  - `def layout_problems(boxes: list[Box]) -> list[str]`. Iterate `for i, a in enumerate(boxes): for b in boxes[i + 1:]:`, skip when `not _overlaps(a, b)`. Keep `messages: list[str]` and `seen: set[str]`; append a message only if it is not in `seen`. For text/text append `f"{a.label} overlaps {b.label}"`. For text/picture or text/illustration append `f"{text.label} overlaps the {other.kind}"` in either draw order. For text/caption append `f"{text.label} crosses the caption box border"` only when `_wholly_inside(text, caption)` is false. Ignore all non-text/non-caption pairs. Return `messages`.
- `tests/test_layout.py` (new): add the tests listed below.

**Definition of done:**
- [ ] `tests/test_layout.py`, `test_empty_boxes_return_empty_list`: `layout_problems([]) == []`.
- [ ] `tests/test_layout.py`, `test_text_line_box_empty_line_returns_none`: `text_line_box("narration", "", 10, 100, "Helvetica", 11) is None`.
- [ ] `tests/test_layout.py`, `test_text_line_box_uses_font_metrics`: with `line = "Hello"`, `label = "narration"`, `x = 10`, `baseline = 100`, `font_name = "Helvetica"`, `font_size = 11`, compute expected `ascent, descent = getAscentDescent("Helvetica", 11)` and `width = stringWidth("Hello", "Helvetica", 11)`; assert the returned `Box` equals `Box("text", "narration", 10, 100 + descent, 10 + width, 100 + ascent)`.
- [ ] `tests/test_layout.py`, `test_text_boxes_overlap_in_draw_order`: `Box("text", "first", 0, 0, 50, 10)` and `Box("text", "second", 40, 5, 80, 15)` produce exactly `["first overlaps second"]`.
- [ ] `tests/test_layout.py`, `test_overlap_requires_both_dimensions_above_tolerance`: cases with intersection width exactly `0.01` or height exactly `0.01` produce `[]`; a pair with width and height `0.011` produces the text/text message.
- [ ] `tests/test_layout.py`, `test_text_overlapping_picture_reports_picture`: text box and `Box("picture", "picture", ...)` overlapping by more than `0.01` in both axes produce `["narration overlaps the picture"]`.
- [ ] `tests/test_layout.py`, `test_text_overlapping_illustration_reports_illustration`: same pattern with `Box("illustration", "illustration", ...)` produces `["narration overlaps the illustration"]`.
- [ ] `tests/test_layout.py`, `test_text_wholly_inside_caption_is_ignored`: caption `Box("caption", "caption", 0, 0, 100, 100)` and text `Box("text", "dialogue", 10, 10, 20, 20)` produce `[]`.
- [ ] `tests/test_layout.py`, `test_text_crossing_caption_border_reports`: caption `Box("caption", "caption", 0, 0, 100, 100)` and text `Box("text", "dialogue", 90, 10, 110, 20)` produce `["dialogue crosses the caption box border"]`.
- [ ] `tests/test_layout.py`, `test_text_not_overlapping_caption_is_ignored`: caption at `0,0,100,100` and text at `110,10,120,20` produce `[]`.
- [ ] `tests/test_layout.py`, `test_non_text_overlaps_are_ignored`: overlapping picture and illustration boxes produce `[]`.
- [ ] `tests/test_layout.py`, `test_messages_are_deduplicated_in_first_detection_order`: boxes in this list order — `Box("text", "title", 0, 0, 50, 50)`, `Box("picture", "picture", 0, 0, 50, 50)`, `Box("text", "logline", 10, 10, 60, 60)`, `Box("picture", "picture", 10, 10, 60, 60)` — produce exactly `["title overlaps the picture", "title overlaps logline", "logline overlaps the picture"]`.

**Verify:**
```bash
python -m pytest tests/test_layout.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Wire layout boxes into the book stage
<!-- phase: 2 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: vdlc/layout.py, tests/test_layout.py, tests/test_readme.py, tests/test_script.py -->

**Goal:** The book stage records layout boxes from the same numbers used to draw each page and adds layout `warn` rows after overflow rows while still writing the PDF and manifest.

**Changes:**
- `vdlc/book.py`: add `from vdlc.layout import Box, layout_problems, text_line_box`.
- `vdlc/book.py`: add module constant `CAPTION_DIALOGUE_GAP = 18` and replace the literal `18` in the caption-box advance with `CAPTION_DIALOGUE_GAP`.
- `vdlc/book.py`: change `_draw_text` to exactly:
  `def _draw_text(c: canvas.Canvas, text: str, x: float, y: float, font_size: float = 11, italic: bool = False, max_width: float = 348, leading: float = 14, boxes: list | None = None, label: str = "text") -> float`.
  Keep the existing `_font_for(text, italic)` / `_wrap(...)` / drawString / `y -= leading` flow. After each drawn `line`, when `boxes is not None`, call `text_line_box(label, line, x, y, font_name, font_size)` using the current baseline `y` and append it when the result is not `None`.
- `vdlc/book.py`: inside `_write_pdf`, define `page_boxes: list[Box]` and reset it to `[]` at the start of each page. Change the closure to exactly:
  `def draw_checked(page_label: str, text: str, x: float, y: float, font_size: float = 11, italic: bool = False, leading: float = 14, max_width: float = text_width, label: str = "text") -> float`.
  Pass `boxes=page_boxes` and `label=label` into `_draw_text`.
- `vdlc/book.py`: update existing text draw calls to pass labels: title page `label="title"`, logline `label="logline"`, draft line `label="draft line"`; panel page narration `label="narration"`, each dialogue line `label="dialogue"`, each gloss `label="gloss"`.
- `vdlc/book.py`: record non-text boxes from the exact draw numbers:
  - After or before the picture/sketch `c.drawImage(img, (width - draw_w) / 2, y - draw_h, width=draw_w, height=draw_h, ...)`, append `Box("picture", "picture", (width - draw_w) / 2, y - draw_h, (width - draw_w) / 2 + draw_w, y)`.
  - After or before `renderPDF.draw(d, c, (width - d.width) / 2, y - d.height)`, append `Box("illustration", "illustration", (width - d.width) / 2, y - d.height, (width - d.width) / 2 + d.width, y)`.
  - After or before `c.rect(margin - 4, y - box_h, text_width + 8, box_h, stroke=1, fill=1)`, append `Box("caption", "caption", margin - 4, y - box_h, margin - 4 + text_width + 8, y)`.
- `vdlc/book.py`: change `_write_pdf` to exactly:
  `def _write_pdf(title: str, logline: str, manifest: dict[str, Any], film_path: Path, problems: list | None = None) -> tuple[bytes, list[str]]`.
  After each page's draws, before moving to the next page, when `problems is not None`, append `(page_label, text)` for every `text` in `layout_problems(page_boxes)`, where `page_label` is the same `"title"` or panel id used by `draw_checked`. Keep the existing two-value return shape.
- `vdlc/book.py`: in `book_film`, create `problems: list[tuple[str, str]] = []`, call `_write_pdf(title, logline, manifest, film_path, problems)` with the fifth argument positional, then after the existing overflow-row loop add:
  `for label, text in problems: report.add("warn", "title page layout" if label == "title" else f"panel {label} layout", text)`.
  Do not change the return value or add `fail` rows for layout problems.
- `tests/test_book.py`: append only the tests below; leave every existing test unchanged, especially the existing `test_book_film_adds_layout_warnings` and its positional-only `_write_pdf` replacement.

**Definition of done:**
- [ ] `tests/test_book.py`, appended `test_draw_text_appends_one_box_per_drawn_line`: create `boxes = []` and `c = canvas.Canvas(BytesIO())`; call `_draw_text(c, "word " * 30, 36, 500, max_width=80, boxes=boxes, label="narration")`; assert `len(boxes) == len(_wrap("word " * 30, "Helvetica", 11, 80))` and every box has `kind == "text"` and `label == "narration"`. Uses in-memory `BytesIO`; no file teardown.
- [ ] `tests/test_book.py`, appended `test_write_pdf_records_all_box_kinds`: set up `film = _film(vault)`, `_valid_book(film, panels=("p1",))`, overwrite the script with `_write_script(film, [_scene(_panel("p1", narration="Narration.", dialogue=[{"speaker": "Dad", "line": "你好", "gloss": "Hello."}]))])`, then `_write_picture(film, "p1")` and `_write_illustration(film, "p1", SIMPLE_ILLUSTRATION)`. Monkeypatch `vdlc.book.layout_problems` with `def fake_layout(boxes): captured.extend(boxes); return []`; run `book_film(film, force=True)`; assert `ok is True` and `{"text", "picture", "illustration", "caption"} <= {box.kind for box in captured}`. `monkeypatch` fixture undoes the patch.
- [ ] `tests/test_book.py`, appended `test_book_film_has_no_layout_warnings_for_fixture`: `film = _film(vault)`, `_valid_book(film, panels=("p1",))`, `_write_picture(film, "p1")`; assert `book_film(film, force=True)[1] is True` and `[row for row in report.rows if row.status == "warn" and row.item.endswith(" layout")] == []`.
- [ ] `tests/test_book.py`, appended `test_book_film_no_panels_has_no_layout_warnings`: `film = _film(vault)`, `_write_script(film, [], title="Empty", logline="A logline.")`, `_write_checks(film, {})`; assert `book_film(film, force=True)[1] is True` and the report has no `warn` rows with `item.endswith(" layout")`.
- [ ] `tests/test_book.py`, appended `test_book_film_illustrated_chinese_dialogue_and_gloss_has_no_layout_warnings`: same setup as `test_write_pdf_records_all_box_kinds` without the monkeypatch; assert `ok is True` and no layout warn rows.
- [ ] `tests/test_book.py`, appended `test_book_film_three_line_title_has_no_layout_warnings`: `film = _film(vault)`, `_valid_book(film, panels=("p1",))`; use `long_title = "A Very Long Title That Wraps Across Three Lines In The Book Stage Layout"`; assert `len(_wrap(long_title, "Helvetica", 24, A5[0] - 2 * 36)) == 3`; overwrite the script with `_write_script(film, [_scene(_panel("p1"))], title=long_title)`, write the picture with `_write_picture(film, "p1")`; assert `ok is True` and no layout warn rows.
- [ ] `tests/test_book.py`, appended `test_book_film_caption_dialogue_gap_8_reports_dialogue_border`: set up `film = _film(vault)`, `_valid_book(film, panels=("p1",))`, overwrite with `_write_script(film, [_scene(_panel("p1", narration="Narration.", dialogue=[{"speaker": "Dad", "line": "你好", "gloss": ""}]))])`, `_write_picture(film, "p1")`, `_write_illustration(film, "p1", SIMPLE_ILLUSTRATION)`; monkeypatch `vdlc.book.CAPTION_DIALOGUE_GAP` to `8`; run `book_film(film, force=True)`; assert `ok is True`, no row has `status == "fail"`, both `pdf_path, manifest_path = _outputs(film)` exist, and `("warn", "panel p1 layout", "dialogue crosses the caption box border") in [(row.status, row.item, row.note) for row in report.rows]`. `monkeypatch` undoes the gap change.
- [ ] Existing `test_book_film_adds_layout_warnings` remains unchanged and passes in the same `tests/test_book.py` run, proving `_write_pdf` is called with the fifth `problems` argument positionally and the overflow rows keep their existing item names.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: README Quality control paragraph and test
<!-- phase: 3 -->
<!-- targets: README.md, tests/test_readme.py -->
<!-- frozen: vdlc/book.py, vdlc/layout.py, tests/test_book.py, tests/test_layout.py -->

**Goal:** The `## Quality control` section documents the book layout check, and `tests/test_readme.py` fails if the key phrase disappears.

**Changes:**
- `README.md`: append one paragraph to the existing `## Quality control` section, without changing any heading or any other section:
  `**Book layout.** The book stage checks text against text, pictures, the illustration and the caption box, and reports problems as `title page layout` or `panel <id> layout` warn rows after the existing overflow warnings; the PDF and manifest are still written.`
- `tests/test_readme.py`: append one test:
  `def test_quality_control_mentions_book_layout_warnings():` using `section = _section("Quality control")`; assert `"`panel <id> layout` warn rows" in section`.

**Definition of done:**
- [ ] `tests/test_readme.py`, appended `test_quality_control_mentions_book_layout_warnings`: reads the `## Quality control` section and asserts the exact substring `` `panel <id> layout` warn rows `` is present.
- [ ] `tests/test_readme.py::test_h2_headings_in_order` still passes, proving the heading list and order are unchanged.

**Verify:**
```bash
python -m pytest tests/test_readme.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The pure layout ordering, deduplication and tolerance logic can be subtly wrong; Phase 1's `tests/test_layout.py` catches ordering, exact `0.01` boundary and duplicate-message cases.
- Recorded picture, sketch, illustration or caption boxes can use a different coordinate than the draw call; Phase 2's `test_write_pdf_records_all_box_kinds` catches missing kinds, and the gap-8 test catches caption-box vertical placement.
- `_draw_text` signature and keyword order can break existing book drawing calls; the existing `tests/test_book.py` PDF and text tests run in Phase 2 and catch regressions.
- `book_film` can accidentally pass `problems` by keyword, breaking the positional-only `_write_pdf` replacement in the existing `test_book_film_adds_layout_warnings`; Phase 2 runs that unchanged test.
- `CAPTION_DIALOGUE_GAP` can remain a local literal, so the gap-8 monkeypatch would not take effect; the Phase 2 gap-8 test catches it.
- README edits can move headings or change another section; Phase 3's `tests/test_readme.py` catches both the key phrase and the heading order.
- Final regression risk across unrelated stages; the final whole-suite verification and each phase's Verify block re-run on the finished branch.

## Open questions
- The exact README key phrase formatting is not named. Assumption: the paragraph contains `` `panel <id> layout` warn rows `` and `tests/test_readme.py` asserts that exact backticked substring.
- The exact order of distinct `layout_problems` messages is not pinned beyond "in order". Assumption: compare boxes in list/draw order with later boxes, deduplicating while preserving first occurrence, as specified in Phase 1.
- New test function names are not pinned by the approved documents. Assumption: the names in this plan are used; no public API depends on them.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/016-vdlc-lint-piece-1-layout-check/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/016-vdlc-lint-piece-1-layout-check`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

