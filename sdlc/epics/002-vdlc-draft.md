# VDLC sketch draft, README and plugin: status

Design: [`docs/vdlc-draft.md`](../../docs/vdlc-draft.md) · Base branch: `main` · State: in progress

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: Sketch-draft backend | 008-vdlc-draft-piece-1-sketch-draft | #56 | #61 | merged |
| 2: Workflow backend and README | | | | planned |
| 3: vdlc-github plugin (repo `ly2xxx/vdlc-github`, outside the pipeline) | | | | planned |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

Start piece 2 (design merged in PR 55, piece 1 in PR 61).

## Deviations and follow-ups

- Piece 1: deviations: report crop path resolved relative to `film.root`; Gemini blocked-term entries also get `backend`; extra downscale test; draft line wraps at `text_width`. Ollama review concerns: unreadable sketch crashes (fixed in piece 2); `existing`-only books read "mixed" (fixed in piece 2); entry shapes tested via the implementation's own helpers; blocked-term backend, empty-sketch and no-sketch-field branches untested. No live run yet.
