# VDLC sketch draft, README and plugin: status

Design: [`docs/vdlc-draft.md`](../../docs/vdlc-draft.md) · Base branch: `main` · State: complete

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: Sketch-draft backend | 008-vdlc-draft-piece-1-sketch-draft | #56 | #61 | merged |
| 2: Workflow backend and README | 009-vdlc-draft-piece-2-workflow-backend | #63 | #68 | merged |
| 3: vdlc-github plugin (repo `ly2xxx/vdlc-plugin`, outside the pipeline) | (none) | (none) | ly2xxx/vdlc-plugin#1 | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

Epic complete (Dec 21, 2026): 256 tests pass on main. Before the first live run: add `OLLAMA_API_KEY` (and `GEMINI_API_KEY` for real pictures, else a sketch draft); create environment `vdlc-review` with required reviewers; allow GitHub Actions to create pull requests; create the `vdlc` label.

## Deviations and follow-ups

- Piece 1: deviations: report crop path resolved relative to `film.root`; Gemini blocked-term entries also get `backend`; extra downscale test; draft line wraps at `text_width`. Ollama review concerns: unreadable sketch crashes (fixed in piece 2); `existing`-only books read "mixed" (fixed in piece 2); entry shapes tested via the implementation's own helpers; blocked-term backend, empty-sketch and no-sketch-field branches untested. No live run yet.
- Piece 2: deviations: resolve step keeps reading the issue body with `jq` (an existing test pins it), falling back to `ISSUE_BODY`; `test_final_job_opens_pr_and_uploads_artifact` now asserts the title through `PR_TITLE`. Ollama review concerns: an issue line like `image_backend: gemini extra` falls back to `auto` instead of failing; every `OSError` while saving a sketch is reported as "unreadable sketch"; PR title tests check the script text, not an executed branch. No live run yet.
- Piece 3: Claude could not create repos from the cloud session, so Yang created `ly2xxx/vdlc-plugin` (not `vdlc-github`); the plugin keeps the name `vdlc-github`. Skills not yet run against a live book run.
