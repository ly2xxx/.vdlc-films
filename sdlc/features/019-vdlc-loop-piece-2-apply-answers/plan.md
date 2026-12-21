<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-loop.md#rules-for-every-piece,docs/vdlc-loop.md#facts-the-plan-must-not-guess,docs/vdlc-loop.md#done,docs/vdlc-loop.md#piece-2@997fc18 -->
## Approach
Add a new `answers` stage that reuses the existing questions parser/renderer, validates each answered question deterministically, writes only the canvas or scene files it changes, and marks each successfully applied question `Status: applied`; then expose it through the CLI, extend `scene_prompt`, and wire it into the script job and README. The work is split into four reviewable phases: title answers and CLI/status plumbing, guess answers, note answers and prompt support, then workflow/README integration.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| With no questions file, `answers` reports `ok answers "no questions"` and exits 0; otherwise only questions with an answer and no `Status: applied` are applied, and each applied question is rewritten with `Status: applied`. | 1, 2, 3, 13 | 1 |
| A `title` answer replaces only the title part of the title node heading, keeps any `" · …"` suffix, and is accepted only as one line of 1–80 characters. | 4, 5 | 1 |
| `guess` answers `yes`, `keep` or `correct` (any case, trailing `.!` ignored) remove `[guess…]` from that line only; other answers use validated Ollama changes, get one retry after an invalid reply, and then add `warn question <id> "answer not applied: <reason>"` with the file unchanged. | 6, 7, 8, 9, 10, 13 | 2 |
| A `note` answer is appended as `- <question> <answer>` under `## Author notes` in the scene file, creating the section when missing, and `scene_prompt` includes the notes when the section exists; a line no longer found gives `warn question <id> "line changed"`. | 11, 12 | 3 |
| The workflow's `script` job runs the answers step before `Run script` and forces the script when answers changed scenes or `story.canvas`; the README documents answering questions and that equal lines in one scene share one question, with tests covering the new module, prompt, workflow and README. | 14, 15, 16 | 4 |
| The existing tests still pass. | 16 | 1–4; final `python -m pytest -q` |

## Phase 1: Answers CLI, title answers and status rewriting
<!-- phase: 1 -->
<!-- targets: vdlc/answers.py, vdlc/__main__.py, tests/test_answers.py -->
<!-- frozen: tests/test_questions.py, tests/test_script.py, tests/test_workflow.py, tests/test_readme.py -->

**Goal:** `python -m vdlc answers films/<film>` handles a missing questions file, rejects a missing film folder with exit 2, applies valid title answers, skips empty/already-applied answers, and rewrites applied question blocks with `Status: applied`.

**Changes:**
- `vdlc/answers.py`: new module. Public signature:
  - `answers_film(film_path: str | Path, post_json: Callable[[str, dict[str, str], dict], dict] | None = None) -> tuple[Report, bool]`
  - Imports: `dataclasses`, `json`, `Path`, `Callable`, `Any`, `Report`, `Question`, `read_questions`, `render_questions`, `load_film`.
  - Behaviour:
    1. `path = Path(film_path)`; if `not path.is_dir()`, raise `FileNotFoundError(str(film_path))`.
    2. `film = load_film(path)`.
    3. If `path / "questions.md"` does not exist, `report.add("ok", "answers", "no questions")` and return `(report, True)`.
    4. `questions = read_questions(path / "questions.md")`.
    5. Iterate in file order. Skip when `q.answer.strip() == ""` or `q.status == "applied"`. In this phase, only `q.kind == "title"` is handled; `guess` and `note` are left unchanged and not marked applied until Phases 2 and 3.
    6. Track applied question ids. At the end, if any were applied, rewrite `questions.md` with `render_questions(path.name, new_questions)`, using `dataclasses.replace(q, status="applied")` for applied ids.
    7. Always return `(report, True)` after processing; warnings do not make the stage fail.
  - Helper `_replace_status(question: Question, status: str) -> Question`: use `dataclasses.replace`; on `TypeError`, fall back to `Question(question.id, question.kind, question.scene, question.file, question.line, question.question, question.answer, status)`.
  - Helper `_apply_title(film, question: Question, film_path: Path, report: Report) -> bool`:
    - Reject if `"\n" in question.answer or "\r" in question.answer or not (1 <= len(question.answer) <= 80)`.
    - Find `node` in `(film.canvas or {}).get("nodes", [])` where `node.get("id") == "title"`.
    - In `node["text"].split("\n")`, find the first line starting exactly with `"# "`. Let `rest = line[2:]`; use `rest.partition(" · ")` to split `title_part`, separator, suffix. Replace with `"# " + question.answer + separator + suffix`.
    - Write `Path(film_path) / "story.canvas"` as `json.dumps(film.canvas, indent=1, ensure_ascii=False) + "\n"`.
    - On invalid or missing title node/line: `report.add("warn", f"question {question.id}", "answer not applied: <reason>")`; reasons: `"title answer must be one line of 1-80 characters"`, `"canvas missing"`, `"title node missing"`, `"title node has no # line"`.
- `vdlc/__main__.py`:
  - Import `answers_film` from `vdlc.answers`.
  - In `build_parser`, add:
    - `answers = commands.add_parser("answers", help="Apply the author's answers to a film.")`
    - `answers.add_argument("film")`
  - In `main`, add branch before the final `else`:
    - `elif args.command == "answers": report, clean = answers_film(args.film)`
  - Do not change the existing exception tuple; `FileNotFoundError` already maps to `fail input` and exit 2.

**Definition of done:**
- [ ] `tests/test_answers.py`, test `test_answers_no_questions_reports_ok_and_cli_exits_zero`: with no `questions.md`, call `answers_film(film)` and assert `clean is True`, a row `(status, item, detail) == ("ok", "answers", "no questions")`, and `main(["answers", str(film)]) == 0`.
- [ ] `tests/test_answers.py`, test `test_answers_missing_film_raises_and_cli_exits_two`: `answers_film(tmp_path / "missing")` raises `FileNotFoundError`; `main(["answers", str(tmp_path / "missing")]) == 2`; capsys output contains `fail input`.
- [ ] `tests/test_answers.py`, test `test_answers_title_replaces_title_keeps_suffix_and_marks_applied`: write one title question with `answer="New Title"` via `render_questions`; run `answers_film`; assert the title node’s first `# ` line is exactly `# New Title · story board`, `questions.md` contains `Status: applied`, and no warning row exists.
- [ ] `tests/test_answers.py`, test `test_answers_invalid_title_warns_and_leaves_canvas_and_status`: parametrise invalid answers `"x" * 81` and `"a\nb"`; assert `story.canvas` bytes are unchanged, `questions.md` still does not mark that question applied, and a warning row has item `question title` and detail starting `answer not applied:`.
- [ ] `tests/test_answers.py`, test `test_answers_skips_empty_and_already_applied_answers`: include one title question with `answer=""` and one with `status="applied"`; run; assert canvas unchanged, no warnings, and the applied block remains `Status: applied`.

**Verify:**
```bash
python -m pytest tests/test_answers.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Guess answers
<!-- phase: 2 -->
<!-- targets: vdlc/answers.py, tests/test_answers.py -->
<!-- frozen: vdlc/script.py, tests/test_script.py, tests/test_workflow.py, tests/test_readme.py -->

**Goal:** Simple guess answers remove `[guess…]` from every exact recorded line in the named scene only, complex guess answers are applied only after deterministic validation and one retry, and stale/invalid guesses warn without failing the stage.

**Changes:**
- `vdlc/answers.py`: extend `answers_film` with `q.kind == "guess"`.
  - Add `import re`, `from typing import Any`.
  - Add `from vdlc.config import load_config`, `from vdlc.lint import BlockedTerm, blocklist, lint_prompt`, `from vdlc.ollama import chat`, `from vdlc.vault import _read_front_matter`.
  - Constants:
    - `_GUESS_MARKER = re.compile(r" ?\[guess(?::[^\]]*)?\]")`
    - `_SIMPLE_GUESS = {"yes", "keep", "correct"}`
  - Helper `_find_scene(film: Any, film_path: Path, question: Question) -> Any | None`: match `scene.scene == question.scene` first, otherwise match `scene.path.resolve() == (film_path / question.file).resolve()`.
  - Helper `_apply_guess(question: Question, film: Any, film_path: Path, post_json, report: Report) -> bool`:
    - `scene = _find_scene(...)`; if `scene is None`, report `warn question <id>` with `"line changed"` and return `False`.
    - Read fresh body with `_read_front_matter(scene.path)[1]`. If `question.line` is not present as an exact item in `body.split("\n")`, report `warn question <id>` with `"line changed"` and return `False`.
    - Normalise simple answer with `question.answer.strip().lower().rstrip(".!")`. If in `_SIMPLE_GUESS`, replace each exact line equal to `question.line` with `_GUESS_MARKER.sub("", line)`; write the scene body; return `True`. No Ollama call.
    - Otherwise call `_complex_guess(...)`.
  - Helper `_complex_guess(question, scene, body: str, film_root: str | Path, post_json, report: Report) -> bool`:
    - `prompt = _guess_prompt(body, question)`.
    - Attempt 1 and one retry. On `OSError` or `ValueError` from `chat`, treat as invalid with reason `f"Ollama call failed: {exc}"`.
    - On invalid reply, retry with `prompt + f"\n\nPrevious reply was invalid: {reason}\nReturn only valid JSON."`.
    - If retry is valid, apply all changes, write the scene body, return `True`.
    - If retry is invalid, `report.add("warn", f"question {question.id}", f"answer not applied: {reason}")`, leave the file/status unchanged, return `False`.
  - Helper `_guess_prompt(body: str, question: Question) -> str`: include scene body, recorded line, question text, answer, and the exact JSON shape `{"changes": [{"old": "...", "new": "..."}]}`; state 1–6 changes, whole-line `old`, question line must be one `old`, no `[guess` in `new`, keep first character and `|` count, do not change `#` headings/front matter.
  - Helper `_validate_changes(reply: Any, body: str, question: Question, film_root: str | Path) -> tuple[list[dict[str, str]] | None, str | None]`:
    - Reply must be a dict with `changes` list of length 1–6, else reason `"reply must have 1-6 changes"`.
    - Each change must be a dict with string `old` and string `new`.
    - Reject duplicate `old` values.
    - Each `old` must occur exactly once in `body.split("\n")`; otherwise reason `f"old line not found exactly once: {old}"`.
    - `question.line` must be one of the `old` values; otherwise reason `"reply must change the question line"`.
    - Reject `new` containing `[guess`; reject `old.lstrip().startswith("#")` or `new.lstrip().startswith("#")`; reject `old.startswith("---")` or `new.startswith("---")`.
    - Require `old[:1] == new[:1]` and `old.count("|") == new.count("|")`.
    - Build proposed body with `_replace_lines(body, changes)` and call `lint_prompt(proposed, blocklist(film_root))`; on `BlockedTerm`, reason `f"blocked term: {exc.term}"`.
    - Return `(changes, None)` when valid, else `(None, reason)`.
  - Helper `_replace_lines(body: str, changes: list[dict[str, str]]) -> str`: split on `"\n"`, replace the single matching `old` line with `new`, join with `"\n"`.
  - Helper `_write_scene_body(path: Path, old_body: str, new_body: str) -> None`: read current file text, compute `prefix = text[:-len(old_body)] if old_body else text`, write `prefix + new_body` with UTF-8. Use the fresh `old_body` read at the start of each guess/note application so multiple questions in one scene do not use stale bodies.

**Definition of done:**
- [ ] `tests/test_answers.py`, test `test_answers_simple_guess_removes_marker_only_on_recorded_line`: parametrise answers `["yes", "keep", "correct", "YES.", "Correct!"]`; write a guess question for `scenes/s4-elevator.md` with line `- Co-worker 1: Hi dummy [guess]`; assert that line becomes `- Co-worker 1: Hi dummy`, the outro’s `[guess: ...]` line is unchanged, no fake `post_json` call occurs, the question is marked applied, and no warning is emitted.
- [ ] `tests/test_answers.py`, test `test_answers_simple_guess_missing_line_warns_line_changed`: use a recorded line that is absent; assert `warn` row item `question q1`, detail exactly `line changed`, scene file unchanged, and status unchanged.
- [ ] `tests/test_answers.py`, test `test_answers_complex_guess_applies_valid_changes`: fake `post_json` returns `{"message": {"content": json.dumps({"changes": [{"old": "- Co-worker 1: Hi dummy [guess]", "new": "- Co-worker 1: Hi there"}]})}}`; assert one call, prompt contains the recorded line and answer, scene line becomes `- Co-worker 1: Hi there`, status applied, no warning.
- [ ] `tests/test_answers.py`, test `test_answers_complex_guess_retries_once_with_error`: fake returns invalid `{"changes": []}` first and a valid reply second; assert two calls, second prompt contains `"reply must have 1-6 changes"`, scene changed, status applied.
- [ ] `tests/test_answers.py`, test `test_answers_complex_guess_invalid_twice_warns`: parametrise invalid replies covering too few/many changes, missing `old`, duplicate `old`, question line absent from changes, `new` containing `[guess`, first character changed, `|` count changed, heading change, and blocked-term lint failure; assert two calls, warning item `question q1`, detail starts `answer not applied:`, scene file unchanged, status unchanged.
- [ ] `tests/test_answers.py`, test `test_answers_complex_guess_ollama_errors_are_invalid_and_retried`: parametrise fake `post_json` raising `OSError` twice and `ValueError` twice; assert two calls, warning `answer not applied:` prefix, scene unchanged, status unchanged.

**Verify:**
```bash
python -m pytest tests/test_answers.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Note answers and scene prompt notes
<!-- phase: 3 -->
<!-- targets: vdlc/answers.py, vdlc/script.py, tests/test_answers.py, tests/test_script.py -->
<!-- frozen: tests/test_workflow.py, tests/test_readme.py -->

**Goal:** Note answers append `- <question> <answer>` under `## Author notes` in the named scene, and `scene_prompt` includes an `Author notes (follow them):` part when that section exists.

**Changes:**
- `vdlc/answers.py`: extend `answers_film` with `q.kind == "note"`.
  - Helper `_apply_note(film_path: Path, question: Question, report: Report) -> bool`:
    - If `question.file` is empty, or the path is missing, not a file, or resolves outside `Path(film_path).resolve()`, report `warn question <id>` with `answer not applied: scene file not found` and return `False`.
    - Read `body = _read_front_matter(path)[1]`; build `line = f"- {question.question} {question.answer}"`; compute `new_body = _append_author_note(body, line)`; write `_write_scene_body(path, body, new_body)`; return `True`.
  - Helper `_append_author_note(body: str, line: str) -> str`:
    - Work on `body.split("\n")`.
    - If no line exactly `## Author notes`, remove trailing empty lines, append a blank line if content exists, then `## Author notes`, `line`, and a trailing empty line.
    - If the section exists, find the next line starting `## ` after it; insert `line` before that next heading, after the section’s last non-empty line; keep any trailing empty line.
- `vdlc/script.py`: in `scene_prompt(...)`, keep the existing signature and return shape. Import `from vdlc.vault import _sections` if not already imported. Before `"\n\n".join(parts)`, do:
  - `sections = _sections(scene.body)`
  - if `"Author notes" in sections`: `parts.append(f"Author notes (follow them):\n{sections['Author notes'].strip(chr(10))}")`
  - No notes section means no new part.

**Definition of done:**
- [ ] `tests/test_answers.py`, test `test_answers_note_appends_under_new_author_notes_section`: write a note question for `scenes/s1-dinner.md`; assert the file still starts with its original front matter/content, ends with `## Author notes\n- <question> <answer>\n`, and the question is marked `Status: applied`.
- [ ] `tests/test_answers.py`, test `test_answers_note_appends_to_existing_author_notes_section`: pre-write `## Author notes\n- old note\n` into a scene file; run; assert `- old note` is preserved and the new `- <question> <answer>` appears after it and before any later `## ` heading.
- [ ] `tests/test_answers.py`, test `test_answers_note_missing_file_warns_and_leaves_status`: use `file="scenes/missing.md"`; assert warning item `question <id>`, detail starts `answer not applied:`, scene files unchanged, and status unchanged.
- [ ] `tests/test_script.py`, test `test_scene_prompt_includes_author_notes_when_section_exists`: follow the existing `test_scene_prompt_uses_action_dialogue_cards_and_previous_panels` pattern; use `_set_section(scene.path, "Author notes", "Keep the elevator silent.")`, reload the scene, call `scene_prompt(scene, film, title, logline, [])`, and assert the prompt contains exactly `Author notes (follow them):\nKeep the elevator silent.`.
- [ ] `tests/test_script.py`, test `test_scene_prompt_omits_author_notes_when_section_absent`: assert `"Author notes (follow them):"` is not in the prompt.

**Verify:**
```bash
python -m pytest tests/test_answers.py tests/test_script.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Workflow and README integration
<!-- phase: 4 -->
<!-- targets: .github/workflows/vdlc-github-book.yml, README.md, tests/test_workflow.py, tests/test_readme.py -->
<!-- frozen: vdlc/answers.py, vdlc/script.py, tests/test_answers.py, tests/test_script.py -->

**Goal:** The `script` job applies author answers before running the script and forces the script when answers changed scenes or `story.canvas`; the README explains answering questions and equal-line sharing.

**Changes:**
- `.github/workflows/vdlc-github-book.yml`: in the `script` job, add a step before the existing step named `Run script`:
  - name: `Apply author answers`
  - `id: answers`
  - env: `PYTHONPATH: ${{ github.workspace }}/.vdlc-engine`
  - run:
    - `python -m vdlc answers "films/${{ needs.resolve.outputs.film }}"`
    - `FILM="${{ needs.resolve.outputs.film }}"`
    - `if ! git diff --quiet -- "films/$FILM/scenes" "films/$FILM/story.canvas"; then echo "flag=--force" >> "$GITHUB_OUTPUT"; fi`
  - Keep the existing force expression on the `Run script` command and append `${{ steps.answers.outputs.flag }}` immediately after it, for example `python -m vdlc script "films/${{ needs.resolve.outputs.film }}" <existing force expression> ${{ steps.answers.outputs.flag }}`.
- `README.md`:
  - In `## Quality control`, keep the existing **Author questions** paragraph and append the sentence `Equal lines in one scene share one question.`
  - Add a new paragraph, with no new `##` heading:
    - `**Answering questions.** Open `films/<film>/questions.md`, write an `Answer` under any open question, and run the workflow from the script stage. The answers stage applies title, guess and note answers, marks each applied question `Status: applied`, and warns instead of blocking when an answer is stale or invalid.`
- `tests/test_workflow.py`: add workflow assertions using the existing `_job(id)`, `step_by_id`, `FORCE_EXPR` helpers.
- `tests/test_readme.py`: add README assertions using the existing `_section(heading)` helper.

**Definition of done:**
- [ ] `tests/test_workflow.py`, test `test_script_job_applies_answers_before_run_script`: `job = _job("script")`; `answers_step = step_by_id(job, "answers")`; assert its index is before the step named `Run script`; assert its `run` contains `python -m vdlc answers "films/${{ needs.resolve.outputs.film }}"`, `git diff --quiet -- "films/$FILM/scenes" "films/$FILM/story.canvas"`, and `echo "flag=--force" >> "$GITHUB_OUTPUT"`; assert the `Run script` run contains `${{ steps.answers.outputs.flag }}` after `FORCE_EXPR`.
- [ ] `tests/test_readme.py`, test `test_quality_control_mentions_answering_questions`: `_section("Quality control")` contains `**Answering questions**`, `questions.md`, and `Status: applied`.
- [ ] `tests/test_readme.py`, test `test_author_questions_mentions_equal_lines_share_one_question`: `_section("Quality control")` contains `Equal lines in one scene share one question`.
- [ ] Existing heading-order test still passes, proving no new `##` heading was added.

**Verify:**
```bash
python -m pytest tests/test_workflow.py tests/test_readme.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Re-rendering `questions.md` with `render_questions` could drop or reorder author content; Phase 1 checks that applied status is written and empty/applied blocks are untouched.
- Canvas title replacement could lose the `" · …"` suffix or rewrite the wrong line; Phase 1 checks the exact fixture title line and invalid-title no-op.
- Scene body writes could corrupt front matter or use stale bodies when one scene has multiple questions; Phases 2 and 3 read the current body before each write and assert untouched lines/content.
- Complex guess validation could partially apply changes; Phase 2 validates first, applies only after a valid reply, and asserts invalid replies leave the file unchanged.
- The Ollama retry could be skipped or loop; Phase 2 asserts exactly two calls after an invalid reply and after `OSError`/`ValueError`.
- Workflow flag placement could force the script at the wrong time; Phase 4 asserts the answers step order, diff condition, output write, and appended flag position.
- README edits could add a new `##` heading; Phase 4 relies on the existing heading-order test.

## Open questions
- The exact `<reason>` text after `answer not applied:` is not specified. This plan uses stable human-readable strings; tests assert the `answer not applied:` prefix plus unchanged file/status.
- An invalid `title` answer leaves the canvas and status unchanged and adds the same `answer not applied: <reason>` warning, per the intent open question.
- An answered question already marked `Status: applied` is silently skipped, and an empty answer is treated as unanswered with no warning, per the intent open question.
- Simple guess answers update every exact occurrence of the recorded line in that scene; complex guess replies are rejected if any `old` is not unique.
- A `note` answer with an empty, missing, or out-of-film `File` is not applied, warns with `answer not applied: scene file not found`, and leaves status unchanged.
- The plan assumes `read_questions(path)` returns `list[Question]` and `render_questions(film_name, questions)` returns the complete `questions.md` text. If the existing API differs, adapt only the call site in Phase 1 and preserve the specified behaviour.
- `lint_prompt` is called with the proposed whole changed scene body and `blocklist(film.root)`, per the spec open question.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/019-vdlc-loop-piece-2-apply-answers/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/019-vdlc-loop-piece-2-apply-answers`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

