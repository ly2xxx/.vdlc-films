# Build log: 023-optional-author-questions

## Phase 1: Ignore placeholder markers and preserve skipped question reports

Status: done. Files changed: `vdlc/questions.py`, `tests/test_questions.py`.

`collect_questions` now skips a line whose every marker is a placeholder (`[guess: …]` or `[guess: ...]`, checked by the new `is_placeholder`). `questions_film` keeps `Status: skipped` with its answer and reports `<open> open, <answered> answered, <skipped> skipped`.

Commands: `python -m pytest tests/test_questions.py -v`: 27 passed. `sdlc_stage.py verify --phase 1` exit 0. Full suite: 603 passed. On film 002 (ly2xxx/yang_film_studio), `collect_questions` now gives 9 questions instead of 13; the four header questions `*-c36560` are gone.

Deviations:
- The skip test is `all(is_placeholder(m) for m in GUESS.findall(line))`, which is the plan's `not any(not …)`.
- The new report wording also changed three more existing assertions in `tests/test_questions.py` (`test_questions_film_creates_file_and_reports`, `test_questions_film_keeps_answer_by_id`, `test_questions_film_no_scenes_writes_without_guess`): `, 0 skipped` is appended to the expected text. No assertion was loosened.
- The answered count is `len(questions) - open - skipped`, the same as the plan's two sums.

## Phase 2: Skip answers close questions without applying anything

Status: done. Files changed: `vdlc/answers.py`, `tests/test_answers.py`.

An answer of `skip` (normalised like the simple guess answers, so `Skip.` and `SKIP!` count) now marks any question `Status: skipped`, with no Ollama call and no change to scenes, canvas or notes, and the last row reads `<n> applied, <k> skipped, <m> open`. Questions already `applied` or `skipped` are left alone, and the file is rewritten only when a status changed.

Commands: `python -m pytest tests/test_answers.py -v`: 42 passed. `sdlc_stage.py verify --phase 2` exit 0. Full suite: 609 passed.

Deviations:
- The skip row keeps the shape of the existing applied row: item `question <id>`, note `skipped` (the design says `ok question <id> skipped`). The plan's tests wrote it as item `question`, note `<id> skipped`; the tests here assert the design's shape.
- `skipped` is a set of ids, like `applied`, instead of a list rewritten by index; the result is the same.
- `test_answers_skips_empty_and_already_applied_answers` now expects `0 applied, 0 skipped, 1 open`.
- Extra test `test_answers_skip_mixed_with_applied_and_open`: applied, skipped and open together, and an answer that only starts with "skip" is applied as an ordinary answer.

## Phase 3: Document optional questions and skip

Status: done. Files changed: `README.md`, `tests/test_readme.py`.

The **Author questions** paragraph now says questions are optional and never block the run, and that a header line which only explains `[guess: …]` is not asked. The **Answering questions** paragraph says `skip` closes a question without changing anything (`Status: skipped`), and that an empty answer stays open while the run continues.

Commands: `python -m pytest tests/test_readme.py -v`: 26 passed. `sdlc_stage.py verify --phase 3 --full` exit 0. Full suite: 611 passed.

Deviations: the two paragraphs were edited in place rather than rewritten, so the existing sentences and their tests stay as they were. The tests share a small `_paragraph` helper, and the skip test also checks `Status: skipped`.
