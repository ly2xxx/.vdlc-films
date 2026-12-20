# VDLC picture book: status

Design: [`docs/vdlc-book.md`](../../docs/vdlc-book.md) · Base branch: `main` · State: complete

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: Vault loader and check | 001-vdlc-book-piece-1-vault-loader | #3 | #8 | merged |
| 2: Canvas from a sketch photo | 002-vdlc-book-piece-2-canvas-from | #10 | #15 | merged |
| 3: Script | 003-vdlc-book-piece-3-script | #17, #19 (re-plan) | #23 | merged |
| 4: Reference sheets | 004-vdlc-book-piece-4-reference-sheets | #25 | #30 | merged |
| 5: Scene pictures and consistency check | 005-vdlc-book-piece-5-scene-pictures | #32 | #37 | merged |
| 6: Book PDF and manifest | 006-vdlc-book-piece-6-book-pdf | #39 | #42 | merged |
| 7: The stepped workflow | 007-vdlc-book-piece-7-stepped-workflow | #44, #51, #53 (re-verify) | #48 | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

Epic complete (Dec 20, 2026): 199 tests pass on main. Before the first live run: add `GEMINI_API_KEY`; create environment `vdlc-review` with required reviewers; allow GitHub Actions to create pull requests; optionally set `VDLC_*` variables.

## Deviations and follow-ups

- Piece 1: no plan deviations. Ollama review concerns carried into piece 2: missing film folder exits 0; tests may write to the real job summary; prop prompt reads every table row. Its PyYAML 6.0.5 concern was wrong (CI installed it).
- Piece 2: test fix in phase 4 (force test kept the real source photo); only the first character/prop per page is linked; `--force` checks the old canvas. Live vision call not yet exercised (piece 7).
- Piece 3: first plan put the raw scene file in the prompt; 2A's transcription names a blocklisted person, so the design was clarified (PR 18) and the feature re-planned (#19). Test helper puts Dialogue bullets in replies. Live text-model call not yet exercised (piece 7).
- Piece 4: deviation: report note "generated after N redraw(s)" on retries. Ollama review concerns: model-call exceptions crash without a summary (piece 5 design now requires handling them); prop vision prompt lists forms but not the card text; scalar `face_refs` treated as empty; no test for `--force` when all redraws fail. Live Gemini/vision calls not yet exercised (piece 7).
- Piece 5: deviations: `_prop_row` returns the card's full Form table row (prop_forms gives names only); vision prompt scores 10 when nothing to compare; a blocked term in redraw issues stops the remaining panels. Review concerns: malformed-reply and sheet-in-images paths not directly tested. Live calls not yet exercised (piece 7).
- Piece 6: deviations: A5 MediaBox test compares with reportlab's A5 floats (plan expected 420x595); missing scene layer gives null; extra Han wrap test. Review concerns left open: invalid UTF-8 script/checks raises instead of exit 2; Han glosses can't be italic in STSong-Light.
- Piece 7: deviations: `issues` types [opened, labeled]; model-variable fallbacks; film name validated in `resolve`; commits add all of `cards/`; commits run on failure. Two gate bugs found by Ollama's review were fixed before merge (failed stage resumed by next gate; rejected gate bypassed with a later `start`). Open: issue runs for the same film from two issues can race in `resolve`.
