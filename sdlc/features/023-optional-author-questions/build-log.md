# Build log: 023-optional-author-questions

## Phase 1: Ignore placeholder markers and preserve skipped question reports

Status: done. Files changed: `vdlc/questions.py`, `tests/test_questions.py`.

`collect_questions` now skips a line whose every marker is a placeholder (`[guess: …]` or `[guess: ...]`, checked by the new `is_placeholder`). `questions_film` keeps `Status: skipped` with its answer and reports `<open> open, <answered> answered, <skipped> skipped`.

Commands: `python -m pytest tests/test_questions.py -v`: 27 passed. `sdlc_stage.py verify --phase 1` exit 0. Full suite: 603 passed. On film 002 (ly2xxx/yang_film_studio), `collect_questions` now gives 9 questions instead of 13; the four header questions `*-c36560` are gone.

Deviations:
- The skip test is `all(is_placeholder(m) for m in GUESS.findall(line))`, which is the plan's `not any(not …)`.
- The new report wording also changed three more existing assertions in `tests/test_questions.py` (`test_questions_film_creates_file_and_reports`, `test_questions_film_keeps_answer_by_id`, `test_questions_film_no_scenes_writes_without_guess`): `, 0 skipped` is appended to the expected text. No assertion was loosened.
- The answered count is `len(questions) - open - skipped`, the same as the plan's two sums.
