<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-questions-optional.md#rules,docs/vdlc-questions-optional.md#facts,docs/vdlc-questions-optional.md#change@5360381 -->
## Summary
The author-question flow now treats the scene header’s `[guess: …]` marker as explanatory text, not a question, and adds `skip` as a way to close any title, guess or note question without changing authored content. Reports and `questions.md` distinguish skipped questions from open and answered ones, and the README documents that author questions are optional and how to skip one.

## Behaviour
1. Given `is_placeholder` receives `[guess: …]`, `[guess: ...]`, or either marker with spaces around the ellipsis, when called, then it returns `True`.
2. Given `is_placeholder` receives `[guess]`, `[guess: 瞒着父母]`, or a marker whose text after `guess:` contains an ellipsis plus other text, when called, then it returns `False`.
3. Given the scene header line `Read by hand from the spread; unsure words are marked [guess: …].`, when `collect_questions(film)` runs, then it produces no question for that line.
4. Given a stripped scene-body line contains `[guess: 瞒着父母]`, when `collect_questions(film)` runs, then it produces one `kind="guess"` question for that line with id `<scene>-<sha1(line)[:6]>` and file `scenes/<scene-file>`.
5. Given a stripped scene-body line contains bare `[guess]`, when `collect_questions(film)` runs, then it produces one `kind="guess"` question for that line.
6. Given a stripped scene-body line contains both a placeholder marker and a real marker, when `collect_questions(film)` runs, then it produces one `kind="guess"` question for that line.
7. Given a scene body contains no `[guess...]` markers or only placeholder markers, when `collect_questions(film)` runs, then it produces no guess question for that scene.
8. Given two equal stripped scene-body lines in one scene contain a real marker, when `collect_questions(film)` runs, then it produces only one question for that line in that scene.
9. Given a question of kind `title`, `guess`, or `note` has `Answer: skip` or a form that normalises the same way as `_SIMPLE_GUESS` such as `Skip.`, when `answers_film` runs, then no scene file, `story.canvas`, or author-note content changes, the supplied `post_json` callable is not called, that question’s `Status:` becomes `skipped`, and the report contains a row `ok question <id> skipped`.
10. Given a question in `questions.md` has an empty `Answer:`, when `answers_film` runs, then the question remains open with no status change and no `ok question` row, and the run returns success.
11. Given a question already has `Status: skipped`, when `answers_film` runs, then it is not reprocessed and no additional `ok question <id> skipped` row is written for it.
12. Given one question was newly skipped and no question was newly applied, when `answers_film` adds its final report row, then it is `ok answers "0 applied, 1 skipped, <m> open"` and the skipped question is not included in `<m>`.
13. Given `questions.md` contains open questions with empty `Answer:`, answered questions with non-empty answers and no `Status: skipped`, and skipped questions with `Status: skipped`, when `questions_film` rewrites `questions.md`, then its `questions` report row is `ok questions "<open> open, <answered> answered, <skipped> skipped"`, with skipped questions excluded from open and answered.
14. Given an existing `questions.md` question has `Answer: Skip.` and `Status: skipped`, when `questions_film` rewrites the file, then that question still contains `Answer: Skip.` and `Status: skipped`.
15. Given README’s `## Quality control` section, when its Author questions paragraph is read, then it contains the word `optional`, states author questions never block the run, and states the header line’s `[guess: …]` is not asked.
16. Given README’s `## Quality control` section, when its Answering questions paragraph is read, then it contains `` `skip` `` and states that `skip` closes a question without changing anything.
17. Given the full test suite, when it runs without network access, secrets, or manual steps, then it passes.

## Interfaces
- **`vdlc/questions.py`**
  - Add `def is_placeholder(marker: str) -> bool`.
  - `def collect_questions(film: Film) -> list[Question]` keeps its signature; behavior changes to ignore lines whose `GUESS` matches are all placeholders.
  - `Question.status` accepts the new value `skipped`.
  - `def questions_film(film_path: str | Path) -> tuple[Report, bool]` keeps its signature; behavior changes to preserve `Status: skipped` with its answer and to report `ok questions "<open> open, <answered> answered, <skipped> skipped"`.
- **`vdlc/answers.py`**
  - Existing alias `PostJson = Callable[[str, dict[str, str], dict], dict]`.
  - `def answers_film(film_path: str | Path, post_json: PostJson | None = None) -> tuple[Report, bool]` keeps its signature; behavior changes to mark normalized `skip` answers as `Status: skipped` with row `ok question <id> skipped`, skip Ollama calls and authored-content writes, and report `ok answers "<n> applied, <k> skipped, <m> open"`.

## Out of scope
- Changing the workflow, book or script stages.
- Making author questions blocking.
- Changing how non-skip answers are applied.
- Redesigning the question file format beyond preserving the `skip` answer and `Status: skipped`.
- Changing the workflow’s open-question counting command.
- Adding network-dependent tests, secrets, or manual test steps.

## Open questions
None.
