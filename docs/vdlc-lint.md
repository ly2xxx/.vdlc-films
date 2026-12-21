# VDLC layout check and narration lint

Asked for by Yang on Dec 21, 2026, after quality control on films 001–003
found two kinds of fault by eye. First, text touched other things on the
page: the title page overlap, then dialogue touching the caption box (fixed
in feature 015). Second, Ollama's narration quoted the scene files' planning
notes as if they were story: "like a “Bag ad.”", "Title card: …", "Its motive
stays hidden.". The engine now catches both itself. Built in 2 pieces, in
order: piece 1 checks the book's layout, piece 2 lints the narration. Each
extends the code earlier pieces merged and never redesigns it.

## Rules for every piece

- **Extend, don't redesign**: the rules in `docs/vdlc-book.md`,
  `docs/vdlc-draft.md` and `docs/vdlc-qc.md` (Rules sections) still hold:
  package `vdlc/`, Markdown report with exit codes 0/1/2, files only inside the
  repo, "exists" unless `--force`, and no model calls for the sketch backend or
  the book.
- **Findings are warn rows, never failures**: a layout problem or a planning
  note adds a `warn` row to the stage's report. The book and the script are
  still written and the stage still succeeds (exit 0 when nothing else fails).
- **Deterministic checks only**: no new dependency, no rendering the PDF
  back, and no model judging. The script stage may ask Ollama to rewrite (piece
  2), but only the fixed checks below decide.
- **Tests**: pytest in `tests/`, one file per module, no network, no keys,
  using the `vault` fixture and the helpers named in Facts. Every existing test
  keeps passing unchanged.
- **README**: each piece adds one paragraph to the `## Quality control`
  section of `README.md`, and a test in `tests/test_readme.py` that checks the
  paragraph's key phrase. Section headings stay as `HEADINGS` lists them.
- **Never in scope**: changing page geometry (sizes, gaps, fonts) apart from
  naming the existing 18 pt gap; the workflow file; the canvas, refs and
  pictures stages; the vdlc-plugin skills.

## Facts the plan must not guess

Read from the code on Dec 21, 2026 (main at 4c50211). Use these exactly.

- `vdlc/book.py`:
  - `_draw_text(c, text, x, y, font_size=11, italic=False, max_width=348, leading=14) -> float`
    draws `_wrap(text, font_name, font_size, max_width)` line by line from
    baseline `y`, steps `y -= leading` after each line, and returns that `y`.
  - `_font_for(text, italic)` gives `"STSong-Light"` for text with Han,
    otherwise `"Helvetica-Oblique"` (italic) or `"Helvetica"`.
  - `_write_pdf(title, logline, manifest, film_path) -> tuple[bytes, list[str]]`
    returns the PDF bytes and `overflow`, the labels (`"title"` or a panel id)
    of pages whose text runs past the bottom margin. Keep this return shape:
    `tests/test_book.py` unpacks two values.
  - Inside `_write_pdf`: A5 page, `margin = 36`,
    `text_width = width - 2 * margin`, and the closure
    `draw_checked(page_label, text, x, y, font_size=11, italic=False, leading=14, max_width=text_width)`,
    which every text draw goes through. Title page: the title (24/28), the
    logline (12/15) and, unless the backend is gemini, the draft line (11/14).
    Panel page: narration (11/14), each dialogue line `"{speaker}: {line}"`
    (11/14) and each gloss (10/13, italic, at `margin + 12`).
  - Plain page: the picture is drawn by `c.drawImage(img, (width - draw_w) / 2, y - draw_h, width=draw_w, height=draw_h, …)`.
    Illustrated page: the sketch is drawn the same way, the illustration by
    `renderPDF.draw(d, c, (width - d.width) / 2, y - d.height)`, the caption
    box by `c.rect(margin - 4, y - box_h, text_width + 8, box_h, stroke=1, fill=1)`,
    and after the box `y = y - box_h - 18`.
  - `book_film` adds `report.add("warn", item, "text runs past the bottom margin")`
    for each overflow label, where item is `"title page layout"` or
    `f"panel {label} layout"`. Its `script` is the parsed `book/script.json`
    (`scenes[].panels[]` with `id`, `narration`, `dialogue`).
- Font metrics: `reportlab.pdfbase.pdfmetrics.getAscentDescent(font_name, font_size)`
  returns `(ascent, descent)`, with descent negative. Helvetica at 11 gives
  (7.898, -2.277); STSong-Light at 11 gives (8.272, -2.981).
  `pdfmetrics.stringWidth(text, font_name, font_size)` gives the width.
- `vdlc/report.py`: `Report.add(status, item, note)`; rows are
  `ReportRow(status, item, note)` in `report.rows`.
- `vdlc/lint.py` holds `blocklist`, `lint_prompt` and `BlockedTerm` (the IP
  blocklist). `tests/test_lint.py` tests it.
- `vdlc/script.py` `script_film(film_path, force=False, post_json=None)`: for
  each scene, `scene_prompt(scene, film, title, logline, previous_panels)`, then
  `chat(prompt, cfg.text_model, as_json=True, post_json=sender)`, then
  `validate_panels(scene, reply, film, terms)`. A `ScriptValidationError` adds
  `fail` / `script` and returns `(report, False)`. `scene.action` is the
  scene file's `## Action` text, put in the prompt as `f"Action:\n{scene.action}"`.
- Fixture `tests/fixtures/studio/films/001-walter-dad/scenes/s3-atrium.md`
  Action contains `labelled "Bag 广告"` and `[guess: a near-miss or a dad trick past a startled worker]`.
- Test helpers: in `tests/test_book.py`, `_film(vault)`, `_valid_book(film, panels=("p1", "p2"))`,
  `_write_script(film, scenes, title=…, logline=…)`, `_scene(*panels)`,
  `_panel(panel_id, narration="Narration.", dialogue=None)`, `_write_picture`,
  `_write_checks`, `_write_illustration(film, panel_id, content)`,
  `SIMPLE_ILLUSTRATION`, `_rows(report, item)`, `FILM`, `PASSED`, and
  `book_film(FILM, force=True)`. In `tests/test_script.py`,
  `_fake_post(replies, calls)` (one queued reply per model call),
  `_reply_for(scene, panel_count=1, spread=False)` (narration
  `"Scene {scene} panel {i}."`), `load_film(FILM)` and
  `script_film(FILM, force=True, post_json=…)`.
- `tests/test_book.py::test_book_film_adds_layout_warnings` pins the exact
  layout rows, and replaces `_write_pdf` with `lambda *args: (b"%PDF-1.4\n", ["title", "p1"])`:
  it accepts positional arguments only and fills nothing in.

## Done

- Piece 1 (PR 111, feature 016): `vdlc/layout.py` with `Box(kind, label, x0, y0, x1, y1)`,
  `TOLERANCE = 0.01`, `text_line_box` and `layout_problems`. `vdlc/book.py`:
  `CAPTION_DIALOGUE_GAP = 18`; `_draw_text(…, boxes=None, label="text")`;
  `_write_pdf(title, logline, manifest, film_path, problems=None)` checks each
  page in a local `finish_page`; `book_film` adds layout warn rows after the
  overflow rows. README's Quality control section has a **Book layout**
  paragraph. 363 tests.
- Piece 2 (PR 118, feature 017): `vdlc/lint.py` with `PLANNING_PHRASES` and
  `planning_notes(text)`. `vdlc/script.py`: `story_action(action)`,
  `NARRATION_RULE` at the end of `scene_prompt`, `MAX_REWRITES = 2` and
  `_flagged(panels)`; `script_film` asks for rewrites and adds
  `panel <id> narration` warn rows. `book_film` adds the same rows after the
  layout rows. README has a **Narration planning notes** paragraph. 403 tests.

## Piece 1: Layout check in the book stage

The book stage reports any text that overlaps other text, a picture, the
illustration or the caption box's border.

- New module `vdlc/layout.py`:
  - `@dataclass(frozen=True) class Box` with `kind` (`"text"`, `"picture"`,
    `"illustration"`, `"caption"`), `label` (`"title"`, `"logline"`,
    `"draft line"`, `"narration"`, `"dialogue"`, `"gloss"`; for other kinds,
    the kind), and `x0, y0, x1, y1` (PDF points, y up, x0 < x1, y0 < y1).
  - `text_line_box(label, line, x, baseline, font_name, font_size) -> Box | None`:
    None for an empty line; otherwise `x0 = x`, `x1 = x + stringWidth`,
    `y0 = baseline + descent`, `y1 = baseline + ascent`.
  - `layout_problems(boxes: list[Box]) -> list[str]`, in order, without
    repeats. Two boxes overlap when their intersection is wider and taller than
    0.01 pt.
    - Text overlapping text: `"<a> overlaps <b>"` (labels in draw order).
    - Text overlapping a picture or the illustration: `"<a> overlaps the picture"`
      or `"<a> overlaps the illustration"`.
    - Text that overlaps the caption box without lying wholly inside it:
      `"<a> crosses the caption box border"`.
- `vdlc/book.py`:
  - `_draw_text` gains keyword `boxes: list | None = None` and
    `label: str = "text"`, and appends one `text_line_box` per line drawn.
  - `draw_checked` gains `label` and passes the page's box list. Picture,
    sketch, illustration and caption-box rectangles are recorded from the same
    numbers used to draw them.
  - Name the gap: `CAPTION_DIALOGUE_GAP = 18`, used in `y = y - box_h - CAPTION_DIALOGUE_GAP`.
  - `_write_pdf` gains a fifth parameter `problems: list | None = None`;
    after each page it appends `(page_label, text)` for each
    `layout_problems` result.
  - `book_film` passes a new list as the fifth positional argument (never by
    keyword, so the Facts test's lambda still works) and, after the overflow
    rows, adds
    `report.add("warn", item, text)` with the same item names
    (`"title page layout"`, `f"panel {label} layout"`).
- Tests:
  - `tests/test_layout.py`: one test per rule, a no-overlap case, the
    0.01 tolerance, and no repeats.
  - `tests/test_book.py`: the fixture film, an illustrated page with Chinese
    dialogue and a gloss, and a three-line title give no layout rows. With
    `CAPTION_DIALOGUE_GAP` monkeypatched to 8, an illustrated page with
    `"Dad: 你好"` gives
    `("warn", "panel p1 layout", "dialogue crosses the caption box border")`.
- README: the book stage checks text against text, pictures and the caption
  box, and reports problems as `panel <id> layout` warn rows.

## Piece 2: Planning-note lint for narration

Narration stays story text: the script stage keeps planning notes out of it,
and both stages report any that get through.

- `vdlc/lint.py`:
  - `PLANNING_PHRASES = ("notebook", "sketch", "labelled", "labeled", "title card", "guess", "card id", "ad slot", "product placement", "storyboard", "left open", "stays hidden", "can be swapped", "to be decided")`.
  - `planning_notes(narration: str) -> list[str]`: each phrase found
    (case-insensitive, whole words, in tuple order), then `"quotation marks"`
    if the text contains any of `"`, `“`, `”`, `「`, `」`.
- `vdlc/script.py`:
  - `story_action(action: str) -> str` removes every `[guess: …]` marker
    (with the space before it) and every line whose text, after a list marker
    (`-`, `*` or `1.`), starts with `Card ids for this scene`.
  - `scene_prompt` uses `story_action(scene.action)` and adds this sentence:
    "Narration tells only the story: never mention the notebook, the sketch,
    labels, guesses or open questions, and never use quotation marks."
  - In `script_film`, after `validate_panels` passes, it checks each panel's
    narration with `planning_notes`. If any is found, it asks again with the
    same prompt plus `"Rewrite the narration; these panels contain planning notes: "`
    and `"<id>: <notes joined with ', '>"` joined with `"; "`. It asks at
    most 2 more times. A retry reply that fails `validate_panels` ends the
    retries, and the last valid panels are kept. For each panel still flagged,
    it adds `report.add("warn", f"panel {id} narration", "planning note: " + ", ".join(notes))`.
- `vdlc/book.py` `book_film` adds the same warn row for each script panel
  whose narration `planning_notes` flags, after the layout rows.
- Tests:
  - `tests/test_lint.py`: each phrase, whole words only (`"sketchy"` passes),
    case, quotation marks, and a clean line.
  - `tests/test_script.py`: `story_action` on the s3-atrium Action; the prompt
    sentence; a flagged reply then a clean retry (2 calls for that scene, no warn
    row); three flagged replies (3 calls for that scene, one warn row); an invalid retry (the
    first panels kept, warn row).
  - `tests/test_book.py`: a `"Title card: Everyone has a dream."` narration
    gives `("warn", "panel p1 narration", "planning note: title card")`.
- README: narration is checked for planning notes, and the script stage asks
  Ollama to rewrite up to twice.
