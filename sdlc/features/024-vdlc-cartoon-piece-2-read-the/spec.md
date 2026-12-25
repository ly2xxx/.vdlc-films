<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-2@59c91da -->
## Summary

Adds a new `vdlc_cartoon` package and the command `python -m vdlc_cartoon cast films/<film>` to read a finished picture book and write `films/<film>/cartoon/cast.json` on `cartoon/<film>` with `people`, `voices` and each panel’s names. It deterministically recovers people and the rest of each drawing, names people from speakers, cards and shirt colours, keeps unknown people as still `extra-N` entries with `warn` rows, and preserves an existing `cast.json`.

## Behaviour

1. Given a finished book with `book/script.json` and at least one drawing under `book/illustrations/`, when `python -m vdlc_cartoon cast films/<film>` runs, then it exits 0 and writes `films/<film>/cartoon/cast.json`.
2. Given a successful cast run, when `cast.json` is opened, then it contains top-level `people`, `voices`, and the names present in each panel.
3. Given no `book/script.json`, when the command runs, then it exits 2, writes no `cast.json`, and its report says to finish the book first.
4. Given no drawings under `book/illustrations/`, when the command runs, then it exits 2, writes no `cast.json`, and its report says to finish the book first.
5. Given a finished book, when it is read, then every panel is available with its `id`, `narration`, `dialogue` (`speaker`, `line`, `gloss`), `characters`, `props`, and its matching `book/illustrations/<panel>.svg`.
6. Given the three fixture books, when cast is run offline, then the total people count is 65 in 36 of the 44 drawings.
7. Given the eight listed close-up and landscape drawings (`001 2A-p3`, `2B-p2`; `002 1-p4`, `2-p3`, `3-p2`; `003 2-p2`, `2-p3`, `3-p3`), when their figures are read, then they yield zero people.
8. Given an SVG containing the approved person template, when `figures(svg)` runs, then each person has `place`, `colours`, `arms`, `mouth`, and the remaining drawing is returned as `background`, `front` and named `props`.
9. Given the parts returned by `figures(svg)`, when they are redrawn, then the people, `background`, `front` and named `props` reproduce the same shapes and fill/stroke colours as the source drawing.
10. Given a dialogue speaker `Sister, possessed` whose cast card is `sister`, when cast is run, then the panel’s names include `sister` and `voices` includes `sister`.
11. Given a person whose shirt colour matches the kit or a card listed for that panel, when cast is run, then that person is named with the matching card.
12. Given a person in a panel that cannot be named, when cast is run, then it is named `extra-1` or the next `extra-N` in that panel’s order, a `warn` row is added to the report, and `cast.json` records no movement for it.
13. Given two unnameable people in one panel, when cast is run, then they are named `extra-1` and `extra-2` in panel order and each has a `warn` row.
14. Given a speaker card and shirt colour that conflict, when cast is run, then an unambiguous explicit card or panel match wins; otherwise the person is `extra-1` with a `warn` row and no movement.
15. Given an existing `films/<film>/cartoon/cast.json`, when the command is run again, then the file is not overwritten, the command exits 0, and the report says the existing cast was kept.
16. Given the cartoon tests, when they run without network access, secrets, a voice model or a browser, then the three-book counts and the redraw checks pass.
17. Given the existing test suite, when it runs after this change, then all existing tests pass.
18. Given any non-book failure such as an unwritable output, when the command runs, then it exits 1 and reports the error.
19. Given the new code, when imports are checked, then `vdlc_cartoon` may import `vdlc`, but `vdlc` does not import `vdlc_cartoon`.

## Interfaces

New package and files:

- `vdlc_cartoon/__init__.py`
- `vdlc_cartoon/__main__.py`
- `vdlc_cartoon/book.py`
- `vdlc_cartoon/figures.py`
- `vdlc_cartoon/cast.py`
- `tests/cartoon/test_book.py`
- `tests/cartoon/test_figures.py`
- `tests/cartoon/test_cast.py`

### `vdlc_cartoon/__main__.py`

- CLI command: `python -m vdlc_cartoon cast films/<film>`
- Calls `cast_film(Path("films/<film>"))`.
- Exit codes: `0` success, `1` other failure, `2` missing book or drawings.

### `vdlc_cartoon/cast.py`

- `cast_film(film_path: Path) -> tuple[Report, bool]`
- `film_path` is the `films/<film>` folder.
- Writes or keeps `film_path / "cartoon" / "cast.json"`.
- Returns `(Report, ok)`, where `ok` is `True` when `cast.json` was written or kept and `False` when the command exits 1 or 2.
- Uses `vdlc.report.Report.add(status, item, note)` and `Report.emit()`.

### `vdlc_cartoon/figures.py`

- `figures(svg: str) -> dict`
- `svg` is the SVG text of one drawing.
- The returned data exposes `people`, `background`, `front` and `props`; each person exposes `place`, `colours`, `arms` and `mouth`.

### `vdlc_cartoon/book.py`

- Reads the finished book using the existing `vdlc.book._read_script`, `vdlc.book._illustration_target` and `vdlc.book.book_slug`.
- Provides the panels with their words and drawings to `cast_film`.
- No public function name beyond the module path is fixed by the approved design; see Open questions.

### `films/<film>/cartoon/cast.json`

Assumed minimal shape, using only approved names plus the panel `id` from `book/script.json`:

```json
{
  "people": [
    {
      "panel": "<panel id>",
      "name": "<card or extra-N>",
      "place": "...",
      "colours": "...",
      "arms": "...",
      "mouth": "..."
    }
  ],
  "voices": {
    "<name>": "<voice>"
  },
  "panels": [
    {
      "id": "<panel id>",
      "names": ["<name>"]
    }
  ]
}
```

## Out of scope

- Recording or filming the cartoon, animating named people, or generating sound and video.
- Posting any film anywhere.
- Changing `vdlc/`, `.github/workflows/vdlc-github-book.yml`, `templates/vdlc-book.yml`, `requirements.txt`, Bounce Back or Safe Mode.
- Adding, rewriting or re-voicing the book’s narration or glosses, and adding lines marked `"added": true`.
- Chinese voices, YouTube, paid pictures or video, Gemini, or any voice-model use.
- Guessing or animating people that cannot be named; they remain `extra-N` and still.
- Creating or switching the `cartoon/<film>` branch; the command writes the path and branch handling stays outside this change.

## Open questions

- The exact nested `cast.json` schema is not supplied by the approved design. Assumption: `people` is a list of per-panel occurrences with `panel`, `name`, `place`, `colours`, `arms`, `mouth`; `voices` maps each name to its lower-case card name; `panels` is a list of `{id, names}`.
- The exact Python return type of `figures(svg)` is not supplied beyond the name `figures(svg)`. Assumption: `figures(svg: str) -> dict` with the approved keys `people`, `background`, `front`, `props`.
- The public helper names inside `vdlc_cartoon/book.py` are not supplied. Assumption: they remain private to that module, and `cast_film` is the only public step function.
- The source of the value stored under `voices` is not supplied. Assumption: each named person maps to the lower-case card name, and no voice model is called.
- The precedence between an existing `cast.json` and a missing book or drawings is not stated. Assumption: missing book or drawings still exits 2, even if `cast.json` exists.
- The scope of `extra-N` numbering across panels is not stated. Assumption: numbering is stable per panel in panel order, as in the intent’s open questions.
- The exact shape of `book.json` `cast[].kit` is not shown. Assumption: shirt colour is read from the existing `kit` data, and no new kit schema is introduced.
