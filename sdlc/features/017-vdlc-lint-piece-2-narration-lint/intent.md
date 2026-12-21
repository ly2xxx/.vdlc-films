<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-lint.md#rules-for-every-piece,docs/vdlc-lint.md#facts-the-plan-must-not-guess,docs/vdlc-lint.md#done,docs/vdlc-lint.md#piece-2@fbf77d9 -->
# Intent: Narration lint for planning notes

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The Ollama script stage turns a scene's notebook transcript into picture-book narration, and the transcripts are full of planning material: sketch labels, "Card ids for this scene" lines, `[guess: …]` markers, storyboard words and open questions. That material leaks into the narration, so the finished book shows production notes to a reader, and someone has to catch and rewrite them by hand during quality control. The same narration sometimes carries quotation marks that read as marking up the text rather than telling the story.

## Outcome
Narration stays story text. `vdlc/lint.py` can recognise planning notes in a line of narration, the script stage in `vdlc/script.py` keeps planning material out of its prompts and asks Ollama to rewrite flagged narration, and both the script stage and `vdlc/book.py` report any note that still gets through as a warn row instead of failing. `README.md` describes the check.

## Done when
- Narration is flagged when it contains any of the approved planning phrases (case-insensitive, whole words only) or any quotation marks, and clean narration is not flagged.
- The script stage's scene action carries no `[guess: …]` markers and no "Card ids for this scene" lines, and its prompt tells the model that narration tells only the story, with no planning notes and no quotation marks.
- When the first reply is flagged, the script stage asks again with the flagged panel ids and their notes, at most twice; a retry that fails validation ends the retries and the last valid panels are kept, and the script is still written.
- Each panel still flagged produces a `panel <id> narration` warn row with note `planning note: <notes>` in the script report, and the book report adds the same row per flagged script panel after its layout rows, with the PDF and manifest still written and the stage still succeeding.
- README's Quality control section says narration is checked for planning notes and that the script stage asks Ollama to rewrite up to twice, and a test in `tests/test_readme.py` checks that paragraph's key phrase.
- The existing tests still pass.

## Not in scope
- Any change to page geometry, layout rules or the piece 1 layout check.
- The IP blocklist lint and the prompt checks that already exist.
- New dependencies, rendering the PDF back, or any model judging the text; the fixed checks alone decide, and the only model call is the existing Ollama rewrite request.
- The workflow file, the canvas, refs and pictures stages, and the vdlc-plugin skills.

## Open questions
- Dialogue and glosses: the check is defined for narration only. Assumption: dialogue lines and glosses are left untouched.
- Double reporting: both stages warn about the same panel. Assumption: a flagged panel may appear as a warn row in both reports, and neither stage fails because of it.
- Scripts already on disk: no new field or rewrite is implied. Assumption: an existing `book/script.json` is not rewritten unless the script stage runs with `--force`, and the book stage's warn row still surfaces its planning notes when the book is rebuilt.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-lint.md#rules-for-every-piece`
- `docs/vdlc-lint.md#facts-the-plan-must-not-guess`
- `docs/vdlc-lint.md#done`
- `docs/vdlc-lint.md#piece-2`

