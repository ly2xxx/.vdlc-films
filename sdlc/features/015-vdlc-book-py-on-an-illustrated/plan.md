<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md@e39e2fd -->
## Approach
Move only the illustrated-page dialogue start from `box_bottom - 8` to `box_bottom - 18` by changing the single subtraction after the caption box, leaving the unillustrated branch untouched, and add tests that inspect recorded draw positions and the caption-box rectangle through the existing test helpers.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| On a page with an illustration, the first dialogue baseline is 18 pt below the caption box bottom. | Behaviour 1 | Phase 1 |
| The existing caption box geometry and narration placement on illustrated pages are unchanged. | Behaviours 3, 4, 5 | Phase 1 |
| Pages without an illustration produce the same layout as before the change. | Behaviour 6 | Phase 1 |
| A test in `tests/test_book.py` asserts the 18 pt first-dialogue gap and that unillustrated pages keep their layout. | Behaviours 1, 2, 6, 7, 8 | Phase 1 |
| The existing tests still pass. | Behaviours 1–8; no regressions | Phase 1 |

## Phase 1: Illustrated-page first dialogue clearance

<!-- phase: 1 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: -->

**Goal:** An illustrated page draws its first dialogue baseline 18 pt below the caption box bottom, while unillustrated pages keep the existing 4 pt offset after narration.

**Changes:**
- `vdlc/book.py`: in `_write_pdf`, inside the illustrated-page branch, leave the caption box drawing, narration call, and geometry untouched, and change exactly this line:
  ```python
  y = y - box_h - 8
  ```
  to:
  ```python
  y = y - box_h - 18
  ```
  Do not change the `else` branch, the dialogue loop, `draw_checked`, `_draw_text`, `_wrap`, or any public signature.
- `tests/test_book.py`: add one module-level SVG constant and one recording helper near `_record_draw_text`:
  ```python
  SIMPLE_ILLUSTRATION = (
      '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
      '<circle cx="50" cy="50" r="40" fill="black"/></svg>'
  )
  ```
  ```python
  def _record_caption_box(monkeypatch) -> list[dict]:
      records: list[dict] = []
      state: dict = {}
      canvas_cls = vdlc.book.canvas.Canvas
      original_rect = canvas_cls.rect
      original_fill = canvas_cls.setFillColorRGB
      original_stroke = canvas_cls.setStrokeColorRGB
      original_line_width = canvas_cls.setLineWidth

      def set_fill(self, r, g, b, *args, **kwargs):
          state["fill"] = (r, g, b)
          return original_fill(self, r, g, b, *args, **kwargs)

      def set_stroke(self, r, g, b, *args, **kwargs):
          state["stroke"] = (r, g, b)
          return original_stroke(self, r, g, b, *args, **kwargs)

      def set_line_width(self, width, *args, **kwargs):
          state["line_width"] = width
          return original_line_width(self, width, *args, **kwargs)

      def rect(self, x, y, width, height, stroke=1, fill=0):
          records.append({
              "x": x,
              "y": y,
              "width": width,
              "height": height,
              "fill": state.get("fill"),
              "stroke": state.get("stroke"),
              "line_width": state.get("line_width"),
              "stroke_arg": stroke,
              "fill_arg": fill,
          })
          return original_rect(self, x, y, width, height, stroke=stroke, fill=fill)

      monkeypatch.setattr(canvas_cls, "setFillColorRGB", set_fill)
      monkeypatch.setattr(canvas_cls, "setStrokeColorRGB", set_stroke)
      monkeypatch.setattr(canvas_cls, "setLineWidth", set_line_width)
      monkeypatch.setattr(canvas_cls, "rect", rect)
      return records
  ```
- `tests/test_book.py`: add `test_illustrated_page_first_dialogue_is_18_pt_below_caption_box(vault, monkeypatch)`:
  - Build `film = _film(vault)`.
  - Use dialogue:
    ```python
    dialogue = [
        {"speaker": "Dad", "line": "Hi", "gloss": ""},
        {"speaker": "Mia", "line": "Yo", "gloss": "hello"},
    ]
    ```
  - Call `_write_script(film, [_scene(_panel("p1", "Narration.", dialogue))])`, `_write_picture(film, "p1")`, `_write_checks(film, {"p1": dict(PASSED)})`, and `_write_illustration(film, "p1", SIMPLE_ILLUSTRATION)`.
  - Install `calls = _record_draw_text(monkeypatch)` and `boxes = _record_caption_box(monkeypatch)`, then assert `book_film(FILM, force=True)[1] is True`.
  - Find:
    ```python
    narration = next(call for call in calls if call["text"] == "Narration.")
    first = next(call for call in calls if call["text"] == "Dad: Hi")
    second = next(call for call in calls if call["text"] == "Mia: Yo")
    gloss = next(call for call in calls if call["text"] == "hello")
    expected_box_h = len(_wrap("Narration.", "Helvetica", 11, A5[0] - 72)) * 14 + 12
    box = next(box for box in boxes if box["height"] == pytest.approx(expected_box_h))
    ```
  - Assert caption geometry and style:
    ```python
    assert box["x"] == pytest.approx(36 - 4)
    assert box["width"] == pytest.approx(A5[0] - 2 * 36 + 8)
    assert box["height"] == pytest.approx(expected_box_h)
    assert box["fill_arg"] == 1 and box["stroke_arg"] == 1
    assert box["fill"] == (1, 1, 1)
    assert box["stroke"] == (0, 0, 0)
    assert box["line_width"] == pytest.approx(0.75)
    ```
  - Assert narration placement and the new gap:
    ```python
    assert narration["y"] == pytest.approx(box["y"] + box["height"] - 16)
    assert narration["leading"] == 14
    assert first["y"] == pytest.approx(box["y"] - 18)
    assert first["leading"] == 14
    assert second["y"] == pytest.approx(first["returned"])
    assert second["leading"] == 14
    assert gloss["y"] == pytest.approx(second["returned"])
    assert gloss["leading"] == 13
    ```
- `tests/test_book.py`: add `test_unillustrated_page_keeps_dialogue_offset_after_narration(vault, monkeypatch)`:
  - Build `film = _film(vault)`, call `_valid_book(film, panels=("p1",))`, install `calls = _record_draw_text(monkeypatch)` and `boxes = _record_caption_box(monkeypatch)`, then assert `book_film(FILM, force=True)[1] is True`.
  - Find `narration = next(call for call in calls if call["text"] == "Narration.")` and `dialogue = next(call for call in calls if call["text"] == "Dad: Hi")`.
  - Assert `boxes == []` and `dialogue["y"] == pytest.approx(narration["returned"] - 4)`.
- `tests/test_book.py`: add `test_illustrated_page_with_empty_dialogue_draws_no_dialogue_lines(vault, monkeypatch)`:
  - Build `film = _film(vault)`.
  - Call `_write_script(film, [_scene(_panel("p1", "Narration.", []))])`, `_write_picture(film, "p1")`, `_write_checks(film, {"p1": dict(PASSED)})`, and `_write_illustration(film, "p1", SIMPLE_ILLUSTRATION)`.
  - Install `calls = _record_draw_text(monkeypatch)`, assert `book_film(FILM, force=True)[1] is True`, assert `_manifest(film)["pages"][0]["illustration"] is not None`, and assert not any `": "` appears in `call["text"]` for `calls`.
- `tests/test_book.py`: add `test_missing_or_unreadable_illustration_leaves_manifest_illustration_none(vault)` parametrized with `content` values `None` and `"not an svg"`:
  - Build `film = _film(vault)`, call `_valid_book(film, panels=("p1",))`, and when `content is not None`, call `_write_illustration(film, "p1", content)`.
  - Assert `book_film(FILM, force=True)[1] is True` and `_manifest(film)["pages"][0]["illustration"] is None`.

**Definition of done:**
- [ ] `tests/test_book.py`, `test_illustrated_page_first_dialogue_is_18_pt_below_caption_box`: proves Behaviours 1, 2, 3, 4, 5; asserts the first dialogue baseline equals `caption_box_bottom - 18`, later dialogue starts at the previous returned y with leading `14`, gloss starts at the previous returned y with leading `13`, and the caption box still uses `x = margin - 4`, `width = text_width + 8`, `height = wrapped lines * 14 + 12`, white fill, black stroke, and `0.75` line width.
- [ ] `tests/test_book.py`, `test_unillustrated_page_keeps_dialogue_offset_after_narration`: proves Behaviour 6; asserts no caption box is recorded and the first dialogue baseline is exactly `narration_returned_y - 4`.
- [ ] `tests/test_book.py`, `test_illustrated_page_with_empty_dialogue_draws_no_dialogue_lines`: proves Behaviour 7; asserts the illustration is recorded and no recorded text contains `": "`.
- [ ] `tests/test_book.py`, `test_missing_or_unreadable_illustration_leaves_manifest_illustration_none`: proves Behaviour 8; asserts missing and unreadable SVG content both leave `book.json` page `illustration` as `None`.
- [ ] `python -m pytest tests/test_book.py -v` passes, including all existing tests in `tests/test_book.py`.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The `8` to `18` change could be applied in the wrong branch or leave the old subtraction in place; the illustrated-gap and unillustrated-layout tests catch both.
- The caption-box recorder could see rectangles emitted by SVG rendering; using `SIMPLE_ILLUSTRATION`, a circle-only SVG, and selecting the rectangle by the expected caption height keeps the test focused on the caption box.
- The existing illustrated-page layout could drift if the caption box, narration call, or dialogue loop is edited; the first test asserts the box geometry, style, narration baseline, later dialogue leading, and gloss leading in one run.

## Open questions
None. The intent’s assumptions are accepted: only the first dialogue line gets the 18 pt gap, later dialogue keeps `14` pt leading, gloss keeps `13` pt leading, and illustrated pages with no dialogue draw no dialogue text.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/015-vdlc-book-py-on-an-illustrated/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/015-vdlc-book-py-on-an-illustrated`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

