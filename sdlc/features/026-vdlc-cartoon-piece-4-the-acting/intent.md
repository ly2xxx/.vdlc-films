<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-4@441b373 -->
# Intent: The acting plan

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
With the book’s lines and cast settled, a cartoon still has no instruction for how each panel should be played: who looks, points or reacts, what props move, where the camera goes, and when room sounds land. Without that, piece 5 has no reliable source for animating the scenes, and a model’s unusable suggestion could stall the film or produce acting that contradicts the book. The cost is rework, unclear review, and no dependable way to know whether a film can be made from the current script.

## Outcome
Every film with a script and cast can get a checked acting plan at `cartoon/acting.json`, produced through the `acting` command in `vdlc_cartoon/acting.py`. The plan gives each panel a camera move and timed cues for named people, props, and room sounds, using only what the script, cast, cards and drawings can play; a model may propose it, but deterministic validation decides. If no valid proposal arrives, a default plan keeps the film possible, and an existing plan is kept while it still fits the lines. The picture-book flow, the shows, and the recorded-word rules are unchanged.

## Done when
- `python -m vdlc_cartoon acting films/<film> [--force]` writes `cartoon/acting.json` with the approved plan shape, and the command reports success or failure with exit 0/1/2.
- Plan validation accepts only playable cues and names, caps each panel at 8 cues, and reports the first unplayable thing as an `ActingError`.
- The default plan needs no model, is valid for all three books, makes people look at the speaker or right for an unseen voice, sets faces from moods, chooses sounds from narration words, and follows `book/shots.json` or pushes in when it is absent.
- A model plan gets one retry with the reasons; if it still fails, the default is written with a `warn` row; an existing plan is kept while it fits the current lines and made again otherwise.
- `read_acting` rechecks an edited plan, and `tests/cartoon/test_acting.py` covers the three-book default, each refusal, the retry, the fallback, and a plan for other lines.
- The existing tests still pass.

## Not in scope
Piece 4 stops at the checked plan: it does not record voices, render frames, film, or post anything, and it does not implement piece 5’s sounds. Nothing in `vdlc/`, `vdlc-github-book.yml`, `templates/vdlc-book.yml`, `requirements.txt`, or the shows is edited. Chinese voices, YouTube, paid pictures or video, and Gemini remain out of scope.

## Open questions
- The plan’s `source` values are not named in the approved shape; assume it records how the plan was obtained, such as model, default fallback, or an existing plan kept, and leave the exact labels to the spec.
- The room-sound vocabulary belongs to piece 5; assume piece 4 records and validates sound cues without adding sound generation.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-cartoon.md#rules-for-every-piece`
- `docs/vdlc-cartoon.md#facts-the-plan-must-not-guess`
- `docs/vdlc-cartoon.md#done`
- `docs/vdlc-cartoon.md#piece-4`

