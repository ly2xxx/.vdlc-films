<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-4@960df65 -->
# Intent: VDLC book reference sheets

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The picture-book pipeline needs every later picture of a character or prop to share one face and one bag. Without a reference sheet, each generated picture can drift from the card text and from the previous picture, costing redraws and review time.

## Outcome
The `refs` command draws and records an approved reference sheet for every character and prop the script uses, so later picture stages have one shared look to follow. The image-generation part most likely belongs in `vdlc/gemini.py`, with the stage exposed through the package’s command surface.

## Done when
- Running `python -m vdlc refs films/<film>` creates `cards/refs/<card-id>.jpg` as JPEG quality 85, aspect 3:2, for each character and prop the script uses.
- Character sheets show front, three-quarter and side views on a neutral background in the style tokens; prop sheets show each form from the prop table with the emblem visible.
- Each new sheet is checked by the vision model for matching the card text and for no text artefacts, with character sheets showing one person; a failed check allows up to two redraws.
- The generated path is written only into the card’s `face_refs` or `refs` front matter; the rest of the card text remains byte-identical.
- Cards whose `face_refs` or `refs` list is already non-empty are skipped so a person’s own photos win.
- The existing tests still pass.

## Not in scope
- Producing the book’s final pictures or pages, or using an image model outside the reference-sheet stage.
- Changing style cards, prompt text, other front-matter keys, or existing personal reference images.
- Video, audio, local ML models, R2/S3 upload, Kling/Veo/Flow, private-repo gates, calling SDLC repositories or their gateway, or changes to the SDLC workflows.

## Open questions
- Which cards count as “used by the script”? Assumption: the union of character ids and prop ids in the panels of `book/script.json`.
- What happens if a sheet still fails the vision check after two redraws? Assumption: the command reports that card as failed, exits 1, and leaves its reference list unchanged.
- Does `--force` override the rule that non-empty reference lists are skipped? Assumption: no; `--force` may replace generated sheets, but cards with existing personal refs still win.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-book.md#rules-for-every-piece`
- `docs/vdlc-book.md#facts-the-plan-must-not-guess`
- `docs/vdlc-book.md#done`
- `docs/vdlc-book.md#piece-4`

