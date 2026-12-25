<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-6@aaf8946 -->
## Approach
Add a browser-free `Stage` that composes the book SVG, cast, acting and timeline into a 1280×720 SVG at any second, then add `frames.py` to rasterise moments on four Chrome pages, write review stills, and render the MP4 through `vdlc_shows.film.render`; wire the `film` command last, leaving `vdlc/`, the shows, the book flow and the approved words untouched.

## Coverage
| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `python -m vdlc_cartoon film films/<film> [--out DIR] [--stills]` works; `--stills` writes `films/<film>/cartoon/stills/<panel>.jpg` without sound, and the film path writes `<story-name>-cartoon.mp4` through `vdlc_shows.film.render`; sound and video remain run artifacts and are never committed. | 1, 2, 3, 4, 5 | 3, 4 |
| The stage renders a valid 1280×720 frame at second `t`, and the stage test checks every half second of the three books: valid frame, on the page, heads whole, captions fit, only the speaker talks, and each cue does what it says. | 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 20, 23 | 2 |
| Backgrounds extend past the page’s sides and foot while the camera stays on the page at its edges; people the book ends at the waist get legs; everybody breathes, blinks and turns; `extra-N` stays still; the speaker’s mouth follows the sound; conversation camera leans in on the speaker; looks last until the next look or 0.3 s after their line, faces until the next face; an unnamed two-eye-and-mouth figure takes the one speaker missing from the picture. | 7, 9, 10, 11, 12, 13, 14, 15, 16, 17 | 2 |
| Captions have at most two rows, light the spoken word, show the speaker’s name above, and a title card and end card use reportlab’s `VeraBd.ttf`. | 18, 19 | 1 |
| Frames are drawn on four Chrome pages (`channel="chrome"` or `VDLC_CHROME`), and `test_frames.py` covers drawing faked and once with Chrome where it is installed. | 21, 22, 24 | 3, 4 |
| The existing tests still pass. | 25 | 4 |

## Phase 1: Stage geometry, people, captions and cards
<!-- phase: 1 -->
<!-- targets: vdlc_cartoon/stage.py, tests/cartoon/test_stage.py -->
<!-- frozen: vdlc_cartoon/book.py, vdlc_cartoon/cast.py, vdlc_cartoon/figures.py, vdlc_cartoon/lines.py, vdlc_cartoon/acting.py, vdlc_cartoon/timeline.py, vdlc_cartoon/sound.py, vdlc_cartoon/voices.py, vdlc_cartoon/__main__.py, tests/cartoon/test_book.py, tests/cartoon/test_cast.py, tests/cartoon/test_figures.py, tests/cartoon/test_imports.py, tests/cartoon/test_lines.py, tests/cartoon/test_main.py, tests/cartoon/test_timeline.py, tests/cartoon/test_voices.py, tests/cartoon/test_acting.py, tests/conftest.py -->

**Goal:** A reviewer can call `Stage(book, cast, acting, plan).svg(t)` on a synthetic one-panel film and see a 1280×720 frame with a page, background, legs, idle motion, a speaker mouth, a two-row caption and `VeraBd.ttf` title/end cards.

**Changes:**
- `vdlc_cartoon/stage.py`: create the module with these exact public names and helpers.
  - Imports: `base64`, `html`, `json`, `math`, `re`, `pathlib.Path`, `typing.Any`, `xml.etree.ElementTree as ET`, `reportlab`, `from vdlc_cartoon.book import CartoonInputError`, `from vdlc_cartoon.timeline import FPS`.
  - Constants: `FRAME_W = 1280`, `FRAME_H = 720`, `PAGE_W = 800`, `PAGE_H = 600`, `PAGE_X = 240`, `PAGE_Y = 10`, `FONT_FILE = "VeraBd.ttf"`.
  - `def read_stage_book(film_path: str | Path) -> dict[str, Any]`: read `<film_path>/book/script.json` as UTF-8 JSON; read every `<film_path>/book/illustrations/*.svg` into `{path.stem: path.read_text(encoding="utf-8")}`; return `{**script, "illustrations": illustrations}`. Raise `CartoonInputError(f"missing {path}")` when `book/script.json` or any panel illustration is absent. Validate every `panel["id"]` in `script["scenes"]` has an illustration key.
  - `class Stage:`
    - `def __init__(self, book: dict[str, Any], cast: dict[str, Any], acting: dict[str, Any], plan: dict[str, Any]) -> None`: store the four dicts; raise `CartoonInputError` if `book["title"]`, `book["illustrations"]`, `plan["title"]`, `plan["end"]`, `plan["panels"]` or `plan["lines"]` is missing.
    - `def svg(self, t: float) -> str`: return SVG markup for the frame at second `t`.
  - `_font_style() -> str`: read `Path(reportlab.__file__).parent / "fonts" / "VeraBd.ttf"`; base64-encode its bytes; return `<style>@font-face{font-family:VeraBd;src:url(data:font/ttf;base64,<b64>)}</style>`.
  - `_card(root: ET.Element, text: str, kind: str) -> None`: add a full-frame background rect, a centered `<text font-family="VeraBd" data-card="<kind>" data-font-file="VeraBd.ttf">` element, and `_font_style()`.
  - `_panel_at(plan: dict[str, Any], t: float) -> dict[str, Any]`: return the last `plan["panels"]` entry whose `start <= t < end`; otherwise the first panel when `t` is before all panels, else the last panel.
  - `_active_line(plan: dict[str, Any], t: float) -> dict[str, Any] | None`: return the first `plan["lines"]` entry with `start <= t < end`, else `None`.
  - `_find_person_groups(svg_text: str) -> list[ET.Element]`: parse with `ET.fromstring`; return every `<g>` whose direct children include a `<circle>` with `cx="0"`, `cy="-188"`, `r="24"`. Match local tag names so an `xmlns` is harmless.
  - `_add_legs(g: ET.Element) -> None`: if a direct child `<path>` has `d` starting `M-30 -160`, append two `<path data-legs="left" data-legs="right" d="M-12 -86 L-14 0 L-4 0 L-2 -86 Z" ...>`-style leg paths ending at local `y=0`; do not add them twice.
  - `_mouth_path(openness: float) -> str`: `M-8 -175 Q0 {-175 + 10*openness:.1f} 8 -175`.
  - `_idle_transform(name: str, index: int, t: float) -> str`: for `name` starting `extra-`, return `""`; otherwise return `translate({1.5*math.sin(t+index):.3f} {1.0*math.cos(0.7*t+index):.3f}) rotate({1.5*math.sin(0.4*t+index):.3f}) scale({1+0.006*math.sin(0.8*t+index):.4f} {1+0.006*math.cos(0.8*t+index):.4f})`.
  - `_openness(line: dict[str, Any] | None, name: str, t: float) -> float`: return `0.0` when `line` is `None`, `line["who"] == "narrator"`, or `name` is not in `line["who"].split("+")`; otherwise use `frame = round(t * FPS) - int(line.get("first", round(line["start"] * FPS)))`, clamp `frame` into `line["mouth"]`, and return that float.
  - `_person_fill(g: ET.Element, panel_id: str, name: str, index: int, t: float, line: dict[str, Any] | None, look: str = "", face: str = "") -> None`: set `g.attrib["data-person"] = name`; set `data-extra="true"` when `name.startswith("extra-")`; prefix the existing `transform` with `_idle_transform(name, index, t)`; replace or add the mouth `<path data-mouth="true" data-mouth-open="<3dp>">` using `_mouth_path(_openness(line, name, t))`; add `data-look` and `data-face` when non-empty.
  - `_head_safe(g: ET.Element, frame_transform: str) -> None`: add `data-head="true"` and `data-frame-cx`, `data-frame-cy`, `data-frame-r` to the head circle using a small affine parser for `translate`, `rotate`, `scale`; keep the person group’s translate clamped so `cx-r >= 4`, `cx+r <= FRAME_W-4`, `cy-r >= 4`, `cy+r <= FRAME_H-4`.
  - `_caption_svg(line: dict[str, Any], t: float) -> str`: use `line["text"]`, `line["who"]`, and `line["parts"]`; split text into non-space characters; find the lit index by locating the `parts` entry where `0 <= t - line["start"] < part["end"] - part["start"]` and interpolating its character position; wrap to at most 2 rows of at most 18 characters; return `<g data-caption="true"><rect x="90" y="616" width="1100" height="96" .../><text data-caption-name="<escaped who>" x="110" y="636" ...>...</text><text data-caption-rows="1" ...>...<tspan data-lit="true">...</tspan>...</text></g>`. The rect must satisfy `x >= 0`, `y >= 0`, `x+width <= 1280`, `y+height <= 720`.
  - `Stage.svg(t)` builds `<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720" data-stage="true">`; if `t < plan["title"]` return the title card; if `t >= plan["end"]` return the end card; otherwise add a full-frame `<rect data-background="true" x="-40" y="-40" width="1360" height="800">`, a `<g data-page="true" transform="translate(240 10)">` containing the panel illustration, person groups named from `cast["panels"][panel_id]["people"]` in order with remaining groups named `extra-1`, `extra-2`, etc., and the caption group when a line is active. Return `ET.tostring(root, encoding="unicode")`.
- `tests/cartoon/test_stage.py`: create the first tests in this file.
  - `test_frame_size_background_and_cards`: synthetic one-panel book; assert title frame has `width="1280"`, `height="720"`, `viewBox="0 0 1280 720"`, `data-card="title"`, `font-family="VeraBd"`, `data-font-file="VeraBd.ttf"`, background rect `x < 0`, `y < 0`, `x+width > 1280`, `y+height > 720`; assert end frame has `data-card="end"`.
  - `test_legs_idle_mouth_and_caption`: synthetic panel SVG containing one template person `<g transform="translate(400 400)"><circle cx="0" cy="-188" r="24"/><path d="M-30 -160 L30 -160 L20 -86 L-20 -86 Z"/><circle cx="-8" cy="-190" r="3"/><circle cx="8" cy="-190" r="3"/><path d="M-8 -175 Q0 -170 8 -175"/></g>` plus a second copy named `extra-1`; plan with `title=0.0`, `end=10.0`, one panel `p1` from 0 to 10, one line `{"id":"l1","panel":"p1","who":"Dad","text":"Hello world","mood":"happy","added":false,"start":0.5,"end":1.5,"first":12,"mouth":[0.0,0.8,0.2,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0]}`; at `t=0.54` assert `data-person="Dad"`, two `data-legs` paths, `data-mouth-open > 0.5`, caption rect inside, caption has at most two rows, `data-caption-name="Dad"`, exactly one `data-lit="true"`; at `t=0.60` assert the `Dad` transform differs from `t=0.54`, and the `extra-1` transform is identical.

**Definition of done:**
- [ ] `tests/cartoon/test_stage.py`, test `test_frame_size_background_and_cards`: proves spec 18 and 19 with the concrete XML assertions above.
- [ ] `tests/cartoon/test_stage.py`, test `test_legs_idle_mouth_and_caption`: proves spec 9, 10, 11 and 18 with the concrete synthetic panel and mouth/leg/caption assertions above.
- [ ] Any other observable check: `python -m pytest tests/cartoon/test_stage.py -v` exits 0 on a fresh checkout with `requirements.txt` installed.

**Verify:**
```bash
python -m pytest tests/cartoon/test_stage.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Stage cues, camera, missing speaker and full book sweep
<!-- phase: 2 -->
<!-- targets: vdlc_cartoon/stage.py, tests/cartoon/test_stage.py -->
<!-- frozen: vdlc_cartoon/book.py, vdlc_cartoon/cast.py, vdlc_cartoon/figures.py, vdlc_cartoon/lines.py, vdlc_cartoon/acting.py, vdlc_cartoon/timeline.py, vdlc_cartoon/sound.py, vdlc_cartoon/voices.py, vdlc_cartoon/__main__.py, tests/cartoon/test_book.py, tests/cartoon/test_cast.py, tests/cartoon/test_figures.py, tests/cartoon/test_imports.py, tests/cartoon/test_lines.py, tests/cartoon/test_main.py, tests/cartoon/test_timeline.py, tests/cartoon/test_voices.py, tests/cartoon/test_acting.py, tests/conftest.py -->

**Goal:** The stage test walks every half second of the three copied books and proves the frame, page, heads, captions, mouths and cues from the spec.

**Changes:**
- `vdlc_cartoon/stage.py`: extend `Stage.svg(t)` and helpers.
  - Add `from vdlc_cartoon.acting import FACES` and `from vdlc_cartoon.timeline import moment`.
  - `_cue_time(cue: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> float`: return `moment(by_id[cue["line"]], cue["at"])`.
  - `_camera(panel_id: str, t: float) -> tuple[float, float, float]`: when the active line’s speaker is in `cast["panels"][panel_id]["people"]` and that panel has more than one person, return `(dx, dy, 1.06)` with `dx` and `dy` clamped to `±PAGE_W*(scale-1)/2` and `±PAGE_H*(scale-1)/2`; otherwise return `(0.0, 0.0, 1.0)`. Add `data-camera-scale`, `data-camera-on` and `data-camera-on-page="true"` to the page group.
  - `_cue_state(panel_id: str, t: float) -> dict[str, dict[str, str]]`: for each cue in `acting["panels"][panel_id]["cues"]` compute its time; for `do == "look"` keep the latest look whose time is `<= t`, whose next look time is `> t`, and whose line end `+ 0.3 > t`; for `do in FACES` keep the latest face whose time is `<= t`; for every other cue set `{"cue_do": do, "cue_to": to}` only when `abs(t - cue_time) <= 0.5/FPS`.
  - `_apply_cue(g: ET.Element, name: str, state: dict[str, str]) -> None`: set `data-look`, `data-face`, `data-cue-do`, `data-cue-to` on the person group; shift eye circles by `-2/+2` for `left/right`; replace the mouth path for a face; for `walk/step/run/move` add `translate(±16 0)`, for `jump/hop` add `translate(0 -18)`, for `sit/crouch` add `translate(0 12) scale(1 0.9)`, for `turn` add `rotate(6)`.
  - In `Stage.svg(t)`, after naming the person groups, find panel lines from `plan["lines"]`; collect speakers from `line["who"].split("+")` excluding `narrator`; if exactly one such speaker is not in `cast["panels"][panel_id]["people"]`, assign the first `extra-*` group to that speaker, set `data-takes-speaker="<speaker>"`, and let its mouth follow that line. Add visible prop groups for each `cast["panels"][panel_id]["props"]` entry as `<g data-prop="<name>" data-prop-name="<name>">` with a simple labelled rect; apply `_apply_cue` to props whose name matches a prop cue.
  - Keep `_head_safe`; compute head frame coordinates after the page, camera and idle transforms.
- `tests/cartoon/test_stage.py`: add the full sweep and cue tests.
  - Helpers in the test file: `_studio_film(name: str) -> Path`; `_book(film)` calls `read_stage_book`; `_cast(book)` builds `{"film": book["film"], "people": {speaker: {"name": speaker} for speaker in every dialogue speaker}, "voices": {}, "panels": {panel["id"]: {"people": ordered first appearances of dialogue speakers, "props": []}}}`; `_script(book, cast)` returns `{"film": book["film"], "title": book["title"], "source": "book", "lines": plain_lines(book, cast)}`; `_acting(book, script, cast)` returns deterministic `acting` with `camera={"move":"conversation" if len(people)>1 else "wide","on":people[0] if people else ""}` and, for each non-narrator line, a `look` cue at `"start"` to `"left"` or `"right"` alternating and a `"happy"` face cue at `"start"`.
  - `test_every_half_second_three_books`: for `001-walter-dad`, `002-field-snail`, `003-banking-job`, build `book`, `cast`, `script`, `acting`, `plan = timeline(script, silent(script), acting)`, `stage = Stage(book, cast, acting, plan)`; for `half in range(math.ceil(plan["seconds"] * 2) + 1)`, `t = half / 2`, parse `stage.svg(t)` with `ET.fromstring`; assert root `width="1280"`, `height="720"`, `viewBox="0 0 1280 720"`; assert `data-background` extends past the page and `data-page` is inside the frame; for every `circle[data-head]`, assert `data-frame-cx - data-frame-r >= 0`, `data-frame-cx + data-frame-r <= 1280`, `data-frame-cy - data-frame-r >= 0`, `data-frame-cy + data-frame-r <= 720`; for every caption rect assert inside 1280×720 and `data-caption-rows <= 2`; find the active line, assert every person in `line["who"].split("+")` has `data-mouth-open` equal to the plan mouth at `round(t*FPS) - line["first"]` and every other named person has `data-mouth-open="0.000"`; for every cue in `acting`, call `stage.svg(moment(line, cue["at"]))` and assert the target `data-person` or `data-prop` has `data-cue-do == cue["do"]` and `data-cue-to == cue["to"]`, and for look/face assert `data-look`/`data-face` after the cue moment.
  - `test_missing_speaker_uses_unnamed_figure`: synthetic two-person panel, cast people `["Dad"]`, one line `who="Sister"`; assert the second group has `data-takes-speaker="Sister"` and a non-zero mouth at a frame where `line["mouth"]` is non-zero.

**Definition of done:**
- [ ] `tests/cartoon/test_stage.py`, test `test_every_half_second_three_books`: proves spec 6–17 and 20 with the concrete half-second XML assertions above.
- [ ] `tests/cartoon/test_stage.py`, test `test_missing_speaker_uses_unnamed_figure`: proves spec 17 with the synthetic missing-speaker assertion above.
- [ ] Any other observable check: `python -m pytest tests/cartoon/test_stage.py -v` exits 0 and the test collection includes all three copied books.

**Verify:**
```bash
python -m pytest tests/cartoon/test_stage.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Chrome shooting and review stills
<!-- phase: 3 -->
<!-- targets: vdlc_cartoon/frames.py, tests/cartoon/test_frames.py -->
<!-- frozen: vdlc_cartoon/stage.py, tests/cartoon/test_stage.py, vdlc_cartoon/book.py, vdlc_cartoon/cast.py, vdlc_cartoon/figures.py, vdlc_cartoon/lines.py, vdlc_cartoon/acting.py, vdlc_cartoon/timeline.py, vdlc_cartoon/sound.py, vdlc_cartoon/voices.py, vdlc_cartoon/__main__.py, tests/cartoon/test_book.py, tests/cartoon/test_cast.py, tests/cartoon/test_figures.py, tests/cartoon/test_imports.py, tests/cartoon/test_lines.py, tests/cartoon/test_main.py, tests/cartoon/test_timeline.py, tests/cartoon/test_voices.py, tests/cartoon/test_acting.py, tests/conftest.py -->

**Goal:** `shoot(stage, moments)` returns RGB Pillow frames in order on four Chrome pages, and `stills_film` writes one JPEG per timeline panel without reading or writing sound.

**Changes:**
- `vdlc_cartoon/frames.py`: create the module with `shoot` and `stills_film`.
  - Imports at top: `io`, `os`, `pathlib.Path`, `typing.Any`, `PIL.Image`, `from vdlc.report import Report`, `from vdlc_cartoon.book import CartoonInputError`, `from vdlc_cartoon.stage import Stage, read_stage_book`, `from vdlc_cartoon.lines import read_script`, `from vdlc_cartoon.cast import read_cast`, `from vdlc_cartoon.acting import read_acting`, `from vdlc_cartoon.timeline import silent, timeline`.
  - `_chrome_path() -> str | None`: return `os.environ.get("VDLC_CHROME")` or `None`.
  - `class _Renderer`: context manager. `__enter__` imports `playwright.sync_api.sync_playwright`, starts it, launches Chromium with `channel="chrome"` when `_chrome_path()` is `None`, else `executable_path=_chrome_path()`; creates exactly four pages with viewport `{"width": 1280, "height": 720}`; stores `self.pages`. `draw(svg: str) -> Image.Image` selects `self.pages[self._next % 4]`, increments `_next`, calls `page.set_content(svg, wait_until="load")`, `page.screenshot(type="png")`, returns `Image.open(io.BytesIO(data)).convert("RGB")`. `__exit__` closes context, browser and Playwright; swallows close errors.
  - `def shoot(stage: Stage, moments: list[float]) -> list[Image.Image]:` if `moments == []`, return `[]` without constructing `_Renderer`; otherwise `with _Renderer() as renderer: return [renderer.draw(stage.svg(float(t))) for t in moments]`.
  - `def stills_film(film_path: str | Path) -> tuple[Report, bool]:` read `book = read_stage_book(film)`, `script = read_script(film)`, `cast = read_cast(film)`, `acting = read_acting(film, script, cast)`, `plan = timeline(script, silent(script), acting)`, build `stage = Stage(book, cast, acting, plan)`; collect `moments = [panel["start"] for panel in plan["panels"]]`; call `images = shoot(stage, moments)`; only after all reads and stage construction, create `<film>/cartoon/stills` and save `images[i]` as `<panel["id"]>.jpg` with `image.save(path, "JPEG", quality=90)`. Do not import or read voices, `sound.wav`, `soundfile`, or any MP4 path. Return `(Report("VDLC cartoon")` with `add("ok", "stills", f"wrote {len(images)} stills to {stills_dir}")`, `True)`.
- `tests/cartoon/test_frames.py`: create the file.
  - `test_stills_writes_one_jpg_per_panel_without_sound`: make a temporary film with the minimal files `book/script.json`, `book/illustrations/p1.svg`, `cartoon/script.json`, `cartoon/cast.json`, `cartoon/acting.json`; monkeypatch `vdlc_cartoon.frames.shoot` to return `[Image.new("RGB", (1280, 720), (255, 0, 0))]`; call `stills_film(film)`; assert the report is clean, `film/cartoon/stills/p1.jpg` exists with size 1280×720, and no file whose suffix is `.mp4`, `.wav` or `.mp3` exists under `film/cartoon`.
  - `test_shoot_empty_returns_list_without_renderer`: monkeypatch `vdlc_cartoon.frames._Renderer` to a class whose `__init__` raises `AssertionError`; assert `shoot(object(), []) == []`.
  - `test_shoot_order_with_fake_renderer`: monkeypatch `vdlc_cartoon.frames._Renderer` with a context manager whose `draw(svg)` returns `Image.new("RGB", (1, 1), (i, 0, 0))` for the order it sees and records calls; use a fake stage whose `svg(t)` returns `str(t)`; assert `[image.getpixel((0, 0))[0] for image in shoot(fake_stage, [2.0, 0.0, 1.0])] == [0, 1, 2]` for the fake renderer’s call order.
  - `test_real_chrome_if_installed`: `pytest.mark.skipif(importlib.util.find_spec("playwright") is None or not (os.environ.get("VDLC_CHROME") or shutil.which("google-chrome") or shutil.which("chrome")), reason="Chrome/Playwright not installed")`; use a `FakeStage` whose `svg(t)` returns `<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720"><rect width="1280" height="720" fill="red"/></svg>`; assert one image, mode `"RGB"`, size `(1280, 720)`.

**Definition of done:**
- [ ] `tests/cartoon/test_frames.py`, test `test_stills_writes_one_jpg_per_panel_without_sound`: proves spec 4 and 18–19 integration with the concrete file/absence assertions above.
- [ ] `tests/cartoon/test_frames.py`, test `test_shoot_empty_returns_list_without_renderer`: proves spec 22.
- [ ] `tests/cartoon/test_frames.py`, test `test_shoot_order_with_fake_renderer`: proves spec 21 ordering without Chrome.
- [ ] `tests/cartoon/test_frames.py`, test `test_real_chrome_if_installed`: proves spec 21 and 24 where Chrome/Playwright is installed, and skips cleanly where it is not.
- [ ] Any other observable check: `python -m pytest tests/cartoon/test_frames.py -v` exits 0, with at least one skip allowed for the real-Chrome test.

**Verify:**
```bash
python -m pytest tests/cartoon/test_frames.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Film render and `film` command
<!-- phase: 4 -->
<!-- targets: vdlc_cartoon/frames.py, vdlc_cartoon/__main__.py, tests/cartoon/test_frames.py -->
<!-- frozen: vdlc_cartoon/stage.py, tests/cartoon/test_stage.py, vdlc_cartoon/book.py, vdlc_cartoon/cast.py, vdlc_cartoon/figures.py, vdlc_cartoon/lines.py, vdlc_cartoon/acting.py, vdlc_cartoon/timeline.py, vdlc_cartoon/sound.py, vdlc_cartoon/voices.py, tests/cartoon/test_book.py, tests/cartoon/test_cast.py, tests/cartoon/test_figures.py, tests/cartoon/test_imports.py, tests/cartoon/test_lines.py, tests/cartoon/test_main.py, tests/cartoon/test_timeline.py, tests/cartoon/test_voices.py, tests/cartoon/test_acting.py, tests/conftest.py -->

**Goal:** `python -m vdlc_cartoon film` dispatches both modes, `film_film` writes the MP4 only under the work folder through `vdlc_shows.film.render`, and missing inputs return 2 without partial output.

**Changes:**
- `vdlc_cartoon/frames.py`: add the film path.
  - `_read_sound(path: Path) -> Any`: import `soundfile as sf` inside the function; return `sf.read(path, dtype="float32")[0]`.
  - `class _StageFrames`: wraps `Stage` and `_Renderer`; `def frame(self, seconds: float) -> Image.Image` returns `self.renderer.draw(self.stage.svg(float(seconds)))`.
  - `def film_film(film_path: str | Path, out: str | Path | None = None) -> tuple[Report, bool]:`
    - `film = Path(film_path)`, `folder = work_folder(film, out)`.
    - Validate before creating anything: `book = read_stage_book(film)`, `script = read_script(film)`, `cast = read_cast(film)`, `acting = read_acting(film, script, cast)`, `timeline_path = folder / "timeline.json"`, `sound_path = folder / "sound.wav"`; raise `CartoonInputError(f"missing {path}")` for missing `timeline.json` or `sound.wav`.
    - `plan = json.loads(timeline_path.read_text(encoding="utf-8"))`; `stage = Stage(book, cast, acting, plan)`; `sound = _read_sound(sound_path)`.
    - `from vdlc.book import book_slug`; `name = f"{book_slug(book)}-cartoon.mp4"`; `folder.mkdir(parents=True, exist_ok=True)`; `final = folder / name`; `temp = folder / (name + ".tmp.mp4")`.
    - `from vdlc_shows.film import render` inside the function; open `with _Renderer() as renderer:` and call `render(_StageFrames(stage, renderer), sound, int(plan["frames"]), temp)`; then `temp.replace(final)`.
    - Return `(Report("VDLC cartoon")` with `add("ok", "film", f"wrote {final}")`, `True)`.
  - Do not write any MP4, WAV or sound file under `<film>/cartoon/`; only stills may be written there by `stills_film`.
- `vdlc_cartoon/__main__.py`: add the command exactly.
  - In `build_parser`, after the `sound` parser, add `film = commands.add_parser("film", help="Render the cartoon film or its review stills.")`, `film.add_argument("film")`, `film.add_argument("--out", help="Where the video goes; cartoon-work/<film> without it.")`, `film.add_argument("--stills", action="store_true", help="Write review stills without sound.")`.
  - In `main`, add `elif args.command == "film":` with a lazy `from vdlc_cartoon.frames import film_film, stills_film`; if `args.stills` call `stills_film(args.film)` else `film_film(args.film, args.out)`; let the existing `CartoonInputError`/`ModuleNotFoundError` handler emit a fail report and return 2.
- `tests/cartoon/test_frames.py`: extend.
  - `_make_film(tmp_path: Path) -> Path` fixture/helper creating the minimal film with `book/script.json`, `book/illustrations/p1.svg`, `cartoon/script.json`, `cartoon/cast.json`, `cartoon/acting.json`, and a work folder containing `timeline.json` and `sound.wav`; `timeline.json` has `title`, `end`, `seconds`, `frames`, `panels`, `lines` with one line, `first`, `mouth`, `parts`.
  - `test_film_writes_mp4_through_render_and_not_under_cartoon`: monkeypatch `vdlc_cartoon.frames._read_sound` to return `[0.0]`; inject fake modules `sys.modules["vdlc_shows"] = types.ModuleType("vdlc_shows")` and `sys.modules["vdlc_shows.film"] = types.ModuleType("vdlc_shows.film")` whose `render(stage, sound, frames, out)` records `(stage, sound, frames, Path(out))` and writes `Path(out).write_bytes(b"mp4")`; call `film_film(film, out=tmp_path/"work")`; assert recorded `frames == plan["frames"]`, recorded `out` ends `.mp4`, final `tmp_path/work/<book_slug(book)>-cartoon.mp4` exists, and no `.mp4` or `.wav` exists under `film/cartoon`.
  - `test_film_default_out_is_cartoon_work`: monkeypatch `chdir(tmp_path)` and the same fake render; call `film_film(film)`; assert the final file is under `cartoon-work/<film>/`.
  - `test_cli_dispatches_stills_and_film`: monkeypatch `vdlc_cartoon.frames.stills_film` and `vdlc_cartoon.frames.film_film` to return `(Report("VDLC cartoon"), True)` and record args; assert `main(["film", "films/x", "--stills"]) == 0` calls `stills_film("films/x")`; assert `main(["film", "films/x", "--out", "d"]) == 0` calls `film_film("films/x", "d")`.
  - `test_missing_input_returns_two_without_output`: call `main(["film", str(tmp_path/"missing"), "--stills"])`; assert return value `2` and no `stills` directory under the missing film.

**Definition of done:**
- [ ] `tests/cartoon/test_frames.py`, test `test_film_writes_mp4_through_render_and_not_under_cartoon`: proves spec 1, 2, 5 and 21 integration with the concrete render argument and absence assertions above.
- [ ] `tests/cartoon/test_frames.py`, test `test_film_default_out_is_cartoon_work`: proves spec 3.
- [ ] `tests/cartoon/test_frames.py`, test `test_cli_dispatches_stills_and_film`: proves spec 1 and 4 CLI dispatch.
- [ ] `tests/cartoon/test_frames.py`, test `test_missing_input_returns_two_without_output`: proves spec 5 with return code 2 and no partial output.
- [ ] Any other observable check: `python -m pytest tests/cartoon/test_frames.py -v` exits 0; the existing suite is run by final verification with `python -m pytest -q`.

**Verify:**
```bash
python -m pytest tests/cartoon/test_frames.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Person-template SVG parsing is brittle across the three books. Phase 2’s half-second sweep catches missing legs, unsafe heads, wrong mouths and cue attributes.
- Cue values and camera names are constrained by `acting.py`; if the implementation hard-codes unknown action names instead of using the cue’s `do` and `to`, Phase 2’s per-cue assertions fail.
- Chrome/Playwright may be absent from the base verify environment; Phase 3’s real-Chrome test skips cleanly, while `cartoon-tests.yml` runs it where installed. Phase 4’s fake render tests keep the base gate buildable.
- `vdlc_shows.film.render` argument shape could differ from the assumed integer frame count and float32 sound array; Phase 4’s fake-render test proves the call shape in this plan, and the final cartoon workflow is the integration check.
- Partial output is possible if Chrome fails mid-shoot; Phase 3 reads and constructs `Stage` before creating `stills/`, and Phase 4 renders to a temporary `.tmp.mp4` before replacing the final file.

## Open questions
- The spec’s own open questions are accepted as assumptions: `shoot` returns one RGB Pillow image per moment, and `--stills` selects stills only and writes no MP4.
- The spec does not name the shape of the `book` dict passed to `Stage`; this plan defines it as the envelope returned by the new `read_stage_book`, carrying `title`, `film`, `scenes` and `illustrations`.
- The exact `vdlc_shows.film.render` call shape is read as `render(stage_with_frame, sound_array, frames_int, out_path)` from the approved fact that it needs only `stage.frame(seconds) -> RGB image`; the Phase 4 fake render test asserts this plan’s call shape.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/028-vdlc-cartoon-piece-6-the-film/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/028-vdlc-cartoon-piece-6-the-film`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

