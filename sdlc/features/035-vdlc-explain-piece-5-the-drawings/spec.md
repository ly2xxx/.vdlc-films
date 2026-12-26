<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-5@6e18bd5 -->
## Summary
Add `vdlc_explain/stage.py` and `vdlc_explain/timeline.py` so a mapped repository with lines can produce SVG still drawings and the moments when each still is taken. Add the `stills [--out FOLDER]` command and an explain test workflow; explain work uses the default stills when no output folder is given.

## Behaviour
1. Given a mapped repository with lines, when `python -m vdlc_explain stills --out FOLDER` runs, then it creates `FOLDER` if needed, writes one SVG still for each planned still, exits 0, and changes no tracked file in the mapped repository.
2. Given the same mapped repository with lines and no `--out`, when `stills` runs, then it writes to the explain work folder outside the repository, exits 0, and changes no tracked file in the mapped repository.
3. Given no usable map or no lines, when `stills` runs, then it writes no SVG, reports what is missing, and exits 2.
4. Given an explain-work run with no output folder, when it needs stills, then it uses the stills written by `stills` without `--out` rather than writing them into the mapped repository.
5. Given a plan containing the test drawings notebook, belt, machines, gate, booth, stamp or stage, when stills are written, then each drawing appears in the SVG with its map label supplied as text.
6. Given a plan containing `rooms`, `desk` or `talk:1`, when stills are written, then the rooms, desk and talk-between-two drawings appear in the SVG.
7. Given a part label of any length, including the longest label used by the tests, when the label is drawn, then the label text is present and its text box stays inside its shape.
8. Given a map `look` value in the fixed `LOOKS` set, when a still is drawn, then that look is used; given an unknown look, then the part is drawn as a plain box.
9. Given a traveller value in `page`, `letter`, `coin`, `box`, `photo`, `message`, `table`, when a still is drawn, then the traveller appears with a face.
10. Given two consecutive parts in the plan and a traveller, when their stills are drawn, then the traveller SVG in the later still differs visibly from the traveller SVG in the earlier still.
11. Given a still with a caption, when it is drawn, then the caption is a single non-empty phrase placed in the bottom region and its bounding box does not intersect any traveller face bounding box.
12. Given text that fits one row only after shrinking, when it is fitted, then it is drawn in one row at a reduced font size not below the minimum.
13. Given text still too wide at the minimum font size, when it is fitted, then it is drawn in no more than two rows, each row measured with the font, and no glyph is cut or drawn outside its shape.
14. Given any text box produced by `Stage`, when its SVG is inspected, then the text box bounding box is contained by its containing shape and does not overlap another text box.
15. Given a belt with more than three machines, when `Stage.svg(t)` is called at any time, then at most three machine shapes are visible, and when `t` advances, at least one visible machine moves along the belt.
16. Given a plan, when `moments(plan)` is called, then it returns one moment per still, in plan order, and each moment is usable as the `t` passed to `svg(t)`.
17. Given lines, when `silent(lines)` is called, then it returns a recorded-style mapping with a positive guessed duration for every line id and makes no audio, network or secret-dependent call.
18. Given a map, film, lines and recorded durations, when `timeline(map, film, lines, recorded)` is called, then scenes appear in map order, every line has a start and end, captions are placed at still moments, and sounds are ordered by time.
19. Given `.github/workflows/explain-tests.yml`, when the workflow runs, then it runs `tests/explain` with the cartoon’s packages, and tests that need a package use `skipif` rather than being omitted.
20. Given `tests/explain`, when the explain tests run, then they cover the longest labels, 2 and 6 belt stops, no decisions, one part, and every text box inside its shape.
21. Given the existing test suite, when it is run, then the pre-existing tests still pass.

## Interfaces
### `vdlc_explain/stage.py`
- `def phrases(text: str) -> list[str]`
- `def stills_repo(root: str | Path = ".", out: str | Path | None = None) -> tuple[Report, bool]`
- `class Stage:`
  - `def __init__(self, made: Map, plan: dict[str, Any]) -> None`
  - `def svg(self, t: float) -> str`
  - `def moments(self, plan: dict[str, Any]) -> list[float]`
  - `def fit(self, text: str, size: int, room: float) -> list[str]`
  - `def label(self, text: str, size: int, room: float) -> str`
  - `def plate(self, text: str, size: int, room: float) -> str`
  - `def width(self, text: str, size: int) -> float`
  - `def traveller(self, t: float) -> str`
  - `def part_drawn(self, name: str) -> str`

### `vdlc_explain/timeline.py`
- `def silent(lines: list[Line]) -> dict[str, Any]`
- `def timeline(map: Map, film: str, lines: list[Line], recorded: dict[str, Any]) -> dict[str, Any]`

### `vdlc_explain/__main__.py`
- `build_parser()` gains the subcommand `stills` with optional `--out FOLDER`, defaulting to `None`.
- `run(args)` dispatches `stills` to `vdlc_explain.stage.stills_repo(args.root, args.out)`.
- `main(argv)` keeps its existing shape.

### `.github/workflows/explain-tests.yml`
- New workflow that runs `tests/explain` with the cartoon’s packages, following the package preparation pattern of `.github/workflows/cartoon-tests.yml`.
- Package-dependent tests use `skipif`.

## Out of scope
- Recording voices, mixing sound and making the final video.
- New drawing styles beyond the fixed `look` set.
- Several guides in one repository, a 20-second teaser, other languages, or watching for repository changes by itself.
- Changes to `vdlc`, `vdlc_cartoon`, their workflows, templates, requirements and shows.

## Open questions
- The default stills folder without `--out` is assumed to be the explain work folder outside the mapped repository; the exact folder path is not shown in the facts.
- “Changes visibly after each part” is assumed to be one fixed, recognisable face/traveller change per part within the fixed `look` set; the exact visual change is not specified.
- `moments(plan)` and `timeline(...)` return shapes are assumed to use seconds and mapping entries for scenes, lines, captions and sounds; exact keys are not shown in the facts.
- The design names `fit`, `label`, `plate`, `width`, `traveller` and `part_drawn` but does not give their exact parameter and return shapes; the signatures above are the planning assumption, to be confirmed before implementation.
- `explain-work` is assumed to be the existing explain entry point that calls `stills_repo(root, None)` when no output folder is given; its exact file and call shape are not shown in the facts.
- “The test’s drawings as parts that take any label” is assumed to mean reusing the existing test drawing forms as drawing parts with labels supplied by the map and lines, without changing existing test drawing files.
