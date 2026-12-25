<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-2@834636f -->
# Intent: Read the book and find the people

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
A finished picture book has panels, words and drawings, but nothing yet says which people appear in each panel, what they look like, or which parts of a drawing are people, background, foreground or props. Without that, later cartoon steps cannot cast consistent voices or animate the right figures, and the identification would have to be redone by hand for every film. This wastes review effort and puts the cartoon pipeline at risk of guessing.

## Outcome
The finished book can be read by the cartoon pipeline as panels with their words and drawings, and a reviewable `films/<film>/cartoon/cast.json` identifies the people, their voices and the names present in each panel. The people and the rest of each drawing can be recovered and redrawn from the same parts, while unknown people are kept still and flagged rather than guessed. The work lives in the new `vdlc_cartoon/` package, may import `vdlc` but never the reverse, and does not change the picture-book flow or the shows. Output belongs in `films/<film>/cartoon/` on the `cartoon/<film>` branch.

## Done when
- `python -m vdlc_cartoon cast films/<film>` reads a finished book and writes `cartoon/cast.json` under `films/<film>/cartoon/` with `people`, `voices`, and each panel's names.
- The book is available as panels with their words and drawings; if the book or drawings are missing, the command exits 2 and says to finish the book first.
- Each drawing yields its people with place, colours, arms and mouth, and the rest as `background`, `front` and named `props`; redrawing those parts produces the same shapes and colours, and tests cover the three books' expected counts (65 people in 36 of 44 drawings; the eight listed close-ups and landscapes have none) without network, keys, voice model or browser.
- Speakers join their card (`Sister, possessed` becomes `sister`), people are named by shirt colour matched to the kit or the panel's card list, and anything unnameable becomes `extra-1` with a `warn` row and no movement.
- An existing `cartoon/cast.json` is kept, so a person's or Claude's corrections survive a rerun.
- The existing tests still pass.

## Not in scope
- Recording or filming the cartoon, animating named people, or generating sound and video; those outputs and posting are outside this piece.
- Changing `vdlc/`, `vdlc-github-book.yml`, `templates/vdlc-book.yml` or `requirements.txt`, or changing Bounce Back and Safe Mode.
- Adding, rewriting or re-voicing the book's narration or glosses, and adding lines marked `"added": true`.
- Chinese voices, YouTube, paid pictures or video, Gemini, or any voice-model use in this piece.
- Automatically guessing or animating people that cannot be named; they remain `extra-1` and still.

## Open questions
- What should happen if `cast.json` already exists but the book or drawings changed? Assumption: keep the existing file authoritative and do not overwrite it; the user removes or edits it when regeneration is wanted.
- If more than one person cannot be named, how are they labelled? Assumption: they receive stable `extra-N` names in panel order, each with a `warn` row, and stay still.
- If a speaker's card name and shirt colour disagree with the panel's cast list, which wins? Assumption: use the explicit card or panel match when it is unambiguous; conflicting evidence becomes `extra-1` with a warning rather than a guess.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-cartoon.md#rules-for-every-piece`
- `docs/vdlc-cartoon.md#facts-the-plan-must-not-guess`
- `docs/vdlc-cartoon.md#done`
- `docs/vdlc-cartoon.md#piece-2`

