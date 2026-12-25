<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-2@c775993 -->
## Approach
Add `vdlc_cartoon/` in four reviewable gates: first read the finished book and prove the missing-book/missing-drawing exits, then extract people and marked layers from SVGs with redraw/count proofs, then name people and write or preserve `cartoon/cast.json`, and finally prove the three-book integration, offline behaviour, and that `vdlc` never imports `vdlc_cartoon`. The package uses the existing `vdlc.book`, `vdlc.report.Report` and `vdlc` data shapes; it adds no dependencies and changes no existing `vdlc` or workflow files.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `python -m vdlc_cartoon cast films/<film>` reads a finished book and writes `cartoon/cast.json` under `films/<film>/cartoon/` with `people`, `voices`, and each panel's names. | 1, 2, 18 | Phase 3 |
| The book is available as panels with their words and drawings; if the book or drawings are missing, the command exits 2 and says to finish the book first. | 3, 4, 5 | Phase 1 |
| Each drawing yields its people with place, colours, arms and mouth, and the rest as `background`, `front` and named `props`; redrawing those parts produces the same shapes and colours, and tests cover the three books' expected counts (65 people in 36 of 44 drawings; the eight listed close-ups and landscapes have none) without network, keys, voice model or browser. | 6, 7, 8, 9, 16 | Phase 2 |
| Speakers join their card (`Sister, possessed` becomes `sister`), people are named by shirt colour matched to the kit or the panel's card list, and anything unnameable becomes `extra-1` with a `warn` row and no movement. | 10, 11, 12, 13, 14 | Phase 3 |
| An existing `cartoon/cast.json` is kept, so a person's or Claude's corrections survive a rerun. | 15 | Phase 3 |
| The existing tests still pass. | 17, 19 | Phase 4 / final verification |

## Phase 1: Read the finished book
<!-- phase: 1 -->
<!-- targets: vdlc_cartoon/__init__.py, vdlc_cartoon/__main__.py, vdlc_cartoon/book.py, vdlc_cartoon/cast.py, tests/cartoon/test_book.py -->
<!-- frozen: vdlc/**, tests/*.py, tests/fixtures/**, docs/**, requirements.txt, templates/vdlc-book.yml, .github/workflows/vdlc-github-book.yml -->

**Goal:** `read_book(film_path)` returns the approved panel shape, and the CLI exits 2 with “finish the book first” when either `book/script.json` or a panel drawing is missing.

**Changes:**
- `vdlc_cartoon/__init__.py`: create the package with a one-line docstring; no exports required.
- `vdlc_cartoon/book.py`: add:
  - `class CartoonInputError(ValueError): ...`
  - `def read_book(film_path: Path) -> dict[str, Any]: ...`
  - `read_book` imports and calls `vdlc.book._read_script(film_path)` and `vdlc.book._illustration_target(film_path, panel_id)`.
  - Wrap `_read_script` failures (`OSError`, `ValueError`, `KeyError`, `json.JSONDecodeError`) as `CartoonInputError("finish the book first: book/script.json is missing or unreadable")`.
  - For every `scene in script["scenes"]` and `panel in scene["panels"]`, call `_illustration_target(film_path, panel["id"])`; if the target is `None`, missing, or unreadable, raise `CartoonInputError(f"finish the book first: missing drawing for panel {panel_id}")`.
  - Return `{"film": script.get("film", film_path.name), "title": script.get("title", ""), "logline": script.get("logline", ""), "panels": panels}`.
  - Each panel is `{"id": panel["id"], "scene": scene.get("title", ""), "narration": panel.get("narration", ""), "lines": [{"speaker": d.get("speaker", ""), "text": d.get("gloss", "")} for d in panel.get("dialogue", [])], "cards": panel.get("characters", []), "props": panel.get("props", []), "drawing": <SVG text>}`.
- `vdlc_cartoon/cast.py`: add the Phase 1 stub:
  - `def cast_film(film_path: Path, root: Path | None = None) -> tuple[Report, bool]:`
  - It imports `Report` from `vdlc.report`, calls `read_book(film_path)` to trigger the missing-input proofs, then raises `NotImplementedError("cast is implemented in Phase 3")` for a valid book. `CartoonInputError` is not caught here.
- `vdlc_cartoon/__main__.py`: add `def main(argv: list[str] | None = None) -> int:` using `argparse` with subcommand `cast` and positional `film_path: Path`. It calls `cast_film(args.film_path)`, returns `0` when the returned `ok` is `True`, `1` otherwise, catches `CartoonInputError` and prints `Finish the book first: {exc}` to stderr returning `2`, and catches other exceptions printing `Error: {exc}` to stderr returning `1`. End with `if __name__ == "__main__": raise SystemExit(main())`.

**Definition of done:**
- [ ] `tests/cartoon/test_book.py`, test `test_read_book_returns_approved_panel_shape`: write `tmp_path/"films"/"001-test"/book/script.json` with one scene/panel and `book/illustrations/p1.svg` containing `<svg viewBox="0 0 800 600"><rect x="0" y="0" width="10" height="10" fill="#fff"/></svg>`; assert `read_book(film_path)` has keys `film,title,logline,panels`, the panel has exactly `id,scene,narration,lines,cards,props,drawing`, each line has exactly `speaker,text`, and `drawing` equals the SVG file text.
- [ ] `tests/cartoon/test_book.py`, test `test_missing_script_raises_and_says_finish`: create a film directory without `book/script.json`; assert `pytest.raises(CartoonInputError, match="finish the book first")`.
- [ ] `tests/cartoon/test_book.py`, test `test_missing_drawing_raises_and_says_finish`: write a script with one panel but no SVG; assert `pytest.raises(CartoonInputError, match="finish the book first")`.
- [ ] `tests/cartoon/test_book.py`, test `test_cli_missing_book_exits_2_without_cast`: call `main(["cast", str(film)])`; assert return code `2`, captured stderr contains `finish the book first`, and `(film/"cartoon"/"cast.json").exists()` is `False`.
- [ ] `tests/cartoon/test_book.py`, test `test_cli_missing_drawing_exits_2_without_cast`: same as above with a script but no drawing; assert no `cast.json` was written.

**Verify:**
```bash
python -m pytest tests/cartoon/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Recover people and parts
<!-- phase: 2 -->
<!-- targets: vdlc_cartoon/figures.py, tests/cartoon/test_figures.py, tests/cartoon/studio/** -->
<!-- frozen: vdlc/**, tests/*.py, tests/fixtures/**, tests/cartoon/test_book.py, vdlc_cartoon/__main__.py, vdlc_cartoon/book.py, vdlc_cartoon/cast.py, docs/**, requirements.txt, templates/vdlc-book.yml, .github/workflows/vdlc-github-book.yml -->

**Goal:** `figures(svg)` returns the approved people, props and marked drawing, `plain(drawing)` restores the same shapes and colours, and the synthetic three-book fixtures yield 65 people in 36 of 44 drawings with the eight named zero-person panels.

**Changes:**
- `vdlc_cartoon/figures.py`: add:
  - `class DrawingError(ValueError): ...`
  - `def figures(svg: str) -> dict[str, Any]: ...`
  - `def plain(drawing: str) -> str: ...`
  - Private helpers: `_local(tag)`, `_attr_float(element, name, default=0.0)`, `_is_start(d, prefix)`, `_shape_signature(element)`, `_colour_of(element)`.
  - Reject `<!DOCTYPE` before parsing with `DrawingError("document type is not supported")`.
  - Parse with `xml.etree.ElementTree.fromstring`; allow only local tags `svg, g, rect, circle, ellipse, line, polyline, polygon, path`; any other element raises `DrawingError(f"unsupported shape: {tag}")`.
  - Detect a person group as a `<g>` directly containing a `circle` with `cx≈0, cy≈-188, r≈24` and a `path` whose `d` starts with `M-30 -160`. Do not descend into a detected person group when looking for nested people.
  - Person dict exactly `{"person": int, "label": str, "transform": str, "shirt": str|None, "skin": str|None, "hair": str|None, "arms": {"left": {"elbow": str, "hand": {"cx": float, "cy": float, "r": float, "fill": str|None}}, "right": {...}}, "mouth": str|None, "eyes": [{"cx": float, "cy": float, "r": float, "fill": str|None}, ...]}`. `label` is the text after `id="who:"` or `""`. `transform` is the parent transforms plus this group’s transform joined by spaces.
  - Find the shirt path by `d.startswith("M-30 -160")`; skin from the head circle fill; hair from the first non-shirt, non-arm, non-mouth path/circle with a fill; mouth from a path whose `d` contains `-175` near the head; eyes from circles with `cy≈-190` and `r <= 4`; arms from paths starting `M-28 -152` and `M28 -152` plus the nearest hand circle with `r≈5`.
  - Collect top-level groups that are not people as props: `{"prop": int, "label": str, "transform": str, "colours": [str, ...]}`. `label` is the text after `id="prop:"` or `""`; `colours` is the ordered unique non-`none` fill/stroke colours in that group.
  - Return `{"people": people, "props": props, "drawing": marked_svg}`.
  - Mark the returned drawing by adding: `data-layer="people"` and `data-person="<n>"` on each person group; `data-part="head"|"hair"|"eye"|"mouth"|"face"|"shirt"|"arm-left"|"arm-right"|"hand-left"|"hand-right"` on the matching child elements; `data-layer="front"` and `data-prop="<n>"` on prop groups; `data-layer="background"` on root children before the first person and `data-layer="front"` on root children after the last person.
  - `plain(drawing)` parses the drawing, removes every attribute whose local name is exactly `data-person`, `data-prop`, `data-part` or `data-layer`, and returns an SVG string serialized with `xml.etree.ElementTree.tostring(root, encoding="unicode")` after `xml.etree.ElementTree.register_namespace("", "http://www.w3.org/2000/svg")`.
- `tests/cartoon/studio/make_books.py`: add `def write_studio(root: Path) -> Path:` and `def person_svg(index: int, shirt: str, skin: str = "#f2c9a0", hair: str = "#222222", label: str | None = None, x: float = 0.0, y: float = 0.0) -> str:`. `person_svg` must emit the approved template: head `<circle cx="0" cy="-188" r="24">`, shirt path starting `M-30 -160`, eye circles at `cy="-190"`, mouth path near `y=-175`, two arm paths starting `M-28 -152` / `M28 -152`, and two hand circles with `r="5"`. `write_studio(root)` writes `root/cards/characters/{walter,dad,sister,creature}.md` with YAML front matter `name: ...`, `root/cards/kit/{walter,dad,sister,creature}.svg` containing one `person_svg(...)`, `root/cards/props/bag.md`, and three films `001-walter-dad`, `002-moon-bear`, `003-field-snail`. Each film gets `book/script.json` with the facts’ fields and `book/illustrations/<id>.svg`. Write exactly 44 drawings: the eight zero-person drawings are `001 2A-p3`, `001 2B-p2`, `002 1-p4`, `002 2-p3`, `002 3-p2`, `003 2-p2`, `003 2-p3`, `003 3-p3`; the 36 remaining drawings receive people, with the first 29 in panel order receiving two people and the last seven receiving one person, summing to 65. Put a background `<rect>` before the people in every drawn panel and a front `<path>` after them.
- `tests/cartoon/test_figures.py`: tests listed below. Import `write_studio` and `person_svg` from `tests.cartoon.studio.make_books`.

**Definition of done:**
- [ ] `tests/cartoon/test_figures.py`, test `test_figures_returns_approved_people_and_drawing`: build an SVG with one background rect, one `person_svg(... label="sister")`, one prop group `<g id="prop:bag" transform="translate(10 20)"><rect fill="#8b4513" .../></g>`, and one front path; call `figures(svg)`; assert keys exactly `people,props,drawing`; person keys exactly `person,label,transform,shirt,skin,hair,arms,mouth,eyes`; `label == "sister"`; `transform` contains `translate`; `arms["left"]["elbow"]` and `arms["right"]["elbow"]` are non-empty strings; both hands have numeric `cx,cy,r`; `mouth` is non-empty; `eyes` has two entries; prop keys are exactly `prop,label,transform,colours`; `drawing` contains `data-layer="background"`, `data-layer="people"`, `data-layer="front"`, `data-person="1"`, `data-prop="1"`, `data-part="head"`, `data-part="shirt"`, `data-part="mouth"`, `data-part="arm-left"`, `data-part="arm-right"`, `data-part="hand-left"` and `data-part="hand-right"`.
- [ ] `tests/cartoon/test_figures.py`, test `test_plain_removes_marks_and_preserves_shape_signatures`: parse the original SVG and `plain(figures(svg)["drawing"])` with `xml.etree.ElementTree`; compare a sorted multiset signature of `(local tag, geometry attrs, fill, stroke, transform, id)` for every element; assert equal; assert no serialized `data-person`, `data-prop`, `data-part` or `data-layer` remains; assert `plain(plain(drawing)) == plain(drawing)`.
- [ ] `tests/cartoon/test_figures.py`, test `test_redraw_layers_reproduces_every_shape_and_colour`: from `figures(svg)["drawing"]`, select root children with `data-layer="background"`, `data-layer="people"` and `data-layer="front"`, strip their data attributes, and compare the union of their shape signatures with the original SVG signature multiset; assert all three layers exist and the multisets match.
- [ ] `tests/cartoon/test_figures.py`, test `test_three_books_counts_and_zero_person_panels`: call `root = write_studio(tmp_path / "studio")`; for all `root/films/*/book/illustrations/*.svg`, call `figures`; assert total people count is `65`, drawings with at least one person is `36`, total drawings is `44`, and the eight listed panel ids each yield zero people; for every person assert `mouth` is non-empty, `arms["left"]["elbow"]` and `arms["right"]["elbow"]` are non-empty, and both `hand` dicts have `r`.
- [ ] `tests/cartoon/test_figures.py`, test `test_drawing_error_for_disallowed_shape_and_doctype`: assert `pytest.raises(DrawingError)` for `<svg><text>no</text></svg>` and for `<!DOCTYPE svg><svg></svg>`.

**Verify:**
```bash
python -m pytest tests/cartoon/test_figures.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Name people and write cast
<!-- phase: 3 -->
<!-- targets: vdlc_cartoon/cast.py, vdlc_cartoon/__main__.py, tests/cartoon/test_cast.py -->
<!-- frozen: vdlc/**, tests/*.py, tests/fixtures/**, tests/cartoon/test_book.py, tests/cartoon/test_figures.py, tests/cartoon/studio/**, vdlc_cartoon/book.py, vdlc_cartoon/figures.py, docs/**, requirements.txt, templates/vdlc-book.yml, .github/workflows/vdlc-github-book.yml -->

**Goal:** `cast_film` writes the approved `cast.json` shape, names speakers and shirt matches, leaves unnameable people as still `extra-N` with `warn` rows, and keeps an existing `cast.json` unchanged.

**Changes:**
- `vdlc_cartoon/cast.py`: replace the stub with:
  - `def slug(text: str) -> str:` lowercase, split at the first `,`, `(` or `)` or the words `beside`, `with`/`and`, strip a leading `the|a|an`, replace non-alphanumerics with `-`, collapse and strip `-`. `slug("Sister, possessed") == "sister"`.
  - `def read_cast(film_path: Path) -> dict[str, Any] | None:` return `None` when `film_path/"cartoon"/"cast.json"` is absent, otherwise parse UTF-8 JSON; raise `CartoonInputError` on unreadable/invalid JSON.
  - `def build(book: dict[str, Any], root: Path) -> tuple[dict[str, Any], list[tuple[str, str, str]]]:` returns `(cast_json, warnings)`.
  - Private helpers: `_character_slugs(root) -> list[str]` from `root/"cards"/"characters"/*.md`; `_card_name(root, kind, slug) -> str` reading YAML front matter with `yaml.safe_load` and falling back to `slug`; `_kit_colours(root) -> dict[str, str]` by calling `figures` on `root/"cards"/"kit"/<card>.svg` and taking the first person’s `shirt`; `_prop_slugs(root) -> set[str]` from `root/"cards"/"props"/*.md`.
  - `build` iterates panels in book order. For each panel, call `figures(panel["drawing"])`; for each person in `fig["people"]` order collect candidates:
    1. label: `slug(person["label"])` if non-empty;
    2. unique shirt colour: if exactly one character kit has `person["shirt"]`, add that card slug;
    3. single panel card: if `len(panel["cards"]) == 1` and `len(fig["people"]) == 1`, add `slug(panel["cards"][0])`;
    4. speaker fallback: after the first pass, if exactly one person remains unnamed and a dialogue speaker’s `slug` matches an existing character card, add that speaker slug.
  - If the distinct candidates for one person are more than one, treat as conflict: name it `extra-N` and append `("warn", panel_id, f"person {person['person']} has conflicting card evidence; using {extra_name}")`.
  - If exactly one candidate remains, use it. Otherwise allocate `extra-N`: keep a film-wide `dict[(shirt, hair), str]`, reuse the same `extra-N` for the same shirt/hair unless that name is already used by another unnameable person in the same panel; in that case allocate the next `extra-N`. Append `("warn", panel_id, f"person {person['person']} could not be named; using {extra_name}")` for every extra.
  - Duplicate names are per panel only: the first use is `name`, the second in the same panel is `name-2`, the third `name-3`, etc. The same character in different panels keeps one name.
  - Build `people` as `{cast_name: {"name": display_name}}`; display is the character card front-matter `name` for card names, `cast_name` for extras, and `f"{base_display}-{n}"` for duplicate suffixes.
  - Build `voices` with `"narrator"` first: `{"narrator": {"name": "narrator", "speakers": ["narrator"]}}`; then for each non-extra named person add `{cast_name: {"name": display_name, "speakers": sorted(set(original speaker strings whose slug equals the base card slug))}}`. Extras are not added to `voices`.
  - Build `panels` as `{panel_id: {"people": [cast names in person order], "props": [prop_label_or_empty_string]}}`. A prop’s label is the non-empty text after `id="prop:"` if that slug exists in `root/cards/props`, else `""`.
  - Never add a `movement` key anywhere.
- `vdlc_cartoon/__main__.py`: keep the Phase 1 shape but call the Phase 3 `cast_film`; catch `CartoonInputError` and print `Finish the book first: {exc}` returning `2`; return `1` on `ok is False`; print `Error: {exc}` and return `1` for other exceptions.
- `vdlc_cartoon/cast.py` `cast_film(film_path: Path, root: Path | None = None) -> tuple[Report, bool]`:
  - Create `report = Report()`; call `book = read_book(film_path)` first, so missing book/drawings still exit 2 even if `cast.json` exists.
  - If `film_path/"cartoon"/"cast.json"` exists, call `report.add("info", str(cast_path), "existing cast kept")`, `report.emit()`, return `(report, True)` without reading or rewriting it.
  - Otherwise call `build(book, root or Path.cwd())`; add every warning tuple with `report.add(*warning)`; `cast_path.parent.mkdir(parents=True, exist_ok=True)`; write `json.dumps(cast, indent=2, ensure_ascii=False) + "\n"` with UTF-8.
  - Catch `OSError`, `DrawingError` and `ValueError`, add `report.add("fail", str(cast_path), str(exc))`, emit and return `(report, False)`.
  - On success add `report.add("ok", str(cast_path), f"wrote {len(cast['panels'])} panels")`, emit and return `(report, True)`.

**Definition of done:**
- [ ] `tests/cartoon/test_cast.py`, test `test_slug_converts_speaker_to_card`: assert `slug("Sister, possessed") == "sister"` and `slug("The creature (field-snail), beside her") == "creature"`.
- [ ] `tests/cartoon/test_cast.py`, test `test_build_names_speaker_card_and_voice`: write a minimal film with one person whose shirt matches no kit, no panel cards, and dialogue speaker `Sister, possessed`; root has `cards/characters/sister.md` with `name: Sister`; call `build`; assert `panels["p1"]["people"] == ["sister"]`, `voices["sister"]["speakers"] == ["Sister, possessed"]`, and `list(voices)[0] == "narrator"`.
- [ ] `tests/cartoon/test_cast.py`, test `test_shirt_colour_unique_kit_names_person`: root has `kit/sister.svg` shirt `#ff0000` and `kit/dad.svg` shirt `#0000ff`; one person shirt `#ff0000`; no cards and no speakers; `build` names the person `sister`.
- [ ] `tests/cartoon/test_cast.py`, test `test_single_panel_card_names_only_person`: one person, no kit match, panel `cards: ["sister"]`; `build` names the person `sister`.
- [ ] `tests/cartoon/test_cast.py`, test `test_two_unnameable_people_get_extra_1_and_extra_2_with_warns`: one panel with two people with different shirts/hair, no cards or speakers; assert `panels["p1"]["people"] == ["extra-1", "extra-2"]`; assert exactly two `"warn"` tuples; assert `"movement" not in cast["panels"]["p1"]` and `"movement" not in cast["people"]["extra-1"]`.
- [ ] `tests/cartoon/test_cast.py`, test `test_conflicting_evidence_becomes_extra_with_warning`: one person with `label` `dad` and shirt `#ff0000` matching only `sister` kit; assert the person becomes `extra-1` and one `"warn"` tuple is returned.
- [ ] `tests/cartoon/test_cast.py`, test `test_existing_cast_is_kept`: valid film with `cartoon/cast.json` containing `{"sentinel": true}`; call `cast_film`; assert `ok is True`, file content unchanged, and captured stdout contains `existing cast kept`.
- [ ] `tests/cartoon/test_cast.py`, test `test_cli_writes_cast_and_exits_0`: valid film and root; call `main(["cast", str(film)])`; assert return code `0`; `cast.json` has exactly top-level `people,voices,panels`; every panel has exactly `people,props`; no `movement` appears in serialized JSON.
- [ ] `tests/cartoon/test_cast.py`, test `test_cli_unwritable_output_exits_1`: make `film/cartoon` a regular file; call `main(["cast", str(film)])`; assert return code `1`, captured stderr contains `Error`, and no `cast.json` exists.
- [ ] `tests/cartoon/test_cast.py`, test `test_read_cast_returns_existing_dict_and_none`: assert `read_cast(film)` is `None` without a file and returns the parsed dict with one.

**Verify:**
```bash
python -m pytest tests/cartoon/test_cast.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Prove the three books and imports
<!-- phase: 4 -->
<!-- targets: tests/cartoon/test_cast.py, tests/cartoon/test_imports.py -->
<!-- frozen: vdlc/**, tests/*.py, tests/fixtures/**, tests/cartoon/test_book.py, tests/cartoon/test_figures.py, tests/cartoon/studio/**, vdlc_cartoon/**, docs/**, requirements.txt, templates/vdlc-book.yml, .github/workflows/vdlc-github-book.yml -->

**Goal:** The three synthetic books cast offline with the required counts, every Field Snail person is named, and importing `vdlc` never imports `vdlc_cartoon`.

**Changes:**
- `tests/cartoon/test_cast.py`: extend with integration tests below, reusing `write_studio` from `tests.cartoon.studio.make_books`.
- `tests/cartoon/test_imports.py`: add the import-direction test below.

**Definition of done:**
- [ ] `tests/cartoon/test_cast.py`, test `test_three_books_cast_counts_and_field_snail_named`: `root = write_studio(tmp_path / "studio")`; for every `root/films/*` call `cast_film(film, root)`; assert every result `ok is True`; load each `cartoon/cast.json`; sum `len(panel["people"])` over all panels equals `65`; count panels with non-empty `people` equals `36`; the eight listed panel ids have `people == []`; for `root/films/003-field-snail`, assert every panel person name does not start with `extra-`; assert each `voices` dict starts with `narrator`.
- [ ] `tests/cartoon/test_cast.py`, test `test_three_books_run_without_network`: use `monkeypatch` to replace `socket.socket` and `socket.create_connection` with functions that raise `AssertionError`; run `cast_film` on the three fixture films; assert every result `ok is True`.
- [ ] `tests/cartoon/test_imports.py`, test `test_vdlc_does_not_import_vdlc_cartoon`: run `subprocess.run([sys.executable, "-c", "import vdlc, sys; raise SystemExit(0 if 'vdlc_cartoon' not in sys.modules else 1)"], cwd=repo_root, check=False)`; assert return code `0`.
- [ ] `tests/cartoon/test_imports.py`, test `test_cartoon_package_imports_without_network_modules`: run `subprocess.run([sys.executable, "-c", "import vdlc_cartoon.cast, sys; print('playwright' in sys.modules or 'vdlc.gemini' in sys.modules or 'vdlc.ollama' in sys.modules)"], cwd=repo_root, capture_output=True, text=True, check=False)`; assert return code `0` and stdout.strip() == `False`.

**Verify:**
```bash
python -m pytest tests/cartoon/test_cast.py tests/cartoon/test_imports.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The exact existing signatures of `vdlc.book._read_script` and `vdlc.book._illustration_target` are not shown in the approved facts. Phase 1’s `test_read_book_returns_approved_panel_shape` and both CLI exit-2 tests catch a mismatch before later phases depend on it.
- SVG namespace and serialization differences can break shape comparisons. Phase 2’s `test_plain_removes_marks_and_preserves_shape_signatures` and `test_redraw_layers_reproduces_every_shape_and_colour` compare parsed geometry/colour signatures rather than raw strings.
- The approved person template can be missed if detection uses only exact XML attribute order. Phase 2’s three-book count test catches missed or double-counted people.
- Naming precedence can silently guess. Phase 3’s conflict, extra, speaker, shirt and single-card tests catch each rule separately.
- An existing `cast.json` must survive reruns and missing-book checks must still win. Phase 3’s `test_existing_cast_is_kept` and the Phase 1 missing-input tests cover both orderings.
- A later phase could accidentally import `vdlc_cartoon` from `vdlc`. Phase 4’s subprocess test catches that.
- The synthetic fixture books prove counts and deterministic shapes, not every real-world SVG variant. If real three-book fixtures are added later, replace `tests/cartoon/studio/make_books.py` without changing the source modules.

## Open questions
- The exact call signatures of `vdlc.book._read_script` and `vdlc.book._illustration_target` are not shown. Assumption: `_read_script(film_path)` returns the parsed script and `_illustration_target(film_path, panel_id)` returns the SVG path or `None`. If the existing code differs, adapt only `vdlc_cartoon/book.py`’s calls and keep the approved panel shape.
- The repository does not contain the three real fixture books. Assumption: `tests/cartoon/studio/make_books.py` creates synthetic copies with the required 44 drawings, 36 occupied drawings, 65 people and the eight named zero-person panel ids. Real fixtures can replace this helper later.
- `cast.json` display names for duplicate people are not shown. Assumption: the key and displayed name both become `name-2`, `name-3`, etc.
- Whether extras appear in `voices` is not stated. Assumption: `voices` contains `narrator` first plus named card people only; extras remain in `people` and `panels` with warning rows.
- The exact speaker value for the narrator is not stated. Assumption: `voices["narrator"] == {"name": "narrator", "speakers": ["narrator"]}`.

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

