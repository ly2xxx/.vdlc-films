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
