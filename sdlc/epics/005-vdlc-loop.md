# VDLC author loop, character kit and animatic: status

Design: [`docs/vdlc-loop.md`](../../docs/vdlc-loop.md) · Base branch: `main` · State: in progress

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: Author questions file | | | | planned |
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

Start piece 1 once the design is merged.

## Deviations and follow-ups

- The vdlc-plugin skills (vdlc-github-book) need updating outside the pipeline:
  answering questions (after piece 2), drawing kits (after piece 3), the job
  numbers 7 and 8 (after piece 5).
