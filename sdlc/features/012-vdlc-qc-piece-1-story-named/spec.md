<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-qc.md#rules-for-every-piece,docs/vdlc-qc.md#facts-the-plan-must-not-guess,docs/vdlc-qc.md#piece-1@1864a60 -->
## Summary
Updates `vdlc/book.py` so a film’s book is written as `book/<story-name>.pdf`, its manifest records that file as `pdf`, and the title page lays out title, logline and draft line from the title’s own last line without overlap or fixed heights. Adds bottom-margin overflow warnings for text without changing the exit code, and updates the book workflow artifact/PR body and README output list.

## Behaviour
1. Given any title text, when `book_slug(title, fallback)` is called, then it returns the NFKD-normalised, ASCII-only, lower-cased title with runs of `[^a-z0-9]` replaced by `-`, leading/trailing `-` stripped, the result cut to 60 characters, trailing `-` stripped again, or `fallback` if that result is empty.
2. Given title `"The Banking Job"`, when `book_slug(title, fallback)` is called, then it returns `"the-banking-job"`.
3. Given a title with accents and punctuation such as `"Café Noir!!"`, when `book_slug(title, fallback)` is called, then it returns `"cafe-noir"`.
4. Given a title made only of Han characters, when `book_slug(title, "001-walter-dad")` is called, then it returns `"001-walter-dad"`.
5. Given an empty title or a title containing only punctuation, when `book_slug(title, "001-walter-dad")` is called, then it returns `"001-walter-dad"`.
6. Given a title whose normalised slug is longer than 60 characters, when `book_slug(title, fallback)` is called, then the returned slug is at most 60 characters and does not end with `-`.
7. Given a script title that yields slug `the-banking-job`, when `book_film` writes the book, then `book/the-banking-job.pdf` exists and `book/book.json` contains `"pdf": "the-banking-job.pdf"`.
8. Given `book.json` parses, has a `pdf` value naming an existing file, and `force` is false, when `book_film` runs, then it returns an `ok` row with item `exists` whose detail is that `pdf` value followed by ` and book.json already exist`, and it does not rewrite the PDF or manifest.
9. Given `force` is true, when `book_film` runs even with an existing valid `book.json` and PDF, then it does not add the `exists` row and rewrites the PDF and manifest.
10. Given `book.json` exists but has no `pdf` key, when `book_film` runs without `force`, then it does not add the `exists` row and writes a new PDF and a `book.json` containing `pdf`.
11. Given `book.json` parses and names a PDF file that does not exist, when `book_film` runs without `force`, then it does not add the `exists` row and rebuilds the PDF and manifest.
12. Given `book.json` cannot be parsed, when `book_film` runs, then it does not add the `exists` row and rebuilds the PDF and manifest.
13. Given the previous `book.json` named `old.pdf` and the new slug produces `new.pdf`, when `book_film` writes the new book, then `book/old.pdf` is removed.
14. Given `book/book.pdf` exists from an older build and the new slug PDF is not `book.pdf`, when `book_film` writes the new book, then `book/book.pdf` is removed.
15. Given the previous `book.json` named the same PDF file as the new slug produces, when `book_film` writes the new book, then that PDF file remains after cleanup.
16. Given the previous `book.json` is unreadable and `book/book.pdf` exists, when `book_film` writes a new book whose PDF differs from `book.pdf`, then `book/book.pdf` is removed and no PDF named by the unreadable manifest is removed.
17. Given a title wider than `text_width`, when `_write_pdf` draws the title page, then the title is wrapped by `_draw_text` at 24 pt with leading 28 from `height - 120` within `text_width`, producing multiple title lines.
18. Given the title wraps to multiple lines, when `_write_pdf` draws the title page, then the first logline baseline is exactly 10 pt below the last title baseline.
19. Given the logline wraps to three lines, when `_write_pdf` draws the title page, then the first draft-line baseline is exactly 12 pt below the last logline baseline.
20. Given the manifest backend is not `gemini`, when `_write_pdf` draws the title page, then it draws `Sketch draft: pictures are the notebook sketches` at 11 pt within `text_width` starting at the computed draft-line baseline.
21. Given the manifest backend is `gemini`, when `_write_pdf` draws the title page, then it draws no draft line.
22. Given a 120-character title and a three-line logline with a non-`gemini` backend, when `_write_pdf` returns, then `"title"` is not in `overflow`, and every title, logline and draft-line baseline is at or above `margin`.
23. Given any title, logline or draft-line text on the title page is drawn at a baseline below `margin`, when `_write_pdf` returns, then `overflow` contains `"title"`.
24. Given any narration, dialogue or gloss line on a panel page is drawn at a baseline below `margin`, when `_write_pdf` returns, then `overflow` contains that panel’s id.
25. Given any panel page has all narration, dialogue and gloss text drawn at or above `margin`, when `_write_pdf` returns, then `overflow` does not contain that panel’s id.
26. Given `_write_pdf` returns an overflow entry `"title"`, when `book_film` completes, then the report contains one `warn` row with item `title page layout` and detail `text runs past the bottom margin`.
27. Given `_write_pdf` returns an overflow entry `p1`, when `book_film` completes, then the report contains one `warn` row with item `panel p1 layout` and detail `text runs past the bottom margin`.
28. Given `_write_pdf` returns multiple overflow entries, when `book_film` completes, then it adds one `warn` row per entry and returns `(Report, True)` when there are no other errors.
29. Given the workflow job `pull-request` uploads the book artifact, when its path is read, then the path is `films/${{ needs.resolve.outputs.film }}/book/*.pdf`.
30. Given the `pull-request` job constructs the pull request body and `book.json` contains `"pdf": "the-banking-job.pdf"`, when the body names the book file, then it names `the-banking-job.pdf` and does not hard-code `book.pdf`.
31. Given `README.md` is read, when its `## Outputs` section is checked, then it lists `films/<film>/book/<story-name>.pdf`.
32. Given the repository test suite with assertions that pin `book.pdf` updated by this change, when `pytest` runs, then every test passes.

## Interfaces
In `vdlc/book.py`:

```python
def book_slug(title: str, fallback: str) -> str:
    ...

def _write_pdf(
    title: str,
    logline: str,
    manifest: dict[str, Any],
    film_path: Path,
) -> tuple[bytes, list[str]]:
    ...

def book_film(
    film_path: str | Path,
    force: bool = False,
    allow_failed: bool = False,
) -> tuple[Report, bool]:
    ...
```

`book_film` keeps its existing signature; its behaviour changes. Its written `book.json` manifest gains the top-level string field `"pdf"` containing `"<slug>.pdf"`. `_write_pdf` now returns `(pdf_bytes, overflow)`, where `overflow` is a list of page labels, each either `"title"` or a panel id.

In `.github/workflows/vdlc-github-book.yml`, the `pull-request` job’s `book-pdf` artifact path becomes `films/${{ needs.resolve.outputs.film }}/book/*.pdf`, and the pull request body must read and name `book.json`’s `pdf` value instead of the literal `book.pdf`.

In `README.md`, the `## Outputs` section lists `films/<film>/book/<story-name>.pdf`.

## Out of scope
- The other QC pieces, including the driving session’s SVG illustrations and the `book/illustrations/` layout.
- Any change to the engine calling a model to draw or QC, the default vision model, `vdlc-review` reviewer settings, or `vdlc-review` gates.
- Changing panel ids, the panel count, speakers, dialogue lines, scene files or cards; any QC findings file.
- Video, paid image calls, an `ANTHROPIC_API_KEY`.
- Uniquifying slugs between films, or renaming existing books beyond the stale-PDF cleanup described above.
- Changing picture fitting or treating a picture that extends below the margin as layout overflow.

## Open questions
- The design does not say whether a picture that extends below the margin counts as overflow. Assumption: only text is measured: title, logline, draft line, narration, dialogue and gloss, not the fitted image.
- The design does not say how the PR body gets the slug. Assumption: it reads `book.json`’s `pdf` from the checked-out film folder, so no new workflow output is needed.
- The design does not say what happens when the previous `book.json` is unreadable while deciding what to delete. Assumption: an unreadable manifest is treated as naming no PDF, so only `book/book.pdf` is a candidate for removal.
