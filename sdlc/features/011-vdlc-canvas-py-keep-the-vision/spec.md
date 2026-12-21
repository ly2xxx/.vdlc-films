<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md@b2ecb4a -->
## Summary
Canvas generation now adds a `title` text node to generated `story.canvas` files so the script stage can extract a title and logline from photo-made films. Reply-supplied title/logline values are used when present; missing values fall back to the film folder name and scene titles. Existing canvas generation and script extraction APIs remain compatible.

## Behaviour
1. Given a vision reply with top-level `title` `"Test"`, top-level `logline` `"A test page"`, and at least one scene, when `canvas_film` writes a new `story.canvas` using a fake `post_json`, then the written canvas contains a node with `id` `"title"`, `type` `"text"`, `x` 0, `y` -420, `width` 1000, `height` 300, and `text` exactly `"# Test\n\nA test page"`.
2. Given the canvas generated from a reply with `title` `"Test"` and `logline` `"A test page"`, when `extract_title_logline` is called on that canvas, then it returns `("Test", "A test page")` and does not raise.
3. Given a vision reply with missing, blank, or non-string `title` and `logline` `"A test page"`, when `canvas_film` writes `story.canvas`, then the `title` node text is `"# <film.path.name>\n\nA test page"`.
4. Given a vision reply with `title` `"Test"` and missing, blank, or non-string `logline`, and the scene records have titles `["Commute", "Longboard"]` in order, when `canvas_film` writes `story.canvas`, then the `title` node text is `"# Test\n\nCommute; Longboard"`.
5. Given a vision reply with missing, blank, or non-string `title` and `logline`, and the scene records have titles `["Commute", "Longboard"]` in order, when `canvas_film` writes `story.canvas`, then the `title` node text is `"# <film.path.name>\n\nCommute; Longboard"`.
6. Given a vision reply with missing, blank, or non-string `title` and `logline`, and every scene record title is blank, when `canvas_film` writes `story.canvas`, then the `title` node text is `"# <film.path.name>\n\n<film.path.name>"` and `extract_title_logline` returns two non-empty strings.
7. Given two source pages processed in order where the first reply has no title or logline and the second reply has `title` `"Second"` and `logline` `"Second logline"`, when `canvas_film` writes `story.canvas`, then the `title` node text is `"# Second\n\nSecond logline"`.
8. Given two source pages processed in order where the first reply supplies only `title` `"First"` and the second reply supplies only `logline` `"Second logline"`, when `canvas_film` writes `story.canvas`, then the `title` node text is `"# First\n\nSecond logline"`.
9. Given an existing caller invokes `build_canvas(film, records, card_paths)` with three positional arguments, when it returns, then the call remains valid, the canvas contains a `title` node using the fallback values, and all existing scene group and card node boxes are unchanged.

## Interfaces

**`vdlc/canvas.py`**

```python
def reply_title_logline(reply: dict) -> tuple[str, str]:
    ...
```

New helper. Returns the reply's top-level `title` and `logline` as stripped strings. Returns `""` for a missing, blank, or non-string field.

```python
def build_canvas(
    film: Film,
    records: list[SceneRecord],
    card_paths: dict[str, Path],
    *,
    title: str = "",
    logline: str = "",
) -> dict:
    ...
```

Changed signature. Adds keyword-only `title` and `logline`. Existing three-positional-argument calls remain valid. The returned canvas includes a first node with `id` `"title"`, `type` `"text"`, `x` 0, `y` -420, `width` 1000, `height` 300, and `text` built from the resolved title and logline.

```python
def canvas_film(
    film_path: str | Path,
    force: bool = False,
    post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
) -> tuple[Report, bool]:
    ...
```

Signature unchanged. Behaviour changes to collect the first non-empty reply title and first non-empty reply logline in source page order and pass them to `build_canvas`; missing values remain empty so `build_canvas` applies fallbacks.

**`vdlc/script.py`**

```python
def extract_title_logline(canvas: dict | None) -> tuple[str, str]:
    ...
```

Signature unchanged. No code change is required; it must continue to extract the heading and next non-empty line from the generated `title` node.

## Out of scope
- Changing `vdlc/script.py` `extract_title_logline` beyond accepting the generated `title` node.
- Changing the vision prompt to require a title or logline.
- Rewriting existing hand-authored canvases.
- Generating script or book content during canvas generation.
- Changing canvas layout beyond adding the `title` node.
- Adding title or logline fields to `SceneSpec`, scene files, or `SceneRecord`.

## Open questions
- The fallback logline format is not specified. Assumption: scene titles are joined with `"; "` in scene order, blank titles are omitted, and if no non-blank scene titles exist the film folder name is used as the logline.
- The fixture `story.canvas` title node includes extra status-colour text. Assumption: generated title nodes contain only `# <title>`, a blank line, and the logline, because the intent only requires those parts.
- Multiple source pages: assumption is that the first non-empty title and the first non-empty logline are selected independently in source page order.
- Existing `extract_title_logline` splits a heading at `" · "`. Assumption: generated title nodes use the reply title as-is and this existing script behaviour is unchanged, so a reply title containing `" · "` would be extracted only up to that separator.
