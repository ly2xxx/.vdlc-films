<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-5@4edb363 -->
## Summary
The VDLC cartoon pipeline gains a voices stage and a sound stage for filmmakers who already have an approved `script.json` and `acting.json`. Those stages write a chosen-voice record, recorded line WAVs, a mixed `sound.wav`, and a 24 FPS `timeline.json` under `cartoon-work/<film>/`, without changing the picture-book flow or the shows.

## Behaviour
1. Given a film with approved `script.json` and `cast.json`, when `python -m vdlc_cartoon voices films/<film>` runs, then it writes `cartoon-work/<film>/voices.json` and one `cartoon-work/<film>/voice/<line>.wav` for every line in `script["lines"]`, in the script's order.
2. Given the `voices` command is given `--out DIR`, when it runs, then the `voices.json` and `voice/<line>.wav` outputs are written under `DIR` instead of `cartoon-work/<film>/`.
3. Given `cast.json` has a speaker entry with `voice`, `pace` or `change`, when `choose(script, cast, root)` runs, then each present field is used before the narrator, card, prop or unseen-person fallback.
4. Given a speaker has no cast choice, when `choose(script, cast, root)` runs, then the narrator is `bm_george` at `0.92`, a prop gets `change: "small"`, an unseen person gets `change: "muffled"`, a card person gets a woman's or man's voice by the card prompt, and every `change` is one of `""`, `"small"`, `"deep"` or `"muffled"`.
5. Given two speakers in a film, when `choose(script, cast, root)` returns, then no two speakers have the same `voice`.
6. Given a script with lines, when `voices_film` records them, then it calls the supplied `speak` function for the script line texts in `script["lines"]` order and writes each line's WAV under `voice/<line>.wav`.
7. Given a recorded `voices.json`, when it is read, then its `lines` map has exactly the script line ids, each entry has `seconds` and `parts`, and each part has `text`, `start` and `end`.
8. Given a recorded line, when its parts and WAV are checked, then the part text preserves the script line's words, the first part starts at `0`, the last part ends at `seconds`, and no sample is clipped.
9. Given the voice packages are available, when `speakers(voices)` is called, then Kokoro is loaded once and the same loaded model is used for every recorded line.
10. Given a `script.json`, `cast.json` or `acting.json` is missing or unreadable, when the relevant `voices` or `sound` command runs, then it reports a fail and exits `2` instead of writing a partial successful result.
11. Given `sound` runs with approved `script.json`, `cartoon/acting.json`, and either `voices.json` or `silent(script)`, when it completes, then it writes `cartoon-work/<film>/sound.wav` and `cartoon-work/<film>/timeline.json`.
12. Given the `sound` command is given `--out DIR`, when it runs, then its outputs are written under `DIR`; without `--out`, they default to `cartoon-work/<film>/`.
13. Given `timeline.json`, when it is read, then it has exactly `{title, end, seconds, frames, panels, lines, sounds}`, with panels as `{id, start, end}`, lines as each script line plus `start`, `end`, `parts`, and sounds as `{at, sound}`.
14. Given a script, when `timeline(script, recorded, acting)` runs, then `FPS` is `24`, the title lasts `2.4` seconds, the first line starts `0.7` seconds after the title, pictures are separated by `0.9` seconds, and a `3` second end card follows the last picture.
15. Given no recorded `voices.json`, when `silent(script)` supplies the stand-in, then timeline and sound can still be built with the `{voices, lines: {id: {seconds, parts: ...}}}` shape and no recorded WAV is required.
16. Given an acting cue with `who: "room"`, `do: "sound"` and `to` one of `SOUNDS`, when timeline is built, then `sounds` contains `{at, sound}` using `moment(line, at)` for that cue.
17. Given a line and an `at` value of `start`, `end`, or a word in the line, when `moment(line, at)` is called, then it returns the line start, line end, or the word's start second respectively.
18. Given a mixed soundtrack, when `mix(plan, folder)` runs, then it uses `film.loud` and each line's `first` frame and `mouth` to place the recorded line in `sound.wav`.
19. Given `vdlc_cartoon/sound.py` is imported, when `SOUNDS` is read, then it contains exactly `footsteps`, `door`, `clunk`, `slither`, `whoosh`, `splash`, `engine`, `birds`, `traffic`.
20. Given each of the nine piece-4 sounds, when its generator is called twice with the same inputs, then the samples are identical every time, shorter than the line track, and quieter than the line track.
21. Given the music track, when RMS is measured inside and outside line intervals, then the music is quieter under the words than outside them.
22. Given `requirements-cartoon.txt`, when it is read, then it starts with `-r requirements.txt` and pins `numpy`, `scipy`, `soundfile`, `kokoro-onnx` and `playwright` with exact `==` versions.
23. Given `.github/actions/cartoon-prepare/action.yml`, when used with `tools: true`, then it prepares Python 3.12, installs `requirements-cartoon.txt`, checks out the shows engine at `3d686ad05851062161a18881fdf57e769f030dbb`, sets `PYTHONPATH`, and installs ffmpeg.
24. Given `.github/workflows/cartoon-tests.yml`, when a pull request is opened or a push reaches `main` or `feature/**`, then it runs `python -m pytest -q tests/cartoon`.
25. Given `tests/cartoon/test_voices.py` runs without the optional packages, then it skips instead of failing; with the packages, it uses a hum `speak` instead of a voice model and checks different voices, `cast.json` first, every script sentence kept, line order, gaps, no clipping, and each sound being short, quiet and deterministic.
26. Given `tests/cartoon/test_timeline.py`, when the usual test suite runs, then it runs without network access, secrets or manual steps.
27. Given the full existing test suite, when it runs after this change, then the existing tests still pass.

## Interfaces
**`vdlc_cartoon/timeline.py`** (new)
```
def work_folder(film_path, out)
FPS = 24
def moment(line, at)
def timeline(script, recorded, acting) -> {title, end, seconds, frames,
    panels: [{id, start, end}],
    lines: [script's line + start, end, parts],
    sounds: [{at, sound}]}
def silent(script)
```

**`vdlc_cartoon/voices.py`** (new)
```
def choose(script, cast, root) -> {name: {voice, pace, change}}
def speakers(voices)
def record(script, voices, speak, folder)
def voices_film(film_path, out, root, speak) -> tuple[Report, bool]
```
`voices.json` shape:
```
{voices, lines: {id: {seconds, parts: [{text, start, end}]}}}
```
`change` is exactly `""`, `"small"`, `"deep"` or `"muffled"`.

**`vdlc_cartoon/sound.py`** (new)
```
SOUNDS = ("footsteps", "door", "clunk", "slither", "whoosh", "splash", "engine", "birds", "traffic")
def mix(plan, folder)
def sound_film(film_path, out) -> tuple[Report, bool]
```
`SOUNDS` has one generator function per value; exact generator signatures are under Open questions.

**`vdlc_cartoon/__main__.py`** (change)
```
def build_parser() -> argparse.ArgumentParser
def main(argv: list[str] | None = None) -> int
```
`build_parser()` gains `voices` and `sound` subcommands; each takes `film` and optional `--out DIR`. `main()` dispatches to `voices_film` or `sound_film` and keeps the existing `0` / `1` / `2` exit behaviour.

**`requirements-cartoon.txt`** (new)
```
-r requirements.txt
```
plus exact `==` pins for `numpy`, `scipy`, `soundfile`, `kokoro-onnx` and `playwright`.

**`.github/actions/cartoon-prepare/action.yml`** (new)
Prepares Python 3.12, `requirements-cartoon.txt`, the shows engine at `3d686ad05851062161a18881fdf57e769f030dbb`, `PYTHONPATH`, and with `tools: true` ffmpeg.

**`.github/workflows/cartoon-tests.yml`** (new)
Uses `cartoon-prepare` and runs `python -m pytest -q tests/cartoon` on pull requests and on `main` and `feature/**`.

**Tests**
`tests/cartoon/test_timeline.py` is in the usual suite. `tests/cartoon/test_voices.py` skips without the optional packages and hums instead of speaking when they are present.

## Out of scope
- Chinese voices, YouTube, paid pictures or video, and Gemini.
- Changing `vdlc/`, `vdlc-github-book.yml`, `templates/vdlc-book.yml`, `requirements.txt`, the picture-book flow, Bounce Back or Safe Mode.
- Rewriting the approved script or adding lines.
- Using `voice.record` or `film.mix` for one host and an audience.
- Committing `cartoon-work/` outputs or posting a film anywhere.

## Open questions
- The exact pinned versions in `requirements-cartoon.txt` are not named; assumption: use the versions proven in the prototype, with exact `==` pins.
- The `sound` command's full arguments are not shown; assumption: it accepts the same optional `--out DIR` as `voices` and defaults to `cartoon-work/<film>/`.
- The nine sound generator function names and signatures, and the quiet-music helper name, are not stated; assumption: one deterministic generator per `SOUNDS` value plus a music helper at `sfx.RATE`, used only by `mix` and the tests.
- The exact woman's/man's voice ids and the card-prompt mapping are not named; assumption: use the Kokoro voice ids proven in the prototype.
- The approved design does not state explicit return types for `work_folder`, `moment`, `silent`, `speakers`, `record` or `mix`; assumption: they return the shapes named in this spec, with `tuple[Report, bool]` for `*_film`.
- Empty `script["lines"]` and the case of more speakers than distinct voices are not specified; assumption: empty lines produce an empty `voices.json` `lines` map, no line WAVs, and a timeline with empty `lines` and `sounds`, and `choose` reports an input error if it cannot make all voices different.
