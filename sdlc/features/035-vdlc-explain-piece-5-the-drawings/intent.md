<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-5@7e79a16 -->
# Intent: The drawings for the explain guide

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
People reading an explain guide can follow the map and the spoken lines, but they cannot see the parts of the repository, the traveller's path or the order in which pictures would appear. Without drawings and a timing plan, the guide stays a script, the owner cannot check that the pictures match the claims, and the later film has nothing visual to build on.

## Outcome
A mapped repository with lines can produce a set of still drawings and the moments at which each is taken. The drawings cover the test's notebook, belt, machines, gate and booth, stamp and stage under any label, plus rooms, desk and a talk between two; a labelled traveller changes after each part, captions sit at the bottom, and labels always fit. The drawing and timing code belongs in `vdlc_explain/stage.py` and `vdlc_explain/timeline.py`; `stills` and the explain work use it, and the explain tests run in their own workflow.

## Done when
- The `stills [--out FOLDER]` command writes a guide's still drawings for a mapped repository with lines, and `explain-work` uses those stills when no output folder is given.
- The drawings include the test's parts under any label and the new rooms, desk and talk-between-two parts; `look` selects from a fixed set, and an unknown look is a plain box.
- The traveller is one of `page`, `letter`, `coin`, `box`, `photo`, `message`, `table`, has a face, and visibly changes after each part; captions are one phrase at the bottom, clear of the faces.
- Text is measured with the font, shrinks to a minimum and then breaks into two rows, never cut or drawn over; every text box stays inside its shape, and a belt shows at most three machines and moves along.
- `timeline.py` provides `silent(lines)` and `timeline(map, film, lines, recorded)` for placing scenes, lines, captions and sounds, and `explain-tests.yml` runs `tests/explain` with the cartoon's packages, skipping only package-dependent tests with `skipif`; the tests cover the longest labels, 2 and 6 stops, no decisions, one part, and every text box inside its shape.
- The existing tests still pass.

## Not in scope
- Recording voices, mixing sound and making the final video; this piece prepares the drawings and the timing only.
- New drawing styles beyond the fixed `look` set, several guides in one repository, a 20-second teaser, other languages, or watching for changes by itself.
- Changes to `vdlc`, `vdlc_cartoon`, their workflows, templates, requirements and shows.

## Open questions
- The idea does not say where `stills` writes without `--out`; assumed to be the explain work folder, not the repository.
- "Changes visibly after each part" does not define the visual change; assumed one fixed, recognisable change per part, within the fixed `look` set.
- The idea says `timeline.py` is built here but does not say whether later steps consume it in this piece; assumed it is built and tested here, while voices, sound and video remain outside this piece.
- "The test's drawings as parts that take any label" could mean copying forms or reusing them as drawing parts; assumed the forms are reused as drawing parts with labels supplied by the map and lines, and no existing test drawing files are changed.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-explain.md#rules-for-every-piece`
- `docs/vdlc-explain.md#facts-the-plan-must-not-guess`
- `docs/vdlc-explain.md#done`
- `docs/vdlc-explain.md#piece-5`

