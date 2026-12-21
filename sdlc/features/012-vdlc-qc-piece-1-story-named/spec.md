<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-qc.md#rules-for-every-piece,docs/vdlc-qc.md#facts-the-plan-must-not-guess,docs/vdlc-qc.md#piece-1@76605fb -->
## Summary
The book output changes to a story-named PDF derived from the script title, with the manifest naming that file and stale PDF cleanup. The title page lays out wrapped text from `_draw_text` return values, text overflows are reported as warnings, and the workflow/README references follow the new filename.

## Behaviour
1. Given title `"The Banking Job"` and fallback `"001-walter-dad"`, when `book_slug` is called, then it returns `"the-banking-job"`.
2. Given title `"Café: Déjà Vu!"` and fallback `"001-walter-dad"`, when `book_slug` is called, then it returns `"cafe-deja-vu"`.
3. Given a title that normalises to an empty string, including an empty title, a punctuation-only title, or a Han-only title, and fallback `"001-walter-dad"`, when `book_slug` is called, then it returns `"001-walter-dad"`.
4. Given a title whose normalised form is longer than 60 characters, when `book_slug` is called, then it returns at most 60 characters with no leading or trailing `-`.
5. Given a valid film whose script title is `"The Banking Job"` and no existing outputs, when `book_film` runs, then `book/the-banking-job.pdf` exists and `book.json` contains `"pdf": "the-banking-job.pdf"`.
6. Given `--force` is not set and `book.json` parses, contains `pdf` `"the-banking-job.pdf"`, and `book/the-banking-job.pdf` exists, when `book_film` runs, then the existing PDF bytes are unchanged and the report contains an `ok` `exists` row with detail `"the-banking-job.pdf and book.json already exist"`.
7. Given `--force` is not set and `book.json` parses but has no `pdf` key, when `book_film` runs, then it does not add the `exists` row and rebuilds the book with a `pdf` key.
8. Given `--force` is not set and `book.json` is missing or malformed, or its `pdf` names a file that does not exist under `book/`, when `book_film` runs, then it does not add the `exists` row and rebuilds the book.
9. Given the previous `book.json` named `old.pdf` and `book/book.pdf` exists, when `book_film` writes `book/new.pdf`, then `book/old.pdf` and `book/book.pdf` are absent after the run and `book/new.pdf` exists.
10. Given the previous `book.json` is unreadable, when `book_film` writes `book/new.pdf`, then it does not fail, writes `book/new.pdf`, and removes `book/book.pdf` if present.
11. Given a title page is built, when `_write_pdf` draws the title, then the title is drawn by a `_draw_text` call at `x = margin`, `y = height - 120`, `font_size = 24`, `leading = 28`.
12. Given the title's `_draw_text` call returns `y_after_title`, when `_write_pdf` draws the logline, then the logline's `_draw_text` call starts at `y = y_after_title - 10`.
13. Given a non-gemini backend and the logline's `_draw_text` call returns `y_after_logline`, when `_write_pdf` draws the draft line, then the draft line's `_draw_text` call starts at `y = y_after_logline - 12`.
14. Given a gemini backend, when `_write_pdf` builds the title page, then no sketch draft line is drawn.
15. Given a 120-character title, a 3-line logline, and a non-gemini backend, when `_write_pdf` builds the title page, then every title, logline, and draft-line text baseline is at or above `margin`, and the logline and draft line are not drawn at `height - 150` or `height - 180`.
16. Given a page whose drawn text baseline has a `y` below `margin`, when `_write_pdf` returns, then `overflow` contains `"title"` for the title page or the page's panel id for a panel page.
17. Given `_write_pdf` returns overflow entries `["title", "p1"]`, when `book_film` adds report rows, then it adds one `warn` row item `title page layout` and one `warn` row item `panel p1 layout`, each with detail `"text runs past the bottom margin"`, without changing the command's exit code.
18. Given a panel page with many dialogue lines that draw below `margin`, when `book_film` runs on an otherwise valid film, then the report has a `warn` `panel <id> layout` row with detail `"text runs past the bottom margin"` and the command still exits `0`.
19. Given the book workflow file, when the `pull-request` job uploads the book artifact, then the upload path is `films/<film>/book/*.pdf` with `<film>` supplied by `needs.resolve.outputs.film`.
20. Given `films/<film>/book/book.json` contains `pdf` `"the-banking-job.pdf"`, when the `pull-request` job writes the pull request body, then the body names `"the-banking-job.pdf"` and does not name `book.pdf`.
21. Given README `## Outputs` is inspected, when it lists committed book files, then it contains `films/<film>/book/<story-name>.pdf`.
22. Given the repository test suite after assertions for the new PDF path are updated, when it runs, then it passes without network access, secrets, or manual steps.

## Interfaces
- `vdlc/book.py`: add `def book_slug(title: str, fallback: str) -> str`.
- `vdlc/book.py`: change `def _write_pdf(title: str, logline: str, manifest: dict[str, Any], film_path: Path) -> bytes` to `def _write_pdf(title: str, logline: str, manifest: dict[str, Any], film_path: Path) -> tuple[bytes, list[str]]`, where the list contains `"title"` or panel ids.
- `vdlc/book.py`: keep `def book_film(film_path: str | Path, force: bool = False, allow_failed: bool = False) -> tuple[Report, bool]` unchanged in signature; add top-level `book.json` field `"pdf": "<slug>.pdf"` (`str`) and add the new layout warning rows.
- `.github/workflows/vdlc-github-book.yml`: in the `pull-request` job, keep artifact name `book-pdf` and set the upload path to `films/${{ needs.resolve.outputs.film }}/book/*.pdf`; make the PR body read and name `pdf` from `films/${{ needs.resolve.outputs.film }}/book/book.json`.
- `README.md`: replace the `## Outputs` entry `films/<film>/book/book.pdf` with `films/<film>/book/<story-name>.pdf`.
- `tests/test_book.py`, `tests/test_workflow.py`, `tests/test_readme.py`: update the existing assertions and helpers that pin `book/book.pdf`, the artifact path, or the README `## Outputs` entry.

## Out of scope
- The other QC pieces, including SVG illustrations from the driving session and the `book/illustrations/` layout.
- Any change to the engine calling a model to draw or QC, the default vision model, `vdlc-review` reviewer settings, or `vdlc-review` gates.
- Changing panel ids, the panel count, speakers, dialogue lines, scene files or cards; any QC findings file.
- Video, paid image calls, or an `ANTHROPIC_API_KEY`.
- Uniquifying slugs between films, or renaming existing books beyond the stale-PDF cleanup described above.
- Changing workflow job names, needs, gate conditions, or environments; rewriting README sections other than `## Outputs`.

## Open questions
- Overflow is measured from drawn text baselines. Assumption: a page overflows when any drawn text line has a `y` below `margin`; only title, logline, draft-line, narration, dialogue, and gloss text count, not the fitted picture.
- The PR job obtains the slug source. Assumption: it reads `pdf` from `films/<film>/book/book.json` in the checked-out film folder, so no new workflow output is added.
- The previous `book.json` may be unreadable while deciding what to delete. Assumption: an unreadable manifest names no PDF, so only `book/book.pdf` is a removal candidate.
- The title-page gaps use the returned `y` after each block's last line. Assumption: the next block's first baseline is `returned_y - 10` for the logline and `returned_y - 12` for the draft line.
