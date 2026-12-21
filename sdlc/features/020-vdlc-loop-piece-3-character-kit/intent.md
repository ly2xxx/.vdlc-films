<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-loop.md#rules-for-every-piece,docs/vdlc-loop.md#facts-the-plan-must-not-guess,docs/vdlc-loop.md#done,docs/vdlc-loop.md#piece-3@9eff8ba -->
# Intent: Character kit and cast page

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Readers meet the story’s characters and props only inside panels, with no cast page that introduces them before the book begins. The studio also has no shared, validated place for one SVG per card, so missing, oversized, malformed, linked or unsupported kit files can keep the cast page absent or let an unsafe asset approach the book. This costs the author a clear cast introduction and costs quality control a deterministic way to warn about kit files without blocking the book.

## Outcome
Characters and props selected by the script can have shared kit SVGs at `cards/kit/<card-id>.svg`. A new `vdlc/kit.py` validates those SVGs against the approved size, tag, entity, parse, size and link rules. When at least one selected character or prop has a problem-free kit, `vdlc/book.py` adds a Cast page after the title page and records the cast in the manifest; problem kits are warned about and left out.

## Done when
- `vdlc/kit.py` defines `KIT_MAX_BYTES = 200_000`, the approved `ALLOWED_TAGS`, `kit_path(root, card_id)` and `svg_problems(path)` with the approved problem messages for size, entities, unreadable SVG, disallowed elements and links; it imports nothing from `vdlc/book.py`.
- The book PDF, when at least one selected character/prop has a problem-free kit, has a Cast page after the title page with a 2 × 3 grid continuing past six, each kit scaled into its cell and labelled by the card’s front-matter `name` or its id; without such kits it has no Cast page.
- Panel page numbers shift by the cast page count, `finish_page("cast")` is used, and the manifest’s `cast` list names each selected card and its `cards/kit/<id>.svg` path or `null`.
- The report shows `ok cast "<k> of <n> cards have a kit"` with missing ids when any lack kits, and `warn card <id> kit "<problem>"` for problematic kits, leaving those kits out of the page.
- The README has a **Character kit** paragraph in `## Quality control`, checked by `tests/test_readme.py`; `tests/test_kit.py` and the cast tests in `tests/test_book.py` cover the named behaviors.
- The existing tests still pass.

## Not in scope
Drawing or authoring kit SVGs in the engine; per-film copies of kits; changing the reference-sheet, picture, canvas or other workflow stages beyond the cast page above; adding a kit CLI subcommand or workflow job not named by Piece 3; Gemini, audio, the canvas, refs and pictures stages; the vdlc-plugin skills; a new README `##` heading.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-loop.md#rules-for-every-piece`
- `docs/vdlc-loop.md#facts-the-plan-must-not-guess`
- `docs/vdlc-loop.md#done`
- `docs/vdlc-loop.md#piece-3`

