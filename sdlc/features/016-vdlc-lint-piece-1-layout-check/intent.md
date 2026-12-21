<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-lint.md#rules-for-every-piece,docs/vdlc-lint.md#facts-the-plan-must-not-guess,docs/vdlc-lint.md#piece-1@87ae5fc -->
# Intent: Layout check in the book stage

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The book stage lays out the title, narration, dialogue, glosses, pictures and illustrations without checking whether they collide. An author or reviewer can ship a page where text sits on other text or artwork, or crosses the caption box, and the report gives no warning. They find the defect only by opening the PDF and looking, which costs review time and lets a broken page through.

## Outcome
Once this is done, the book stage reports text that overlaps other text, a picture, the illustration, or the caption box border as `warn` rows. The report names the title page or affected panel, while the PDF and manifest are still written and the stage still succeeds. The author sees layout problems in the same report as the existing overflow warnings.

## Done when
- The book stage reports text overlapping text, a picture or the illustration, and text overlapping the caption box without lying wholly inside it, as `warn` rows named `title page layout` or `panel <id> layout`.
- Overlap is judged with the 0.01 pt tolerance, and each problem appears once, in order.
- The fixture film, an illustrated page with Chinese dialogue and a gloss, and a three-line title produce no layout warn rows.
- With the caption-to-dialogue gap reduced to 8, an illustrated page containing `Dad: 你好` reports `panel p1 layout` with `dialogue crosses the caption box border`.
- The `## Quality control` section of `README.md` gains its paragraph on the book stage's layout check, and `tests/test_readme.py` checks its key phrase.
- The existing tests still pass.

## Not in scope
- Changing page geometry, such as sizes, gaps or fonts; the existing 18 pt caption-to-dialogue gap is only named.
- The workflow file; the canvas, refs and pictures stages; the vdlc-plugin skills.
- Rendering the PDF back, adding a dependency, or using a model to judge layout.
- Making layout problems fail the stage or changing the exit codes.
- Piece 2, rewriting the script with Ollama.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-lint.md#rules-for-every-piece`
- `docs/vdlc-lint.md#facts-the-plan-must-not-guess`
- `docs/vdlc-lint.md#piece-1`

