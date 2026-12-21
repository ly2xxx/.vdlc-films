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
