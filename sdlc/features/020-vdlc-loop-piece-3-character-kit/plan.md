<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-loop.md#rules-for-every-piece,docs/vdlc-loop.md#facts-the-plan-must-not-guess,docs/vdlc-loop.md#done,docs/vdlc-loop.md#piece-3@4a13308 -->
## Approach
Add one small, dependency-light kit validator, then make the book compute the selected cast once, write it to the manifest and report, render only problem-free kits onto Cast pages after the title page, and finally document the shared kit path in the existing README section. The phases keep the book buildable throughout: validator first, manifest/report second, page rendering and numbering third, README fourth.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `vdlc/kit.py` defines `KIT_MAX_BYTES = 200_000`, the approved `ALLOWED_TAGS`, `kit_path(root, card_id)` and `svg_problems(path)` with the approved problem messages for size, entities, unreadable SVG, disallowed elements and links; it imports nothing from `vdlc/book.py`. | 1–10 | 1 |
| The book PDF, when at least one selected character/prop has a problem-free kit, has a Cast page after the title page with a 2 × 3 grid continuing past six, each kit scaled into its cell and labelled by the card’s front-matter `name` or its id; without such kits it has no Cast page. | 11–15 | 3 |
| Panel page numbers shift by the cast page count, `finish_page("cast")` is used, and the manifest’s `cast` list names each selected card and its `cards/kit/<id>.svg` path or `null`. | 17, 19, 20, 21 | 3 |
| The report shows `ok cast "<k> of <n> cards have a kit"` with missing ids when any lack kits, and `warn card <id> kit "<problem>"` for problematic kits, leaving those kits out of the page. | 16, 18 | 3 |
| The README has a **Character kit** paragraph in `## Quality control`, checked by `tests/test_readme.py`; `tests/test_kit.py` and the cast tests in `tests/test_book.py` cover the named behaviors. | 22–23 | 4 |
| The existing tests still pass. | 23 | 4 |

Phase 2 adds the manifest/report groundwork used by the Phase 3 rows.

## Phase 1: Kit validator

<!-- phase: 1 -->
<!-- targets: vdlc/kit.py, tests/test_kit.py, requirements.txt -->
<!-- frozen: tests/conftest.py, vdlc/book.py, tests/test_book.py, tests/test_readme.py, vdlc/vault.py, vdlc/report.py, vdlc/refs.py, tests/test_refs.py, tests/test_script.py, tests/test_workflow.py -->

**Goal:** `vdlc/kit.py` validates one SVG kit exactly as specified, and its tests prove every message, order, and no-exception case.

**Changes:**
- `requirements.txt`: if `svglib` is not already listed, add `svglib>=1.5`; keep the existing `reportlab` requirement.
- `vdlc/kit.py`: new module with exactly these public facts:
  - `from pathlib import Path`
  - `from xml.etree import ElementTree`
  - `from svglib.svglib import svg2rlg`
  - `KIT_MAX_BYTES: int = 200_000`
  - `ALLOWED_TAGS: set[str] = {"svg", "g", "rect", "circle", "ellipse", "line", "polyline", "polygon", "path"}`
  - `def kit_path(root: str | Path, card_id: str) -> Path:` returns `Path(root) / "cards" / "kit" / f"{card_id}.svg"`.
  - `def svg_problems(path: str | Path) -> list[str]:` returns a list of problem strings, ordered as size, entities, unreadable SVG, sorted disallowed elements, links, with no duplicates.
  - `svg_problems` semantics:
    - Missing/unreadable file: append `"not readable SVG"` and return without raising.
    - `stat().st_size > KIT_MAX_BYTES`: append `"larger than 200 KB"`.
    - Decoded text contains `"<!DOCTYPE"` or `"<!ENTITY"`: append `"entities are not allowed"`.
    - `ElementTree.fromstring` raises, root local name is not `"svg"`, `svg2rlg` raises/returns `None`, or the drawing’s `width`/`height` is falsy or `0`: append `"not readable SVG"`; do not raise.
    - Parseable root `svg`: collect local tag names with `tag.rsplit("}", 1)[-1]`; for each distinct tag outside `ALLOWED_TAGS`, append `f"element {tag} not allowed"`, sorted by tag name, once per tag.
    - Any attribute whose local name is `"href"` (including `{http://www.w3.org/1999/xlink}href`): append `"links are not allowed"` once.
    - Return `list(dict.fromkeys(problems))` to preserve first occurrence order.
  - `vdlc/kit.py` must not import or reference `vdlc.book`; keep it independent.
- `tests/test_kit.py`: new pytest module using `tmp_path` and `monkeypatch`; no network.

**Definition of done:**
- [ ] `tests/test_kit.py`, `test_constants`: assert `KIT_MAX_BYTES == 200_000` and `ALLOWED_TAGS == {"svg", "g", "rect", "circle", "ellipse", "line", "polyline", "polygon", "path"}`.
- [ ] `tests/test_kit.py`, `test_kit_path`: with `root = tmp_path` and `card_id = "dad-v2"`, assert `kit_path(root, "dad-v2") == tmp_path / "cards/kit/dad-v2.svg"`.
- [ ] `tests/test_kit.py`, `test_size_boundary_and_over_limit`: write an SVG padded to exactly `200_000` bytes and assert `"larger than 200 KB" not in svg_problems(path)`; write `200_001` bytes and assert it is present.
- [ ] `tests/test_kit.py`, `test_entities`: write SVG text containing `<!DOCTYPE` or `<!ENTITY` in a comment and assert `"entities are not allowed"` is present.
- [ ] `tests/test_kit.py`, `test_unreadable_cases`: parametrize missing path, malformed XML, non-`svg` root, `monkeypatch.setattr("vdlc.kit.svg2rlg", lambda path: None)`, and a fake drawing with `width=0` or `height=0`; each call returns a list containing `"not readable SVG"` and raises nothing.
- [ ] `tests/test_kit.py`, `test_disallowed_elements_sorted_once`: monkeypatch `vdlc.kit.svg2rlg` to return `types.SimpleNamespace(width=10, height=10)`, write `<svg><foo/><bar/><foo/></svg>`, and assert the element messages are exactly `["element bar not allowed", "element foo not allowed"]`.
- [ ] `tests/test_kit.py`, `test_links`: write `<svg><rect href="x"/></svg>` and `<svg xmlns:xlink="..."><rect xlink:href="x"/></svg>`; assert `"links are not allowed"` is present once.
- [ ] `tests/test_kit.py`, `test_problem_order_no_duplicates`: monkeypatch `vdlc.kit.svg2rlg` to a valid fake drawing, write a >200 KB SVG containing an XML comment with `<!ENTITY`, `<foo/>`, and `<rect href="x"/>`; assert the list equals `["larger than 200 KB", "entities are not allowed", "element foo not allowed", "links are not allowed"]`.
- [ ] `tests/test_kit.py`, `test_does_not_import_book`: `inspect.getsource(vdlc.kit)` contains no `vdlc.book` import or reference.
- [ ] No existing test files are changed in this phase.

**Verify:**
```bash
python -m pytest tests/test_kit.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Cast manifest and report rows

<!-- phase: 2 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: vdlc/kit.py, tests/test_kit.py, tests/conftest.py, tests/test_readme.py, README.md, requirements.txt, vdlc/refs.py, tests/test_refs.py, vdlc/vault.py, vdlc/report.py, tests/test_script.py, tests/test_workflow.py -->

**Goal:** `book_film` writes the selected cast to `manifest["cast"]` and emits the exact `ok cast` and per-problem `warn card <id> kit` rows, without yet drawing Cast pages.

**Changes:**
- `vdlc/book.py`: add imports `from vdlc.kit import kit_path, svg_problems` and `from vdlc.refs import selected_ids`.
- `vdlc/book.py`: add these internal helpers with exact signatures:
  - `def _cast_entries(film_path: str | Path, script: dict) -> list[dict]:`
    - `root = Path(film_path).parent.parent`
    - `character_ids, prop_ids = selected_ids(script)`
    - iterate `character_ids + prop_ids`, and build `{"card": card_id, "kit": f"cards/kit/{card_id}.svg" if kit_path(root, card_id).exists() else None}`.
    - Return entries in that order.
  - `def _cast_rows(report, cast: list[dict], root: Path) -> None:`
    - `n = len(cast)`
    - `have_kit = [entry for entry in cast if entry["kit"] is not None]`
    - `missing = [entry["card"] for entry in cast if entry["kit"] is None]`
    - `detail = f"{len(have_kit)} of {n} cards have a kit"`; if `missing`, append `"; missing: " + ", ".join(missing)`.
    - `report.add("ok", "cast", detail)` always, including `0 of 0 cards have a kit`.
    - For each entry with `entry["kit"]` not `None`, loop `for problem in svg_problems(root / entry["kit"]):` and call `report.add("warn", f"card {entry['card']} kit", problem)`.
- `vdlc/book.py`: in `book_film`, use the existing in-memory `script` object already loaded for panels. After the base manifest is built and before `_write_pdf`, add:
  - `root = Path(film_path).parent.parent`
  - `cast = _cast_entries(film_path, script)`
  - `manifest["cast"] = cast`
  - `_cast_rows(report, cast, root)`
- Do not draw Cast pages in this phase. `_write_pdf` may ignore `manifest["cast"]` until Phase 3.

**Definition of done:**
- [ ] `tests/test_book.py`, `test_cast_manifest_lists_selected_cards`: use `_film(vault)` and `_valid_book(film)`, monkeypatch `vdlc.book.selected_ids` to return `(["dad-v2"], ["bag-chevron"])`, run `book_film`, and assert `_manifest(film)["cast"] == [{"card": "dad-v2", "kit": None}, {"card": "bag-chevron", "kit": None}]`.
- [ ] `tests/test_book.py`, `test_cast_manifest_uses_kit_path_when_file_exists`: create `cards/kit/dad-v2.svg` with a valid SVG string, monkeypatch `vdlc.book.selected_ids` to return `(["dad-v2"], [])`, run `book_film`, and assert the entry is `{"card": "dad-v2", "kit": "cards/kit/dad-v2.svg"}`.
- [ ] `tests/test_book.py`, `test_cast_report_missing_and_bad_kits`: select `["dad-v2", "bag-chevron"]`, write a bad `cards/kit/dad-v2.svg` containing `<foo/>`, leave `bag-chevron` missing, run `book_film`, then assert:
  - `_rows(report, "cast")[0].status == "ok"`
  - `_rows(report, "cast")[0].detail == "1 of 2 cards have a kit; missing: bag-chevron"`
  - `[row.detail for row in _rows(report, "card dad-v2 kit")] == ["element foo not allowed"]`
- [ ] `tests/test_book.py`, `test_cast_report_zero_selected_cards`: monkeypatch `vdlc.book.selected_ids` to return `([], [])`, run `book_film`, and assert `_rows(report, "cast")[0].detail == "0 of 0 cards have a kit"`.
- [ ] If the existing `test_manifest_shape_and_repo_relative_paths` asserts an exact manifest key set, add `cast` to that expected set; otherwise do not change that test.

**Verify:**
```bash
python -m pytest tests/test_book.py -v -k 'cast_manifest or cast_report'
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Cast pages, page shift, and layout warning

<!-- phase: 3 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: vdlc/kit.py, tests/test_kit.py, tests/conftest.py, tests/test_readme.py, README.md, requirements.txt, vdlc/refs.py, tests/test_refs.py, vdlc/vault.py, vdlc/report.py, tests/test_script.py, tests/test_workflow.py -->

**Goal:** The book renders problem-free kits onto 2 × 3 Cast pages after the title page, shifts panel page numbers, calls `finish_page("cast")`, and maps a cast-page layout problem to `cast page layout`.

**Changes:**
- `vdlc/book.py`: add imports `from math import ceil`, `from reportlab.graphics import renderPDF`, `from reportlab.lib.pagesizes import A5`, and `from svglib.svglib import svg2rlg`.
- `vdlc/book.py`: add helper `def _cast_label(film, card_id: str) -> str:`:
  - `card = film.cards.get(card_id)`.
  - If `card is None`, return `card_id`.
  - `meta, _body = _read_front_matter(card.path)`; `name = str(meta.get("name", "")).strip()`.
  - Return `name or card_id`.
- `vdlc/book.py`: add helper `def _problem_free_cast(manifest: dict, root: Path) -> list[dict]:`
  - `cast = manifest.get("cast") or []`
  - Return entries where `entry.get("kit")` is not `None` and `svg_problems(root / entry["kit"]) == []`.
- `vdlc/book.py`: add helper `def _draw_cast_page(c, film, entries: list[dict], root: Path) -> None:`:
  - `width, height = A5`
  - Use margin `36`, heading `"Cast"` with `c.setFont("Helvetica-Bold", 18)` at `(36, height - 56)`.
  - Grid is 2 columns × 3 rows. Cell width is `(width - 72) / 2`; cell height is `(height - 100) / 3`.
  - For each entry index, `col = index % 2`, `row = index // 2`.
  - `drawing = svg2rlg(str(root / entry["kit"]))`; skip if `None`.
  - Scale with `scale = min((cell_width - 8) / drawing.width, (cell_height - 24) / drawing.height)`; call `drawing.scale(scale, scale)` and multiply `drawing.width` and `drawing.height` by `scale`.
  - Draw with `renderPDF.draw(drawing, c, x + (cell_width - drawing.width) / 2, y + 20 + (cell_height - 24 - drawing.height) / 2)`.
  - Draw label with `c.setFont("Helvetica", 9)` and `c.drawCentredString(x + cell_width / 2, y + 4, _cast_label(film, entry["card"]))`.
- `vdlc/book.py`: in `_write_pdf`, after the title page is finished and before panel pages:
  - `film = load_film(film_path)`; `root = Path(film_path).parent.parent`.
  - `problem_free = _problem_free_cast(manifest, root)`.
  - `cast_page_count = ceil(len(problem_free) / 6) if problem_free else 0`.
  - For each chunk of six problem-free entries, call `_draw_cast_page(c, film, chunk, root)` and then `finish_page("cast")`.
- `vdlc/book.py`: in the existing panel page-entry construction, add `cast_page_count` to the panel page number (`number = 2 + cast_page_count + panel_index`); leave the title page entry unchanged.
- `vdlc/book.py`: in `book_film`’s existing label-to-report-item mapping, use:
  - `"title"` → `"title page layout"`
  - `"cast"` → `"cast page layout"`
  - anything else → `f"panel {label} layout"`

**Definition of done:**
- [ ] `tests/test_book.py`, `test_cast_page_after_title_page`: monkeypatch `vdlc.book.selected_ids` to `(["dad-v2"], [])`, write a valid `cards/kit/dad-v2.svg`, run `_valid_book(film)` and `book_film`, read `_pdf(film)` with the existing PDF-reader import, assert four pages (title, Cast, p1, p2), page 2 text contains `"Cast"`, and the Cast page text contains the card `name` or `dad-v2`.
- [ ] `tests/test_book.py`, `test_cast_page_absent_without_kits`: select `(["dad-v2"], [])` with no kit file, build the same book, assert three pages and no `"Cast"` text.
- [ ] `tests/test_book.py`, `test_cast_page_filters_bad_kits`: select two cards, write one valid kit and one bad kit (`<foo/>`), build the book, assert the valid label is on the Cast page, the bad card label/id is not, and `_rows(report, "card <bad-id> kit")` contains the `element foo not allowed` warning.
- [ ] `tests/test_book.py`, `test_cast_pages_shift_panel_page_numbers`: build once without a kit, read `_manifest(film)["pages"]`; then create a valid kit and rebuild; compare the existing page-entry `number` fields and assert each panel page number increased by exactly `1`, while the title page entry, if present, is unchanged. Use the existing page-entry key that identifies a panel; do not add a new manifest key.
- [ ] `tests/test_book.py`, `test_cast_pages_use_finish_page_label`: monkeypatch `vdlc.book.finish_page` to record labels (preserve its existing signature and call the original); build a book with one valid kit; assert `"cast"` is in the recorded labels.
- [ ] `tests/test_book.py`, `test_cast_page_layout_warning_uses_cast_item`: monkeypatch `vdlc.book._write_pdf` to return `(b"%PDF-1.4", ["cast"])`, run `book_film`, and assert a report row with item `"cast page layout"` exists and no row with item `"panel cast layout"` exists.

**Verify:**
```bash
python -m pytest tests/test_book.py -v -k 'cast_page'
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: README Character kit paragraph

<!-- phase: 4 -->
<!-- targets: README.md, tests/test_readme.py -->
<!-- frozen: vdlc/kit.py, vdlc/book.py, tests/test_kit.py, tests/test_book.py, tests/conftest.py, requirements.txt, vdlc/refs.py, tests/test_refs.py, vdlc/vault.py, vdlc/report.py, tests/test_script.py, tests/test_workflow.py -->

**Goal:** The existing `## Quality control` section documents the shared kit path and Cast page, and `tests/test_readme.py` checks the exact key phrases.

**Changes:**
- `README.md`: under the existing `## Quality control` heading, add exactly one paragraph beginning with bold `**Character kit**`; do not add a new `##` heading. The paragraph must name the shared path `cards/kit/<card-id>.svg` and the `Cast page`. Suggested text:
  “**Character kit**: each selected character or prop can have one shared SVG at `cards/kit/<card-id>.svg`. The engine validates the kit in `vdlc/kit.py`; problem-free kits appear on a Cast page after the title page, while bad kits are warned about and left off the page.”
- `tests/test_readme.py`: add `def test_quality_control_mentions_character_kit():`
  - `section = _section("Quality control")`
  - `assert "**Character kit**" in section`
  - `assert "cards/kit/<card-id>.svg" in section`
  - `assert "Cast page" in section`

**Definition of done:**
- [ ] `tests/test_readme.py`, `test_quality_control_mentions_character_kit`: the test above passes against the updated `README.md`.
- [ ] The existing `test_readme.py` tests still pass.

**Verify:**
```bash
python -m pytest tests/test_readme.py -v -k character_kit
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- `svglib`/`renderPDF` may not be present or may render differently; Phase 1’s `requirements.txt` change and Phase 3’s Cast-page PDF test catch missing/broken dependency or scaling.
- `svg2rlg` can return a drawing with zero `width`/`height`; Phase 1’s unreadable-case test and Phase 3’s valid-kit fixture catch accidental “not readable” results.
- Adding `cast` may break an exact manifest-shape assertion; Phase 2 explicitly updates that expected key set only if the existing test asserts exact keys.
- Page-number shift depends on the existing manifest page-entry shape; Phase 3’s `test_cast_pages_shift_panel_page_numbers` catches off-by-one or title-page changes.
- Script selection shape is not re-guessed: Phase 2 and 3 tests monkeypatch `vdlc.book.selected_ids`, so cast integration is tested without inventing a new script schema.
- `finish_page` may be a local closure; if it is not module-level, Phase 3’s monkeypatch test must use the existing recorder or lift it to the existing module-level helper named by the spec without changing its signature.

## Open questions
None. The plan follows the spec’s stated assumptions: `kit_path` returns `pathlib.Path`, `svg_problems` takes `str | Path`, a missing kit returns `["not readable SVG"]`, a problematic but existing kit keeps its path in `manifest["cast"]`, zero selected cards emit `0 of 0 cards have a kit` without a `missing` suffix, and one warning row is emitted per problem string.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/020-vdlc-loop-piece-3-character-kit/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/020-vdlc-loop-piece-3-character-kit`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

