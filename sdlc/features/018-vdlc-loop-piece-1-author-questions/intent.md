<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-loop.md#rules-for-every-piece,docs/vdlc-loop.md#facts-the-plan-must-not-guess,docs/vdlc-loop.md#piece-1@a956b53 -->
# Intent: Author questions file

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Authors and quality-control sessions leave open decisions in scene files as `[guess: …]` notes, and in the canvas title when the folder name is only a slug. Those questions are currently scattered across the scenes and the quality-control report, so the author has no single place to answer them and later stages can keep working from guesses. This costs review time and risks a book that ships with unresolved title or story questions.

## Outcome
The book job of the workflow produces `films/<film>/questions.md` on `vdlc/<film>` as the author’s single place to answer open questions, preserving answers and quality-control notes across reruns. The file distinguishes title questions, guess questions and quality-control notes, and the same stage is available as `python -m vdlc questions films/<film>`. The stage belongs in `vdlc/questions.py`; the workflow runs it during the book job, and the pull request surfaces how many questions are still open.

## Done when
- `films/<film>/questions.md` is written and read back in the specified shape, including a title question only when the title node exists and its slug equals the folder name, guess questions from marked scene lines, and note blocks added by quality control.
- Guess questions are one per distinct stripped line matching `GUESS`, in scene then line order, with stable SHA-1-based ids, and equal lines in one scene give one question.
- Re-running keeps existing answers by id and keeps note blocks without `Status: applied`; other blocks are dropped, the file is rewritten, and the report is `ok questions "<n> open, <m> answered"` with exit 0.
- `python -m vdlc questions films/<film>` runs the stage; the book workflow runs it after “Run book” and before the commit; the pull-request job adds `Questions for the author: $OPEN open in films/$FILM/questions.md.` when `OPEN` is above 0.
- README has an **Author questions** paragraph in `## Quality control`, and tests cover the questions module, the workflow step and the README key phrase.
- The existing tests still pass.

## Not in scope
- Auto-answering questions or changing the script, book or story based on answers.
- Creating or editing quality-control note blocks; this piece preserves existing notes.
- Changes to page geometry, the existing book/quality-control/lint rules, or stages outside the named questions step.
- The canvas, refs and pictures stages; Gemini; audio; drawing SVG in the engine; and the vdlc-plugin skills.
- Committing generated MP4/animatic artifacts or adding model calls to the questions stage.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-loop.md#rules-for-every-piece`
- `docs/vdlc-loop.md#facts-the-plan-must-not-guess`
- `docs/vdlc-loop.md#piece-1`

