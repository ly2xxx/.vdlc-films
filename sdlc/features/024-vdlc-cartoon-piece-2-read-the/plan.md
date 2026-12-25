<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-2@7a7edea -->
## Approach
Add the smallest new package, `vdlc_cartoon/`, that reads the finished book files, splits each SVG into people plus background/front/props by the approved person template, names people from speakers, panel cards and shirt colours, and writes or keeps `cartoon/cast.json`. Tests use synthetic fixture books shaped like the approved three-book counts, so no network, keys, voice model or browser is needed, and `vdlc/`, the workflows, `requirements.txt` and existing tests are untouched.

## Coverage
| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `python -m vdlc_cartoon cast films/<film>` reads a finished book and writes `cartoon/cast.json` under `films/<film>/cartoon/` with `people`, `voices`, and each panel's names. | 1, 2, 10, 11, 12, 13, 14 | 3 |
| The book is available as panels with their words and drawings; if the book or drawings are missing, the command exits 2 and says to finish the book first. | 3, 4, 5, 18 | 1, 3 |
| Each drawing yields its people with place, colours, arms and mouth, and the rest as `background`, `front` and named `props`; redrawing those parts produces the same shapes and colours, and tests cover the three books' expected counts (65 people in 36 of 44 drawings; the eight listed close-ups and landscapes have none) without network, keys, voice model or browser. | 6, 7, 8, 9, 16 | 2, 3 |
| Speakers join their card (`Sister, possessed` becomes `sister`), people are named by shirt colour matched to the kit or the panel's card list, and anything unnameable becomes `extra-1` with a `warn` row and no movement. | 10, 11, 12, 13, 14 | 3 |
| An existing `cartoon/cast.json` is kept, so a person's or Claude's corrections survive a rerun. | 15 | 3 |
| The existing tests still pass. | 17, 19 | All phases |

## Phase 1: Read the finished book
<!-- phase: 1 -->
<!-- targets: vdlc_cartoon/__init__.py, vdlc_cartoon/book.py, tests/cartoon/test_book.py -->
<!-- frozen: vdlc/**, tests/test_*.py, tests/conftest.py, requirements.txt -->

**Goal:** `read_book(film_path)` returns every panel with its words, cast manifest and matching SVG text, and raises the right exception when the book or drawings are missing.

**Changes:**
- `vdlc_cartoon/__init__.py`: package docstring and `__all__ = []`.
- `vdlc_cartoon/book.py`: add these exact names and shapes.
  - `class MissingBookError(Exception): pass`
  - `class MissingDrawingsError(Exception): pass`
  - `def _read_json(path: Path) -> dict:` reads UTF-8 and returns the parsed object; let JSON errors propagate as `ValueError`.
  - `def _read_manifest(film_path: Path) -> dict:` checks `film_path / "book.json"` first, then `film_path / "book" / "book.json"`; returns `{}` when neither exists, and `manifest.get("cast", [])` is always treated as a list.
  - `def read_book(film_path: Path) -> dict:` exact return shape:
    ```python
    {
        "script": script,          # full parsed book/script.json
        "cast": cast_entries,      # list from book.json["cast"], or []
        "panels": [
            {
                "id": panel["id"],
                "narration": panel.get("narration", ""),
                "dialogue": panel.get("dialogue", []),
                "shot": panel.get("shot"),
                "characters": panel.get("characters", []),
                "props": panel.get("props", []),
                "scene": scene.get("scene"),
                "scene_title": scene.get("title"),
                "layer": scene.get("layer"),
                "svg": svg_text_or_None,
                "drawing": svg_path_or_None,
            }
        ],
    }
    ```
  - `read_book` reads `film_path / "book" / "script.json"`. If it is not a file, raise `MissingBookError("book/script.json is missing; finish the book first.")`.
  - `read_book` checks `film_path / "book" / "illustrations"`. If the directory is missing or `sorted(illustrations_dir.glob("*.svg"))` is empty, raise `MissingDrawingsError("book/illustrations has no SVG drawings; finish the book first.")`.
  - For each panel in `script.get("scenes", [])` in order, then each `scene.get("panels", [])` in order, copy the panel fields above and set `svg`/`drawing` from `illustrations_dir / f"{panel['id']}.svg"` when that file exists, otherwise `None`.
  - Do not import `vdlc_cartoon` from anything under `vdlc/`.
- `tests/cartoon/test_book.py`: helpers write fixture books under `tmp_path`; no teardown beyond pytest `tmp_path`.
  - `test_read_book_returns_panels_with_words_and_svg`: create `book/script.json` with two panels and one `book/illustrations/1-p1.svg`; assert `read_book` returns `script`, two panels in script order, panel fields `id`, `narration`, `dialogue`, `characters`, `props`, `scene`, `svg`, `drawing`; assert the first panel has SVG text and the second has `svg is None`.
  - `test_read_book_missing_script_raises_missing_book`: no `book/script.json`; assert `MissingBookError`.
  - `test_read_book_no_drawings_raises_missing_drawings`: script exists, no `book/illustrations`; assert `MissingDrawingsError`.
  - `test_read_book_reads_book_json_cast`: write `book.json` with `{"cast": [{"card": "sister", "kit": {"shirt": "#e14b4b"}}]}`; assert `read_book(...)["cast"][0]["card"] == "sister"`.

**Definition of done:**
- [ ] `tests/cartoon/test_book.py`, `test_read_book_returns_panels_with_words_and_svg`: proves spec 5; asserts the returned panel keys and SVG association exactly.
- [ ] `tests/cartoon/test_book.py`, `test_read_book_missing_script_raises_missing_book`: proves spec 3 at the book-reader level.
- [ ] `tests/cartoon/test_book.py`, `test_read_book_no_drawings_raises_missing_drawings`: proves spec 4 at the book-reader level.
- [ ] `tests/cartoon/test_book.py`, `test_read_book_reads_book_json_cast`: proves the cast manifest is available for later naming.
- [ ] `python -m pytest tests/cartoon/test_book.py -v` passes with no network, keys, voice model or browser.

**Verify:**
```bash
python -m pytest tests/cartoon/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Split a drawing into people and the rest
<!-- phase: 2 -->
<!-- targets: vdlc_cartoon/figures.py, tests/cartoon/test_figures.py -->
<!-- frozen: vdlc/**, vdlc_cartoon/book.py, tests/cartoon/test_book.py, tests/test_*.py, tests/conftest.py, requirements.txt -->

**Goal:** `figures(svg)` finds each approved person group, exposes place/colours/arms/mouth, returns background/front/named props, and `redraw(parts)` reproduces the same element shapes and paint attributes.

**Changes:**
- `vdlc_cartoon/figures.py`: standard library only (`re`, `xml.etree.ElementTree as ET`, `copy`).
  - `SVG_NS = "http://www.w3.org/2000/svg"` and `ET.register_namespace("", SVG_NS)`.
  - `def _local(tag: str) -> str:` returns the part after `}`.
  - `def _num(value: str | None) -> float | None:` returns `float(value)` or `None`.
  - `def _attr_num(el: ET.Element, name: str) -> float | None:`.
  - `def _paint(el: ET.Element | None, key: str) -> str | None:` returns `el.get(key)` or parses `el.get("style", "")` for `key:value`; strip and lower-case nothing except surrounding whitespace.
  - `def _serialize(el: ET.Element) -> str:` returns `ET.tostring(el, encoding="unicode")`.
  - `def _is_person_group(el: ET.Element) -> bool:` true when `_local(el.tag) == "g"`, `el.get("transform")` is not `None`, and some descendant circle has `cx == 0`, `cy == -188`, `r == 24` within `1e-6`.
  - `def _person(el: ET.Element) -> dict:` exact keys:
    ```python
    {
        "place": el.get("transform", ""),
        "colours": {
            "shirt": str | None,
            "head": str | None,
            "eyes": str | None,
            "mouth": str | None,
            "hands": str | None,
        },
        "arms": list[str],   # serialized arm paths and hand circles
        "mouth": str | None, # serialized mouth path
        "elements": [str],   # one serialized <g> for redraw
    }
    ```
    Find the shirt path whose `d` starts `M-30 -160`; head circle `cx=0 cy=-188 r=24`; eye circles `cy=-190`; mouth path whose numbers include a y in `[-180, -170]`; arm paths whose `d` starts `M28 -152` or `M-28 -152`; hand circles that are not head/eyes and have `cy > -188` and `r <= 12`.
  - `def figures(svg: str) -> dict:` exact keys:
    ```python
    {
        "people": [person, ...],       # document order
        "background": [str, ...],      # serialized non-person fragments before first person, or all when no people
        "front": [str, ...],           # serialized non-person fragments after first person
        "props": {name: [str, ...]},   # elements with id "prop:<name>" or "prop-<name>"
    }
    ```
    Parse with `ET.fromstring(svg)`. Find person groups recursively with `root.iter()`. Build a deep copy of the tree and remove person elements from their parents, preserving non-person parents and their non-person children. Serialize the remaining top-level children into `background`/`front` by their original order relative to the first person. For each remaining element whose `id` starts `prop:` or `prop-`, add its serialized fragment under the name after the prefix.
  - `def redraw(parts: dict) -> str:` returns `"".join(parts["background"] + [frag for p in parts["people"] for frag in p["elements"]] + parts["front"])`.
- `tests/cartoon/test_figures.py`: helper `person_group(x, y, shirt)` writes the approved template exactly: head circle `cx=0 cy=-188 r=24`, shirt path starting `M-30 -160`, two eye circles at `cy=-190`, mouth path `M-10 -175 Q0 -168 10 -175`, two arm paths starting `M28 -152`/`M-28 -152`, and two hand circles with `cy=-118`.
  - `test_figures_finds_person_and_parts`: one person group at `translate(100 300) rotate(0) scale(1)`, one background rect, one front ellipse, one `<g id="prop:bag">`; assert one person, `place` starts with `translate(100 300)`, `colours["shirt"] == "#e14b4b"`, `len(arms) == 4`, `mouth` contains `-175`, `props["bag"]` has one fragment, background has the rect, front has the ellipse.
  - `test_redraw_reproduces_shapes_and_colours`: parse the original SVG and `redraw(parts)` inside `<svg xmlns="...">`; recursively compare `(local tag, sorted attrib items)` for every non-root element; assert equal lists.
  - `test_figures_closeup_has_no_people`: SVG with only rect, path and ellipse; assert `people == []`, all fragments in `background`, `front == []`.

**Definition of done:**
- [ ] `tests/cartoon/test_figures.py`, `test_figures_finds_person_and_parts`: proves spec 8 and the required person keys.
- [ ] `tests/cartoon/test_figures.py`, `test_redraw_reproduces_shapes_and_colours`: proves spec 9 with exact element/paint comparison.
- [ ] `tests/cartoon/test_figures.py`, `test_figures_closeup_has_no_people`: proves the no-person close-up/landscape shape.
- [ ] `python -m pytest tests/cartoon/test_figures.py -v` passes offline.

**Verify:**
```bash
python -m pytest tests/cartoon/test_figures.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Cast the film and command exit codes
<!-- phase: 3 -->
<!-- targets: vdlc_cartoon/cast.py, vdlc_cartoon/__main__.py, tests/cartoon/test_cast.py -->
<!-- frozen: vdlc/**, vdlc_cartoon/book.py, vdlc_cartoon/figures.py, tests/cartoon/test_book.py, tests/cartoon/test_figures.py, tests/test_*.py, tests/conftest.py, requirements.txt -->

**Goal:** `python -m vdlc_cartoon cast films/<film>` writes or keeps `cartoon/cast.json`, names known people, keeps unknown people still as `extra-N`, and returns 0/1/2 exactly as specified.

**Changes:**
- `vdlc_cartoon/cast.py` imports `json`, `re`, `Path`, `Report` from `vdlc.report`, `read_book`/`MissingBookError`/`MissingDrawingsError` from `.book`, and `figures` from `.figures`.
  - `def _normalise_colour(value: str) -> str:` lower-case and remove all whitespace.
  - `def _kit_colours(kit: object) -> set[str]:` recursively collect string values whose dict key contains `"shirt"`; if none, collect all string values; return normalised colours.
  - `def _word_tokens(text: str) -> list[str]:` lower-case, replace non-alphanumeric with spaces, split.
  - `def _speaker_cards(panel: dict, known_cards: set[str]) -> set[str]:` for each `panel["dialogue"]` entry, take `speaker`; a card matches when every token of the card appears in the speaker tokens, so `Sister, possessed` matches `sister` and `The creature (field-snail), beside her` matches `creature`. Return lower-case card names.
  - `def cast_film(film_path: Path) -> tuple[Report, bool]:`
    - Create `report = Report()`.
    - Call `book = read_book(film_path)`. On `MissingBookError`, add `report.add("error", "book", "Finish the book first: book/script.json is missing.")`, set `report.exit_code = 2`, return `(report, False)`. On `MissingDrawingsError`, use item `"drawings"` and note `"Finish the book first: book/illustrations has no SVG drawings."`, `report.exit_code = 2`, return `(report, False)`.
    - `cast_path = film_path / "cartoon" / "cast.json"`. If it exists, add `report.add("ok", "cast", "Existing cartoon/cast.json kept.")`, return `(report, True)`.
    - Build `cast_by_card = {str(entry.get("card", "")).lower(): entry for entry in book["cast"] if entry.get("card")}`.
    - For each panel in `book["panels"]` order:
      - If `panel["svg"] is None`, append `{"id": panel["id"], "names": []}` to `panels` and continue.
      - `parts = figures(panel["svg"])`.
      - Candidates are lower-cased `panel["characters"]` plus `_speaker_cards(panel, set(cast_by_card))`, restricted to cards in `cast_by_card`.
      - For each person in `parts["people"]` order: get `shirt = _normalise_colour(person["colours"].get("shirt") or "")`; find candidates whose kit colours contain `shirt`. If exactly one candidate matches, use that card name. Otherwise increment a per-panel `extra_index` and use `f"extra-{extra_index}"`, and add `report.add("warn", f"{panel['id']}:{name}", "Unnameable person; kept still.")`. Append a person entry exactly:
        ```python
        {
            "panel": panel["id"],
            "name": name,
            "place": person["place"],
            "colours": person["colours"],
            "arms": person["arms"],
            "mouth": person["mouth"],
        }
        ```
        Do not add any movement key. For non-extra names, set `voices.setdefault(name, name.lower())`. Extras are omitted from `voices`.
      - Append `{"id": panel["id"], "names": [p["name"] for p in panel_people]}` to `panels`.
    - Write `cast_path` with `json.dumps({"people": people, "voices": voices, "panels": panels}, indent=2, ensure_ascii=False) + "\n"`. Create `cast_path.parent` with `mkdir(parents=True, exist_ok=True)`. On `OSError`, add `report.add("error", "cast", str(exc))`, set `report.exit_code = 1`, return `(report, False)`.
    - On success add `report.add("ok", "cast", f"Wrote {cast_path}.")`, return `(report, True)`.
- `vdlc_cartoon/__main__.py`:
  - `def main(argv: list[str] | None = None) -> int:` uses `argparse.ArgumentParser(prog="python -m vdlc_cartoon")`, required subparser `cast`, positional `film` of type `Path`.
  - Call `report, ok = cast_film(args.film)`, then `report.emit()`, return `0 if ok else getattr(report, "exit_code", 1)`.
  - `if __name__ == "__main__": raise SystemExit(main())`.
- `tests/cartoon/test_cast.py`: helper `person_group(x, y, shirt)` same template as Phase 2; helper `make_film(tmp_path, panels, svg_map, cast=None)` writes `book/script.json`, `book/illustrations/<id>.svg` and optional `book.json`.
  - `test_cast_writes_people_voices_and_panel_names`: one red-shirt person, `book.json` cast `sister` kit `{"shirt": "#e14b4b"}`, panel dialogue speaker `"Sister, possessed"`, panel `characters == ["sister"]`; call `cast_film`; assert `ok is True`, `cartoon/cast.json` has top-level `people`, `voices`, `panels`, `people[0]["name"] == "sister"`, `voices["sister"] == "sister"`, `panels[0]["names"] == ["sister"]`.
  - `test_missing_book_and_drawings_exit_2`: no script -> `ok is False`, `report.exit_code == 2`, no `cast.json`; then script but no illustrations -> same, and emitted report text contains `"finish the book first"` case-insensitively.
  - `test_existing_cast_is_kept`: write sentinel `cartoon/cast.json`; run with valid book; assert file text unchanged and `ok is True`.
  - `test_unnameable_people_become_extras_with_warnings_and_no_movement`: two unknown-shirt people in one panel; run; assert names `["extra-1", "extra-2"]`, no person entry has a `"movement"` key, and `report.emit()` output captured with `capsys` contains `"extra-1"` and `"warn"`.
  - `test_conflicting_evidence_is_extra`: two cast cards in the panel both have the same red kit, one red-shirt person; run; assert name `"extra-1"` and a warning was emitted.
  - `test_three_book_counts`: build the 44-panel fixture exactly:
    - `001`: `1-p1`, `1-p2`, `1-p3`, `1-p4`, `2A-p1`, `2A-p2`, `2A-p3`, `2A-p4`, `2B-p1`, `2B-p2`, `2B-p3`, `3-p1`, `3-p2`, `3-p3`; no people in `2A-p3`, `2B-p2`.
    - `002`: `1-p1`..`1-p4`, `2-p1`..`2-p4`, `3-p1`..`3-p3`, `4-p1`..`4-p3`; no people in `1-p4`, `2-p3`, `3-p2`.
    - `003`: `1-p1`..`1-p4`, `2-p1`..`2-p4`, `3-p1`..`3-p4`, `4-p1`..`4-p4`; no people in `2-p2`, `2-p3`, `3-p3`.
    - For the 36 panels with people, give the first 29 panels two people and the last 7 panels one person, yielding 65 people. Run `cast_film` for each book. Assert total `people` entries across the three `cast.json` files is 65, total panels with non-empty `names` is 36, and each of the eight named no-person panels has `names == []`.
  - `test_cli_exit_codes`: call `main(["cast", str(film)])`; valid book returns 0; missing script returns 2; make `film / "cartoon"` a regular file and assert valid book returns 1.
  - `test_vdlc_does_not_import_vdlc_cartoon`: read every `vdlc/**/*.py` file and assert the text `"vdlc_cartoon"` is absent.

**Definition of done:**
- [ ] `tests/cartoon/test_cast.py`, `test_cast_writes_people_voices_and_panel_names`: proves spec 1, 2, 10 and the required `cast.json` keys.
- [ ] `tests/cartoon/test_cast.py`, `test_missing_book_and_drawings_exit_2`: proves spec 3, 4 and the “finish the book first” report.
- [ ] `tests/cartoon/test_cast.py`, `test_existing_cast_is_kept`: proves spec 15.
- [ ] `tests/cartoon/test_cast.py`, `test_unnameable_people_become_extras_with_warnings_and_no_movement`: proves spec 12 and 13.
- [ ] `tests/cartoon/test_cast.py`, `test_conflicting_evidence_is_extra`: proves spec 14.
- [ ] `tests/cartoon/test_cast.py`, `test_three_book_counts`: proves spec 6 and 7 without network, keys, voice model or browser.
- [ ] `tests/cartoon/test_cast.py`, `test_cli_exit_codes`: proves spec 18 and the 0/2/1 command codes.
- [ ] `tests/cartoon/test_cast.py`, `test_vdlc_does_not_import_vdlc_cartoon`: proves spec 19.
- [ ] `python -m pytest tests/cartoon/test_cast.py -v` passes offline.

**Verify:**
```bash
python -m pytest tests/cartoon/test_cast.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The exact signatures of `vdlc.book._read_script`, `_illustration_target` and `book_slug` are not shown in the approved facts. Phase 1 avoids guessing them by reading `book/script.json` and `book/illustrations/<panel>.svg` directly; Phase 1 tests catch path/field mistakes.
- The location and shape of `book.json` cast kit data are not shown. Phase 1 checks both `book.json` and `book/book.json`; Phase 3 `_kit_colours` reads shirt-related string values and falls back to all kit strings. Phase 3 naming tests catch a wrong kit assumption.
- SVG person groups may be nested rather than top-level. Phase 2 specifies recursive person discovery and removal from a deep copy; the redraw test catches lost shapes or colours.
- Prop naming is assumed to use `id="prop:<name>"` or `id="prop-<name>"`. If real drawings use another marker, `props` will be empty but the drawing still redraws; Phase 2 props test catches the implemented marker only.
- `Report` may not allow the dynamic `exit_code` attribute. If it uses `__slots__`, the CLI can pre-check missing files before calling `cast_film`; Phase 3 CLI test catches the wrong exit code.
- Existing `cast.json` must be kept even when the book changed. Phase 3 reads the book first, then checks `cast.json`; Phase 3 preservation test catches overwrite or wrong precedence.

## Open questions
- The exact signatures of `vdlc.book._read_script`, `vdlc.book._illustration_target` and `vdlc.book.book_slug` are not supplied by the approved facts. Assumption: `vdlc_cartoon.book` reads the same paths directly (`book/script.json`, `book/illustrations/<panel>.svg`) so the plan is buildable without guessing those signatures.
- The exact location of the `book.json` manifest is not supplied. Assumption: check `films/<film>/book.json` first, then `films/<film>/book/book.json`; if neither exists, cast manifests are empty.
- The exact `book.json` `cast[].kit` shape is not supplied. Assumption: strings under keys containing `shirt` are shirt colours, with a fallback to all string values; colours are compared after lower-casing and removing whitespace.
- The prop marker in SVGs is not supplied. Assumption: props are named by `id="prop:<name>"` or `id="prop-<name>"`; unnamed non-person elements remain in `background`/`front` and still redraw.
- `figures(svg)` returns an extra per-person `elements` list and `redraw(parts)` helper for the redraw test; these are not written into `cast.json`.
- Extras are omitted from `voices` and have no movement key. If a later step needs a voice key for every person, map `extra-N` to `extra-N` in a later piece.
- `Report` is assumed to accept a dynamic `exit_code` attribute. If not, the CLI should pre-check `read_book` and map missing-book/drawing errors to 2 before calling `cast_film`.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/024-vdlc-cartoon-piece-2-read-the/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/024-vdlc-cartoon-piece-2-read-the`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

