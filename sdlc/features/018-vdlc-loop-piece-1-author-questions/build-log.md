# Build log: 018-vdlc-loop-piece-1-author-questions

## Phase 1: Questions model and Markdown shape

Status: built. Files changed: `vdlc/questions.py`, `tests/test_questions.py`.

`Question`, `GUESS`, `collect_questions`, `render_questions` and `read_questions` as the plan gives them. The tests are the plan's eight, plus one that renders a sample and reads it back unchanged.

Commands and results:
- `sdlc_stage.py verify … --phase 1`: Result PASSED, 9 passed, scope: 2 files, all inside the targets.

Deviations:
- `collect_questions` catches `ScriptValidationError` from `extract_title_logline`: a title node without a heading or logline gives no title question instead of crashing. The design says no title node means no title question; a broken one is the script stage's error to report.
- One extra test, `test_render_then_read_round_trips`.

## Phase 2: Write, preserve and report

Status: built. Files changed: `vdlc/questions.py`, `tests/test_questions.py`.

`questions_film(film_path)` raises `FileNotFoundError` for a missing film or `scenes/`, keeps answers by id and note blocks without `Status: applied`, drops other blocks, writes `questions.md` and reports `ok questions "<n> open, <m> answered"`. Tests as the plan lists them; the notes test also checks that kept notes come after the collected questions.

Commands and results:
- `sdlc_stage.py verify … --phase 2`: Result PASSED, 14 passed, scope: 2 files, all inside the targets.

Deviations: none.

## Phase 3: CLI and README

Status: built. Files changed: `vdlc/__main__.py`, `README.md`, `tests/test_questions.py`, `tests/test_readme.py`.

`python -m vdlc questions films/<film>` (no `--force`) runs `questions_film`; a missing film or `scenes/` exits 2 through the existing `FileNotFoundError` handling. README's Quality control section has the **Author questions** paragraph, placed before the narration paragraph.

Commands and results:
- `sdlc_stage.py verify … --phase 3`: Result PASSED, 35 passed (questions and README tests), scope: 4 files, all inside the targets.

Deviations:
- The CLI tests check the report's table rows (`| ok | questions |`, `| fail | input |`) rather than the bare words, which a path could also contain.

## Phase 4: Book workflow and pull-request summary

Status: built. Files changed: `.github/workflows/vdlc-github-book.yml`, `tests/test_workflow.py`.

Job `book` has a step "Write author questions" (`id: questions`) after "Run book" and before the commit. "Open pull request" counts empty `Answer:` lines and, when any are open, adds `Questions for the author: $OPEN open in films/$FILM/questions.md.` as its own paragraph at the end of the body.

Commands and results:
- `sdlc_stage.py verify … --phase 4 --full`: Result PASSED, 427 passed, scope: 2 files, all inside the targets.
- First attempt failed in my own new test: its slice of the step's script stopped at the "fi" in "films". Fixed the slice to look for the closing `fi` line.

Deviations:
- The question line is added with `printf '%s\n\n%s'`, a blank line before it, so it is its own paragraph. The plan's snippet added a single newline, which Markdown joins to the paragraph before. The plan's exact grep line and paragraph text are unchanged.
- No `_pr_create_run()` helper exists; the tests use a local `_pr_body_run()`. Two more tests run the step's counting lines in bash: two empty answers give the paragraph with 2, and no file or no open answer adds nothing.
