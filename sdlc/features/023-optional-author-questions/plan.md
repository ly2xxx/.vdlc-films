<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-questions-optional.md#rules,docs/vdlc-questions-optional.md#facts,docs/vdlc-questions-optional.md#change@b9f6fdc -->
## Approach
Make the smallest change: teach `vdlc/questions.py` to recognise placeholder `[guess: …]` markers and preserve/report `skipped` questions, teach `vdlc/answers.py` to short-circuit normalised `skip` answers before any apply or Ollama path, and update the README paragraphs plus focused tests. No new dependencies or workflow changes.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| The scene header line `Read by hand from the spread; unsure words are marked [guess: …].` produces no author question, while `[guess: 瞒着父母]`, bare `[guess]`, and a line with both a placeholder and a real marker still produce a question. | 1, 2, 3, 4, 5, 6, 7, 8 | Phase 1 |
| An empty answer remains open and the run continues; an answer of `skip` (including normalized forms such as `Skip.`) marks any kind of question `Status: skipped` with no Ollama call and no change to scenes, canvas or notes, and reports `ok question <id> skipped`. | 9, 10, 11, 12 | Phase 2 |
| `questions.md` and the `questions`/`answers` reports preserve `skip` and skipped status, count skipped questions separately from open and answered, and use the report text `ok questions "<open> open, <answered> answered, <skipped> skipped"` and `ok answers "<n> applied, <k> skipped, <m> open"`. | 12, 13, 14 | Phase 1, Phase 2 |
| The README’s Quality control section states that author questions are optional and never block the run, that the header line’s `[guess: …]` is not asked, and that `skip` closes a question without changing anything, with README tests checking “optional” and “`skip`”. | 15, 16 | Phase 3 |
| The existing tests still pass. | 17 | Phase 1, Phase 2, Phase 3 |

## Phase 1: Ignore placeholder markers and preserve skipped question reports
<!-- phase: 1 -->
<!-- targets: vdlc/questions.py, tests/test_questions.py -->
<!-- frozen: vdlc/answers.py, tests/test_answers.py, README.md, tests/test_readme.py -->

**Goal:** `collect_questions` no longer asks about the header placeholder, while real markers still create questions, and `questions_film` preserves skipped status and reports skipped counts.

**Changes:**
- `vdlc/questions.py`:
  - Add module-level placeholder regex and function:
    - `_PLACEHOLDER = re.compile(r"\[guess:\s*(?:…|\.\.\.)\s*\]")`
    - `def is_placeholder(marker: str) -> bool:` returning `_PLACEHOLDER.fullmatch(marker.strip()) is not None`.
  - In `collect_questions(film: Film) -> list[Question]`, keep the existing stripped-line `seen` deduplication. Before creating a guess question, compute `markers = GUESS.findall(line)` and skip the line when `not any(not is_placeholder(marker) for marker in markers)`. Keep the existing id `<scene>-<sha1(line)[:6]>` and `file=f"scenes/{scene.path.name}"`.
  - In `questions_film(film_path: str | Path) -> tuple[Report, bool]`, replace the non-note answer lookup with an existing-question lookup by id, e.g. `existing_by_id = {q.id: q for q in existing if q.kind != "note"}`. For each collected question with a matching previous question, copy `question.answer = old.answer` and, when `old.status.strip() == "skipped"`, set `question.status = "skipped"`. Keep `kept_notes` exactly as today.
  - After rendering and writing `questions.md`, compute counts from the final `questions` list:
    - `open_count = sum(1 for q in questions if not q.answer.strip() and q.status.strip() != "skipped")`
    - `answered_count = sum(1 for q in questions if q.answer.strip() and q.status.strip() != "skipped")`
    - `skipped_count = sum(1 for q in questions if q.status.strip() == "skipped")`
    - `report.add("ok", "questions", f"{open_count} open, {answered_count} answered, {skipped_count} skipped")`
- `tests/test_questions.py`:
  - Import `is_placeholder` from `vdlc.questions`.
  - Add parameterised `test_is_placeholder(marker, expected)` covering `[guess: …]`, `[guess: ...]`, `[guess:   …   ]`, `[guess: ... ]`, `[guess]`, `[guess: 瞒着父母]`, and `[guess: … more]`.
  - Add `test_collect_questions_ignores_header_and_placeholders_but_keeps_real_markers(vault)`.
  - Add `test_questions_film_preserves_skipped_answer_and_reports_skipped(vault)`.
  - Update `test_questions_film_reports_open_and_answered_counts` so the expected report message keeps its existing open/answered numbers and appends `, 0 skipped`.

**Definition of done:**
- [ ] `tests/test_questions.py`, `test_is_placeholder`: proves spec behaviours 1 and 2. Use `pytest.mark.parametrize` with the exact marker strings above and assert `is_placeholder(marker) is expected`. No teardown is needed.
- [ ] `tests/test_questions.py`, `test_collect_questions_ignores_header_and_placeholders_but_keeps_real_markers(vault)`: proves spec behaviours 3-8. In a fresh `vault`, load `film = load_film(_film(vault))`, take `scene = film.scenes[0]`, write a scene body containing the header line, a real `[guess: 瞒着父母]` line, bare `[guess]`, a mixed `[guess: …]` plus real marker line, a duplicate of the real line, and a placeholder-only line. Reload with `load_film(_film(vault))`, filter `q.kind == "guess"`, and assert the question lines are exactly the real, bare, and mixed lines in body order; assert the first question id is `f"{scene.scene}-{hashlib.sha1(real_line.encode('utf-8')).hexdigest()[:6]}"` and file is `f"scenes/{scene.path.name}"`. No teardown beyond the temporary `vault`.
- [ ] `tests/test_questions.py`, `test_questions_film_preserves_skipped_answer_and_reports_skipped(vault)`: proves spec behaviours 13 and 14. Load `film_path = _film(vault)`, `film = load_film(film_path)`, pick an existing `kind == "guess"` question from `collect_questions(film)`, write `questions.md` with `render_questions(film.path.name, [Question(id=target.id, kind=target.kind, scene=target.scene, file=target.file, line=target.line, question=target.question, answer="Skip.", status="skipped")])`, then call `questions_film(film_path)`. Assert `ok is True`, the rewritten file contains `Answer: Skip.` and `Status: skipped`, `read_questions(film_path / "questions.md")` still has that id with `answer == "Skip."` and `status == "skipped"`, and `_question_row(report)[-1]` equals `f"{len(all_questions) - 1} open, 0 answered, 1 skipped"`. No teardown beyond the temporary `vault`.
- [ ] `tests/test_questions.py`, updated `test_questions_film_reports_open_and_answered_counts`: proves the new `ok questions "<open> open, <answered> answered, <skipped> skipped"` shape for a zero-skipped file by appending `, 0 skipped` to the existing expected message.
- [ ] The Verify block below exits 0 and shows the new placeholder/report assertions passing.

**Verify:**
```bash
python -m pytest tests/test_questions.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Skip answers close questions without applying anything
<!-- phase: 2 -->
<!-- targets: vdlc/answers.py, tests/test_answers.py -->
<!-- frozen: vdlc/questions.py, tests/test_questions.py, README.md, tests/test_readme.py -->

**Goal:** `answers_film` marks normalised `skip` answers as `Status: skipped`, reports `ok question <id> skipped`, makes no Ollama call, leaves authored content unchanged, and reports applied/skipped/open counts.

**Changes:**
- `vdlc/answers.py`:
  - Keep `PostJson = Callable[[str, dict[str, str], dict], dict]` unchanged.
  - In `answers_film(film_path: str | Path, post_json: PostJson | None = None) -> tuple[Report, bool]`, after reading `questions.md`, process questions by index and compute `normalised = question.answer.strip().lower().rstrip(".!")`.
  - Before the existing empty-answer/applied guard, handle skip:
    - If `normalised == "skip"` and `question.status.strip() == "skipped"`, continue without a row and without incrementing `skipped`.
    - If `normalised == "skip"` otherwise, replace the list entry with `_replace_status(question, "skipped")`, increment a local `skipped` counter, add `report.add("ok", "question", f"{question.id} skipped")`, mark the file as changed, and `continue`.
  - Leave `_SIMPLE_GUESS` and the existing title/guess/note apply paths unchanged for non-skip answers. Existing applied questions still get `_replace_status(..., "applied")` and `ok question <id> applied`.
  - After processing, write `questions.md` with `render_questions(film.path.name, questions)` whenever any status changed, so `Status: skipped` and the original answer such as `Skip.` are preserved.
  - Compute final open count as `sum(1 for q in questions if not q.answer.strip() and q.status.strip() != "skipped")`.
  - Replace the final report row with `report.add("ok", "answers", f"{applied} applied, {skipped} skipped, {open_count} open")`, where `skipped` counts questions newly skipped in this call.
- `tests/test_answers.py`:
  - Update every existing assertion on the final `ok answers` message to include the new skipped count, normally `0 skipped`, while preserving the existing applied/open numbers.
  - Add `test_answers_skip_title_normalized_marks_skipped_without_post_or_writes(vault)`.
  - Add `test_answers_skip_guess_does_not_change_scene_or_canvas(scene4)`.
  - Add `test_answers_skip_note_does_not_append_or_touch_canvas(vault)`.
  - Add `test_answers_empty_answer_stays_open_and_no_question_row(vault)`.
  - Add `test_answers_already_skipped_is_left_alone(vault)`.

**Definition of done:**
- [ ] `tests/test_answers.py`, `test_answers_skip_title_normalized_marks_skipped_without_post_or_writes(vault)`: proves spec behaviours 9 and 12 for a title question. Use `film = _film(vault)`, `_write_questions(film, [_title_q(answer="Skip.")])`, capture `_title_line(film)` and `(film / "story.canvas").read_text(encoding="utf-8")`, use `post, calls = _fake([], [])`, call `answers_film(film, post)`, and assert `ok is True`, `calls == []`, title line and canvas unchanged, `_status(film, "title") == "skipped"`, `_rows(report)` contains the row `("ok", "question", "title skipped")`, and the final row is `("ok", "answers", "0 applied, 1 skipped, 0 open")`. No extra teardown: `vault` is a temporary copy and `_fake` is in-process.
- [ ] `tests/test_answers.py`, `test_answers_skip_guess_does_not_change_scene_or_canvas(scene4)`: proves spec behaviours 9 and 12 for a guess question. Use `film = scene4`, `_write_questions(film, [_guess_q(answer="skip")])`, capture `_scene_text(film, "s4-elevator.md")` and `(film / "story.canvas").read_text(encoding="utf-8")`, use `post, calls = _fake([], [])`, call `answers_film(film, post)`, and assert `calls == []`, scene and canvas unchanged, `_status(film, "q1") == "skipped"`, `_rows(report)` contains `("ok", "question", "q1 skipped")`, and the final row is `("ok", "answers", "0 applied, 1 skipped, 0 open")`. No extra teardown.
- [ ] `tests/test_answers.py`, `test_answers_skip_note_does_not_append_or_touch_canvas(vault)`: proves spec behaviours 9 and 12 for a note question. Use `film = _film(vault)`, `_write_questions(film, [_note_q(file="scenes/s1-dinner.md", answer="skip")])`, capture `(film / "scenes/s1-dinner.md").read_text(encoding="utf-8")` and canvas text, use `post, calls = _fake([], [])`, call `answers_film(film, post)`, and assert `calls == []`, scene and canvas unchanged, `_status(film, "note-1") == "skipped"`, `_rows(report)` contains `("ok", "question", "note-1 skipped")`, and the final row is `("ok", "answers", "0 applied, 1 skipped, 0 open")`. No extra teardown.
- [ ] `tests/test_answers.py`, `test_answers_empty_answer_stays_open_and_no_question_row(vault)`: proves spec behaviour 10. Use `_write_questions(film, [_title_q(answer="")])`, call `answers_film(film, _fake([], [])[0])`, assert `ok is True`, status remains empty, the fake was not called, no `ok question` row exists, and the final row is `("ok", "answers", "0 applied, 0 skipped, 1 open")`. No extra teardown.
- [ ] `tests/test_answers.py`, `test_answers_already_skipped_is_left_alone(vault)`: proves spec behaviour 11. Use `_write_questions(film, [_title_q(answer="Skip.", status="skipped")])`, call `answers_film(film, _fake([], [])[0])`, assert status stays `skipped`, the fake was not called, no `ok question` row is written, and the final row is `("ok", "answers", "0 applied, 0 skipped, 0 open")`. No extra teardown.
- [ ] The Verify block below exits 0 and shows skip normalisation, no-post, unchanged-content, count, and already-skipped assertions passing.

**Verify:**
```bash
python -m pytest tests/test_answers.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Document optional questions and skip
<!-- phase: 3 -->
<!-- targets: README.md, tests/test_readme.py -->
<!-- frozen: vdlc/questions.py, vdlc/answers.py, tests/test_questions.py, tests/test_answers.py -->

**Goal:** README’s Quality control section documents optional author questions, the header placeholder exception, and `skip`, with README tests proving the exact phrases.

**Changes:**
- `README.md`:
  - In `## Quality control`, replace the **Author questions** paragraph with text that includes: author questions are `optional`; they `never block the run`; they are written to `films/<film>/questions.md`; the scene header line `Read by hand from the spread; unsure words are marked [guess: …].` explains the marker and its `[guess: …]` is `not asked`; real markers such as `[guess: 瞒着父母]` or bare `[guess]` still become questions; and keep the exact sentence `Equal lines in one scene share one question`.
  - In `## Quality control`, replace the **Answering questions** paragraph with text that includes: write answers after `Answer:` and keep the `Status:` line; `skip` closes a question without changing anything (scenes, canvas or notes); an empty answer leaves the question open and the run continues; applied questions use `Status: applied`; skipped questions use `Status: skipped`.
- `tests/test_readme.py`:
  - Add `test_quality_control_author_questions_are_optional_and_header_not_asked()`.
  - Add `test_quality_control_answering_questions_mentions_skip()`.

**Definition of done:**
- [ ] `tests/test_readme.py`, `test_quality_control_author_questions_are_optional_and_header_not_asked`: proves spec behaviour 15. Extract `_section("Quality control")`, isolate the paragraph matching `r"\*\*Author questions\*\*(.*?)(?=\n\n|\Z)"` with `re.S`, and assert the paragraph contains `optional`, `never block the run`, `[guess: …]`, and `not asked`. No teardown.
- [ ] `tests/test_readme.py`, `test_quality_control_answering_questions_mentions_skip`: proves spec behaviour 16. Extract `_section("Quality control")`, isolate the paragraph matching `r"\*\*Answering questions\*\*(.*?)(?=\n\n|\Z)"` with `re.S`, and assert the paragraph contains `` `skip` `` and `closes a question without changing anything`. No teardown.
- [ ] Existing README tests still pass, including `**Author questions**`, `films/<film>/questions.md`, `**Answering questions**`, `questions.md`, `Status: applied`, and `Equal lines in one scene share one question`.
- [ ] The Verify block below exits 0.

**Verify:**
```bash
python -m pytest tests/test_readme.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The placeholder regex may be too narrow or too broad; Phase 1’s parameterised `test_is_placeholder` and collection test catch missing bare `[guess]`, mixed markers, or placeholder-only lines.
- `questions_film` may lose skipped status or count skipped as open/answered; Phase 1’s preservation and report tests catch this.
- `answers_film` may call an apply path before the skip branch, causing scene/canvas/note writes or `post_json` calls; Phase 2’s skip title/guess/note tests assert `calls == []` and unchanged content.
- Normalised skip may miss `Skip.` or treat empty answers as skip; Phase 2’s title and empty-answer tests catch this.
- Already-skipped questions may get a duplicate `ok question` row; Phase 2’s already-skipped test catches this.
- README tests may match the wrong paragraph; Phase 3 isolates the **Author questions** and **Answering questions** paragraphs explicitly.

## Open questions
None.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/023-optional-author-questions/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/023-optional-author-questions`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

