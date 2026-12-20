<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-draft.md#rules-for-every-piece,docs/vdlc-draft.md#facts-the-plan-must-not-guess,docs/vdlc-draft.md#piece-1@656bec8 -->
## Summary

Adds a `VDLC_IMAGE_BACKEND` setting (`auto`, `gemini`, `sketch`) and uses the sketch backend so `refs`, `pictures`, and `book` can produce a readable draft `book.pdf` from existing scene sketch crops with no model image calls. Gemini behavior is preserved except checks entries gain a `backend` marker, and sketch-derived books are recorded in `book.json` and on the PDF title page.

## Behaviour

1. Given `VDLC_IMAGE_BACKEND` is unset, when `load_config()` is called, then `Config.image_backend` is `"auto"`.
2. Given `VDLC_IMAGE_BACKEND` is set with surrounding whitespace or mixed case, when `load_config()` is called, then `Config.image_backend` is the lower-cased, stripped value.
3. Given any `VDLC_IMAGE_BACKEND` value, when `load_config()` is called, then it returns a `Config` and does not raise.
4. Given `VDLC_IMAGE_BACKEND` is `auto` and `GEMINI_API_KEY` is set to a non-empty value, when `resolve_backend(cfg)` is called, then it returns `"gemini"`.
5. Given `VDLC_IMAGE_BACKEND` is `auto` and `GEMINI_API_KEY` is unset or empty, when `resolve_backend(cfg)` is called, then it returns `"sketch"`.
6. Given `VDLC_IMAGE_BACKEND` is `sketch`, when `resolve_backend(cfg)` is called, then it returns `"sketch"` whether or not `GEMINI_API_KEY` is set.
7. Given `VDLC_IMAGE_BACKEND` is `gemini` and `GEMINI_API_KEY` is set to a non-empty value, when `resolve_backend(cfg)` is called, then it returns `"gemini"`.
8. Given `VDLC_IMAGE_BACKEND` is `gemini` and `GEMINI_API_KEY` is unset or empty, when `resolve_backend(cfg)` is called, then it raises `ConfigError` and the message names `GEMINI_API_KEY`.
9. Given `VDLC_IMAGE_BACKEND` is any value other than `auto`, `gemini`, or `sketch`, including set-but-empty, when `resolve_backend(cfg)` is called, then it raises `ConfigError` and the message names the invalid setting/value.
10. Given `resolve_backend(cfg)` raises `ConfigError`, when `main` runs `refs`, `pictures`, or `book`, then it emits one fail `input` row and returns `2`.
11. Given sketch mode was selected by `auto` with no non-empty `GEMINI_API_KEY`, when `refs_film` runs with a valid `book/script.json`, then the report's first row is `warn` item `backend` note `"sketch draft: no GEMINI_API_KEY, no reference sheets"`.
12. Given sketch mode was selected by explicit `VDLC_IMAGE_BACKEND=sketch`, when `refs_film` runs, then the report's `backend` warn note is `"sketch draft: VDLC_IMAGE_BACKEND=sketch"`.
13. Given sketch mode, when `refs_film` runs with a valid script, then it emits one `ok` row per selected card with note `"sketch draft: no sheet"`.
14. Given sketch mode, when `refs_film` runs, then neither `generate` nor `chat` is called and no reference-sheet image file is written.
15. Given sketch mode, when `refs_film` runs, then every card markdown file is byte-identical before and after.
16. Given sketch mode and missing `book/script.json`, when `main(["refs", film])` runs, then it emits one fail `input` row and returns `2`.
17. Given sketch mode and panels whose scene sketches exist, when `pictures_film` runs, then it writes `book/pictures/<panel-id>.jpg` for each panel in script order as RGB JPEG quality 85, preserving aspect ratio and only scaling down so the longer side is at most 1536 px.
18. Given sketch mode and two panels in the same scene, when `pictures_film` runs, then both output pictures come from that scene's sketch crop and the source crop file is byte-identical before and after.
19. Given sketch mode, when `pictures_film` runs, then no `generate`/`chat` or other model call is made, no reference sheet is required, and `VDLC_MAX_IMAGES` is not consumed.
20. Given sketch mode and a panel whose scene has no matching sketch, an empty sketch, or a missing sketch file, when `pictures_film` runs, then that panel's check has `"passed": false` and issue `"no sketch for scene <id>"`, and the command returns `1`.
21. Given sketch mode and a newly written panel picture, when `pictures_film` runs, then that panel's checks entry is `{"scores": {}, "issues": [], "attempts": 0, "passed": true, "backend": "sketch"}`.
22. Given sketch mode and an existing panel picture that is kept because neither `--force` nor a matching `--panel` is given, when `pictures_film` runs, then the picture is not rewritten and its previous `checks.json` entry is preserved when one exists.
23. Given sketch mode and an existing panel picture that is kept but has no previous `checks.json` entry, when `pictures_film` runs, then its entry has `"backend": "existing"` and `"passed": true`.
24. Given sketch mode and `--force` or `--panel <id>` naming a panel, when `pictures_film` runs, then that existing picture is regenerated from the scene sketch and its entry follows the sketch entry rule.
25. Given sketch mode, when `pictures_film` runs, then the report has the sketch-draft `backend` warn row followed by `ok` rows item `panel <id>` note `"sketch draft from <repo-relative crop path>"`.
26. Given sketch mode and a script with no panels, when `pictures_film` runs, then it writes an empty checks object and returns clean.
27. Given gemini mode, when `pictures_film` writes or rewrites a panel's checks entry, then that entry includes `"backend": "gemini"` and all other gemini behavior is unchanged.
28. Given every page's check has backend `gemini` or has no backend key, when `book_film` writes `book.json`, then top-level `"backend"` is `"gemini"`.
29. Given every page's check has backend `sketch`, when `book_film` writes `book.json`, then top-level `"backend"` is `"sketch"`.
30. Given page checks contain both `sketch` and `gemini` backends, when `book_film` writes `book.json`, then top-level `"backend"` is `"mixed"`.
31. Given top-level backend is not `gemini`, when `book_film` writes the PDF, then the title page contains `"Sketch draft: pictures are the notebook sketches"` at 11 pt at `height - 180`, and the report contains a `warn` row item `backend` note equal to the backend value.
32. Given top-level backend is `gemini`, when `book_film` writes the PDF, then the title page does not contain the sketch-draft line and the report has no backend warn row.
33. Given the repository test suite with no network and no real API keys, when pytest runs, then new tests cover config, refs, pictures, book, and main using the `vault` fixture and `monkeypatch` for `GEMINI_API_KEY`/`VDLC_IMAGE_BACKEND`, tests expecting Gemini calls set a key or backend, and all existing tests still pass.

## Interfaces

`vdlc/config.py`:
```python
class ConfigError(ValueError): ...

@dataclass(frozen=True)
class Config:
    text_model: str
    vision_model: str
    image_model: str
    ollama_host: str
    ollama_api_key: str | None
    gemini_api_key: str | None
    image_backend: str

def load_config() -> Config: ...

def resolve_backend(cfg: Config) -> str: ...
```
`Config.image_backend` is lower-cased and stripped, defaulting to `"auto"` when unset. `resolve_backend` returns only `"gemini"` or `"sketch"` and raises `ConfigError`.

`vdlc/__main__.py`:
```python
def main(argv: list[str] | None = None) -> int: ...
```
No signature change. `ConfigError` is caught in the same one-row fail `input` exit-2 path as `FileNotFoundError`, `CanvasInputError`, `RefsInputError`, `PicturesInputError`, and `BookInputError`.

`vdlc/refs.py`: no new or changed public signature. `refs_film` keeps its existing parameters and `tuple[Report, bool]` return type.

`vdlc/pictures.py`:
```python
def pictures_film(
    film_path: str | Path,
    force: bool = False,
    panel: str | None = None,
    image_post_json: PostJson | None = None,
    vision_post_json: PostJson | None = None,
) -> tuple[Report, bool]: ...
```
No signature change. Checks entries gain `"backend"` with values `"gemini"`, `"sketch"`, or `"existing"` as specified above.

`vdlc/book.py`:
```python
def book_film(film_path: str | Path, force: bool = False, allow_failed: bool = False) -> tuple[Report, bool]: ...
```
No signature change. `book.json` gains top-level `"backend": str` with values `"gemini"`, `"sketch"`, or `"mixed"`. Page check entries may carry `"backend": str`. `_write_pdf` keeps its existing signature and draws the sketch-draft title-page line when `manifest["backend"] != "gemini"`.

## Out of scope

- Claude-drawn SVG pictures, an `ANTHROPIC_API_KEY`, or any other model-drawn fallback.
- Video, moving the workflow into a reusable workflow, or changing the workflow's pinned job names, `needs`, environments, and gate conditions.
- Any call to an sdlc repository.
- Changing the `canvas` or `script` stages; they remain unchanged and still use Ollama.
- Redesigning Gemini image generation or changing existing Gemini behavior beyond adding `"backend": "gemini"` to checks entries.
- Updating `README.md`; the inaccurate statement about images in git is not addressed by this piece.

## Open questions

- `refs` sketch mode: “selected card” is assumed to mean every card selected by the script via `selected_ids`, not only plans left after skip/exists filtering; the `ok` row item is assumed to be the card id.
- `pictures` sketch mode: the exact text of the `backend` warn row is not restated in Piece 1; assumption: it uses the same two messages as `refs`.
- `pictures` sketch mode: a failed panel entry is assumed to use the standard entry shape with `"backend": "sketch"`, `"passed": false`, `"issues": ["no sketch for scene <id>"]`, empty scores, and `0` attempts.
- `pictures` sketch mode: a kept picture with no previous checks entry is assumed to use the standard entry shape with `"backend": "existing"`, `"passed": true`, empty scores, no issues, and `0` attempts.
- `pictures` gemini mode: the design says every checks entry gains `"backend": "gemini"`; assumption: entries written or rewritten by the gemini path get it, while previously kept entries follow the existing keep rule and are not rewritten.
- `book` with zero pages: the every-page backend rule is vacuous; assumption: backend is `"gemini"` because there are no non-gemini pages and a missing backend counts as Gemini.
