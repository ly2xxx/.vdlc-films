<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-6@e802967 -->
# Intent: Cartoon Piece 6: The Film

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The people producing a VDLC cartoon have approved lines, cast, acting, voices and mixed sound, but no way to see the finished piece as a film; they can only inspect files and reports. That costs review time and lets camera, caption, motion and still-frame defects reach later handoff. They need a deterministic film and stills step that turns the approved pieces into a watchable cartoon without changing the book, the shows or the approved words.

## Outcome
A finished film folder can be rendered as a 1280×720 cartoon film and review stills, with the book’s drawings, approved words, camera, character motion, captions, cues and sound behaving as approved. This belongs in `vdlc_cartoon/stage.py` and `vdlc_cartoon/frames.py`; the picture book flow, the shows and the approved words stay unchanged.

## Done when
- `python -m vdlc_cartoon film films/<film> [--out DIR] [--stills]` works; `--stills` writes `films/<film>/cartoon/stills/<panel>.jpg` without sound, and the film path writes `<story-name>-cartoon.mp4` through `vdlc_shows.film.render`; sound and video remain run artifacts and are never committed.
- The stage renders a valid 1280×720 frame at second `t`, and the stage test checks every half second of the three books: valid frame, on the page, heads whole, captions fit, only the speaker talks, and each cue does what it says.
- Backgrounds extend past the page’s sides and foot while the camera stays on the page at its edges; people the book ends at the waist get legs; everybody breathes, blinks and turns; `extra-N` stays still; the speaker’s mouth follows the sound; conversation camera leans in on the speaker; looks last until the next look or 0.3 s after their line, faces until the next face; an unnamed two-eye-and-mouth figure takes the one speaker missing from the picture.
- Captions have at most two rows, light the spoken word, show the speaker’s name above, and a title card and end card use reportlab’s `VeraBd.ttf`.
- Frames are drawn on four Chrome pages (`channel="chrome"` or `VDLC_CHROME`), and `test_frames.py` covers drawing faked and once with Chrome where it is installed.
- The existing tests still pass.

## Not in scope
- Changes to `vdlc/`, `vdlc-github-book.yml`, `templates/vdlc-book.yml`, `requirements.txt`, or the shows’ appearance and sound.
- New narration, new glosses, or unapproved added lines; the film keeps the book’s words and already-approved lines exactly.
- Recording voices, mixing sound, planning acting, editing lines, or changing cast and timeline behavior; the film step consumes those outputs.
- Chinese voices, YouTube, paid pictures or video, Gemini.
- Posting a film anywhere, or committing sound and video artifacts.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-cartoon.md#rules-for-every-piece`
- `docs/vdlc-cartoon.md#facts-the-plan-must-not-guess`
- `docs/vdlc-cartoon.md#done`
- `docs/vdlc-cartoon.md#piece-6`

