# Build log: 019-vdlc-loop-piece-2-apply-answers

## Phase 1: Answers CLI, title answers and status rewriting

Status: built. Files changed: `vdlc/answers.py`, `vdlc/__main__.py`, `tests/test_answers.py`.

`answers_film(film_path, post_json=None)` raises `FileNotFoundError` for a missing film, reports `ok answers "no questions"` without a questions file, skips empty and `Status: applied` answers, applies title answers (the heading's title part, keeping any ` · …` suffix; canvas written `json.dumps(…, indent=1, ensure_ascii=False) + "\n"`), and rewrites `questions.md` with `Status: applied` on each applied question. CLI `python -m vdlc answers films/<film>`.

Commands and results:
- `sdlc_stage.py verify … --phase 1`: Result PASSED, 6 passed, scope: 3 files, all inside the targets.

Deviations:
- The invalid-title test can't put `"a\nb"` through `questions.md`: `read_questions` reads one line per field, so the file gives back `"a"`, a valid title. The 81-character answer goes through the file as planned; the line-break case calls `_apply_title` directly in its own test.
- The report also has an `ok question <id> "applied"` row per applied question and a closing `ok answers "<n> applied, <m> open"` row, so a run says what it did.

## Phase 2: Guess answers

Status: built. Files changed: `vdlc/answers.py`, `tests/test_answers.py`.

A `yes`, `keep` or `correct` answer (any case, trailing `.` or `!`) removes the guess markers from every line of the question's scene equal to the recorded line, with no Ollama call. Any other answer goes to Ollama with the scene body, the line, the question and the answer; the reply's changes are applied only when `_validate_changes` passes (1–6 changes, each `old` a whole line found once, no repeated `old`, the question's line among them, no `[guess`, one line each, no heading or front-matter change, same first character and `|` count, no blocked term). One retry with the reason appended; `OSError` and `ValueError` from `chat` count as invalid. A line no longer in the scene gives `warn question <id> "line changed"`.

Commands and results:
- `sdlc_stage.py verify … --phase 2`: Result PASSED, 27 passed, scope: 2 files, all inside the targets.

Deviations:
- The blocklist check covers only the new lines, not the whole proposed scene body. The fixture's `s2a-commute.md` quotes "Ben Stiller" in its transcription (the notebook's direction for people), and README's gotcha says scene transcriptions can quote blocked names; checking the whole body would reject every answer in such a scene. An added test, `test_answers_blocked_name_elsewhere_in_scene_does_not_block`, proves an answer there still applies, and the "blocked term" invalid reply still fails.
- The question's line is compared with each `old` after stripping, because questions store the stripped line while `old` is a whole body line.
- `_validate_changes` takes the blocklist terms rather than the film root, so they're read once per question.

## Phase 3: Note answers and scene prompt notes

Status: built. Files changed: `vdlc/answers.py`, `vdlc/script.py`, `tests/test_answers.py`, `tests/test_script.py`.

A `note` answer appends `- <question> <answer>` to the scene's `## Author notes` section (created at the end when missing, else added after the section's last line). `scene_prompt` adds `Author notes (follow them):\n<section>` when the section has text; the narration rule still ends the prompt.

Commands and results:
- `sdlc_stage.py verify … --phase 3`: Result PASSED, 109 passed (answers and script tests), scope: 4 files, all inside the targets.

Deviations:
- A note is found by its `File:` line when it has one, else by its `Scene:` id. The plan used `File:` only, but the design (Piece 1) defines a note as a block "with `Scene:` and `Question:`" added by the quality-control session, which may have no `File:`. Added test `test_answers_note_found_by_scene_id_without_file`. A `File:` outside the film folder is refused like a missing file (tested).
- The scene-prompt test first appends an `## Author notes` section, because the existing `_set_section` helper only replaces a section that already exists.

## Phase 4: Workflow and README integration

Status: built. Files changed: `.github/workflows/vdlc-github-book.yml`, `README.md`, `tests/test_workflow.py`, `tests/test_readme.py`.

Job `script` runs step "Apply author answers" (`id: answers`) before "Run script": it runs `python -m vdlc answers`, and when `git diff --quiet -- "films/$FILM/scenes" "films/$FILM/story.canvas"` fails it writes `flag=--force`; "Run script" appends `${{ steps.answers.outputs.flag }}` after the existing force expression. README's Quality control section says equal lines share one question and has the **Answering questions** paragraph.

Commands and results:
- `sdlc_stage.py verify … --phase 4 --full`: Result PASSED, 465 passed, scope: 4 files, all inside the targets.
- First attempt failed one README test: the paragraph's bold label included its period ("**Answering questions.**"). Changed it to "**Answering questions**:", like the Author questions paragraph.

Deviations:
- The step gets `FILM` from `env` (like the commit steps) rather than a `FILM=` line in its script.
- Added `test_answers_step_flags_force_only_when_scenes_change`: it runs the step's script in a scratch git repository with a stand-in `python`, and checks the flag is written when a scene changed and not otherwise.

## Review fix: note answers only touch scene files

Ollama's review of PR 133 found that a note's `File:` could name any existing file under the film folder, so `File: story.canvas` or `File: questions.md` would get Markdown appended. `_note_path` now accepts only a `.md` file directly in the film's `scenes/` folder; anything else is `answer not applied: scene file not found`. Tests: the missing-file test also covers `story.canvas`, `questions.md` and `README.md`, and a new test checks the canvas is untouched.

- `python -m pytest -q`: 472 passed.
