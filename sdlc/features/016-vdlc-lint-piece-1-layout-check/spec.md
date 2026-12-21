<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-lint.md#rules-for-every-piece,docs/vdlc-lint.md#facts-the-plan-must-not-guess,docs/vdlc-lint.md#piece-1@76bfbca -->
## Summary
The book stage gains a deterministic layout check that records text, picture, sketch, illustration and caption-box boxes and reports text collisions as `warn` rows under `title page layout` or `panel <id> layout`. Authors and reviewers see these warnings in the existing book report while the PDF and manifest are still written and the stage still succeeds.

## Behaviour
1. Given an empty box list, when `layout_problems([])` is called, then it returns `[]`.
2. Given `text_line_box` is called with an empty string line, when it runs, then it returns `None`.
3. Given `text_line_box(label, line, x, baseline, font_name, font_size)` is called with a non-empty line, when it runs, then it returns a `Box` with `kind == "text"`, the supplied `label`, `x0 == x`, `x1 == x + stringWidth(line, font_name, font_size)`, `y0 == baseline + descent`, and `y1 == baseline + ascent`, using `getAscentDescent(font_name, font_size)`.
4. Given two text boxes whose intersection is wider than 0.01 pt and taller than 0.01 pt, when `layout_problems` runs, then the result contains `"<first-label> overlaps <second-label>"` with the labels in draw order.
5. Given two text boxes whose intersection is not both wider than 0.01 pt and taller than 0.01 pt, when `layout_problems` runs, then no text-to-text message is returned for them.
6. Given a text box and a picture box overlap by more than 0.01 pt in both width and height, when `layout_problems` runs, then the result contains `"<text-label> overlaps the picture"`.
7. Given a text box and an illustration box overlap by more than 0.01 pt in both width and height, when `layout_problems` runs, then the result contains `"<text-label> overlaps the illustration"`.
8. Given a text box lies wholly inside a caption box, when `layout_problems` runs, then no caption-box message is returned for that text.
9. Given a text box overlaps a caption box but is not wholly inside it, when `layout_problems` runs, then the result contains `"<text-label> crosses the caption box border"`.
10. Given a text box does not overlap a caption box, when `layout_problems` runs, then no caption-box message is returned for that text.
11. Given the only overlaps are between non-text boxes, when `layout_problems` runs, then it returns `[]`.
12. Given several overlapping pairs that produce the same message, when `layout_problems` runs, then each distinct message appears once, in the order of its first detection while comparing boxes in draw order with later boxes.
13. Given `_draw_text` draws wrapped text with a supplied `boxes` list and `label`, when it returns, then it has appended one `Box` with that label for each drawn non-empty line.
14. Given the book stage draws a picture or sketch, when it records its box, then the `Box` has `kind == "picture"` and the same x, y, width and height used in the draw call.
15. Given the book stage draws an illustration, when it records its box, then the `Box` has `kind == "illustration"` and the same x, y, width and height used in the draw call.
16. Given the book stage draws the caption box, when it records its box, then the `Box` has `kind == "caption"` and the same x, y, width and height used in the draw call.
17. Given `_write_pdf` is called with a non-`None` fifth `problems` list, when it lays out a page with layout problems, then it appends `(page_label, text)` for each result of `layout_problems` for that page and still returns `(pdf_bytes, overflow)` with the existing two-value shape.
18. Given `book_film` receives a title-page problem with page label `"title"`, when it builds the report, then after the overflow rows it adds a `warn` row with item `"title page layout"` and note equal to the problem text.
19. Given `book_film` receives a panel problem with page label `"p1"`, when it builds the report, then after the overflow rows it adds a `warn` row with item `"panel p1 layout"` and note equal to the problem text.
20. Given `_write_pdf` is replaced by a function accepting positional arguments only, when `book_film` calls it, then the fifth `problems` argument is passed positionally and the replacement receives a list.
21. Given a layout problem is reported, when `book_film` completes with no other failure, then the returned boolean is `True` and the report contains no `fail` row for that problem.
22. Given a layout problem is reported, when `book_film` completes with no other failure, then the PDF path and manifest path exist.
23. Given a book with empty scenes, when the book stage runs, then the report has no layout warn rows.
24. Given a panel with no picture, illustration or caption box recorded, when the book stage runs, then no picture, illustration or caption-box layout warn row is added for that page.
25. Given the fixture film, when `book_film(FILM, force=True)` runs, then the report has no layout warn rows.
26. Given an illustrated page with Chinese dialogue and a gloss, when the book stage runs, then the report has no layout warn rows.
27. Given a title that wraps to three lines, when the book stage runs, then the report has no layout warn rows.
28. Given `CAPTION_DIALOGUE_GAP` is monkeypatched to 8 and an illustrated page contains `"Dad: 你好"`, when the book stage runs, then the report contains the row `("warn", "panel p1 layout", "dialogue crosses the caption box border")`.
29. Given `README.md`'s `## Quality control` section, when `tests/test_readme.py` runs, then a test asserts the section contains the key phrase `panel <id> layout` warn rows.
30. Given the repository test suite, when it runs without network access, secrets or manual steps, then all existing tests and the new layout tests pass.

## Interfaces
- **`vdlc/layout.py` (new).** Add `@dataclass(frozen=True) class Box` with fields, in order: `kind: str`, `label: str`, `x0: float`, `y0: float`, `x1: float`, `y1: float`. `kind` is one of `"text"`, `"picture"`, `"illustration"`, `"caption"`; `label` is one of `"title"`, `"logline"`, `"draft line"`, `"narration"`, `"dialogue"`, `"gloss"` for text boxes, and for other kinds it is the kind. `x0 < x1` and `y0 < y1` in PDF points with y up.
- **`vdlc/layout.py`.** Add `def text_line_box(label: str, line: str, x: float, baseline: float, font_name: str, font_size: float) -> Box | None`. It returns `None` for an empty line; otherwise a `Box` with `kind="text"` and coordinates from `stringWidth` and `getAscentDescent`.
- **`vdlc/layout.py`.** Add `def layout_problems(boxes: list[Box]) -> list[str]`. It returns, in first-detection order without repeats, the messages `"<a> overlaps <b>"`, `"<a> overlaps the picture"`, `"<a> overlaps the illustration"`, and `"<a> crosses the caption box border"`, using the 0.01 pt width-and-height intersection rule.
- **`vdlc/book.py`.** Add `CAPTION_DIALOGUE_GAP = 18`, used in `y = y - box_h - CAPTION_DIALOGUE_GAP`.
- **`vdlc/book.py`.** Change `_draw_text` to `def _draw_text(c: canvas.Canvas, text: str, x: float, y: float, font_size: float = 11, italic: bool = False, max_width: float = 348, leading: float = 14, boxes: list | None = None, label: str = "text") -> float`. It keeps returning `float` and, when `boxes` is not `None`, appends one `text_line_box(...)` per drawn non-empty line with `label`.
- **`vdlc/book.py`.** Inside `_write_pdf`, change the closure to `def draw_checked(page_label: str, text: str, x: float, y: float, font_size: float = 11, italic: bool = False, leading: float = 14, max_width: float = text_width, label: str = "text") -> float`. It passes the page’s box list to `_draw_text` and the supplied `label`.
- **`vdlc/book.py`.** Change `_write_pdf` to `def _write_pdf(title: str, logline: str, manifest: dict[str, Any], film_path: Path, problems: list | None = None) -> tuple[bytes, list[str]]`. It appends `(page_label, text)` to `problems` for each `layout_problems` result and keeps the existing return shape.
- **`vdlc/book.py`.** Keep `def book_film(film_path: str | Path, force: bool = False, allow_failed: bool = False) -> tuple[Report, bool]` unchanged. It creates a new problems list, passes it as the fifth positional argument to `_write_pdf`, and after the overflow rows adds `report.add("warn", item, text)`, where `item` is `"title page layout"` for page label `"title"` and otherwise `f"panel {label} layout"`.
- **`README.md` and `tests/test_readme.py`.** Add one paragraph to `## Quality control` stating that the book stage checks text against text, pictures and the caption box, and reports problems as `panel <id> layout` warn rows. Add a test in `tests/test_readme.py` asserting the key phrase `panel <id> layout` warn rows.
- **Tests.** Add `tests/test_layout.py` with one test per layout rule, a no-overlap case, the 0.01 pt tolerance, and no repeats. Extend `tests/test_book.py` with the fixture-film, illustrated Chinese-dialogue-plus-gloss, three-line-title, and `CAPTION_DIALOGUE_GAP = 8` cases.

## Out of scope
- Changing page geometry: A5 size, margins, `text_width`, font sizes, leading, picture or illustration sizes, or the 18 pt caption-to-dialogue gap value. Only naming `CAPTION_DIALOGUE_GAP = 18`.
- Changing existing overflow detection or moving its rows; layout rows are added after them.
- Changing the workflow file, the canvas, refs or pictures stages, or the vdlc-plugin skills.
- Rendering the PDF back, adding a dependency, or using a model to judge layout.
- Making layout problems fail the stage or changing exit codes `0`, `1` or `2`.
- Changing the manifest shape, PDF writing, or existing report statuses.
- Auto-fixing layout problems, changing text wrapping, or changing fonts.
- Piece 2, rewriting the script with Ollama.
- Changing README section headings or README sections other than `## Quality control`.

## Open questions
- The exact README key phrase is not named. Assumed the test asserts `panel <id> layout` warn rows in the `## Quality control` section.
- The exact order of distinct `layout_problems` messages is not pinned beyond “in order”. Assumed first-detection order by comparing boxes in list/draw order with later boxes, deduplicating while preserving first occurrence.
- The approved design does not name the new test functions. Assumed implementers may choose test names; no public API depends on them.
