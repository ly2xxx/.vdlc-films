<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-6@900b606 -->
## Summary
Adds the film stage to `vdlc_explain/`: `sound.py` records lines, mixes sound and writes each film’s WAV and timeline; `film.py` renders and checks the two repository films. The new CLI subcommands are `voices`, `sound` and `film`; `vdlc/`, `vdlc_cartoon/`, `vdlc_shows/`, their workflows, templates and requirements remain untouched.

## Behaviour
1. Given a usable map, lines for at least one film returned by `to_make(root)`, and a caller-supplied `speak`, when `voices` runs with `--out DIR`, then `DIR/voices.json` exists with `said` holding each line’s exact `text` and `lines` keyed by line id holding at least `seconds` and `mouth`.
2. Given the same run, when `voices` succeeds, then `DIR/voice/` exists and contains one recording for every line from `speak`.
3. Given `to_make(root)` is empty, when `voices` runs, then it writes neither `DIR/voices.json` nor any file under `DIR/voice/` and returns `(Report, False)`.
4. Given `DIR/voices.json` and `DIR/voice/` where every current line’s `text` equals its `said` text and has a recording, when `sound` runs for each film `f` in `to_make(root)`, then `DIR/f.wav` and `DIR/f.timeline.json` exist.
5. Given a `<film>.timeline.json` written by `sound`, when it is read, then it has the plan keys `film`, `seconds`, `frames`, `scenes`, `lines`, `captions` and `sounds`.
6. Given a scene in that plan, when it is inspected, then its `start` is before its first line’s `start`, its `open` is after its last line’s `end`, and its `end` is after `open`.
7. Given a cue in that plan, when it is inspected, then its value lies between the `start` and `end` of the line whose `from` names that cue.
8. Given any current line’s `text` differs from its `said` text in `DIR/voices.json`, when `sound` runs for that film, then it reports the stale take, writes neither `DIR/<film>.wav` nor `DIR/<film>.timeline.json`, and returns `(Report, False)`.
9. Given `DIR/voices.json` or a recording for a current line is missing, when `sound` runs for that film, then it writes neither `DIR/<film>.wav` nor `DIR/<film>.timeline.json` and returns `(Report, False)`.
10. Given both `everyone` and `developer` are returned by `to_make(root)` and `DIR/everyone.wav`, `DIR/everyone.timeline.json`, `DIR/developer.wav` and `DIR/developer.timeline.json` exist, when `film` runs, then `DIR/<repository>-for-everyone.mp4` and `DIR/<repository>-for-developers.mp4` exist, where `<repository>` is `repository_name(root)`.
11. Given a rendered video whose `frames` differ from its plan’s `frames` by more than one frame, when `film` checks that video, then it reports a length failure, leaves no final `.mp4` for that film, and returns `(Report, False)`.
12. Given a rendered video with no audio stream, when `film` checks that video, then it reports a sound failure, leaves no final `.mp4` for that film, and returns `(Report, False)`.
13. Given a rendered video whose loudness is outside the loudness standard used by the existing show film check, when `film` checks that video, then it reports a loudness failure, leaves no final `.mp4` for that film, and returns `(Report, False)`.
14. Given a rendered video of 10 MB or more, when `film` checks that video, then it reports a size failure, leaves no final `.mp4` for that film, and returns `(Report, False)`.
15. Given `DIR/<film>.wav` or `DIR/<film>.timeline.json` is missing for a film returned by `to_make(root)`, when `film` runs, then it writes no `.mp4` for that film and returns `(Report, False)`.
16. Given `to_make(root)` is empty, when `film` runs, then it writes no `.mp4` and returns `(Report, False)`.
17. Given `vdlc_explain.sound` and `vdlc_explain.film` are not already imported, when `vdlc_explain.__main__` is imported, then neither module appears in `sys.modules`.
18. Given `run(args)` handles `voices`, `sound` or `film`, when it executes, then `vdlc_explain.sound` or `vdlc_explain.film` is imported inside that call rather than at module import.
19. Given `vdlc_cartoon.voices.record`, `vdlc_cartoon.sound.mix` and `vdlc_shows.film.render` are replaced by recording test doubles, when `voices`, `sound` and `film` run, then each corresponding double is called.
20. Given a copy of the pre-change `vdlc/`, `vdlc_cartoon/`, `vdlc_shows/`, `.github/workflows/`, `templates/`, `requirements.txt` and `requirements-cartoon.txt`, when the test compares each old file with the current tracked file, then every old file is byte-for-byte identical.
21. Given the existing test suite, when it runs, then it passes.

## Interfaces
### `vdlc_explain/sound.py`
```python
def voices_repo(root: str | Path, out: str | Path, speak) -> tuple[Report, bool]
def mix(plan: dict[str, Any], folder: Path) -> np.ndarray
def sound_repo(root: str | Path, out: str | Path) -> tuple[Report, bool]
```
`voices_repo` reads the approved lines, passes `speak` unchanged to `vdlc_cartoon.voices.record`, and writes `voices.json` and `voice/` under `out`. `mix` has the same contract as `vdlc_cartoon.sound.mix` and delegates to it. `sound_repo` calls the existing `timeline(made, film, lines, recorded)` from `vdlc_explain/timeline.py`, then writes `<film>.wav` and `<film>.timeline.json`.

### `vdlc_explain/film.py`
```python
def video_name(repository: str, film: str) -> str
def film_repo(root: str | Path, out: str | Path) -> tuple[Report, bool]
```
`video_name` returns `<repository>-for-everyone.mp4` for `film == "everyone"` and `<repository>-for-developers.mp4` for `film == "developer"`. `film_repo` uses `repository_name(root)`, the existing `vdlc_shows.film.render`, and the existing show film checks for length, sound and loudness, plus the size check.

### `vdlc_explain/__main__.py`
```python
def build_parser()
def run(args)
def main(argv)
```
Add subcommands:
```text
python -m vdlc_explain [--root R] voices [--out DIR]
python -m vdlc_explain [--root R] sound [--out DIR]
python -m vdlc_explain [--root R] film [--out DIR]
```
`run` imports `vdlc_explain.sound` and `vdlc_explain.film` only inside its command handling. No existing public names are removed or changed.

### `vdlc_explain/timeline.py`
No new names; piece 5’s existing `timeline(made, film, lines, recorded) -> dict[str, Any]` is reused.

## Out of scope
- Other languages, a 20-second teaser, several guides in one repository, and watching for changes by itself.
- Changing or copying `vdlc/`, `vdlc_cartoon/`, `vdlc_shows/`, their workflows, templates or requirements, or the shows.
- Running, installing or importing the target repository’s code.
- Making claims without a file and an exact quote; logos or real people.
- Committing or posting sound and video.
- Adding a `--film` selector for choosing one film at a time.

## Open questions
- The commands are not told whether to make one film or both at a time. Assumption: each command covers the films returned by `to_make(root)`; when both are returned, both named videos are produced, with no `--film` flag.
- The design gives no thresholds for length, sound and loudness. Assumption: length is within one frame of the plan’s `frames`, sound means a non-empty audio stream, loudness uses the existing show film standard, 10 MB means 10,000,000 bytes, and a failed check removes the failing video and returns false.
- The idea does not say which speaker supplies `speak`. Assumption: `speak` is supplied by the caller so tests use no network or voice model; the production callable is not named in the approved material and must be supplied by the caller.
- The approved material does not say whether line ids are unique across both films. Assumption: they are unique, so one `voices.json` can be keyed by line id for all recorded films.
