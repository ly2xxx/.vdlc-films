# VDLC author loop, character kit and animatic: status

Design: [`docs/vdlc-loop.md`](../../docs/vdlc-loop.md) · Base branch: `main` · State: in progress

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: Author questions file | 018-vdlc-loop-piece-1-author-questions | #121 | #126 | merged |
| 2: Apply author answers | | | | planned |
| 3: Character kit and cast page | | | | planned |
| 4: Shot plan | | | | planned |
| 5: Silent animatic | | | | planned |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

Review: Yang asked Claude to review and merge every pull request of this epic
when it is green (Dec 21, 2026), the design included.

Decisions (Yang, Dec 21, 2026): answers in `films/<film>/questions.md` on the
branch; the kit shared in `cards/kit/`; the animatic MP4 as a run artifact
only.

## Next

Start piece 2.

## Deviations and follow-ups

- The vdlc-plugin skills (vdlc-github-book) need updating outside the pipeline:
  answering questions (after piece 2), drawing kits (after piece 3), the job
  numbers 7 and 8 (after piece 5).
- Piece 1: deviations: a malformed title node gives no title question (caught `ScriptValidationError`); the PR-body question line is its own paragraph; extra tests (round trip, the PR step's count run in bash). Ollama review concerns (test gaps): guess tests reuse the module's `GUESS`; no test of a QC note plus the question paragraph together; `Status: open` notes untested; README didn't mention that equal lines share a question (piece 2 fixes the wording). Claude reviewed and merged PR 126.
