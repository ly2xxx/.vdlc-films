<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-loop.md#rules-for-every-piece,docs/vdlc-loop.md#facts-the-plan-must-not-guess,docs/vdlc-loop.md#done,docs/vdlc-loop.md#piece-3@c0da824 -->
## Summary
The engine gains a shared character/prop kit validator and a Cast page in the book before the panel pages. Authors get a cast introduction built from problem-free SVG kits, and quality control gets deterministic warnings for bad kit files without blocking the book.

## Behaviour
1. Given `vdlc/kit.py`, when its module constants are read, then `KIT_MAX_BYTES` is `200_000` and `ALLOWED_TAGS` is exactly `{"svg", "g", "rect", "circle", "ellipse", "line", "polyline", "polygon", "path"}`.
2. Given a repository root and a card id, when `kit_path(root, card_id)` is called, then it returns `<root>/cards/kit/<card-id>.svg`.
3. Given a kit file of exactly `200_000` bytes, when `svg_problems(path)` is called, then the returned list does not contain `larger than 200 KB`.
4. Given a kit file larger than `200_000` bytes, when `svg_problems(path)` is called, then the returned list contains `larger than 200 KB`.
5. Given a kit file whose text contains `<!DOCTYPE` or `<!ENTITY`, when `svg_problems(path)` is called, then the returned list contains `entities are not allowed`.
6. Given a missing, unreadable, non-`svg`-rooted, or zero-size/`None`-`svg2rlg` kit file, when `svg_problems(path)` is called, then the returned list contains `not readable SVG` and no exception is raised.
7. Given a parseable kit SVG containing elements outside `ALLOWED_TAGS`, when `svg_problems(path)` is called, then the returned list contains each distinct `element <tag> not allowed` once, sorted by tag name.
8. Given a parseable kit SVG with any `href` attribute, when `svg_problems(path)` is called, then the returned list contains `links are not allowed`.
9. Given a parseable kit SVG with several problem types, when `svg_problems(path)` is called, then applicable messages are ordered as size, entities, unreadable SVG, sorted disallowed elements, links, with no duplicates.
10. Given `vdlc/kit.py`, when its imports are inspected, then it imports nothing from `vdlc/book.py`.
11. Given a film whose script selects at least one character or prop whose kit file exists and `svg_problems` returns `[]`, when `book_film` builds the PDF, then a Cast page appears immediately after the title page.
12. Given a film whose selected cards all lack a problem-free kit, when `book_film` builds the PDF, then no Cast page is present.
13. Given a film with no selected characters or props, when `book_film` builds the PDF, then no Cast page is present and the report has an `ok cast` row with detail `0 of 0 cards have a kit`.
14. Given more than six problem-free kits, when Cast pages are laid out, then kits are placed in a 2 × 3 grid and continue on additional Cast pages after six.
15. Given a kit shown on the Cast page, when its cell is rendered, then the kit is scaled into the cell and labelled below by the card's front-matter `name`, or by the card id when `name` is missing.
16. Given a selected card with a kit that has problems, when `book_film` runs, then each problem string from `svg_problems` appears in a `warn` row whose item is `card <id> kit`, and that kit is not drawn on the Cast page.
17. Given selected cards, when `book_film` writes the manifest, then `cast` is a list in `selected_ids` order with one entry per card shaped `{"card": <id>, "kit": "cards/kit/<id>.svg"}` when the kit file exists or `{"card": <id>, "kit": None}` when it does not.
18. Given selected cards, when `book_film` builds the report, then it contains an `ok cast` row with detail `<k> of <n> cards have a kit`, and appends `; missing: <ids>` when any selected card has no kit file.
19. Given a Cast page is present, when `book_film` writes the manifest pages, then every panel page number is increased by the number of Cast pages compared with the same book without a Cast page, and the title page number is unchanged.
20. Given a Cast page is laid out, when `_write_pdf` finishes that page, then `finish_page` is called with label `"cast"` for each Cast page.
21. Given a Cast page layout problem is reported by `book_film`, when its report row is emitted, then the row item is `cast page layout` rather than `panel cast layout`.
22. Given `README.md`, when `tests/test_readme.py` runs, then the `## Quality control` section contains a **Character kit** paragraph naming the shared kit path and the Cast page.
23. Given the repository, when `pytest` runs offline, then `tests/test_kit.py`, the cast tests in `tests/test_book.py`, and the existing tests pass, with the new tests covering the kit helpers, Cast page presence/absence, page shift, and bad-kit warning and omission.

## Interfaces
**`vdlc/kit.py`**
- `KIT_MAX_BYTES: int = 200_000`
- `ALLOWED_TAGS: set[str] = {"svg", "g", "rect", "circle", "ellipse", "line", "polyline", "polygon", "path"}`
- `kit_path(root: str | Path, card_id: str) -> Path`
- `svg_problems(path: str | Path) -> list[str]`
- `vdlc/kit.py` must not import from `vdlc/book.py`.

**`vdlc/book.py`**
- `book_film` keeps its existing signature and gains Cast page and manifest `cast` behavior.
- `_write_pdf(title, logline, manifest, film_path, problems=None) -> (bytes, overflow)` keeps its existing signature and renders Cast pages from `manifest["cast"]`.
- `finish_page(label)` keeps its existing signature; label `"cast"` is used for each Cast page.
- `book_film` maps label `"cast"` to report item `"cast page layout"`.

## Out of scope
- Drawing or authoring kit SVGs in the engine.
- Per-film copies of kits.
- Changing the reference-sheet, picture, canvas or other workflow stages beyond the Cast page described here.
- Adding a kit CLI subcommand or workflow job.
- Gemini, audio, the canvas, refs and pictures stages.
- The vdlc-plugin skills.
- Adding a new README `##` heading.

## Open questions
- `kit_path` return type and `svg_problems` path parameter type are not given in the approved design; assumed `pathlib.Path` and `str | pathlib.Path`.
- For a selected card whose kit file exists but has problems, the manifest entry's `kit` is assumed to remain the file path; `null` is assumed only when the kit file is absent.
- A missing kit file passed to `svg_problems` is assumed to return `["not readable SVG"]` rather than raise.
- When no cards are selected, `book_film` is assumed to emit `ok cast` with detail `0 of 0 cards have a kit` and no `missing` suffix.
- When one kit has multiple problems, `svg_problems` is assumed to return all applicable messages and `book_film` to emit one warning row per problem.
