<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-loop.md#rules-for-every-piece,docs/vdlc-loop.md#facts-the-plan-must-not-guess,docs/vdlc-loop.md#done,docs/vdlc-loop.md#piece-5@6d0fbe1 -->
# Intent: VDLC loop piece 5: silent animatic

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Authors and reviewers of a film have no way to watch the planned book as a timed silent preview; shot durations, camera moves and narration timing exist only as data. Without a rendered animatic they must infer pacing from stills and the shot plan, which slows feedback and makes timing problems expensive to catch late.

## Outcome
The engine gains a silent-animatic stage in `vdlc/animatic.py` that turns the film’s panels, shot plan and narration into an MP4, with a CLI command and a workflow job that uploads the result as the `animatic` artifact. The MP4 remains a run artifact and is not committed; the pull request tells reviewers where the artifact is.

## Done when
- `python -m vdlc animatic films/<film> [--force]` writes `book/<slug>-animatic.mp4` from the panels, `book/shots.json` and the narration, using the approved frame fallback, zoom/pan expression, SRT timing, segment and concat behavior; missing shots exits 2, missing ffmpeg reports `fail animatic "ffmpeg not found"` and exits 1, and success reports `ok animatic "<file>, <n> shots, <t> s"`.
- Workflow job `animatic`, displayed as `7 · Silent animatic`, needs resolve and qc, runs only when qc succeeded, installs ffmpeg, runs `shots` then `animatic --force`, uploads the `animatic` artifact and commits with `STAGE: animatic`.
- Workflow job `pull-request` becomes `8 · ✋ Open the pull request`, needs resolve, qc and animatic, and its body says `Silent animatic: the animatic artifact of run <id>.` when the animatic job succeeded.
- README adds the silent animatic stage under `## What it does` and an animatic bullet under Outputs.
- `tests/test_animatic.py` covers commands, zoom, SRT and, when ffmpeg is available, one real render checking 960×720 and total length; workflow tests are updated.
- The existing tests still pass.

## Not in scope
Audio, the canvas, refs and pictures stages, Gemini, drawing SVG in the engine, and the vdlc-plugin skills. The animatic MP4 stays a run artifact rather than committed content, and the existing book, lint and QC rules are not redesigned.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-loop.md#rules-for-every-piece`
- `docs/vdlc-loop.md#facts-the-plan-must-not-guess`
- `docs/vdlc-loop.md#done`
- `docs/vdlc-loop.md#piece-5`

