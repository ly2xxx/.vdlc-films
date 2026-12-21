<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md@416cbdc -->
## Approach

Make the smallest change in `dialogue_lines`: ignore fully parenthesized stage-direction bullets and, for bullets matching `- Speaker: line (gloss)`, return only the stripped `line`; leave plain or malformed bullets as raw text as today. `scene_prompt` and `validate_panels` already consume `dialogue_lines`, so their derived expected lines and matching become spoken-line based without signature changes, and `tests/test_script.py` is extended to prove every required parsing and matching behaviour.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| Dialogue bullets in `- Speaker: line (gloss)` form yield the speaker and the spoken line, with the gloss not included in the spoken line. | 1, 2, 5, 6 (the speaker label is parsed only to remove it; `dialogue_lines` returns only spoken lines, per the spec interface) | Phase 1 |
| Dialogue bullets that are parenthesized stage directions are ignored when deriving expected dialogue. | 3, 4, 8 | Phase 1 |
| Panel dialogue validation compares the model’s spoken lines, in order, to the parsed spoken lines from the scene Dialogue bullets only. | 7, 9, 10, 11, 12, 13, 14, 15 | Phase 1 |
| `tests/test_script.py` covers speaker/line/gloss parsing, stage-direction bullets, and matching on the spoken line only. | 1–15 | Phase 1 |
| The existing tests still pass. | All existing `tests/test_script.py` cases remain unchanged in behaviour | Phase 1 |

## Phase 1: Parse spoken dialogue lines

<!-- phase: 1 -->
<!-- targets: vdlc/script.py, tests/test_script.py -->
<!-- frozen: tests/conftest.py -->

**Goal:** `dialogue_lines` returns parsed spoken lines for `Speaker: line (gloss)` bullets, ignores fully parenthesized stage-direction bullets, and keeps raw text for malformed/plain bullets; validation and prompts consume those parsed lines.

**Changes:**
- `vdlc/script.py`: change only the body of `dialogue_lines(section: str) -> list[str]`; keep its name, parameter, return type, and no new public names. Preserve the current split/strip/`"- "` handling, then apply these rules in order:
  - If `text` is empty, skip it as today.
  - If `text.startswith("(") and text.endswith(")")`, skip it as a stage-direction bullet.
  - Try `match = re.fullmatch(r"([^:]+):\s*(.+?)\s*\(([^()]*)\)", text)`.
  - If `match` and `match.group(2).strip()` is non-empty, append only `match.group(2).strip()` and continue.
  - Otherwise append the stripped raw `text` as today. `re` is already imported; no dependency changes.
  - Exact replacement body:
    ```python
    def dialogue_lines(section: str) -> list[str]:
        lines = []
        for line in (section or "").splitlines():
            stripped = line.strip()
            if not stripped.startswith("- "):
                continue
            text = stripped[2:].strip()
            if not text:
                continue
            if text.startswith("(") and text.endswith(")"):
                continue
            match = re.fullmatch(r"([^:]+):\s*(.+?)\s*\(([^()]*)\)", text)
            if match:
                spoken = match.group(2).strip()
                if spoken:
                    lines.append(spoken)
                    continue
            lines.append(text)
        return lines
    ```
- `vdlc/script.py`: do not change `scene_prompt` or `validate_panels` signatures or structures; both already call `dialogue_lines(scene.dialogue)`. Do not change the raw `Dialogue:` block in `scene_prompt` or any JSON/Markdown schema.
- `tests/test_script.py`: add the tests below near `test_dialogue_lines_preserves_bullets` and the existing `validate_panels` tests. Use the existing `vault`, `_film`, `_scene`, `_panel`, `_line`, `blocklist`, `json`, `re`, and `pytest` imports/helpers; do not modify `tests/conftest.py`.

**Definition of done:**
- [ ] `tests/test_script.py`, test `test_dialogue_lines_parses_speaker_line_and_gloss`: no fixture; assert `dialogue_lines("- Dad: 你好 (Hello.)") == ["你好"]`, and assert `dialogue_lines("- Dad: 你好 (Hello.)\n- Mum: 再见 (Goodbye.)") == ["你好", "再见"]`; proves behaviours 1–2 and that speaker and gloss are excluded.
- [ ] `tests/test_script.py`, test `test_dialogue_lines_omits_stage_direction_bullets`: no fixture; assert `dialogue_lines("- (Dad turns to camera)") == []`, and assert `dialogue_lines("- (Dad turns to camera)\n- Dad: 你好 (Hello.)") == ["你好"]`; proves behaviours 3–4.
- [ ] `tests/test_script.py`, test `test_dialogue_lines_keeps_plain_and_malformed_bullets`: no fixture; assert `dialogue_lines("- 你好") == ["你好"]`, `dialogue_lines("- Dad: 你好") == ["Dad: 你好"]`, `dialogue_lines("") == []`, and `dialogue_lines("intro\n- \n") == []`; proves behaviours 5–7.
- [ ] `tests/test_script.py`, test `test_scene_prompt_bullets_use_parsed_spoken_lines(vault)`: use `film = _film()` and `scene = _scene(film, dialogue="- (Dad turns to camera)\n- Dad: 你好 (Hello.)")`; call `prompt = scene_prompt(scene, film, "T", "L", [])`; run `match = re.search(r"\(the bullets are: (\[.*?\])\)", prompt)`; assert `match is not None`, `json.loads(match.group(1)) == ["你好"]`, and `"Dad" not in match.group(1)`, `"Hello." not in match.group(1)`, `"(Dad turns to camera)" not in match.group(1)`; proves behaviour 8. Uses the existing `vault` fixture; no teardown.
- [ ] `tests/test_script.py`, test `test_validate_panels_accepts_parsed_spoken_lines_in_order(vault)`: parametrize `dialogue` over `["- Dad: 你好 (Hello.)\n- Mum: 再见 (Goodbye.)", "- Dad: 你好 (Hello.)\n- (Dad turns to camera)\n- Mum: 再见 (Goodbye.)"]`; build `scene = _scene(film, dialogue=dialogue)` and two panels with dialogue `[{"speaker": "Dad", "line": "你好", "gloss": "Hello."}]` and `[{"speaker": "Mum", "line": "再见", "gloss": "Goodbye."}]`; assert `validate_panels(scene, {"panels": panels}, film, blocklist(film.root)) == panels`; proves behaviours 9–10. Uses `vault`; no teardown.
- [ ] `tests/test_script.py`, test `test_validate_panels_accepts_empty_dialogue_when_only_stage_direction(vault)`: `scene = _scene(_film(), dialogue="- (Dad turns to camera)")`; one panel via `_panel(scene, 1)` with empty dialogue; assert `validate_panels(...) == panels`; proves behaviour 11. Uses `vault`; no teardown.
- [ ] `tests/test_script.py`, test `test_validate_panels_rejects_dialogue_when_only_stage_direction(vault)`: same stage-direction-only scene; one panel with `[{"speaker": "Dad", "line": "你好", "gloss": "Hello."}]`; assert `pytest.raises(ScriptValidationError)` around `validate_panels(...)`; proves behaviour 12. Uses `vault`; no teardown.
- [ ] `tests/test_script.py`, test `test_validate_panels_rejects_speaker_or_gloss_in_spoken_line(vault)`: parametrize `line` over `["Dad: 你好", "你好 (Hello.)"]`; `scene = _scene(_film(), dialogue="- Dad: 你好 (Hello.)")`; one panel with `{"speaker": "Dad", "line": line, "gloss": "Hello."}`; assert `pytest.raises(ScriptValidationError)`; proves behaviour 13. Uses `vault`; no teardown.
- [ ] `tests/test_script.py`, test `test_validate_panels_rejects_parsed_spoken_line_order_mismatch(vault)`: `scene = _scene(_film(), dialogue="- Dad: 你好 (Hello.)\n- Mum: 再见 (Goodbye.)")`; one panel with dialogue lines `["再见", "你好"]` and valid speakers/glosses; assert `pytest.raises(ScriptValidationError)`; proves behaviour 14. Uses `vault`; no teardown.
- [ ] `tests/test_script.py`, test `test_validate_panels_ignores_speaker_label_for_matching(vault)`: `scene = _scene(_film(), dialogue="- Dad: 你好 (Hello.)")`; one panel with `{"speaker": "Mum", "line": "你好", "gloss": "Hello."}`; assert `validate_panels(...) == panels`; proves behaviour 15. Uses `vault`; no teardown.
- [ ] Run `python -m pytest tests/test_script.py -v`; expected exit code 0 with all existing and new tests passing.

**Verify:**
```bash
python -m pytest tests/test_script.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks

- The parsing regex could accidentally include gloss text or leave the speaker in the spoken line. `test_dialogue_lines_parses_speaker_line_and_gloss`, `test_validate_panels_rejects_speaker_or_gloss_in_spoken_line`, and existing `test_validate_panels_accepts_valid_reply` catch this.
- Stage-direction detection might be ordered after the speaker regex or might only strip one side. `test_dialogue_lines_omits_stage_direction_bullets` and the stage-direction validation tests catch this.
- Malformed bullets such as `- Dad: 你好` might be parsed instead of preserved raw. `test_dialogue_lines_keeps_plain_and_malformed_bullets` catches this.
- The raw `Dialogue:` block in `scene_prompt` still contains stage directions and glosses by design; the derived bullet-list test targets only `the bullets are: ...` so it does not incorrectly require raw prompt removal.
- Existing script-generation tests rely on `dialogue_lines`; running the full `tests/test_script.py` in the Verify block proves they still pass.

## Open questions

None.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/010-vdlc-script-py-read-speaker-line/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/010-vdlc-script-py-read-speaker-line`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

