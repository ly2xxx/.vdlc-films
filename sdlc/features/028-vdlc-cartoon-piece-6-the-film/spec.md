<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-6@bd1f8c1 -->
## Summary
Adds a film step to `vdlc_cartoon` that builds a 1280×720 stage from the finished book, cast, acting plan and timeline, and renders either review stills or the MP4. It adds the `film` command while leaving the picture book flow, the shows and the approved words unchanged.

## Behaviour
1. Given a finished film folder with the required prior outputs, when `python -m vdlc_cartoon film films/<film>` runs without `--stills`, then it writes `<story-name>-cartoon.mp4` through `vdlc_shows.film.render` under the work folder and returns 0 when the step report is clean.
2. Given `--out DIR` is passed without `--stills`, when the command runs, then the MP4 work artifact is written under `DIR`, and no MP4 or sound file is written under `films/<film>/cartoon/`.
3. Given `--out` is omitted without `--stills`, when the command runs, then the MP4 work artifact is written under `cartoon-work/<film>/`.
4. Given `--stills`, when the command runs, then it writes `films/<film>/cartoon/stills/<panel>.jpg` for every panel in the script timeline without sound or MP4, and it does not require recorded voices or `sound.wav`.
5. Given missing required data for the requested mode, when the command runs, then it raises `CartoonInputError`, reports the failure, returns 2, and writes no partial output for that mode.
6. Given any half-second moment `t` in the timeline of any of the three copied test books, when `Stage(book, cast, acting, plan).svg(t)` is drawn, then the result is a valid 1280×720 frame.
7. Given the same moments, when drawn, then backgrounds extend past the page’s sides and foot and the camera stays on the page at the page’s edges.
8. Given the same moments, when drawn, then every person’s head is wholly inside the frame.
9. Given a person whose book drawing ends at the waist, when drawn at any `t`, then legs are drawn down to what they stand behind.
10. Given any person whose name is not `extra-N`, when `t` advances across the film, then that person breathes, blinks and turns; given `extra-N`, when `t` advances, then that figure’s drawing stays still.
11. Given a line with `mouth` values in `plan`, when a frame at `t` is drawn, then only the people named by that line’s `who` split on `+` have mouth openness following `mouth`, all other mouths stay closed, and a narrator line moves no mouth.
12. Given a conversation panel, when a line is being spoken, then the camera leans in on that line’s speaker.
13. Given a look cue, when `t` is at or after the cue and before the next look cue or 0.3 s after its line, then the person’s look matches the cue.
14. Given the boundary after a look cue, when `t` reaches the next look cue or 0.3 s after its line, then the previous look is no longer applied.
15. Given a face cue, when `t` is at or after the cue and before the next face cue, then the person’s face matches the cue.
16. Given the next face cue, when `t` reaches it, then the previous face is replaced.
17. Given a panel with exactly one speaker from `cast.json` missing from the drawing and an unnamed figure with two eyes and a mouth, when that speaker’s line is drawn, then that figure takes the speaker and its mouth follows the line.
18. Given a caption for a line, when drawn, then it has at most two rows, the speaker’s name is above the line, the currently spoken word is lit, and the caption box lies wholly inside 1280×720.
19. Given the title card or end card, when drawn, then it uses reportlab’s `VeraBd.ttf`.
20. Given every visual camera, person or prop cue in `acting.json`, when `Stage.svg(t)` is drawn at the cue’s moment, then the named person or prop does the cue’s `do` to `to` as stated.
21. Given `shoot(stage, moments)` with non-empty `moments`, when Chrome is available, then it draws on four Chrome pages using `channel="chrome"` or the `VDLC_CHROME` path and returns the frames in the same order as `moments`.
22. Given `shoot(stage, [])`, when called, then it returns an empty list without launching Chrome.
23. Given `tests/cartoon/test_stage.py`, when run on the three copied books, then it checks every half second and passes the stage checks in criteria 6–20 without network, secrets, voice model or manual steps.
24. Given `tests/cartoon/test_frames.py`, when run, then it passes with the drawing faked without Chrome and, where Chrome is installed, also performs one real Chrome drawing using `channel="chrome"` or `VDLC_CHROME`.
25. Given the existing test suite, when run, then all existing tests still pass.

## Interfaces

### `vdlc_cartoon/stage.py`
```python
from typing import Any

class Stage:
    def __init__(
        self,
        book: dict[str, Any],
        cast: dict[str, Any],
        acting: dict[str, Any],
        plan: dict[str, Any],
    ) -> None: ...

    def svg(self, t: float) -> str: ...
```
`Stage` is browser-free. `svg(t)` returns the SVG markup for the 1280×720 frame at second `t`.

### `vdlc_cartoon/frames.py`
```python
from pathlib import Path
from typing import Any

from PIL import Image
from vdlc.report import Report
from vdlc_cartoon.stage import Stage

def shoot(stage: Stage, moments: list[float]) -> list[Image.Image]: ...

def stills_film(film_path: str | Path) -> tuple[Report, bool]: ...

def film_film(
    film_path: str | Path,
    out: str | Path | None = None,
) -> tuple[Report, bool]: ...
```
`shoot` returns the drawn RGB frames in `moments` order. `stills_film` writes stills only. `film_film` writes the MP4 through `vdlc_shows.film.render`.

### `vdlc_cartoon/__main__.py`
`build_parser() -> argparse.ArgumentParser` and `main(argv: list[str] | None = None) -> int` gain the `film` command:

```python
film = commands.add_parser("film", help="Render the cartoon film or its review stills.")
film.add_argument("film")
film.add_argument("--out", help="Where the video goes; cartoon-work/<film> without it.")
film.add_argument("--stills", action="store_true", help="Write review stills without sound.")
```
`main` dispatches `args.command == "film"` to `stills_film(args.film)` when `--stills` is present, otherwise to `film_film(args.film, args.out)`.

## Out of scope
- Changes to `vdlc/`, `vdlc-github-book.yml`, `templates/vdlc-book.yml`, `requirements.txt`, or the shows’ appearance and sound.
- New narration, new glosses, or unapproved added lines; the film keeps the book’s words and already-approved lines exactly.
- Recording voices, mixing sound, planning acting, editing lines, or changing cast and timeline behaviour; the film step consumes those outputs.
- Chinese voices, YouTube, paid pictures or video, Gemini.
- Posting a film anywhere, or committing sound and video artifacts.
- Changing the picture book flow or redefining pieces 1–5 beyond adding the `film` command.

## Open questions
The approved design does not name the image type returned by `shoot`; the assumption is one RGB Pillow image per moment. It also does not say whether `--stills` suppresses the MP4; the assumption is that `--stills` selects stills only and writes no MP4.
