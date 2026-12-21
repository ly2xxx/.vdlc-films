<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md@fe57568 -->
## Approach
Add the new `reply_title_logline` helper, make `build_canvas` prepend a deterministic `title` text node using supplied values or folder/scene-title fallbacks, then make `canvas_film` collect the first non-empty reply title and logline independently in existing source-page order and pass them to `build_canvas`. Existing canvas layout, `extract_title_logline`, and three-positional-argument callers remain unchanged.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| Generating `story.canvas` from a vision reply with a title and logline produces a text node with id `title` whose content starts with `# <reply title>` and whose next non-empty text is the reply logline. | 1, 2, 7, 8, 9 | 2 |
| `vdlc/script.py` `extract_title_logline` returns the reply title and logline from that generated canvas instead of raising. | 2 | 2 |
| Generating a canvas from a vision reply missing title and/or logline fills the title node with the film folder name and scene titles as fallbacks, and extraction returns those values. | 3, 4, 5, 6 | 2 |
| `tests/test_canvas.py` covers both reply-supplied title/logline and fallback cases. | 1–9 | 1, 2 |
| The existing tests still pass. | 9 | 1, 2 |

## Phase 1: Title node in build_canvas

<!-- phase: 1 -->
<!-- targets: vdlc/canvas.py, tests/test_canvas.py -->
<!-- frozen: tests/test_script.py, tests/conftest.py, tests/fixtures/studio/films/001-walter-dad/story.canvas -->

**Goal:** `build_canvas` returns a canvas whose first node is the generated `title` text node using passed values or fallbacks, without changing existing scene and card boxes.

**Changes:**
- `vdlc/canvas.py`: add this helper after the existing `_text` / `_texts` helpers:
  ```python
  def reply_title_logline(reply: dict) -> tuple[str, str]:
      if not isinstance(reply, dict):
          return "", ""
      title = reply.get("title")
      logline = reply.get("logline")
      return (
          title.strip() if isinstance(title, str) else "",
          logline.strip() if isinstance(logline, str) else "",
      )
  ```
- `vdlc/canvas.py`: change `build_canvas` to exactly:
  ```python
  def build_canvas(
      film: Film,
      records: list[SceneRecord],
      card_paths: dict[str, Path],
      *,
      title: str = "",
      logline: str = "",
  ) -> dict:
  ```
- Inside `build_canvas`, resolve the node text before constructing the returned canvas:
  ```python
  def _clean(value: object) -> str:
      return value.strip() if isinstance(value, str) else ""

  resolved_title = _clean(title) or film.path.name
  scene_titles: list[str] = []
  for record in records:
      scene_title = _clean(record.title)
      if scene_title:
          scene_titles.append(scene_title)
  resolved_logline = _clean(logline) or "; ".join(scene_titles) or film.path.name
  title_node = {
      "id": "title",
      "type": "text",
      "x": 0,
      "y": -420,
      "width": 1000,
      "height": 300,
      "text": f"# {resolved_title}\n\n{resolved_logline}",
  }
  ```
- In `build_canvas`, prepend `title_node` exactly once to the existing `nodes` list before returning `{"nodes": ..., "edges": ...}`. Do not change any existing node fields, node ids, group boxes, card boxes, or edges.
- `tests/test_canvas.py`: extend the existing `from vdlc.canvas import ...` line with `reply_title_logline`, and add:
  ```python
  from vdlc.script import extract_title_logline
  ```

**Definition of done:**
- [ ] `tests/test_canvas.py`, test `test_reply_title_logline_strips_and_filters_non_strings`: parametrize with `({"title": " Test ", "logline": " A test page "}, ("Test", "A test page"))`, `({}, ("", ""))`, `({"title": "", "logline": "   "}, ("", ""))`, and `({"title": 1, "logline": None}, ("", ""))`; assert `reply_title_logline(reply) == expected`.
- [ ] `tests/test_canvas.py`, test `test_build_canvas_title_node_uses_reply_values`: use the existing `vault` fixture, `film = load_film("films/001-walter-dad")`, records `SceneRecord("2A", "Commute", "reality", film.path / "scenes/2a-commute.md", film.path / "sketches/2a-commute.jpg", "dad-v2", "bag-chevron")` and `SceneRecord("2B", "Longboard", "daydream", film.path / "scenes/2b-longboard.md", None, "dad-v2", "bag-chevron")`, paths for `("dad-v2", "bag-chevron", "2p5d-ink", "ip-blocklist")`; call `build_canvas(film, records, paths, title="Test", logline="A test page")`; assert `canvas["nodes"][0] == {"id": "title", "type": "text", "x": 0, "y": -420, "width": 1000, "height": 300, "text": "# Test\n\nA test page"}`, `extract_title_logline(canvas) == ("Test", "A test page")`, `_box(_node(canvas, "g-2a")) == (0, 0, 440, 760)`, and `_box(_node(canvas, "card-dad")) == (100, 1000, 520, 420)`.
- [ ] `tests/test_canvas.py`, test `test_build_canvas_title_node_fallbacks`: parametrize four cases using the same two records: `title="", logline="A test page"` expects `"# 001-walter-dad\n\nA test page"`; `title="Test", logline=""` expects `"# Test\n\nCommute; Longboard"`; `title="", logline=""` expects `"# 001-walter-dad\n\nCommute; Longboard"`; blank scene titles `"", "   "` with no title/logline expects `"# 001-walter-dad\n\n001-walter-dad"`. For each case assert `_node(canvas, "title")["text"]` equals the expected text and `extract_title_logline(canvas)` returns the two expected non-empty strings.
- [ ] Existing `tests/test_canvas.py` tests still pass unchanged, especially `test_build_canvas_two_scene_layout` and `test_build_canvas_omits_sketch_node_for_missing_bbox`, proving three-positional-argument `build_canvas` calls remain valid and existing boxes are unchanged.
- [ ] All new tests use the existing `vault` fixture for isolated filesystem writes; no background threads, servers, or additional teardown are required.

**Verify:**
```bash
python -m pytest tests/test_canvas.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Collect reply title and logline in canvas_film

<!-- phase: 2 -->
<!-- targets: vdlc/canvas.py, tests/test_canvas.py -->
<!-- frozen: tests/test_script.py, tests/conftest.py, tests/fixtures/studio/films/001-walter-dad/story.canvas -->

**Goal:** `canvas_film` writes `story.canvas` using reply-supplied title/logline when present, fallbacks when absent, and independently picks the first non-empty title and logline across source pages.

**Changes:**
- `vdlc/canvas.py`: in `canvas_film`, keep the existing signature exactly:
  ```python
  def canvas_film(
      film_path: str | Path,
      force: bool = False,
      post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
  ) -> tuple[Report, bool]:
  ```
- Inside `canvas_film`, before the existing source-page loop, initialise:
  ```python
  collected_title = ""
  collected_logline = ""
  ```
- Immediately after each existing `reply = request_page(...)` call in the source loop, add:
  ```python
  page_title, page_logline = reply_title_logline(reply)
  if not collected_title:
      collected_title = page_title
  if not collected_logline:
      collected_logline = page_logline
  ```
  Use the existing source loop order unchanged; do not sort or reorder sources.
- Change the existing `build_canvas(...)` call to pass the collected values as keywords:
  ```python
  canvas = build_canvas(
      film,
      records,
      card_paths,
      title=collected_title,
      logline=collected_logline,
  )
  ```
  Keep the rest of `canvas_film` behaviour, return shape, report handling, and existing-file/`force` logic unchanged.
- No changes to `vdlc/script.py`; `extract_title_logline` continues to read the first `title` node’s heading and next non-empty line.
- `tests/test_canvas.py`: extend the existing `from vdlc.canvas import ...` line with `canvas_film`.

**Definition of done:**
- [ ] `tests/test_canvas.py`, test `test_canvas_film_title_node_uses_reply_values`: unlink `vault / "films/001-walter-dad/story.canvas"`, call the existing `_fresh_source(vault)` helper, define `fake(url, headers, body)` returning `{"message": {"content": json.dumps(TWO_SCENES)}}`, call `canvas_film("films/001-walter-dad", post_json=fake)`, assert the return boolean is `True`, read `story.canvas`, assert `_node(canvas, "title") == {"id": "title", "type": "text", "x": 0, "y": -420, "width": 1000, "height": 300, "text": "# Test\n\nA test page"}`, and assert `extract_title_logline(canvas) == ("Test", "A test page")`.
- [ ] `tests/test_canvas.py`, test `test_canvas_film_title_node_fallbacks`: parametrize three replies derived from `TWO_SCENES`: remove `title` only and expect `"# 001-walter-dad\n\nA test page"`; remove `logline` only and expect `"# Test\n\nCommute; Longboard"`; remove both and expect `"# 001-walter-dad\n\nCommute; Longboard"`. For each case unlink `story.canvas`, call `_fresh_source(vault)`, pass a `fake` returning that reply to `canvas_film(..., post_json=fake)`, and assert the generated `title` node text and extraction result.
- [ ] `tests/test_canvas.py`, test `test_canvas_film_title_node_fallback_when_scene_titles_blank`: use a reply copied from `TWO_SCENES`, remove `title` and `logline`, set both scene titles to `""` and `"   "`; unlink `story.canvas`, call `_fresh_source(vault)`, call `canvas_film(..., post_json=fake)`, assert the title node text is `"# 001-walter-dad\n\n001-walter-dad"`, and assert `extract_title_logline` returns two non-empty strings.
- [ ] `tests/test_canvas.py`, test `test_canvas_film_uses_first_non_empty_title_and_logline_across_pages`: delete all `film/sources/*.jpg`, save `page-1.jpg` and `page-2.jpg` as JPEG RGB images, unlink `story.canvas`, and use a `fake` returning two replies in call order: first has no top-level `title`/`logline` and a scene, second has `"title": "Second"`, `"logline": "Second logline"` and a scene. Call `canvas_film(..., post_json=fake)` and assert the title node text is `"# Second\n\nSecond logline"`.
- [ ] `tests/test_canvas.py`, test `test_canvas_film_collects_title_and_logline_independently_across_pages`: create two source JPEGs, unlink `story.canvas`, and use a `fake` returning first reply with `"title": "First"` and no logline, second reply with `"logline": "Second logline"` and no title. Call `canvas_film(..., post_json=fake)` and assert the title node text is `"# First\n\nSecond logline"`.
- [ ] Existing `tests/test_canvas.py` tests still pass under this phase, including `test_build_canvas_two_scene_layout`, `test_canvas_main_generates_two_scene_page`, `test_canvas_skip_existing_canvas`, and `test_canvas_force_writes_generated_canvas`, proving the existing `canvas_film` signature and existing-canvas behaviour are preserved.
- [ ] All new tests use the existing `vault` fixture and pass filesystem writes through it; two-page tests delete only files under the fixture’s `sources/` directory and do not start servers or background processes.

**Verify:**
```bash
python -m pytest tests/test_canvas.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Prepending the `title` node could change assumptions about node order; Phase 1’s exact first-node assertion and existing ID-based layout tests catch this.
- Fallback logline joining could mishandle blank or missing scene titles; Phase 1’s fallback matrix and Phase 2’s blank-scene-title test catch this.
- Multi-page collection could use the wrong title or logline order; Phase 2’s two-page tests return replies in call order and assert the first non-empty values are selected.
- Existing hand-authored canvases must not change; the fixture is frozen and the skip/force canvas tests catch accidental writes.

## Open questions
None. The plan follows the spec’s stated assumptions: missing title falls back to `film.path.name`; missing logline falls back to non-blank scene titles joined with `"; "` or `film.path.name`; first non-empty title and logline are collected independently in source page order.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/011-vdlc-canvas-py-keep-the-vision/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/011-vdlc-canvas-py-keep-the-vision`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

