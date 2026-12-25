<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-5@57bcc9a -->
# Intent: VDLC cartoon voices and sound

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
People making VDLC cartoon films can approve the book's words and the acting, but they cannot hear the result: there are no chosen voices, recorded lines, sound effects, music, or timed soundtrack. Without those, a film cannot be assembled or checked against its pictures, and each film must be voiced and timed by hand, with no deterministic guard that the book's words, order and gaps survive. This piece gives the cartoon pipeline a voiced, timed sound stage while keeping the existing picture-book flow and shows untouched.

## Outcome
Once done, an approved `script.json` and `acting.json` can be turned into a voiced, timed soundtrack under `cartoon-work/<film>/`: `voices.json` with chosen voices and recorded line parts, `voice/<line>.wav`, `sound.wav`, and `timeline.json` that places panels, lines and sounds at 24 FPS. The new work belongs in `vdlc_cartoon/timeline.py`, `vdlc_cartoon/voices.py`, and `vdlc_cartoon/sound.py`, with the `voices` and `sound` commands, `requirements-cartoon.txt`, the shared `cartoon-prepare` action, and `cartoon-tests.yml`. The book's words stay word for word, added lines stay marked and droppable, a person approves the lines before recording, and all sound-stage outputs remain run artifacts that are never committed or posted.

## Done when
- `python -m vdlc_cartoon voices films/<film> [--out DIR]` chooses each speaker's `voice`, `pace` and `change` with `cast.json` first, otherwise narrator `bm_george` at 0.92, a woman's or man's voice by card prompt, a prop's `small`, an unseen person's `muffled`, and all different; it loads Kokoro once and writes `cartoon-work/<film>/voices.json` plus `voice/<line>.wav`, with every approved script line spoken in order, its `seconds` and timed `parts`, and nothing clipped.
- `python -m vdlc_cartoon sound films/<film>` writes `cartoon-work/<film>/sound.wav` and `timeline.json` with `{title, end, seconds, frames, panels, lines, sounds}`, 24 FPS, a 2.4 s title, 0.7 s before the first line, 0.9 s between pictures and a 3 s end card; `timeline.py` supplies `work_folder`, `FPS`, `moment`, `timeline` and `silent`, and the mix uses `film.loud` with each line's `first` frame and `mouth`.
- `sound.py` has the nine piece-4 sounds made from noise and tones, plus quiet music that is darker where the words are; each sound is short, quiet and the same every time.
- `requirements-cartoon.txt` lists `-r requirements.txt` and pins numpy, scipy, soundfile, kokoro-onnx and playwright exactly; `.github/actions/cartoon-prepare/action.yml` prepares Python 3.12, those packages, the shows engine at its named commit, `PYTHONPATH` and, with `tools: true`, ffmpeg; `cartoon-tests.yml` runs `python -m pytest -q tests/cartoon` on pull requests and on `main` and `feature/**`.
- `test_timeline.py` runs in the usual suite; `test_voices.py` skips without the packages and hums instead of speaking, checking different voices, `cast.json` first, every sentence kept, order, gaps, nothing clipped, and each sound short, quiet and the same every time.
- The existing tests still pass.

## Not in scope
- Chinese voices, YouTube, paid pictures or video, and Gemini.
- Changing `vdlc/`, `vdlc-github-book.yml`, `templates/vdlc-book.yml`, `requirements.txt`, the picture-book flow, or Bounce Back and Safe Mode.
- Rewriting the approved script or adding lines; using `voice.record` or `film.mix` for one host and an audience; committing the cartoon-work outputs; posting a film anywhere.

## Open questions
- The exact pinned versions in `requirements-cartoon.txt` are not named; assume the versions proven in the prototype are used.
- The `sound` command's full arguments are not shown; assume it accepts the same optional `--out DIR` as `voices` and defaults to `cartoon-work/<film>/`.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-cartoon.md#rules-for-every-piece`
- `docs/vdlc-cartoon.md#facts-the-plan-must-not-guess`
- `docs/vdlc-cartoon.md#done`
- `docs/vdlc-cartoon.md#piece-5`

