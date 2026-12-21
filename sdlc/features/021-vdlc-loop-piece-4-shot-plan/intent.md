<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-loop.md#rules-for-every-piece,docs/vdlc-loop.md#facts-the-plan-must-not-guess,docs/vdlc-loop.md#done,docs/vdlc-loop.md#piece-4@04c4949 -->
# Intent: VDLC loop piece 4: shot plan

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Film authors and the downstream animatic pipeline have a finished script and book but no committed per-panel timing or camera-move plan. Without it, each panel’s duration and movement must be guessed later, which risks uneven pacing and repeated manual rework.

## Outcome
Each film has a committed `book/shots.json` containing one shot for every script panel, with a whole-second duration from 2 to 8 and a camera move from the approved set. Ollama supplies the plan when it returns valid JSON; otherwise a deterministic default keeps the workflow moving. The work most likely belongs in `vdlc/shots.py`, with a `shots` CLI subcommand and the same report and exit behavior as the other stages.

## Done when
- `vdlc/shots.py` provides the approved shot-planning behavior: the five moves, 2–8 whole seconds, prompt, validation, default plan, and film runner.
- `python -m vdlc shots films/<film> [--force]` writes or reuses `book/shots.json` with `film`, `source`, total `seconds`, and `shots` in script order; an existing file is reused unless forced or the panel IDs changed.
- A valid Ollama reply gives every panel exactly once in script order with the exact keys, whole seconds 2–8, and an allowed move; invalid output gets one retry.
- If the reply is still invalid or `chat` raises `OSError`/`ValueError`, the default plan is written and the report has a `warn shots "<reason>; default plan"` row; the default uses `seconds = min(8, max(3, round(words / 3)))` from narration and move `hold`, and a successful plan reports `ok shots "<n> shots, <t> s"`.
- README Outputs has a bullet for `films/<film>/book/shots.json`, and `tests/test_shots.py` covers this piece.
- The existing tests still pass.

## Not in scope
- Rendering the animatic MP4, any video or audio, or executing camera moves.
- Changing script, pictures, book layout, QC, canvas, refs or lint behavior beyond reading the script.
- Gemini, drawing SVG in the engine, or the vdlc-plugin skills.
- New README `##` headings or manifest fields outside the shot plan.

## Open questions
- What should happen when `book/shots.json` exists but cannot be read or has no panel list? Assumption: treat it as changed and replan; if replanning fails, write the default plan.
- Should narration edits that keep the same panel IDs invalidate an existing plan? Assumption: no; reuse it unless `--force` or the panel IDs change, matching the approved design.
- The README key phrase for the new Outputs bullet is not named. Assumption: use the `films/<film>/book/shots.json` path as the phrase tested by `tests/test_readme.py`.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-loop.md#rules-for-every-piece`
- `docs/vdlc-loop.md#facts-the-plan-must-not-guess`
- `docs/vdlc-loop.md#done`
- `docs/vdlc-loop.md#piece-4`

