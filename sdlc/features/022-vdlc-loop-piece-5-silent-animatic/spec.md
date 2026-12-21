<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-loop.md#rules-for-every-piece,docs/vdlc-loop.md#facts-the-plan-must-not-guess,docs/vdlc-loop.md#done,docs/vdlc-loop.md#piece-5@3664312 -->
## Summary
Add a silent-animatic stage in `vdlc/animatic.py` that renders the film’s panels, `book/shots.json` and narration to `book/<slug>-animatic.mp4`, exposed as `python -m vdlc animatic films/<film> [--force]`. Wire it into the workflow as job `7 · Silent animatic`, upload the MP4 as the `animatic` artifact, move the pull-request job to `8 · ✋ Open the pull request`, and update README and tests. The MP4 remains a run artifact and is never committed.

## Behaviour
1. Given a film with `book/shots.json`, panels and a script, when `python -m vdlc animatic films/<film>` runs, then it writes `book/<slug>-animatic.mp4` and reports `ok animatic "<file>, <n> shots, <t> s"`, where `<file>` is the repository-relative MP4 path, `<n>` is the number of shots, and `<t>` is the total seconds.
2. Given the CLI invocation includes `--force`, when parsed, then the `animatic` subcommand accepts it and calls `animatic_film(..., force=True)`.
3. Given `book/shots.json` is absent, when the CLI animatic command runs, then it exits 2 and does not create or replace the MP4.
4. Given `ffmpeg` is not on `PATH` and `book/shots.json` is present, when `animatic_film` runs, then it returns a report containing a `fail` row with item `animatic` and detail `ffmpeg not found`, returns `False`, and the CLI exits 1.
5. Given a panel whose illustration file is readable by `vdlc.book._load_illustration`, when the panel’s frame is prepared, then that illustration is used as the frame input instead of the JPEG or white fallback.
6. Given no readable illustration but `book/pictures/<panel>.jpg` exists, when the panel’s frame is prepared, then that JPEG is used as the frame input.
7. Given neither a readable illustration nor `book/pictures/<panel>.jpg`, when the panel’s frame is prepared, then the input is the white `lavfi` source `color=c=white:s=960x720`.
8. Given `zoom_expr(move, n)`, when the move is a hold, then `z` is `1`; when it is a zoom-in, then `z` is `min(1+0.15*on/n,1.15)`; when it is a zoom-out, then `z` is `max(1.15-0.15*on/n,1)`.
9. Given `zoom_expr(move, n)`, when the move is a pan, then `z` is `1.15` and the `x` expression moves across the frame as `on` advances.
10. Given shots and a script, when `srt(shots, script)` is called, then it returns standard SRT text with one cue per shot in shot order, cue start and end times equal to cumulative shot durations, and cue text equal to that shot’s narration.
11. Given `segment_command(frame, zoom, frames, output)`, then it returns the Facts segment command as a list: `ffmpeg -y -i <frame>` with the scale/pad/zoompan/format filter, `-frames:v <frames>`, `-c:v libx264`, and the segment output path.
12. Given `concat_command(list_file, subtitles, output)`, then it returns the Facts concat command as a list: `ffmpeg -y -f concat -safe 0 -i <list_file>` with `-vf subtitles=<subtitles>`, `-c:v libx264`, `-pix_fmt yuv420p`, `-movflags +faststart`, and the final output path.
13. Given rendering succeeds, when `animatic_film` runs, then it writes segments, the concat list and subtitles in a temporary folder first and writes the final MP4 at `book/<slug>-animatic.mp4`.
14. Given `.github/workflows/vdlc-github-book.yml`, then job id `animatic` has display name `7 · Silent animatic`, needs `resolve` and `qc`, and runs only when `needs.qc.result == 'success'`.
15. Given the `animatic` workflow job, then it installs ffmpeg with `sudo apt-get install -y ffmpeg`, runs `python -m vdlc shots "films/${{ needs.resolve.outputs.film }}"`, then `python -m vdlc animatic "films/${{ needs.resolve.outputs.film }}" --force` with the engine on `PYTHONPATH`.
16. Given the `animatic` workflow job, then it uploads an artifact named `animatic` for the generated MP4 and its commit step sets `STAGE: animatic`; the generated MP4 remains ignored by `*.mp4`.
17. Given the workflow file, then job `pull-request` has display name `8 · ✋ Open the pull request`, needs `resolve`, `qc` and `animatic`, and keeps the existing pull-request `if` behaviour.
18. Given `needs.animatic.result == 'success'`, when the pull-request body is built, then it contains `Silent animatic: the animatic artifact of run <id>.` with the current run id; otherwise it omits that sentence.
19. Given qc failed, when the workflow simulation reaches `animatic`, then `animatic` is skipped.
20. Given qc succeeded and animatic failed, when the workflow simulation reaches `pull-request`, then `pull-request` is not skipped and its body omits the animatic sentence.
21. Given `README.md`, when read, then `## What it does` names the silent animatic stage and Outputs has an animatic bullet; `tests/test_readme.py` asserts the key phrase `silent animatic`.
22. Given `tests/test_animatic.py`, when run without ffmpeg, then the command, zoom and SRT tests run without network access; when ffmpeg is available, one real render asserts width 960, height 720 and total duration equal to the shot-plan total.
23. Given `tests/test_workflow.py`, then `EXPECTED_NAMES` includes `7 · Silent animatic` and `8 · ✋ Open the pull request`, and the pull-request tests use the new needs and body behaviour.
24. Given the full pytest suite, when run, then all existing tests still pass.

## Interfaces

**`vdlc/animatic.py` (new)**
- `def zoom_expr(move: str, n: int) -> tuple[str, str, str]:` returns the `(z, x, y)` ffmpeg zoompan expression strings.
- `def srt(shots: list[dict], script: dict) -> str:` returns SRT text; `script` is the parsed script object from `vdlc.book._read_script`.
- `def segment_command(frame: str | Path, zoom: tuple[str, str, str], frames: int, output: str | Path) -> list[str]:` returns the ffmpeg segment command as an argument list.
- `def concat_command(list_file: str | Path, subtitles: str | Path, output: str | Path) -> list[str]:` returns the ffmpeg concat command as an argument list.
- `def animatic_film(film_path: str | Path, force: bool = False, run=subprocess.run) -> tuple[Report, bool]:`
  - Raises `FileNotFoundError` when `book/shots.json` is absent, which the CLI maps to exit 2.
  - Returns `(Report, False)` with `fail animatic "ffmpeg not found"` when ffmpeg is not on `PATH`.
  - On success returns `(Report, True)` with `ok animatic "<file>, <n> shots, <t> s"`.

**`vdlc/__main__.py`**
- Import `animatic_film` from `vdlc.animatic`.
- `def build_parser() -> argparse.ArgumentParser:` adds subcommand `animatic` with positional `film` and `--force` (`action="store_true"`).
- `def main(argv: list[str] | None = None) -> int:` adds the branch calling `animatic_film(args.film, force=args.force)`.

**`.github/workflows/vdlc-github-book.yml`**
- New job id `animatic`, display name `7 · Silent animatic`, needs `resolve` and `qc`, condition only when `needs.qc.result == 'success'`.
- Steps install ffmpeg, run `shots`, run `animatic --force`, upload artifact `animatic`, and commit with `STAGE: animatic`.
- Job id `pull-request` display name becomes `8 · ✋ Open the pull request`; needs `resolve`, `qc`, `animatic`; existing pull-request `if` behaviour retained; body adds the animatic sentence only when `needs.animatic.result == 'success'`.

**`README.md`**
- Add the silent animatic stage under `## What it does`.
- Add an Outputs bullet for the animatic MP4 run artifact.
- Do not add a new `##` heading.

**Tests**
- New `tests/test_animatic.py` covering commands, zoom, SRT, and one real render when ffmpeg is available.
- Update `tests/test_workflow.py` (`EXPECTED_NAMES`, pull-request tests) and `tests/test_readme.py` for the README key phrase.

## Out of scope
Audio, the canvas, refs and pictures stages, Gemini, drawing SVG in the engine, and the vdlc-plugin skills. The animatic MP4 is not committed, `.gitignore` keeps `*.mp4`, and the existing book, lint and QC rules are not redesigned. No new `##` README heading is added.

## Open questions
None.
