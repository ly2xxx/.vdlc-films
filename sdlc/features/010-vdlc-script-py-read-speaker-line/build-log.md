# Build log: 010-vdlc-script-py-read-speaker-line

## Phase 1: Parse spoken dialogue lines

**Status:** done. **Files changed:** `vdlc/script.py`, `tests/test_script.py`.

`dialogue_lines` now skips fully parenthesized stage-direction bullets and, for `Speaker: line (gloss)` bullets, returns only the spoken line; plain and malformed bullets keep their raw text. `scene_prompt` and `validate_panels` pick this up unchanged, and ten tests cover behaviours 1–15 of the spec.

Commands and results:

- `python -m pytest tests/test_script.py -v` (the phase's Verify block): 62 passed.
- With the old `vdlc/script.py` and the new tests: 7 failed, 55 passed, so the new tests catch the old behaviour.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 010-vdlc-script-py-read-speaker-line --phase 1 --full`: exit 0; scope inside the targets, no frozen file touched, contract matches the tag, whole suite 274 passed.
- `dialogue_lines` on ly2xxx/yang_film_studio's real scenes: scene 1 gives `['我原来的公司让我回去了……']` (the stage-direction bullet is dropped); scene 4 gives `['Co-worker 1: Hi dummy [guess]', 'Co-worker 2: Hi dummy [guess]']`, because those bullets have no `(gloss)` and the spec keeps such bullets as raw text.

Deviations from the plan: none. `dialogue_lines` uses the plan's exact body.
