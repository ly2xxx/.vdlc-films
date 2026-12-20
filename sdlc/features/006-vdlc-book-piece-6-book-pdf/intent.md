<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-6@d902a7e -->
# Intent: Book PDF and manifest

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
A film can already have generated panel pictures, a script and check results, but there is no readable book assembled from them and no single page-by-page manifest for the vision stage. Reviewers must stitch the outputs together by hand, which delays review and risks pages and check results drifting out of sync.

## Outcome
The `book` command turns a film's script, pictures and check results into an A5 portrait PDF and a matching `book/book.json` manifest. The PDF gives reviewers the film as a book, while the manifest gives the vision stage the same page order with repo-relative picture paths, scene layers and check entries. The command refuses to produce a book when a panel lacks a picture or did not pass its check unless failures are explicitly allowed.

## Done when
- `python -m vdlc book films/<film>` creates `book/book.pdf`: A5 portrait, a title page with title and logline, then one page per panel with the picture fitted to the top, narration, and dialogue lines formatted `speaker: line` with the gloss in italics; Chinese text uses STSong-Light, so a two-panel book has three PDF pages, and `requirements.txt` lists `reportlab>=5.1.3`.
- The same command creates `book/book.json` with `{film, title, logline, pages: [{page, panel, scene, layer, picture, narration, dialogue, shot, check}]}`, and each `picture` path is repo-relative.
- In the manifest, `layer` comes from the page's scene in `book/script.json`, and `check` is that panel's entry in `book/checks.json` or `null` when absent.
- The command exits 1 when any panel has no picture or a failed check (a missing check counts as failed), unless `--allow-failed` is passed.
- When `book/book.pdf` and `book/book.json` already exist, the stage skips with `exists` unless `--force` is passed.
- The existing tests still pass.

## Not in scope
- Changing the script, picture or check generation stages; the book stage only consumes their outputs.
- New page layouts, covers, illustrations or content beyond the title page and per-panel pages described above.
- Rewriting existing vault files or changing the vault format or `.gitignore`.
- Video, audio, ArcFace or other local ML models, R2/S3 upload, Kling/Veo/Flow, private-repo gates, and changing the sdlc workflows.

## Open questions
- The design does not define the manifest's `film` value or `page` numbering. Assumption: `film` is the film folder name (for example `001-walter-dad`), and `page` is the 1-based PDF page number including the title page.
- The design does not say what happens when `book/script.json` is missing or unreadable. Assumption: this is bad input and the command exits 2, because the book cannot be titled or ordered without it.
- The design does not say what happens when only one of `book/book.pdf` or `book/book.json` exists. Assumption: the stage regenerates missing output and skips only when both exist.
- The design does not spell out whether `--allow-failed` also permits missing pictures. Assumption: it permits both missing pictures and failed checks, since the failure sentence groups them.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-book.md#rules-for-every-piece`
- `docs/vdlc-book.md#facts-the-plan-must-not-guess`
- `docs/vdlc-book.md#done`
- `docs/vdlc-book.md#piece-6`

