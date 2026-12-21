<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-lint.md#rules-for-every-piece,docs/vdlc-lint.md#facts-the-plan-must-not-guess,docs/vdlc-lint.md#done,docs/vdlc-lint.md#piece-2@bcac521 -->
## Approach
Add a pure `planning_notes` lint in `vdlc/lint.py`, strip planning material from the script action and add the narration rule in `scene_prompt`, add a bounded retry loop and warn rows in `script_film`, reuse `planning_notes` in `book_film` after layout rows, and document the check in README. Every phase extends the existing pytest files and proves itself with its own test command.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| Narration is flagged when it contains any of the approved planning phrases (case-insensitive, whole words only) or any quotation marks, and clean narration is not flagged. | 1–5 | 1 |
| The script stage's scene action carries no `[guess: …]` markers and no "Card ids for this scene" lines, and its prompt tells the model that narration tells only the story, with no planning notes and no quotation marks. | 6–10 | 2 |
| When the first reply is flagged, the script stage asks again with the flagged panel ids and their notes, at most twice; a retry that fails validation ends the retries and the last valid panels are kept, and the script is still written. | 11–13, 15 | 3 |
| Each panel still flagged produces a `panel <id> narration` warn row with note `planning note: <notes>` in the script report, and the book report adds the same row per flagged script panel after its layout rows, with the PDF and manifest still written and the stage still succeeding. | 14–18 | 3–4 |
| README's Quality control section says narration is checked for planning notes and that the script stage asks Ollama to rewrite up to twice, and a test in `tests/test_readme.py` checks that paragraph's key phrase. | 19–20 | 4 |
| The existing tests still pass. | 21 | 1–4 |

## Phase 1: Planning-note lint
<!-- phase: 1 -->
<!-- targets: vdlc/lint.py, tests/test_lint.py -->
<!-- frozen: tests/test_book.py, tests/test_script.py, tests/test_readme.py, vdlc/script.py, vdlc/book.py, README.md -->

**Goal:** `planning_notes` returns approved phrases in tuple order plus `"quotation marks"`, and clean narration returns an empty list.

**Changes:**
- `vdlc/lint.py`: add `import re` at the top. Add module-level:
  ```python
  PLANNING_PHRASES = ("notebook", "sketch", "labelled", "labeled", "title card", "guess", "card id", "ad slot", "product placement", "storyboard", "left open", "stays hidden", "can be swapped", "to be decided")
  ```
- `vdlc/lint.py`: add exactly:
  ```python
  def planning_notes(narration: str) -> list[str]:
      notes = [
          phrase for phrase in PLANNING_PHRASES
          if re.search(rf"\b{re.escape(phrase)}\b", narration, re.IGNORECASE)
      ]
      if any(mark in narration for mark in ('"', "“", "”", "「", "」")):
          notes.append("quotation marks")
      return notes
  ```
  Keep `BlockedTerm`, `blocklist` and `lint_prompt` unchanged.
- `tests/test_lint.py`: change the import to include `PLANNING_PHRASES` and `planning_notes`. Add the tests listed below.

**Definition of done:**
- [ ] `tests/test_lint.py`, `test_planning_notes_finds_each_phrase`: parametrized over every entry of `PLANNING_PHRASES`; call `planning_notes(f"a {phrase} b")` and assert `phrase in result`.
- [ ] `tests/test_lint.py`, `test_planning_notes_returns_phrases_in_tuple_order`: call `planning_notes("to be decided storyboard title card sketch notebook")` and assert exactly `["notebook", "sketch", "title card", "storyboard", "to be decided"]`.
- [ ] `tests/test_lint.py`, `test_planning_notes_is_case_insensitive`: call `planning_notes("SkEtCh and TITLE CARD")` and assert exactly `["sketch", "title card"]`.
- [ ] `tests/test_lint.py`, `test_planning_notes_whole_word_only`: call `planning_notes("sketchy")` and assert `"sketch" not in result` and the result is `[]`.
- [ ] `tests/test_lint.py`, `test_planning_notes_flags_each_quotation_mark`: parametrized over `['"', '“', '”', '「', '」']`; call `planning_notes(f"clean {mark} text")` and assert exactly `["quotation marks"]`.
- [ ] `tests/test_lint.py`, `test_planning_notes_lists_quotation_marks_after_phrases`: call `planning_notes('sketch "quote"')` and assert exactly `["sketch", "quotation marks"]`.
- [ ] `tests/test_lint.py`, `test_planning_notes_clean_and_empty`: assert `planning_notes("") == []` and `planning_notes("A clean line.") == []`.
- [ ] No teardown or fixtures needed; all tests are pure in-process calls.

**Verify:**
```bash
python -m pytest tests/test_lint.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Story action and scene prompt
<!-- phase: 2 -->
<!-- targets: vdlc/script.py, tests/test_script.py -->
<!-- frozen: vdlc/lint.py, vdlc/book.py, README.md, tests/test_lint.py, tests/test_book.py, tests/test_readme.py -->

**Goal:** `story_action` removes `[guess: …]` markers and `Card ids for this scene` lines, and `scene_prompt` uses the cleaned action and adds the exact narration rule sentence.

**Changes:**
- `vdlc/script.py`: ensure `import re` is present at the top. Add this function immediately before `scene_prompt`:
  ```python
  def story_action(action: str) -> str:
      cleaned = re.sub(r" ?\[guess:[^\]]*\]", "", action)
      lines = []
      for line in cleaned.splitlines(keepends=True):
          if re.match(r"^\s*(?:-|\*|1\.)\s*Card ids for this scene\b", line):
              continue
          lines.append(line)
      return "".join(lines)
  ```
- `vdlc/script.py`, `scene_prompt(scene: Scene, film: Film, title: str, logline: str, previous_panels: list[dict]) -> str`: change the Action text from `f"Action:\n{scene.action}"` to `f"Action:\n{story_action(scene.action)}"`. Append this exact sentence as its own line at the end of the returned prompt, with a preceding newline:
  ```
  Narration tells only the story: never mention the notebook, the sketch, labels, guesses or open questions, and never use quotation marks.
  ```
  Leave `scene_cards`, `dialogue_lines`, previous-panel text and all validation code unchanged.
- `tests/test_script.py`: add the tests listed below. Use the existing `_film()` and `_scene(film, **changes)` helpers; the fixture’s s3-atrium Action text is in `tests/fixtures/studio/films/001-walter-dad/scenes/s3-atrium.md`.

**Definition of done:**
- [ ] `tests/test_script.py`, `test_story_action_removes_guess_marker_in_place`: assert `story_action("a [guess: near-miss] b") == "a b"`.
- [ ] `tests/test_script.py`, `test_story_action_removes_guess_marker_at_start`: assert `story_action("[guess: x] text") == " text"`; the marker is gone and the trailing text space is preserved.
- [ ] `tests/test_script.py`, `test_story_action_removes_card_ids_lines`: parametrized over `"- Card ids for this scene: p1"`, `"* Card ids for this scene"` and `"  1. Card ids for this scene: p1"`; for each, call `story_action(f"first\n{line}\nlast")` and assert exactly `"first\nlast"`.
- [ ] `tests/test_script.py`, `test_story_action_leaves_clean_action_unchanged`: parametrized over `""`, `"plain action\nsecond line"` and `"- not a card id line"`; assert the result equals the input.
- [ ] `tests/test_script.py`, `test_scene_prompt_uses_story_action_for_s3_atrium`: create `film = _film()` and `scene = _scene(film, action=<exact s3-atrium Action text>)`; call `scene_prompt(scene, film, "Title", "Logline.", [])`; assert `story_action(scene.action) in prompt`, `"[guess:" not in prompt`, and the exact narration sentence is in the prompt.
- [ ] `tests/test_script.py`, `test_scene_prompt_omits_card_ids_line`: create a scene with action `"First\n- Card ids for this scene: p1\nLast"`; call `scene_prompt(...)`; assert `"Card ids for this scene" not in prompt`, `"First" in prompt`, and `"Last" in prompt`.
- [ ] No teardown or fixtures needed; all tests are pure in-process calls.

**Verify:**
```bash
python -m pytest tests/test_script.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Script retries and narration warn rows
<!-- phase: 3 -->
<!-- targets: vdlc/script.py, tests/test_script.py -->
<!-- frozen: vdlc/lint.py, vdlc/book.py, README.md, tests/test_lint.py, tests/test_book.py, tests/test_readme.py -->

**Goal:** A flagged first reply makes at most two rewrite calls; a failed retry keeps the last valid panels, and every still-flagged panel gets exactly one `panel <id> narration` warn row while the script is still written.

**Changes:**
- `vdlc/script.py`: add `planning_notes` to the existing `vdlc.lint` import.
- `vdlc/script.py`, `script_film(film_path: str | Path, force: bool = False, post_json: Callable[[str, dict[str, str], dict], dict] | None = None) -> tuple[Report, bool]`: after `panels = validate_panels(scene, reply, film, terms)` succeeds, replace the direct use of `panels` with this bounded retry loop:
  ```python
  def _flagged(current: list[dict]) -> list[tuple[dict, list[str]]]:
      return [
          (panel, notes)
          for panel in current
          if (notes := planning_notes(panel.get("narration") or ""))
      ]

  flagged = _flagged(panels)
  attempts = 0
  while flagged and attempts < 2:
      detail = "; ".join(
          f"{panel['id']}: {', '.join(notes)}"
          for panel, notes in flagged
      )
      retry_prompt = (
          prompt
          + "\nRewrite the narration; these panels contain planning notes: "
          + detail
      )
      reply = chat(retry_prompt, cfg.text_model, as_json=True, post_json=sender)
      attempts += 1
      try:
          retried = validate_panels(scene, reply, film, terms)
      except ScriptValidationError:
          break
      panels = retried
      flagged = _flagged(panels)

  for panel, notes in flagged:
      report.add(
          "warn",
          f"panel {panel['id']} narration",
          "planning note: " + ", ".join(notes),
      )
  ```
  Use the same `chat` callable, `cfg.text_model`, `as_json=True` and `sender` already used for the first call. Keep the existing script rendering/writing and success return path unchanged. A retry `ScriptValidationError` must not add a `fail` row and must not return `(report, False)`; break the retry loop and keep the last valid `panels`.
- `tests/test_script.py`: add `import json` if it is not already present. Add the three tests below using `load_film(FILM)`, `_reply_for`, `_fake_post`, `_outputs` and `script_film(FILM, force=True, post_json=fake)`.

**Definition of done:**
- [ ] `tests/test_script.py`, `test_script_film_retries_flagged_narration_once`: target `film.scenes[0]`; build `flagged = _reply_for(scene)` with `flagged["panels"][0]["narration"] = "Title card: Everyone has a dream."`; queue `[flagged, _reply_for(scene)] + [_reply_for(s) for s in film.scenes[1:]]`; assert `ok is True`, both files from `_outputs(vault)` exist, `len(calls) == len(film.scenes) + 1`, no `panel <id> narration` row exists, and any recorded request body’s `prompt` contains `f"Rewrite the narration; these panels contain planning notes: {panel_id}: title card"`.
- [ ] `tests/test_script.py`, `test_script_film_stops_after_two_flagged_retries`: target `film.scenes[0]`; create three separate flagged replies for that scene, all with narration `"Title card: Everyone has a dream."`; queue them followed by clean replies for `film.scenes[1:]`; assert `ok is True`, `len(calls) == len(film.scenes) + 2`, exactly one row `("warn", f"panel {panel_id} narration", "planning note: title card")` exists, and the script files exist.
- [ ] `tests/test_script.py`, `test_script_film_keeps_last_valid_panels_when_retry_invalid`: target `film.scenes[0]`; queue the flagged first reply, then an invalid retry made by copying `_reply_for(scene)` and setting `invalid["panels"][0]["id"] = "not-a-panel"`, then clean replies for `film.scenes[1:]`; assert `ok is True`, `len(calls) == len(film.scenes) + 1`, the warn row exists, and `json.loads(json_path.read_text(encoding="utf-8"))["scenes"][0]["panels"][0]["narration"] == "Title card: Everyone has a dream."`.
- [ ] No background threads or server fixtures are needed; `_fake_post` is the only test double and returns in-process.

**Verify:**
```bash
python -m pytest tests/test_script.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Book narration warn rows and README
<!-- phase: 4 -->
<!-- targets: vdlc/book.py, README.md, tests/test_book.py, tests/test_readme.py -->
<!-- frozen: vdlc/lint.py, vdlc/script.py, tests/test_lint.py, tests/test_script.py -->

**Goal:** `book_film` reports each still-flagged script panel as a narration warn row after all overflow/layout rows, the PDF and manifest are still written, and README’s Quality control section and its test record the new check.

**Changes:**
- `vdlc/book.py`: add `planning_notes` to the existing `vdlc.lint` import.
- `vdlc/book.py`, `book_film(film_path: str | Path, force: bool = False, allow_failed: bool = False) -> tuple[Report, bool]`: immediately after the existing loop that adds layout warn rows, and before the function returns, add:
  ```python
  for scene in script.get("scenes", []):
      for panel in scene.get("panels", []):
          narration = panel.get("narration", "")
          if not isinstance(narration, str):
              continue
          notes = planning_notes(narration)
          panel_id = panel.get("id")
          if notes and panel_id:
              report.add(
                  "warn",
                  f"panel {panel_id} narration",
                  "planning note: " + ", ".join(notes),
              )
  ```
  Keep the existing PDF and manifest writing and the success return path unchanged. Do not add narration rows for clean panels.
- `README.md`: inside the existing `## Quality control` section, add one paragraph:
  ```
  **Narration planning notes:** narration is checked for planning notes. When the script stage finds them, it asks Ollama to rewrite up to twice; any note that survives is reported as a `warn` row in the script and book reports.
  ```
  Do not add or rename any `##` heading.
- `tests/test_book.py`: add the two tests below using `_film(vault)`, `_valid_book(film, panels=("p1", "p2"))`, `_write_script`, `_scene`, `_panel`, `_outputs`, `book_film(FILM, force=True)` and the existing `_write_pdf` monkeypatch pattern.
- `tests/test_readme.py`: add `test_quality_control_mentions_narration_planning_notes` using the existing `_section("Quality control")` helper.

**Definition of done:**
- [ ] `tests/test_book.py`, `test_book_film_warns_about_planning_notes`: create a valid book with `_valid_book(film, panels=("p1", "p2"))`, overwrite its script with `_write_script(film, [_scene(_panel("p1", narration="Title card: Everyone has a dream."), _panel("p2"))])`, run `report, ok = book_film(FILM, force=True)`, assert `ok is True`, assert `("warn", "panel p1 narration", "planning note: title card")` is in `[(r.status, r.item, r.note) for r in report.rows]`, and assert both paths from `_outputs(film)` exist.
- [ ] `tests/test_book.py`, `test_book_film_narration_warnings_follow_layout_warnings`: same flagged p1 script setup; monkeypatch `vdlc.book._write_pdf` with `lambda *args: (b"%PDF-1.4\n", ["title", "p1"])`; run `book_film(FILM, force=True)`; assert `ok is True`; build `rows = [(r.status, r.item, r.note) for r in report.rows]`; assert the narration row index is greater than every row index whose note is `"text runs past the bottom margin"`.
- [ ] `tests/test_readme.py`, `test_quality_control_mentions_narration_planning_notes`: read `_section("Quality control")`; assert `"planning notes" in section`, `"asks Ollama to rewrite up to twice" in section`, and `"narration is checked" in section`.
- [ ] Existing `tests/test_book.py::test_book_film_adds_layout_warnings` remains untouched and still passes; no server, thread or network fixture is needed.

**Verify:**
```bash
python -m pytest tests/test_book.py tests/test_readme.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Whole-word matching with `\b` could miss phrases next to punctuation or match inside words; Phase 1’s parametrized phrase, `"sketchy"` and tuple-order tests catch it.
- `story_action` could remove too much, leave a stray space, or drop the final newline; Phase 2’s marker-in-place, marker-at-start, list-line and unchanged-action tests catch it.
- Adding the narration sentence could break an existing exact-prompt assertion; Phase 2 runs all of `tests/test_script.py`, and the final full suite re-checks it.
- The retry loop could change the number of `chat` calls for existing fake replies or return failure on an invalid retry; Phase 3’s two-call, three-call and invalid-retry tests catch it, and the final full suite catches regressions in older script tests.
- `book_film` could add narration rows before layout rows or add duplicate rows; Phase 4’s order test and exact-row test catch it, and the existing layout-row test remains frozen.
- README could change an `##` heading or omit the key phrase; Phase 4’s `tests/test_readme.py` checks both the new paragraph and the existing heading-order test.

## Open questions
- Dialogue and glosses are untouched; only narration is checked. Assumed as stated in the intent.
- A flagged panel may appear as a warn row in both the script and book reports; neither stage fails because of it. Assumed as stated in the intent.
- An existing `book/script.json` is not rewritten unless the script stage runs with `--force`; the book stage still reports its planning notes when rebuilt. Assumed as stated in the intent.
- Retry prompts list multiple flagged panels in script panel order. Assumed from the spec open question.
- README’s checked key phrase is `planning notes`, and the paragraph also contains `asks Ollama to rewrite up to twice`. Assumed from the spec open question.
- `story_action` allows leading whitespace before `-`, `*` or `1.` when removing a `Card ids for this scene` line. Assumed from the spec open question.
- `[guess:` matching is literal lower-case only and the marker ends at the first `]`. Assumed from the approved fixture and text.
- The retry prompt adds a newline before `Rewrite the narration; these panels contain planning notes: ` so it starts on its own line; the exact required substring is preserved. If a reviewer requires no newline, the tests should compare the exact concatenation instead.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/017-vdlc-lint-piece-2-narration-lint/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/017-vdlc-lint-piece-2-narration-lint`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

