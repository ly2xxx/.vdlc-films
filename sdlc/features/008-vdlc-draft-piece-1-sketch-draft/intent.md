<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-draft.md#rules-for-every-piece,docs/vdlc-draft.md#facts-the-plan-must-not-guess,docs/vdlc-draft.md#piece-1@73045ea -->
# Intent: Sketch-draft backend for VDLC books

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
A film maker or reviewer without a `GEMINI_API_KEY`, or one who wants to iterate without image-model cost, cannot currently run `refs`, `pictures` and `book` to get a readable draft. The pipeline depends on Gemini image generation or stops before producing a book, so story, panels and layout cannot be reviewed from the notebook sketches at zero image cost.

## Outcome
The `vdlc` package supports a sketch image backend selected by `VDLC_IMAGE_BACKEND` (`auto`, `gemini`, `sketch`). With sketch active, `refs`, `pictures` and `book` produce a readable `book.pdf` from existing scene sketch crops without any model image call or image cost; Gemini behavior remains unchanged when selected or available, and invalid backend settings are input errors. The changes most likely belong in the existing `vdlc` configuration, refs, pictures, book and CLI modules.

## Done when
- `VDLC_IMAGE_BACKEND` defaults to `auto`, resolves to `gemini` only when `GEMINI_API_KEY` is set and non-empty and otherwise to `sketch`, accepts explicit `sketch`, and makes both `gemini` without a key and any unknown value exit 2 with a message naming `GEMINI_API_KEY` or the invalid setting.
- In sketch mode, `refs` emits the sketch-draft `backend` warning and one `ok` row per selected card with note "sketch draft: no sheet", makes no `generate`/`chat` call, leaves card files byte-identical, and still exits 2 when `book/script.json` is missing.
- In sketch mode, `pictures` reads each panel's scene sketch crop in script order and writes `book/pictures/<panel-id>.jpg` as RGB JPEG q85, keeping aspect ratio and scaling down only so the longer side is at most 1536 px; panels in one scene share that scene's crop, the crop is never modified, no model is called, missing or absent scene sketches fail that panel with issue "no sketch for scene <id>" and exit 1, existing pictures are kept unless `--force` or `--panel` names them, new checks entries are `{"scores": {}, "issues": [], "attempts": 0, "passed": true, "backend": "sketch"}`, and a kept picture keeps its previous `checks.json` entry when present and otherwise gets `"backend": "existing"` with `passed` true.
- In gemini mode, `pictures` behavior is unchanged except every checks entry gains `"backend": "gemini"`; `book` records top-level `"backend"` as `gemini`, `sketch` or `mixed` from the page checks (a missing backend counts as `gemini`) and adds the title-page line "Sketch draft: pictures are the notebook sketches" and a report warning whenever the value is not `gemini`.
- Tests in `tests/` cover config, refs, pictures, book and main with the `vault` fixture and `monkeypatch` for keys/backend, no network, no keys, and no additional image-model cost; tests that expect Gemini calls set `GEMINI_API_KEY` or the backend first.
- The existing tests still pass.

## Not in scope
- Claude-drawn SVG pictures, an `ANTHROPIC_API_KEY`, or any other model-drawn fallback.
- Video, moving the workflow into a reusable workflow, or changing the workflow's pinned job names, `needs`, environments and gate conditions.
- Any call to an sdlc repository.
- Changing the `canvas` or `script` stages; they remain unchanged and still use Ollama.
- Redesigning Gemini image generation or changing existing Gemini behavior beyond adding `"backend": "gemini"` to checks.
- Updating `README.md`; the inaccurate statement about images in git is not addressed by Piece 1.

## Open questions
- The design facts note that `README.md` currently says no full-size images go in git, which is inaccurate, but Piece 1 does not name README changes. Assumption: correcting README is outside this piece and will be handled separately.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-draft.md#rules-for-every-piece`
- `docs/vdlc-draft.md#facts-the-plan-must-not-guess`
- `docs/vdlc-draft.md#piece-1`

