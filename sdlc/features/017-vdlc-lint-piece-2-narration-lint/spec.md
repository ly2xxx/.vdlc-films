<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-lint.md#rules-for-every-piece,docs/vdlc-lint.md#facts-the-plan-must-not-guess,docs/vdlc-lint.md#done,docs/vdlc-lint.md#piece-2@a13bef2 -->
## Summary
Adds a deterministic planning-note lint for narration in `vdlc/lint.py`, uses it to keep planning material out of the script prompt and to ask Ollama to rewrite flagged narration, and reports any surviving notes as `warn` rows in the script and book reports. Documentation in `README.md` records the new quality-control check.

## Behaviour
1. Given a narration containing any single entry of `PLANNING_PHRASES` as a whole word in any case, when `planning_notes(narration)` is called, then the returned list contains that lower-case tuple entry.
2. Given a narration containing several approved phrases, when `planning_notes(narration)` is called, then each matched phrase appears once in `PLANNING_PHRASES` order.
3. Given narration `"sketchy"`, when `planning_notes(narration)` is called, then the result does not contain `"sketch"` because the match is whole-word only.
4. Given narration containing any of `"`, `“`, `”`, `「`, `」`, when `planning_notes(narration)` is called, then the result includes `"quotation marks"` after any matched phrases.
5. Given empty narration or narration with no approved phrase and no quotation mark, when `planning_notes(narration)` is called, then the result is an empty list.
6. Given an action containing a `[guess: …]` marker, when `story_action(action)` is called, then the marker and one immediately preceding space, if present, are absent and all other characters keep their order.
7. Given an action containing a line whose text, after a list marker `-`, `*` or `1.`, starts with `Card ids for this scene`, when `story_action(action)` is called, then that whole line is absent and the other lines remain.
8. Given an action with no `[guess: …]` marker and no `Card ids for this scene` line, including an empty action, when `story_action(action)` is called, then the action is returned unchanged.
9. Given the `s3-atrium.md` scene action, when `scene_prompt(scene, film, title, logline, previous_panels)` is called, then the returned prompt contains the `story_action(scene.action)` text, contains no raw `[guess: …]` marker from that action, and contains exactly: `Narration tells only the story: never mention the notebook, the sketch, labels, guesses or open questions, and never use quotation marks.`
10. Given a scene action containing a `Card ids for this scene` line, when `scene_prompt(...)` is called, then the returned prompt does not contain that line.
11. Given a scene whose first reply passes `validate_panels` but has flagged narration, when `script_film(...)` runs, then the next `chat` call for that scene uses the same prompt plus exactly `Rewrite the narration; these panels contain planning notes: ` followed by `; `-joined entries of the form `<id>: <notes joined with ", ">`.
12. Given a scene whose first reply is flagged, when `script_film(...)` runs, then it makes at most two more `chat` calls for that scene.
13. Given a scene whose first reply is flagged and whose first retry is clean, when `script_film(...)` runs, then that scene makes exactly two `chat` calls, no `panel <id> narration` warn row is added for it, the script is written, and the stage succeeds.
14. Given a scene whose three replies are flagged for the same panel, when `script_film(...)` runs, then that scene makes exactly three `chat` calls, the report contains one row `("warn", "panel <id> narration", "planning note: <notes>")` for that panel, the script is written, and the stage succeeds.
15. Given a scene whose first reply is valid but flagged and whose retry fails `validate_panels`, when `script_film(...)` runs, then retries stop, the first valid panels are kept, the still-flagged panel gets the same `warn` row, the script is written, and the stage succeeds.
16. Given a valid book whose script panel `p1` narration is `"Title card: Everyone has a dream."`, when `book_film(FILM, force=True)` runs, then `report.rows` contains `("warn", "panel p1 narration", "planning note: title card")`, the PDF and manifest are written, and the stage succeeds.
17. Given a book report that also contains overflow or layout warn rows, when `book_film(...)` adds narration rows for flagged panels, then those narration rows follow all overflow and layout rows.
18. Given a book whose panel narrations produce no planning notes, when `book_film(...)` runs, then it adds no `panel <id> narration` rows.
19. Given `README.md`, when the `## Quality control` section is read, then it contains a paragraph stating that narration is checked for planning notes and that the script stage asks Ollama to rewrite up to twice.
20. Given `tests/test_readme.py`, when it runs, then it checks the `## Quality control` section for the paragraph’s key phrase `planning notes`.
21. Given the existing test suite, when pytest runs without network access, secrets or manual steps, then all pre-existing tests pass unchanged.

## Interfaces
### `vdlc/lint.py`
Add:
```python
PLANNING_PHRASES = ("notebook", "sketch", "labelled", "labeled", "title card", "guess", "card id", "ad slot", "product placement", "storyboard", "left open", "stays hidden", "can be swapped", "to be decided")

def planning_notes(narration: str) -> list[str]
```

### `vdlc/script.py`
Add:
```python
def story_action(action: str) -> str
```

Change behaviour without changing the signature of:
```python
def scene_prompt(scene: Scene, film: Film, title: str, logline: str, previous_panels: list[dict]) -> str
```
`scene_prompt` uses `story_action(scene.action)` in the `Action:` text and adds the required narration sentence.

Change behaviour without changing the signature of:
```python
def script_film(
    film_path: str | Path,
    force: bool = False,
    post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
) -> tuple[Report, bool]
```
`script_film` performs the retry loop and adds `panel <id> narration` warn rows.

### `vdlc/book.py`
Change behaviour without changing the signature of:
```python
def book_film(film_path: str | Path, force: bool = False, allow_failed: bool = False) -> tuple[Report, bool]
```
`book_film` adds the same narration warn rows after its layout rows.

### `README.md`
Add a paragraph to the existing `## Quality control` section; no code interface.

## Out of scope
- Any change to page geometry, layout rules or the piece 1 layout check.
- Any change to the IP blocklist lint, `BlockedTerm`, `blocklist` or `lint_prompt`.
- New dependencies, rendering the PDF back, or any model judging the text; only the fixed planning-note check decides, and the only model call involved is the existing Ollama rewrite request.
- The workflow file, the canvas, refs and pictures stages, and the vdlc-plugin skills.
- Changes to dialogue and glosses; only narration is checked.
- New script fields or rewriting an existing `book/script.json` unless the script stage runs with `--force`.

## Open questions
- The retry prompt’s ordering of multiple flagged panels is not stated. Assumption: panels are listed in script panel order.
- The exact key phrase checked in `tests/test_readme.py` is not stated. Assumption: the key phrase is `planning notes`; the paragraph also states that the script stage asks Ollama to rewrite up to twice.
- The `story_action` list-marker match does not say whether leading indentation is allowed. Assumption: leading whitespace before `-`, `*` or `1.` is allowed when deciding whether the line starts with `Card ids for this scene`.
- The `[guess: …]` marker case is not stated. Assumption: the marker form is the literal lower-case `[guess:` shown in the fixture and approved text.
