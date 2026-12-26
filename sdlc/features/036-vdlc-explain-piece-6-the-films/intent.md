<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-6@5d67028 -->
# Intent: Explain piece 6 — the films

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
A repository’s explain guide can be read and its lines and drawings planned, but there is no film to watch. The audience and the product owner get no finished video from the explain pipeline, so the explanation stops at text and stills instead of becoming the short, shareable films this piece is meant to provide.

## Outcome
The new `vdlc_explain/` package gains the film stage: it records the lines, mixes voices with sounds and music, and renders two films — one for everyone and one for developers — with scenes and movements timed to the words. The existing book, cartoon and show code stays untouched.

## Done when
- Running `voices` writes `voices.json` in `--out` with each line’s `said` text and `lines` holding seconds and mouth, plus the recordings under `voice/`.
- Running `sound` writes `<film>.wav` and `<film>.timeline.json` in `--out`; a line changed since its recording stops `sound` instead of using the stale take.
- Running `film` writes `<repository>-for-everyone.mp4` and `<repository>-for-developers.mp4`, each checked for length, sound, loudness and size under 10 MB.
- A scene lasts as long as its lines, and movements are timed to the words that name them.
- `__main__.py` imports `sound` and `film` only inside `run`; the cartoon’s voices, sounds and music and the shows’ mix and renderer are reused, with no existing film, cartoon or show step changed.
- The existing tests still pass.

## Not in scope
- Other languages, a 20-second teaser, several guides in one repository, and watching for changes by itself.
- Changing or copying `vdlc/`, `vdlc_cartoon/`, `vdlc_shows/`, their workflows, templates or the shows.
- Running, installing or importing the target repository’s code; making claims without a file and an exact quote; committing or posting sound and video; logos or real people.

## Open questions
- The commands are not told whether to make one film or both at a time. Assumption: they cover the films that have lines and produce both named videos for the repository.
- The design says films are checked for length, sound and loudness but gives no thresholds. Assumption: each check compares against the plan and the existing mix’s loudness standard, and a failed check stops the film.
- The idea does not say which speaker supplies `speak`. Assumption: the already-approved lines and plan decide the speakers, and `speak` is supplied by the caller so tests use no network or voice model.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-explain.md#rules-for-every-piece`
- `docs/vdlc-explain.md#facts-the-plan-must-not-guess`
- `docs/vdlc-explain.md#done`
- `docs/vdlc-explain.md#piece-6`

