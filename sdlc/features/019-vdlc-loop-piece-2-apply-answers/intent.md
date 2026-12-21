<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-loop.md#rules-for-every-piece,docs/vdlc-loop.md#facts-the-plan-must-not-guess,docs/vdlc-loop.md#done,docs/vdlc-loop.md#piece-2@68cd714 -->
# Intent: Apply author answers

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The author can answer open questions in `films/<film>/questions.md`, but the engine does not yet apply those answers before writing the script. The answered title, guesses and notes stay unused, so the generated script can diverge from the author's intent and the author has to hand-edit scenes or answer again. This costs review time and makes the resulting book less trustworthy.

## Outcome
A new answers stage in `vdlc/answers.py`, run by `python -m vdlc answers films/<film>` and by the workflow before the script stage, applies answered questions and marks each applied one `Status: applied`. Title answers update the canvas title, simple guess answers clear the resolved marker, other guess answers make validated changes to the intended scene, and note answers become author notes that the script prompt follows. Missing, stale or invalid answers produce warnings rather than blocking the film; unanswered and already-applied questions are left alone.

## Done when
- With no questions file, `answers` reports `ok answers "no questions"` and exits 0; otherwise only questions with an answer and no `Status: applied` are applied, and each applied question is rewritten with `Status: applied`.
- A `title` answer replaces only the title part of the title node heading, keeps any `" · …"` suffix, and is accepted only as one line of 1–80 characters.
- `guess` answers `yes`, `keep` or `correct` (any case, trailing `.!` ignored) remove `[guess…]` from that line only; other answers use validated Ollama changes, get one retry after an invalid reply, and then add `warn question <id> "answer not applied: <reason>"` with the file unchanged.
- A `note` answer is appended as `- <question> <answer>` under `## Author notes` in the scene file, creating the section when missing, and `scene_prompt` includes the notes when the section exists; a line no longer found gives `warn question <id> "line changed"`.
- The workflow's `script` job runs the answers step before `Run script` and forces the script when answers changed scenes or `story.canvas`; the README documents answering questions and that equal lines in one scene share one question, with tests covering the new module, prompt, workflow and README.
- The existing tests still pass.

## Not in scope
- Changing how questions are collected or rendered, beyond the README clarification about equal lines sharing one question.
- Other VDLC loop pieces, the canvas, refs and pictures stages, Gemini, audio, drawing SVG in the engine, or the vdlc-plugin skills.
- Redesigning existing stages or changing the report, exit-code or model-call conventions the earlier pieces established.

## Open questions
- The design requires a title answer to be one line of 1–80 characters but does not name the failure row; assume an invalid title answer is not applied and adds `warn question <id> "answer not applied: <reason>"`, leaving its status unchanged.
- The design says only questions with an answer and no `Status: applied` are applied; assume an answered question already marked `Status: applied` is silently skipped, and an empty answer is treated as unanswered with no warning.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-loop.md#rules-for-every-piece`
- `docs/vdlc-loop.md#facts-the-plan-must-not-guess`
- `docs/vdlc-loop.md#done`
- `docs/vdlc-loop.md#piece-2`

