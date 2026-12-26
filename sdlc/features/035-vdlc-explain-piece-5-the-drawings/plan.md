<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-5@a2a7048 -->
## Approach
Build `vdlc_explain/stage.py` in three small steps — first text measurement and fitting, then the `Stage` renderer that draws parts, looks, traveller, caption and belt, then `stills_plan`/`stills_repo` plus the `stills` subcommand — and `vdlc_explain/timeline.py` last with `explain-tests.yml`. Each step is provable by its own pytest file under `tests/explain/`, keeps the existing suite green, and uses only the documented names (`claims`, `written`, `read_lines`, `scenes`, `read_map`, `usable`, `ExplainInputError`, `Report`, `TRAVELLERS`) so no part of the plan needs the unseen internals of `Map`.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| The `stills [--out FOLDER]` command writes a guide's still drawings for a mapped repository with lines, and `explain-work` uses those stills when no output folder is given. | 1, 2, 3, 4 | Phase 3 |
| The drawings include the test's parts under any label and the new rooms, desk and talk-between-two parts; `look` selects from a fixed set, and an unknown look is a plain box. | 5, 6, 8 | Phase 2 (the drawing), Phase 3 (the map's `look` reaching the drawing) |
| The traveller is one of `page`, `letter`, `coin`, `box`, `photo`, `message`, `table`, has a face, and visibly changes after each part; captions are one phrase at the bottom, clear of the faces. | 9, 10, 11 | Phase 2 |
| Text is measured with the font, shrinks to a minimum and then breaks into two rows, never cut or drawn over; every text box stays inside its shape, and a belt shows at most three machines and moves along. | 7, 12, 13, 14, 15 | Phase 1 (fit, label, plate), Phase 2 (containment and belt) |
| `timeline.py` provides `silent(lines)` and `timeline(map, film, lines, recorded)` for placing scenes, lines, captions and sounds, and `explain-tests.yml` runs `tests/explain` with the cartoon's packages, skipping only package-dependent tests with `skipif`; the tests cover the longest labels, 2 and 6 stops, no decisions, one part, and every text box inside its shape. | 16, 17, 18, 19, 20 | Phase 2 (`moments`, the long-label / 2-stop / 6-stop / no-machine / one-part cases), Phase 4 (`silent`, `timeline`, the workflow) |
| The existing tests still pass. | 21 | Phase 4 (its Verify block ends with `python -m pytest -q`) |

## Phase 1: Measure, shrink and fit a label
<!-- phase: 1 -->
<!-- targets: vdlc_explain/stage.py, tests/explain/test_stage_text.py -->
<!-- frozen: tests/explain/conftest.py, tests/explain/test_files.py, tests/explain/test_lines.py, tests/explain/test_lines_command.py, tests/explain/test_lines_write.py, tests/explain/test_map.py, tests/explain/test_map_check.py, tests/explain/test_map_safety.py, tests/explain/test_mask_read.py, tests/explain/test_outline.py, tests/explain/test_page_command.py, tests/explain/test_page_pull_request.py, tests/explain/test_page_readme.py, tests/explain/test_scan.py, tests/conftest.py -->

**Goal:** A label of any text is laid out in one row (shrunk to a minimum) or two rows, and its text boxes never leave the label box and never overlap.

**Changes:**
- Create `vdlc_explain/stage.py` with only the stdlib plus an optional cartoon font import at the top:
  ```python
  from __future__ import annotations
  import re
  from typing import Any

  try:  # the cartoon's font if its packages are present
      from vdlc_cartoon.stage import FONT
  except Exception:
      FONT = "sans-serif"

  MIN_SIZE = 10
  ADVANCE = 0.58
  DEFAULT_SECONDS = 2.0
  ```
  Add these module-level functions with exactly these signatures:
  - `def phrases(text: str) -> list[str]`: `str(text).strip()`, split with `re.split(r"(?<=[.!?])\s+", ...)`, strip each part, drop empties; `""` returns `[]`.
  - `def width(text: str, size: int) -> float`: `ADVANCE * float(size) * len(str(text))`. This is the measured advance of `FONT`; every `<text>` row sets `textLength` to it so the rendered width matches the measurement exactly.
  - `def _size(text: str, size: int, room: float) -> int`: the largest `s` in `range(int(size), MIN_SIZE - 1, -1)` with `width(text, s) <= room`; `MIN_SIZE` if none.
  - `def fit(text: str, size: int, room: float) -> list[str]`: return `[text]` if `width(text, size) <= room`; return `[text]` if `width(text, _size(text, size, room)) <= room` (one row, shrunk but not below `MIN_SIZE`); else split on spaces into the first two rows whose words at `MIN_SIZE` both satisfy `width(row, MIN_SIZE) <= room`; else split at the word middle; else, for a single word, split the characters in half. Never returns more than two rows.
  - `def _escape(text: str) -> str`: escape `& < > " '` to `&amp; &lt; &gt; &quot; &#39;`.
  - `def _rows(rows: list[str], chosen: int, room: float, x: float, y: float, cls: str) -> str`: `line_h = chosen * 1.25`; emit `<rect class="{cls}-box" x y width="{room}" height="{line_h * len(rows)}" />`; for each row emit `<text class="{cls}" x="{x + room/2}" y="{by + chosen}" font-family="{FONT}" font-size="{chosen}" text-anchor="middle" textLength="{w}" lengthAdjust="spacingAndGlyphs" data-box="{bx},{by},{w},{chosen}">{_escape(row)}</text>` where `w = min(width(row, chosen), room)`, `bx = x + (room - w) / 2`, `by = y + i * line_h + (line_h - chosen) / 2`. All floats formatted with `:.1f`.
  - `def label(text: str, size: int, room: float, x: float = 0.0, y: float = 0.0) -> str`: `rows = fit(text, size, room)`; `chosen = _size(text, size, room)` when one row else `MIN_SIZE`; return `_rows(rows, chosen, room, x, y, "part-label")`.
  - `def plate(text: str, size: int, room: float, x: float = 0.0, y: float = 0.0) -> str`: `caption = phrases(text)`; use `caption[0]` if any, else `str(text)`; compute `rows`, `chosen` as in `label`; `line_h = chosen * 1.25`; emit a plate `<rect class="plate" x="{x-20}" y="{y-10}" width="{room+40}" height="{line_h*len(rows)+20}" rx="12" />` followed by `_rows(rows, chosen, room, x, y, "caption")`.
  - The `x`/`y` keyword arguments keep the spec's three-argument calls valid; they exist so the caller can place absolute boxes and the tests can read absolute `data-box` values.

**Definition of done:**
- [ ] `tests/explain/test_stage_text.py`, `test_phrases_splits_on_sentence_ends`: spec 11 (one phrase). `assert phrases("One. Two! Three?") == ["One.", "Two!", "Three?"]` and `assert phrases("") == []`.
- [ ] `tests/explain/test_stage_text.py`, `test_text_that_fits_one_row_keeps_one_row`: spec 12. `assert fit("short", 40, 500) == ["short"]`.
- [ ] `tests/explain/test_stage_text.py`, `test_text_that_fits_only_after_shrinking_stays_one_row`: spec 12. `room = stage.width("a somewhat long label", 20)`; `assert fit("a somewhat long label", 40, room) == ["a somewhat long label"]`; `assert MIN_SIZE <= _size(...) < 40`.
- [ ] `tests/explain/test_stage_text.py`, `test_text_too_wide_at_the_minimum_breaks_into_two_rows`: spec 13. With a 60-character text and `room = 120`, `assert len(fit(text, 40, 120)) == 2`; for every row `assert width(row, MIN_SIZE) <= 120`.
- [ ] `tests/explain/test_stage_text.py`, `test_every_label_text_box_stays_inside_its_label_box`: specs 7, 14. Parse `stage.label(LONGEST, 40, 120, x=100, y=50)` with `xml.etree.ElementTree.fromstring('<svg xmlns="http://www.w3.org/2000/svg">' + svg + '</svg>')`; take `rect[@class='part-label-box']` as `(x, y, w, h)`; for every `text[@class='part-label']`, unpack `data-box` and assert `x >= box_x - 1e-6`, `y >= box_y - 1e-6`, `x + w <= box_x + box_w + 1e-6`, `y + h <= box_y + box_h + 1e-6`. Use `LONGEST = "the longest label that the explain tests use, and it has to fit in two rows"`.
- [ ] `tests/explain/test_stage_text.py`, `test_two_rows_do_not_overlap`: spec 14. Two `text[@class='part-label']` elements with the same `part-label-box`; assert their `data-box` rectangles do not intersect (strict inequality on one axis).
- [ ] `tests/explain/test_stage_text.py`, `test_a_caption_is_one_phrase_inside_its_plate`: spec 11. Parse `stage.plate("First. Second.", 32, 900, x=90, y=620)`; assert `phrases(text.text) == [text.text]`; assert the `text[@class='caption']` `data-box` sits inside `rect[@class='caption-box']`, which sits inside `rect[@class='plate']`.
- [ ] Teardown: none needed; `stage.label` and `stage.plate` are pure string functions and the `repository` fixture is not used in this file.

**Verify:**
```bash
python -m pytest tests/explain/test_stage_text.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: The Stage draws one still
<!-- phase: 2 -->
<!-- targets: vdlc_explain/stage.py, tests/explain/test_stage.py -->
<!-- frozen: tests/explain/conftest.py, tests/explain/test_stage_text.py, tests/explain/test_files.py, tests/explain/test_lines.py, tests/explain/test_lines_command.py, tests/explain/test_lines_write.py, tests/explain/test_map.py, tests/explain/test_map_check.py, tests/explain/test_map_safety.py, tests/explain/test_mask_read.py, tests/explain/test_outline.py, tests/explain/test_page_command.py, tests/explain/test_page_pull_request.py, tests/explain/test_page_readme.py, tests/explain/test_scan.py, tests/conftest.py -->

**Goal:** `Stage(made, plan).svg(t)` draws the plan's part (looks, plain box fallback), a facing traveller whose pose changes between stills, the caption at the bottom, and a belt with at most three moving machines, and every text box sits inside its shape.

**Changes:**
- Extend `vdlc_explain/stage.py` (keep every Phase 1 public name unchanged) with:
  - Constants: `LABEL_SIZE = 44`, `CAPTION_SIZE = 32`, `PART_BOX = (80.0, 100.0, 1120.0, 440.0)`, `CAPTION_BOX = (90.0, 620.0, 1100.0, 80.0)`, `TRAVELLER_POS = (180.0, 240.0)`, `BELT_SPEED = 40.0`, `PART_LOOKS = ("notebook", "belt", "machines", "gate", "booth", "stamp", "stage", "rooms", "desk", "talk")`.
  - `_DECOR: dict[str, str]`: one short SVG snippet per non-belt look in `PART_LOOKS` (a path/circle/rect with `class="icon"`), positioned inside `PART_BOX`; the snippets differ per look. `_TRAVELLER_BODIES: dict[str, str]` keyed by the seven names `page, letter, coin, box, photo, message, table`; `_TRAVELLER_POSES: tuple[str, str, str]` of three arm/leg snippets.
  - `class Stage` with:
    - `def __init__(self, made: Any, plan: dict[str, Any]) -> None`: store `self.made = made`, `self.plan = plan`, `self.stills: list[dict[str, Any]] = list(plan.get("stills", []))`.
    - `def width(self, text: str, size: int) -> float` → `width(text, size)`; `def fit(self, text, size, room) -> list[str]` → `fit(...)`; `def label(self, text, size, room) -> str` → `label(...)`; `def plate(self, text, size, room) -> str` → `plate(...)` (delegating wrappers, so the spec's `Stage.width/fit/label/plate` exist).
    - `def moments(self, plan: dict[str, Any]) -> list[float]`: cumulative sum from `0.0` of `float(still.get("seconds", DEFAULT_SECONDS))`, one entry per `plan["stills"]`, in order.
    - `def _index(self, t: float) -> int`: the last index whose moment is `<= t`; `-1` when there are no stills.
    - `def _still(self, name: str) -> dict[str, Any]`: the still whose `"part"` (or `"name"`) equals `name`, else `{"part": name}`.
    - `def _look(self, name: str) -> str`: `str(still.get("look", ""))` from the plan (the map's look reaches the plan through `stills_plan` in Phase 3); no call to `claims` here.
    - `def _part(self, name: str, t: float) -> str`: build `look = self._look(name)`, `x, y, w, h = PART_BOX`; always emit `<rect class="part-box" x y width height />`; when `look in PART_LOOKS` and `look != "belt"` emit `<g class="icon">{_DECOR[look]}</g>`; when `look == "belt"` emit `self._belt(...)` instead; emit `label(still.get("label") or name, LABEL_SIZE, w - 80.0, x=x + 40.0, y=y + h - 150.0)`; wrap in `<g class="part" data-look="{escaped}" data-plain="{true|false}">` where `data-plain="true"` exactly when `look not in PART_LOOKS`.
    - `def _belt(self, still: dict[str, Any], t: float, x: float, y: float, w: float, h: float) -> str`: `stops = max(1, min(int(still.get("stops", 3)), 6))`, `gap = w / 4.0`, span `= w - 80.0`; draw the belt `<rect class="belt" x="{x+40}" y="{y+h-120}" width="{span}" height="40" />`; for each machine `m` compute `pos = (m * gap + float(t) * BELT_SPEED) % (2 * span)`; skip when `pos > span`; emit at most three `<rect class="machine" data-machine="{m}" data-x="{x+40+pos:.1f}" x="{x+40+pos:.1f}" y="{y+h-110}" width="60" height="30" />`; if all were skipped, emit one at `x + 40`. Return `<g class="icon">` + belt + machines + `</g>`.
    - `def part_drawn(self, name: str) -> str`: `return self._part(name, 0.0)`.
    - `def traveller(self, t: float) -> str`: `index = self._index(t)`; return `""` when `index < 0`; `kind = str(self.stills[index].get("traveller", "page"))`, fall back to `"page"` when not in `_TRAVELLER_BODIES`; `pose = index % 3`; emit `<g class="traveller" data-kind="{kind}" data-pose="{pose}">{body}<circle class="face" cx="{fx}" cy="{fy}" r="34" data-box="{fx-34},{fy-34},68,68" />{arms}</g>` with `fx, fy = TRAVELLER_POS`.
    - `def svg(self, t: float) -> str`: return `""` when there are no stills; else the active still's `<g class="still" data-part="{escaped}" data-look="{escaped}" data-traveller="{escaped}">{_part(name, t)}{traveller(t)}{plate(caption, CAPTION_SIZE, CAPTION_BOX[2], x=CAPTION_BOX[0], y=CAPTION_BOX[1])}</g>`.
  - All user text goes through `_escape`.

**Definition of done:**
- [ ] `tests/explain/test_stage.py`, `test_each_named_look_draws_an_icon`: spec 5, 6. A helper `still(part, look, label="", caption="", traveller="page", seconds=2.0, **extra)` builds `{"part", "look", "label", "caption", "traveller", "seconds"}`; a helper `plan(*stills)` returns `{"film": "everyone", "stills": [...]}`. For each of `notebook, machines, gate, booth, stamp, stage, rooms, desk, talk`, `svg(0.0)` of `Stage({}, plan(still("part-" + look, look)))` contains `g[@class='icon']` and `g[@class='part'][@data-look='{look}']`.
- [ ] `tests/explain/test_stage.py`, `test_an_unknown_look_is_a_plain_box`: spec 8. With `look="mystery"`, `g[@class='part']` has `data-plain="true"`, and there is no `g[@class='icon']`; `rect[@class='part-box']` and the label are still present.
- [ ] `tests/explain/test_stage.py`, `test_a_traveller_has_a_face_for_every_name`: spec 9. For each of `page, letter, coin, box, photo, message, table`, `svg(0.0)` has `g[@class='traveller'][@data-kind='{name}']` and a `circle[@class='face']` with a numeric `data-box`.
- [ ] `tests/explain/test_stage.py`, `test_the_traveller_changes_after_each_part`: spec 10. Two stills, `seconds=2.0`; `assert stage.traveller(0.0) != stage.traveller(2.0)`; also assert the two `data-pose` values differ.
- [ ] `tests/explain/test_stage.py`, `test_the_caption_is_at_the_bottom_and_clear_of_the_face`: spec 11. One still with `caption="A notebook."`; unpack the `text[@class='caption']` `data-box` and every `circle[@class='face']` `data-box`; assert `caption_y >= 600` and no rectangle intersection with any face.
- [ ] `tests/explain/test_stage.py`, `test_every_text_box_is_inside_its_shape_and_text_boxes_do_not_overlap`: specs 7, 14. Two stills, the first with `LONGEST`; parse `svg(0.0)`; assert each `text[@class='part-label']` `data-box` sits inside `rect[@class='part-label-box']` and that rect inside `rect[@class='part-box']`; assert the `text[@class='caption']` box sits inside `rect[@class='caption-box']` inside `rect[@class='plate']`; assert the label text boxes are pairwise disjoint and disjoint from the caption box.
- [ ] `tests/explain/test_stage.py`, `test_a_belt_shows_at_most_three_machines_and_moves`: spec 15. A belt still with `stops=6`, `seconds=2.0`; parse `svg(0.0)` and `svg(0.5)`; assert `len(root.findall(".//rect[@class='machine']")) <= 3` in both; collect `data-x` values and assert at least one differs between the two frames.
- [ ] `tests/explain/test_stage.py`, `test_two_and_six_stops`: spec 15. A belt with `stops=2` draws 2 machines at `t=0`; a belt with `stops=6` draws at most 3.
- [ ] `tests/explain/test_stage.py`, `test_one_part_and_no_machines`: spec 16, 20. A one-still non-belt plan: `moments` has length 1, `svg(0.0)` has one `g[@class='still']` and no `rect[@class='machine']`.
- [ ] `tests/explain/test_stage.py`, `test_moments_is_one_per_still_and_usable_as_t`: spec 16. Three stills with `seconds=2.0`: `assert stage.moments(p) == [0.0, 2.0, 4.0]`; `svg(m)` for each `m` reports the matching `data-part`.
- [ ] Teardown: none needed; `Stage({}, ...)` uses no map and no files; no threads or servers are started.

**Verify:**
```bash
python -m pytest tests/explain/test_stage.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: The `stills` command
<!-- phase: 3 -->
<!-- targets: vdlc_explain/stage.py, vdlc_explain/__main__.py, tests/explain/test_still_command.py -->
<!-- frozen: tests/explain/conftest.py, tests/explain/test_stage_text.py, tests/explain/test_stage.py, tests/explain/test_files.py, tests/explain/test_lines.py, tests/explain/test_lines_command.py, tests/explain/test_lines_write.py, tests/explain/test_map.py, tests/explain/test_map_check.py, tests/explain/test_map_safety.py, tests/explain/test_mask_read.py, tests/explain/test_outline.py, tests/explain/test_page_command.py, tests/explain/test_page_pull_request.py, tests/explain/test_page_readme.py, tests/explain/test_scan.py, tests/conftest.py -->

**Goal:** `python -m vdlc_explain stills [--out FOLDER]` writes one SVG per map claim to the given folder (or the explain work folder beside the mapped repository), exits 2 when the map or lines are missing, and never writes inside the mapped repository.

**Changes:**
- Add to `vdlc_explain/stage.py`:
  - `from pathlib import Path`, `from vdlc.report import Report`, `from vdlc_explain.map import Map, TRAVELLERS, claims, read_map, usable`, `from vdlc_explain.lines import Line, read_lines, written`, `from vdlc_explain.scan import ExplainInputError`.
  - `SVG_DOCUMENT = '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">{}</svg>'`.
  - `def stills_plan(made: Map, film: str, lines: list[Line], seconds: float = DEFAULT_SECONDS) -> dict[str, Any]`: iterate `claims(made)`; for the `i`-th `(name, entry, sentence)` append `{"part": str(name), "look": str(entry.get("look", "")), "label": str(name), "caption": (phrases(str(sentence)) or [str(name)])[0], "traveller": ("page" if "page" in TRAVELLERS else (sorted(TRAVELLERS)[0] if TRAVELLERS else "page")), "seconds": float(seconds)}`; return `{"film": film, "stills": stills}`.
  - `def _default_folder(root: Path) -> Path`: `root.resolve().parent / (root.resolve().name + "-explain-work")`.
  - `def _slug(name: str) -> str`: `re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "still"`.
  - `def _inside(path: Path, root: Path) -> bool`: `path.resolve().relative_to(root.resolve())` succeeds.
  - `def stills_repo(root: str | Path = ".", out: str | Path | None = None) -> tuple[Report, bool]`: `root = Path(root)`; `made = read_map(root)`; `why = usable(made)`; raise `ExplainInputError(why)` when `why`; `films = written(root)`; raise `ExplainInputError("no lines: write a film's lines first")` when empty; `film = films[0]`; `lines = read_lines(root, film)`; `plan = stills_plan(made, film, lines)`; `folder = Path(out) if out is not None else _default_folder(root)`; raise `ExplainInputError("the stills folder must be outside the mapped repository")` when `_inside(folder, root)`; `folder.mkdir(parents=True, exist_ok=True)`; build `stage = Stage(made, plan)`; create the report exactly as `vdlc_explain/lines.py:lines_repo` does (read that module; do not invent a constructor) and call `report.add(...)` per file; for each `(i, moment)` of `enumerate(stage.moments(plan))` write `folder / f"{i:02d}-{_slug(str(plan['stills'][i]['part']))}.svg"` with `SVG_DOCUMENT.format(stage.svg(moment))` as `utf-8`; `report.emit()`; return `(report, True)`.
- Change `vdlc_explain/__main__.py` (keep `build_parser`, `run`, `main` shapes):
  - In `build_parser`, next to the `lines` subparser add `stills = sub.add_parser("stills", help="write the guide's still drawings")` and `stills.add_argument("--out", default=None, metavar="FOLDER", help="where to write the stills")`.
  - In `run`, add a `stills` branch with the same shape as the existing `lines` branch: `return stills_repo(args.root, args.out)` (imported at the top of the module from `vdlc_explain.stage`).
  - Leave `main` unchanged; it already turns `ExplainInputError` into exit 2.

**Definition of done:**
- [ ] `tests/explain/test_still_command.py`, `test_stills_writes_one_svg_per_claim_and_touches_no_file`: specs 1, 5, 8. Copy the `root` and `made` fixtures from `tests/explain/test_lines.py` (that file is frozen; copying is allowed) into this module, then add a `mapped_repo` fixture that does `write_map(root, made(root))` and `write_lines(root, {"everyone": [say("narrator", "A notebook.")]})`. Snapshot every file under `mapped_repo` before calling `stills_repo(mapped_repo, tmp_path / "out")`; assert the result is `(_, True)`; assert `len(list((tmp_path / "out").glob("*.svg"))) == len(list(claims(read_map(mapped_repo))))`; assert every file under `mapped_repo` is byte-identical afterwards. For the first SVG, assert `data-look` equals the first claim's `look` (spec 8).
- [ ] `tests/explain/test_still_command.py`, `test_stills_without_out_writes_beside_the_repository`: specs 2, 4. `stills_repo(mapped_repo, None)`; `folder = mapped_repo.resolve().parent / (mapped_repo.resolve().name + "-explain-work")`; assert `folder.is_dir()` and contains at least one `*.svg`; assert `mapped_repo.resolve() not in folder.resolve().parents` and every file under `mapped_repo` is unchanged. This is the folder any later explain-work entry point reuses when it calls `stills_repo(root, None)`.
- [ ] `tests/explain/test_still_command.py`, `test_stills_without_a_map_raises_explain_input_error`: spec 3. `root = repository({})`; `with pytest.raises(ExplainInputError): stills_repo(root, None)`; `assert main(["--root", str(root), "stills", "--out", str(tmp_path / "out")]) == 2`.
- [ ] `tests/explain/test_still_command.py`, `test_stills_without_lines_raises_explain_input_error`: spec 3. `write_map(root, made(root))` only; `with pytest.raises(ExplainInputError): stills_repo(root, None)`; assert the folder is not created.
- [ ] `tests/explain/test_still_command.py`, `test_stills_refuses_a_folder_inside_the_repository`: specs 1, 4. `with pytest.raises(ExplainInputError): stills_repo(mapped_repo, mapped_repo / "stills")`; assert no `*.svg` was written under `mapped_repo`.
- [ ] `tests/explain/test_still_command.py`, `test_the_stills_command_writes_with_out`: spec 1. `assert main(["--root", str(mapped_repo), "stills", "--out", str(tmp_path / "out")]) == 0`; assert `(tmp_path / "out")` contains one `*.svg` per claim and each file parses with `xml.etree.ElementTree`.
- [ ] Teardown: none needed; `repository` and `tmp_path` fixtures clean up automatically; no threads, servers or sockets are started.

**Verify:**
```bash
python -m pytest tests/explain/test_still_command.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: The timeline and the explain workflow
<!-- phase: 4 -->
<!-- targets: vdlc_explain/timeline.py, .github/workflows/explain-tests.yml, tests/explain/test_timeline.py, tests/explain/test_workflow.py -->
<!-- frozen: tests/explain/conftest.py, tests/explain/test_stage_text.py, tests/explain/test_stage.py, tests/explain/test_still_command.py, tests/explain/test_files.py, tests/explain/test_lines.py, tests/explain/test_lines_command.py, tests/explain/test_lines_write.py, tests/explain/test_map.py, tests/explain/test_map_check.py, tests/explain/test_map_safety.py, tests/explain/test_mask_read.py, tests/explain/test_outline.py, tests/explain/test_page_command.py, tests/explain/test_page_pull_request.py, tests/explain/test_page_readme.py, tests/explain/test_scan.py, tests/conftest.py, .github/workflows/cartoon-tests.yml -->

**Goal:** `silent(lines)` and `timeline(map, film, lines, recorded)` place scenes, lines, captions and sounds in the documented order, and `explain-tests.yml` runs `tests/explain` with the cartoon's packages.

**Changes:**
- Create `vdlc_explain/timeline.py`:
  ```python
  from __future__ import annotations
  from typing import Any
  from vdlc_explain.lines import Line, scenes
  from vdlc_explain.map import Map
  from vdlc_explain.stage import DEFAULT_SECONDS, Stage, stills_plan

  GUESS = 0.32
  PAUSE = 0.35
  ```
  - `def silent(lines: list[Line]) -> dict[str, Any]`: return `{str(line["id"]): {"seconds": float(max(0.5, PAUSE + GUESS * len(str(line.get("text", "")).split())))} for line in lines}`. No file, network or secret access.
  - `def timeline(map: Map, film: str, lines: list[Line], recorded: dict[str, Any]) -> dict[str, Any]`:
    - `scene_list = scenes(map, film)` (map order is preserved by `scenes`).
    - `durations = {str(k): float(v.get("seconds", 0.5)) for k, v in recorded.items()}`.
    - Group `lines` by `str(line.get("scene", ""))`; a line whose scene is not a known scene name goes into the first scene (or into `""` when there are no scenes).
    - Walk `scene_list` in order: `start = t`; for each grouped line append `{"id": str(line.get("id", "")), "who": str(line.get("who", "")), "text": str(line.get("text", "")), "mood": str(line.get("mood", "")), "scene": name, "start": t, "end": t + durations.get(str(line["id"]), 0.5)}` and advance `t` by that duration; append `{"scene": name, "start": start, "end": t}` to the scenes; append `{"t": start, "sound": "whoosh" if name.startswith("gate") else "clunk"}` to the sounds.
    - `plan = stills_plan(map, film, lines)`; `stage = Stage(map, plan)`; `captions = [{"t": moment, "text": str(still.get("caption", ""))} for moment, still in zip(stage.moments(plan), plan["stills"])]`.
    - `captions.sort(key=lambda c: c["t"])`; `sounds.sort(key=lambda s: s["t"])`; return `{"scenes": out_scenes, "lines": out_lines, "captions": captions, "sounds": sounds}`.
- Create `.github/workflows/explain-tests.yml`, mirroring `.github/workflows/cartoon-tests.yml` exactly for the parts it names (same checkout pin `actions/checkout@11d5960a326750d5838078e36cf38b85af677262`, `persist-credentials: false`, `permissions: contents: read`, `timeout-minutes: 15`):
  ```yaml
  name: Explain tests
  on:
    pull_request:
    push:
      branches: [main, "feature/**"]
  permissions:
    contents: read
  jobs:
    tests:
      name: Explain tests
      runs-on: ubuntu-latest
      timeout-minutes: 15
      steps:
        - name: Get the repository
          uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0
          with:
            persist-credentials: false
        - name: Prepare the cartoon
          uses: ./.github/actions/cartoon-prepare
          with:
            engine: .
            tools: "true"
        - name: Run the tests
          run: |
            pip install -q pytest
            python -m pytest -q tests/explain
  ```
  Do not add the cartoon's "nothing is skipped" step: the explain tests that need a package use `skipif`.

**Definition of done:**
- [ ] `tests/explain/test_timeline.py`, `test_silent_guesses_a_positive_duration_for_every_line`: spec 17. Two `say(...)` lines; `recorded = silent(lines)`; assert `set(recorded) == {line["id"], ...}` and every `recorded[id]["seconds"] > 0`.
- [ ] `tests/explain/test_timeline.py`, `test_scenes_keep_map_order_and_every_line_has_start_and_end`: spec 18. Build `made` with the copied `root`/`made` fixtures (as in Phase 3), `lines = [say("narrator", "One."), say("narrator", "Two.")]` with `line["scene"]` set to the first two scene names returned by `scenes(made, "everyone")`; `out = timeline(made, "everyone", lines, silent(lines))`; assert `[s["scene"] for s in out["scenes"]] == [s["scene"] for s in scenes(made, "everyone")]`; assert each line has `start < end`; assert `[l["start"] for l in out["lines"]] == sorted(l["start"] for l in out["lines"])`.
- [ ] `tests/explain/test_timeline.py`, `test_captions_sit_at_the_still_moments`: spec 18. `plan = stills_plan(made, "everyone", lines)`; assert `[c["t"] for c in out["captions"]] == Stage(made, plan).moments(plan)`; assert every caption `phrases(text) == [text]`.
- [ ] `tests/explain/test_timeline.py`, `test_sounds_are_ordered_by_time`: spec 18. `assert [s["t"] for s in out["sounds"]] == sorted(s["t"] for s in out["sounds"])` and `all(s["sound"] for s in out["sounds"])`.
- [ ] `tests/explain/test_workflow.py`, `test_the_explain_workflow_runs_the_explain_tests`: spec 19. Read `.github/workflows/explain-tests.yml` and `yaml.safe_load` it; assert `"tests/explain" in " ".join(step.get("run", "") for step in data["jobs"]["tests"]["steps"])`; assert the `uses` list contains `./.github/actions/cartoon-prepare`.
- [ ] `tests/explain/test_workflow.py`, `test_package_dependent_tests_use_skipif`: spec 19. `text = "".join(p.read_text() for p in Path("tests/explain").glob("test_*.py"))`; `assert "skipif" in text`.
- [ ] `tests/explain/test_workflow.py`, `test_the_cartoon_packages_are_available_when_the_workflow_provides_them`: spec 19. At module top `try: from vdlc_cartoon.stage import FONT as CARTOON_FONT; HAVE_CARTOON = True` / `except Exception: CARTOON_FONT = ""; HAVE_CARTOON = False`; mark the test `@pytest.mark.skipif(not HAVE_CARTOON, reason="needs the cartoon's packages")` and `assert stage.FONT == CARTOON_FONT` (Phase 1 already imports the same `FONT` when the cartoon is available).
- [ ] Teardown: none needed; only files under `.github/` and `tests/explain/` are read; no threads, servers, sockets or model calls.

**Verify:**
```bash
python -m pytest tests/explain/test_timeline.py tests/explain/test_workflow.py -v
python -m pytest -q
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks

- **The `Map` shape is not in the facts.** Phases 3 and 4 build maps through the existing `root`/`made` fixtures copied from `tests/explain/test_lines.py` and write them with `write_map`; the package itself only uses `claims(made)` and `entry.get("look", "")`, which the spec names. If `mapped`/`made` need particular repository files, Phase 3's `test_stills_writes_one_svg_per_claim` fails at setup and points straight at the fixture.
- **The default stills folder is an assumption.** Phase 3 proves it is `<mapped-repo-parent>/<mapped-repo-name>-explain-work` and that it is outside the mapped repository; if the owner wants another name it is a one-line change in `_default_folder`.
- **`Report`'s constructor and `add` signature are not shown.** Phase 3 says "match `lines_repo`"; if they differ, the command test fails on import or on `report.add`, in the phase that owns it.
- **`__main__.py`'s subcommand attribute could differ from `args.command`.** The plan says "same shape as the existing `lines` branch"; Phase 3's `test_the_stills_command_writes_with_out` exercises `main(["--root", ...])` end to end, so a wrong attribute fails that test.
- **Font metric is an approximation.** `ADVANCE = 0.58` is enforced by `textLength` on every row, so the drawn width equals the measured width in any SVG renderer; Phase 1's containment tests use the same `width`. Phase 4's `skipif` test checks the cartoon's `FONT` is reused when available.
- **`vdlc_explain.map`/`lines` might import cartoon packages at module import.** Existing `tests/explain/test_map*.py` and `test_lines*.py` already import them in the base suite, so they are light; if not, phase 4's `python -m pytest -q` surfaces it, and the `skipif`-guarded test is the place to widen the guard.
- **The whole suite must still pass.** Phase 4's Verify ends with `python -m pytest -q`, which is exactly what the pipeline's final verification re-runs, so this is the check that catches a regression in any earlier phase.

## Open questions

- **`explain-work`**: no file or command of that name appears in the facts. Assumption (from the spec's open questions): the explain work entry point is out of this piece; `stills_repo(root, None)` writes to the explain work folder beside the mapped repository, and any later explain-work caller reuses that folder by calling `stills_repo(root, None)`. Phase 3 proves the folder and the "no tracked file changes" rule.
- **Plan shape**: `{"film": str, "stills": [{"part", "look", "label", "caption", "traveller", "seconds", "stops"}]}` is a planning shape; the facts do not show one. `stills_plan` produces it, `Stage` and `timeline` consume it.
- **`silent`/`timeline` return keys**: `{line_id: {"seconds": float}}` and `{"scenes", "lines", "captions", "sounds"}` with `start`/`end`/`t` in seconds are planning shapes, flagged by the spec itself as unshown.
- **`label`/`plate` extra `x`/`y` keyword arguments**: added with defaults so the spec's `label(text, size, room)` and `plate(text, size, room)` calls still work; there is no absolute placement possible otherwise.
- **`LOAD`/`TRAVELLERS` exact values**: not shown. `PART_LOOKS` uses the names the intent and spec list; `TRAVELLERS` is imported only for the default traveller in `stills_plan`, and the renderer falls back to `"page"` for any name outside the seven the spec lists.
- **Font family**: `FONT` is the cartoon's `vdlc_cartoon.stage.FONT` when that module imports, else `"sans-serif"`; the exact family string is not in the facts, and `textLength` makes the rendered width independent of it.
- **"No decisions" and "one part"**: read as a plan with no `belt` machines and a plan with a single still; Phase 2 covers both directly, without needing a map with or without decision claims.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/035-vdlc-explain-piece-5-the-drawings/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/035-vdlc-explain-piece-5-the-drawings`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

