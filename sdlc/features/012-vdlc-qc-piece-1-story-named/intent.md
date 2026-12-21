<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,intent.md,docs/vdlc-qc.md#rules-for-every-piece,docs/vdlc-qc.md#facts-the-plan-must-not-guess,docs/vdlc-qc.md#piece-1@3bffd07 -->
# Intent: Story-named book with a title page that fits

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Readers of a film's book get a title page where a long title runs off the page, and where the "Sketch draft" line, drawn at a fixed height, overprints a logline of three or more lines (seen in films 002 and 003). Every film's book is also saved as the same `book/book.pdf`, so the file name says nothing about the story and a rebuilt book can leave a stale PDF behind. Panel pages are laid out without any check that text stays above the bottom margin, so overflow reaches the reader unnoticed.

## Outcome
A film's book is saved as `book/<story-name>.pdf`, derived from the script's title, and the manifest names that file so later stages and the pull request can point at it. The title page lays out from the `y` its text helper returns after the title's last line — not from that line's baseline and not from fixed heights — so title, logline and draft line never overlap or run off the page. Any page whose text passes the bottom margin is reported as a warning without failing the run. The work belongs in `vdlc/book.py`, its tests, the book workflow's artifact path and the README output list.

## Done when
- `book_slug(title, fallback)` in `vdlc/book.py` normalises a title as specified (NFKD, ASCII only, lower-cased, non-alphanumeric runs to `-`, trimmed, cut to 60 characters, trimmed again) and returns the fallback film folder name when the result is empty, so "The Banking Job" gives `the-banking-job` and a Han-only title gives the film name.
- `book_film` writes `book/<slug>.pdf`, adds `"pdf": "<slug>.pdf"` to `book.json`, treats "exists" as: not `--force`, `book.json` parses, has `pdf`, and that file exists (row reads "<slug>.pdf and book.json already exist"), rebuilds a `book.json` without `pdf`, and removes `book/book.pdf` and the PDF the previous `book.json` named when either differs from the new name.
- The title page wraps the title with `_draw_text` at 24 pt, leading 28, from `height - 120`; the logline's first line is drawn 10 pt below the `y` `_draw_text` returns for the title, and the draft line's first line 12 pt below the `y` `_draw_text` returns for the logline — both gaps measured from the returned `y`, not from the last line's baseline; nothing is drawn at a fixed height after the title, so a 120-character title and a 3-line logline stay on the page with the draft line below.
- `_write_pdf` returns `(pdf_bytes, overflow)`, where `overflow` lists page labels (`"title"` or the panel id) whose text went below `margin`; `book_film` adds one `warn` row per entry, item `panel <id> layout` or `title page layout`, detail "text runs past the bottom margin", and the exit code is unchanged.
- The PR job's artifact path is `films/<film>/book/*.pdf`, its body names `book.json`'s `pdf` instead of `book.pdf`, and README `## Outputs` lists `films/<film>/book/<story-name>.pdf`.
- The existing tests still pass.

## Not in scope
- The other QC pieces, including the driving session's SVG illustrations and the `book/illustrations/` layout.
- Any change to the engine calling a model to draw or QC, the default vision model, `vdlc-review` reviewer settings, or `vdlc-review` gates.
- Changing panel ids, the panel count, speakers, dialogue lines, scene files or cards; any QC findings file.
- Video, paid image calls, an `ANTHROPIC_API_KEY`.
- Uniquifying slugs between films, or renaming existing books beyond the stale-PDF cleanup described above.

## Open questions
- **Changed by this revision:** the title-page gaps now start from the `y` `_draw_text` returns after its last line, not from the last line's baseline. Assumption: "10 pt below the title" and "12 pt below the logline" place the next block's first baseline at `returned_y - 10` and `returned_y - 12`. Everything else in this intent is unchanged.
- The design does not say whether a picture that extends below the margin counts as overflow. Assumption: only text (title, logline, draft line, narration, dialogue, gloss) is measured, not the fitted image.
- The design does not say how the PR body gets the slug. Assumption: it reads `book.json`'s `pdf` from the checked-out film folder, so no new workflow output is needed.
- The design does not say what happens when the previous `book.json` is unreadable while deciding what to delete. Assumption: an unreadable manifest is treated as naming no PDF, so only `book/book.pdf` is a candidate for removal.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-qc.md#rules-for-every-piece`
- `docs/vdlc-qc.md#facts-the-plan-must-not-guess`
- `docs/vdlc-qc.md#piece-1`

