<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-2@e61f60b -->
# Intent: Canvas from a sketch photo

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
A film’s notebook photos must become a canvas, scene cards and sketch crops before the book pipeline can work on it. Today that first draft is assembled by hand, which is slow and lets the vault drift from the approved scene, card and canvas formats; the existing checker also has gaps around missing films, test summaries and quoted negative terms that make early failures unreliable.

## Outcome
A film folder with source photos and no `story.canvas` can be turned into a valid first draft by the `canvas` command in the `vdlc` package: a JSON Canvas board, scene files in the Facts format, sketch crops, and the character, prop, style and blocklist cards the scenes need. The generated vault passes `check`, existing files are preserved, and the known piece-1 gaps are closed.

## Done when
- Running `python -m vdlc canvas films/<film>` on a film with `sources/*.jpg` and no `story.canvas` writes `story.canvas`, scene markdown files, and JPEG sketch crops from the source photos.
- With a fake vision reply for a two-scene page, the command produces valid canvas JSON with the approved Facts ids and positions, scene files that `load_film` reads, and crops of the right size.
- Scene files use the Facts format and mark unreadable text as `[guess: …]`; crops use JPEG quality 85, clamp the bbox, and are omitted when the bbox is missing or smaller than 5 %.
- Missing character and prop cards are created, existing cards with the same id are reused, style `2p5d-ink` and blocklist terms are reused, and prompts pass the lint rule.
- If `story.canvas` already exists, the command reports "exists" and leaves it alone; with `--force` it writes `story.generated.canvas` instead, then runs `check` and fails when `check` fails; piece-1 gaps are fixed so a missing film folder or `scenes/` exits 2, tests do not append to a real `GITHUB_STEP_SUMMARY`, and quoted negative terms are read.
- The existing tests still pass.

## Not in scope
- Later book stages: `script`, `refs`, `pictures`, `book`.
- Overwriting an existing `story.canvas` or hand-written vault files.
- Video, audio, local ML models, cloud uploads, or changing the SDLC workflows.

## Open questions
- I assumed every `sources/*.jpg` in a film is a page of the sketch book and that filename order is the processing order. If the vault expects another order, this needs correction.
- I assumed `--force` never overwrites `story.canvas` and may regenerate `story.generated.canvas`; the design does not say what happens if that generated file already exists.
- I assumed the scene file slug in `scenes/<scene-lowercase>-<slug>.md` comes from the scene title, with no separate naming input.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-book.md#rules-for-every-piece`
- `docs/vdlc-book.md#facts-the-plan-must-not-guess`
- `docs/vdlc-book.md#done`
- `docs/vdlc-book.md#piece-2`

