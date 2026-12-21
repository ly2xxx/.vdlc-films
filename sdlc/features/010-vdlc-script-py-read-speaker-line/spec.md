<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md@41b8821 -->
## Summary
Change `vdlc/script.py` so Dialogue bullets in `- Speaker: line (gloss)` form contribute only the spoken line, fully parenthesized stage-direction bullets are omitted, and panel dialogue validation compares the model’s spoken lines, in order, with those parsed spoken lines. Writers and reviewers get script-stage acceptance based on what is actually spoken, independent of speaker labels, glosses, and stage directions. `tests/test_script.py` is extended for the new parsing and matching, and existing script behavior outside this parsing remains unchanged.

## Behaviour
1. Given a Dialogue section containing `- Dad: 你好 (Hello.)`, when `dialogue_lines` is called, then it returns `["你好"]`.
2. Given a Dialogue section containing `- Dad: 你好 (Hello.)` and `- Mum: 再见 (Goodbye.)`, when `dialogue_lines` is called, then it returns `["你好", "再见"]` in bullet order.
3. Given a Dialogue section containing `- (Dad turns to camera)`, when `dialogue_lines` is called, then that bullet is omitted and the function returns `[]`.
4. Given a Dialogue section containing `- (Dad turns to camera)` and `- Dad: 你好 (Hello.)`, when `dialogue_lines` is called, then it returns `["你好"]`.
5. Given a Dialogue section containing `- 你好`, when `dialogue_lines` is called, then it returns `["你好"]`, preserving current behavior for bullets without the `Speaker: line (gloss)` form.
6. Given a Dialogue section containing a malformed bullet without a trailing parenthesized gloss, such as `- Dad: 你好`, when `dialogue_lines` is called, then it returns `["Dad: 你好"]`, preserving current raw-text behavior.
7. Given an empty Dialogue section, or one with no non-empty `- ` bullets, when `dialogue_lines` is called, then it returns `[]`.
8. Given a scene whose Dialogue is `- (Dad turns to camera)\n- Dad: 你好 (Hello.)`, when `scene_prompt` is called, then the list embedded as `the bullets are: ...` is `["你好"]` and excludes `(Dad turns to camera)`, `Dad`, and `Hello.`.
9. Given a scene with Dialogue `- Dad: 你好 (Hello.)\n- Mum: 再见 (Goodbye.)`, when `validate_panels` receives panels whose flattened dialogue `line` values are `["你好", "再见"]` in order, then it accepts the panels.
10. Given a scene with Dialogue `- Dad: 你好 (Hello.)\n- (Dad turns to camera)\n- Mum: 再见 (Goodbye.)`, when `validate_panels` receives panels whose flattened dialogue `line` values are `["你好", "再见"]` in order, then it accepts the panels.
11. Given a scene whose only Dialogue bullet is `- (Dad turns to camera)`, when `validate_panels` receives a panel with an empty dialogue list, then it accepts the panel.
12. Given a scene whose only Dialogue bullet is `- (Dad turns to camera)`, when `validate_panels` receives a panel whose dialogue includes any line, then it raises `ScriptValidationError`.
13. Given a scene with Dialogue `- Dad: 你好 (Hello.)`, when `validate_panels` receives a model dialogue line containing the speaker or gloss, such as `"Dad: 你好"` or `"你好 (Hello.)"`, then it raises `ScriptValidationError` because the expected spoken line is only `"你好"`.
14. Given a scene with parsed spoken lines `["你好", "再见"]`, when the model’s flattened spoken lines are not exactly that list in the same order, then `validate_panels` raises `ScriptValidationError`.
15. Given a scene with Dialogue `- Dad: 你好 (Hello.)`, when `validate_panels` receives a line `"你好"` with a different `speaker` value, then it accepts the panel because speaker labels are not part of matching.

## Interfaces
- `vdlc/script.py`: `dialogue_lines(section: str) -> list[str]` keeps its name, parameter, and return type. Its returned values change to parsed spoken lines: a bullet in `- Speaker: line (gloss)` form contributes `line`; a bullet whose stripped text begins with `(` and ends with `)` is omitted; other non-empty `- ` bullets contribute their stripped text as today.
- `vdlc/script.py`: `validate_panels(scene: Scene, reply: dict, film: Film, terms: list[str]) -> list[dict]` keeps its name, parameters, and return type. It continues to compare flattened `item["line"]` values from `reply["panels"]` to `dialogue_lines(scene.dialogue)`, so expected values are now parsed spoken lines only.
- `vdlc/script.py`: `scene_prompt(scene: Scene, film: Film, title: str, logline: str, previous_panels: list[dict]) -> str` keeps its name, parameters, and return type. Its `(the bullets are: ...)` list uses `dialogue_lines(scene.dialogue)` and now contains parsed spoken lines only.
- No new public names are added.

## Out of scope
- Changing the `book/script.json` or `book/script.md` schema, or adding new dialogue fields.
- Supporting dialogue bullet formats other than `- Speaker: line (gloss)` and fully parenthesized stage-direction bullets; malformed bullets keep current raw-text behavior.
- Using or validating gloss text in matching; existing panel gloss validation is unchanged.
- Validating the model’s `speaker` value against the parsed speaker label.
- Changing the raw `Dialogue:` context block in `scene_prompt` or other prompt wording beyond the derived bullet list.
- Changing non-dialogue validations, report formats, CLI behavior, or workflow files.

## Open questions
- The intent says a parsed bullet yields the speaker and spoken line, but the only named interface is `dialogue_lines(section: str) -> list[str]`, and existing tests consume strings. Assumption: `dialogue_lines` continues to return only spoken lines; the speaker label is parsed only to remove it. Exposing the speaker would require a new interface name that is not specified.
- The intent does not define malformed bullets beyond the two supported forms. Assumption: a bullet whose stripped text begins with `(` and ends with `)` is ignored as a stage direction; any other non-empty `- ` bullet that does not match `- Speaker: line (gloss)` is returned as its stripped text, preserving current behavior.
- The intent does not say whether gloss text is preserved or used. Assumption: the gloss is removed from the spoken line and is not used in matching; existing panel gloss validation is unchanged.
