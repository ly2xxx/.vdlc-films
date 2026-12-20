<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-5@e8a650c -->
# Intent: Scene pictures and consistency checks

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The book pipeline stops at script and reference sheets, so nobody can see each panel as a finished picture or judge whether the story reads visually. Without pictures, the creator cannot approve the book’s visual flow, and face, prop, or style drift only surfaces during manual review. That costs rework and delays before the book can be assembled.

## Outcome
The `pictures` stage draws every script panel into `book/pictures/<panel-id>.jpg`, using the panel’s scripted shot, the linked cards’ prompt text, style tokens, layer palette, negative terms, and reference images. It scores each picture against its reference sheets, redraws failures with feedback, records `book/checks.json`, and reports pass/fail per panel without crashing on model errors. The stage fits the existing one-module-per-command layout as `vdlc/pictures.py`.

## Done when
- Running `python -m vdlc pictures films/<film>` writes one JPEG per script panel under `films/<film>/book/pictures/<panel-id>.jpg`, reusing existing pictures unless `--force` or `--panel <id>` is passed.
- Each drawn panel uses its shot plus linked character and prop prompt text, style tokens, layer palette, negative terms, and reference images made of the panel’s character/prop sheets plus the previous panel’s picture in the same scene; aspect comes from the style card.
- `VDLC_VISION_MODEL` scores each picture as JSON with `face`, `prop`, `style`, `story` (0–10) and `issues`; a panel passes only when every score is at least 7, and a failing picture is redrawn with the issues appended up to 2 times.
- `book/checks.json` records `{panel-id: {scores, issues, attempts, passed}}`, the report has a row per panel, and the command exits 1 if any panel failed.
- The run stops before exceeding `VDLC_MAX_IMAGES` (default 40) image calls; model or generation exceptions count as failed attempts with the error as the issue so the report is always emitted; a panel card with no reference sheet is bad input and exits 2.
- The existing tests still pass.

## Not in scope
- Assembling the final book or changing the script, scenes, cards, canvas, or existing reference sheets.
- Redrawing or validating reference sheets themselves.
- Repo-wide exclusions: video, audio, local ML models, R2/S3 upload, Kling/Veo/Flow, private-repo gates, or changing the SDLC workflows.

## Open questions
- What exactly does “save_sheet_jpeg-style saving” imply for panel dimensions? Assumption: keep the generated aspect from the style card, convert to RGB, save JPEG quality 85 atomically; do not apply the reference sheet’s 1536×1024 fit.
- Does `--panel <id>` accept one panel or several? Assumption: it targets one panel id and bypasses the exists check only for that panel.
- Which picture is “the previous panel’s picture”? Assumption: the prior panel in script order within the same scene; the first panel has none.
- Does `VDLC_MAX_IMAGES` count image-generation calls only, or vision calls too? Assumption: it counts picture-generation calls only.
- What counts as “a panel card with no sheet”? Assumption: any character or prop used by the panel whose card has no usable `face_refs`/`refs` path is bad input, rather than generating a sheet during this stage.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-book.md#rules-for-every-piece`
- `docs/vdlc-book.md#facts-the-plan-must-not-guess`
- `docs/vdlc-book.md#done`
- `docs/vdlc-book.md#piece-5`

