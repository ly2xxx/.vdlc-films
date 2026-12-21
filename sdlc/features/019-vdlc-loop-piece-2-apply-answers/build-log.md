# Build log: 019-vdlc-loop-piece-2-apply-answers

## Phase 1: Answers CLI, title answers and status rewriting

Status: built. Files changed: `vdlc/answers.py`, `vdlc/__main__.py`, `tests/test_answers.py`.

`answers_film(film_path, post_json=None)` raises `FileNotFoundError` for a missing film, reports `ok answers "no questions"` without a questions file, skips empty and `Status: applied` answers, applies title answers (the heading's title part, keeping any ` · …` suffix; canvas written `json.dumps(…, indent=1, ensure_ascii=False) + "\n"`), and rewrites `questions.md` with `Status: applied` on each applied question. CLI `python -m vdlc answers films/<film>`.

Commands and results:
- `sdlc_stage.py verify … --phase 1`: Result PASSED, 6 passed, scope: 3 files, all inside the targets.

Deviations:
- The invalid-title test can't put `"a\nb"` through `questions.md`: `read_questions` reads one line per field, so the file gives back `"a"`, a valid title. The 81-character answer goes through the file as planned; the line-break case calls `_apply_title` directly in its own test.
- The report also has an `ok question <id> "applied"` row per applied question and a closing `ok answers "<n> applied, <m> open"` row, so a run says what it did.
