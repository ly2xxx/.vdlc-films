<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-3@04ecc32 -->
# Intent: Panel-by-panel script from scenes

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The film’s scenes exist as separate storyboard cards with action and dialogue, but there is no panel-by-panel script that later stages can read or that a person can review as a story. This forces manual rewriting, risks dialogue drifting from the scene files, and lets inconsistent or blocked shot wording reach later generation steps.

## Outcome
`python -m vdlc script films/<film>` produces `book/script.json` and `book/script.md`: a validated, linted, readable story told panel by panel, with a film logline, per-scene panels, English narration, preserved dialogue with English gloss, framing/action/setting shots, and linked character and prop card ids. The output is ready for review and for later stages to build on without re-deriving the story from individual scene files.

## Done when
- Running `python -m vdlc script films/<film>` writes both `book/script.json` and `book/script.md`; `script.md` is readable Markdown with one heading per scene.
- `script.json` matches the required shape with `film`, `title`, `logline`, ordered `scenes`, and panels whose ids are `<scene>-p<n>`; each scene has 1–4 panels and the film has at most 20 panels in all.
- Each scene is generated from one `VDLC_TEXT_MODEL` call using the logline, scene file, its cards’ prompt text, and the previous scene’s panels; narration is English and at most 40 words; dialogue keeps the scene file’s lines, with Chinese staying Chinese and an English `gloss`.
- Each panel’s `shot` describes only framing, action, and setting; character, prop, and style words are not written into `shot`, and every `shot` passes prompt lint.
- Validation rejects unknown card ids, invalid ids or limits, and blocked terms; tests with fake replies cover valid files and those failure cases.
- The existing tests still pass.

## Not in scope
- Generating pictures, rendering the book PDF, or producing final image prompts.
- Writing character, prop, or style words into `shot`; those are added later from the cards.
- Editing scene files, card files, `story.canvas`, or other human-authored vault content.
- Changing model configuration, network clients, image generation, video, audio, or other never-in-scope items.

## Open questions
- The source of the film logline is not specified; assume the existing film-level logline already present in the vault is used and appears in both outputs.
- The exact Markdown layout of `script.md` beyond one heading per scene is unspecified; assume a readable scene-by-scene, panel-by-panel presentation derived from `script.json`.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-book.md#rules-for-every-piece`
- `docs/vdlc-book.md#facts-the-plan-must-not-guess`
- `docs/vdlc-book.md#done`
- `docs/vdlc-book.md#piece-3`

