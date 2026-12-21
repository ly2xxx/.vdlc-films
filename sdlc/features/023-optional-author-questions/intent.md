<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-questions-optional.md#rules,docs/vdlc-questions-optional.md#facts,docs/vdlc-questions-optional.md#change@5c77550 -->
# Intent: Optional author questions

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Authors reviewing generated picture-book questions currently get a question for the scene header that only explains the `[guess: …]` marker, so they must sift a spurious question per scene. They also need a way to dismiss a question that is optional or not worth changing, without editing scenes, canvas or notes. This adds noise and effort to the review gate even though author questions are meant to be optional and non-blocking.

## Outcome
The author-question flow in `vdlc/questions.py` and `vdlc/answers.py` treats the marker explanation as explanatory text, keeps real markers as questions, and lets `skip` close any question without changing authored content. Reports and `questions.md` keep skipped questions distinct from open and answered, and the README tells authors that questions are optional and how to skip one. An empty answer remains open; the run continues.

## Done when
- The scene header line `Read by hand from the spread; unsure words are marked [guess: …].` produces no author question, while `[guess: 瞒着父母]`, bare `[guess]`, and a line with both a placeholder and a real marker still produce a question.
- An empty answer remains open and the run continues; an answer of `skip` (including normalized forms such as `Skip.`) marks any kind of question `Status: skipped` with no Ollama call and no change to scenes, canvas or notes, and reports `ok question <id> skipped`.
- `questions.md` and the `questions`/`answers` reports preserve `skip` and skipped status, count skipped questions separately from open and answered, and use the report text `ok questions "<open> open, <answered> answered, <skipped> skipped"` and `ok answers "<n> applied, <k> skipped, <m> open"`.
- The README’s Quality control section states that author questions are optional and never block the run, that the header line’s `[guess: …]` is not asked, and that `skip` closes a question without changing anything, with README tests checking “optional” and “`skip`”.
- The existing tests still pass.

## Not in scope
Changing the workflow, book or script stages; making author questions blocking; changing how non-skip answers are applied; redesigning the question file format; adding network-dependent tests.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-questions-optional.md#rules`
- `docs/vdlc-questions-optional.md#facts`
- `docs/vdlc-questions-optional.md#change`

