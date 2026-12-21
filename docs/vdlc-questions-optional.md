# VDLC author questions: optional, without false guesses

Two small changes to the author-question loop (`docs/vdlc-loop.md`, pieces 1
and 2), built as one feature in at most three phases.

## Rules

- Change only `vdlc/questions.py`, `vdlc/answers.py`, their tests
  (`tests/test_questions.py`, `tests/test_answers.py`), `README.md` and
  `tests/test_readme.py`. The workflow, the book and the script stages stay as
  they are.
- Questions never block a run. An empty answer stays open; the run goes on.
- Tests use the existing `vault` fixture and helpers, with no network.

## Facts

- `vdlc/questions.py`: `GUESS = re.compile(r"\[guess(?::[^\]]*)?\]")`.
  `collect_questions(film)` makes one `kind="guess"` question for every stripped
  scene-body line where `GUESS.search(line)` matches (equal lines in a scene
  once), id `<scene>-<sha1(line)[:6]>`, `file=f"scenes/{scene.path.name}"`.
  `questions_film(film_path)` keeps earlier answers by id
  (`answers_by_id = {q.id: q.answer for q in existing if q.kind != "note"}`),
  keeps notes whose status isn't `applied`, writes `questions.md`, and reports
  `ok questions "<open> open, <answered> answered"` (open = empty `Answer:`).
- `vdlc/answers.py`: `_SIMPLE_GUESS = {"yes", "keep", "correct"}`, compared with
  `answer.strip().lower().rstrip(".!")`. `answers_film(film_path, post_json=None)`
  skips a question whose answer is empty or whose status is `applied`; applied
  ones get `Status: applied` (through `_replace_status` and `render_questions`)
  and a row `ok question <id> applied`; the last row is
  `ok answers "<n> applied, <m> open"`.
- The film's scene files begin with the header line "Read by hand from the
  spread; unsure words are marked [guess: …]." It explains the marker; it is not
  a guess. Today it becomes one question per scene (`1-c36560` … `4-c36560` in
  film 002).
- The workflow counts open questions for the PR with
  `grep -cE '^Answer:[[:space:]]*$'`, so any written answer, `skip` included,
  is not counted as open.

## Change

1. **No question for the marker's own explanation.** A marker whose text after
   `guess:` is only an ellipsis (`…` or `...`, spaces allowed) is a placeholder.
   `collect_questions` asks about a line only when it has at least one marker
   that isn't a placeholder; bare `[guess]` still counts. Add
   `is_placeholder(marker: str) -> bool` in `vdlc/questions.py`. Tests: the
   header line gives no question; `[guess: 瞒着父母]`, `[guess]` and a line with
   a placeholder and a real marker each give one.
2. **`skip` closes a question.** In `answers_film`, an answer equal to `skip`
   (same normalisation as `_SIMPLE_GUESS`, so `Skip.` counts) marks any kind of
   question `Status: skipped`: no Ollama call, no change to scenes, canvas or
   notes, row `ok question <id> skipped`. Skipped questions are not counted as
   open; the last row becomes `ok answers "<n> applied, <k> skipped, <m> open"`.
   A question already `skipped` is left alone. `questions_film` keeps
   `Status: skipped` together with a `skip` answer when it rewrites the file,
   and reports `ok questions "<open> open, <answered> answered, <skipped> skipped"`
   (a skipped question is neither open nor answered).
3. **README.** In `## Quality control`, the **Author questions** paragraph says
   questions are optional and never block the run, and that the header line's
   `[guess: …]` is not asked; the **Answering questions** paragraph says `skip`
   closes a question without changing anything. `tests/test_readme.py` checks
   both phrases: "optional" and "`skip`".
