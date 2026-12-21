<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-loop.md#rules-for-every-piece,docs/vdlc-loop.md#facts-the-plan-must-not-guess,docs/vdlc-loop.md#piece-1@8fb1c04 -->
## Approach
Add a deterministic `vdlc/questions.py` stage that collects the title question and distinct `GUESS` lines, renders and reads the author-facing Markdown, and rewrites it while preserving answers by id and unapplied note blocks. Then wire the same stage into the CLI, the book workflow after “Run book”, the pull-request body, and the README, with tests proving each behaviour without network or model calls.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `films/<film>/questions.md` is written and read back in the specified shape, including a title question only when the title node exists and its slug equals the folder name, guess questions from marked scene lines, and note blocks added by quality control. | 1, 2, 3, 5, 7, 8 | 1, 2 |
| Guess questions are one per distinct stripped line matching `GUESS`, in scene then line order, with stable SHA-1-based ids, and equal lines in one scene give one question. | 3, 4, 5 | 1 |
| Re-running keeps existing answers by id and keeps note blocks without `Status: applied`; other blocks are dropped, the file is rewritten, and the report is `ok questions "<n> open, <m> answered"` with exit 0. | 9, 10, 11, 12, 13 | 2 |
| `python -m vdlc questions films/<film>` runs the stage; the book workflow runs it after “Run book” and before the commit; the pull-request job adds `Questions for the author: $OPEN open in films/$FILM/questions.md.` when `OPEN` is above 0. | 14, 15, 16, 17, 18 | 3, 4 |
| README has an **Author questions** paragraph in `## Quality control`, and tests cover the questions module, the workflow step and the README key phrase. | 19, 20, 21, 22 | 3, 4 |
| The existing tests still pass. | 23 | 4 |

## Phase 1: Questions model and Markdown shape
<!-- phase: 1 -->
<!-- targets: vdlc/questions.py, tests/test_questions.py -->
<!-- frozen: tests/test_main.py, tests/test_workflow.py, tests/test_readme.py, tests/test_book.py, tests/test_script.py, tests/test_vault.py -->

**Goal:** `collect_questions`, `render_questions` and `read_questions` produce the specified question list and Markdown shape without writing files.

**Changes:**
- `vdlc/questions.py` (new):
  - Imports: `hashlib`, `re`, `from dataclasses import dataclass`, `from pathlib import Path`, `from vdlc.book import book_slug`, `from vdlc.script import extract_title_logline`, `from vdlc.vault import Film`.
  - Define `GUESS = re.compile(r"\[guess(?::[^\]]*)?\]")`.
  - Define exactly:
    ```python
    @dataclass
    class Question:
        id: str
        kind: str
        scene: str
        file: str
        line: str
        question: str
        answer: str
        status: str
    ```
  - Implement `def collect_questions(film: Film) -> list[Question]:`
    - Build `canvas = film.canvas or {}` and find a node with `node.get("id") == "title"` in `canvas.get("nodes", [])`.
    - When that node exists, call `extract_title_logline(canvas)` and take its title value. If `book_slug(title, film.path.name) == film.path.name`, append first:
      ```python
      Question(
          id="title",
          kind="title",
          scene="",
          file="",
          line="",
          question=f'The title is "{title}", the folder name. What is the story\'s title?',
          answer="",
          status="",
      )
      ```
    - Then iterate `for scene in film.scenes:` and `for raw in scene.body.splitlines():`. Set `line = raw.strip()`. Keep a per-scene `seen: set[str]`; skip a line when `line in seen` or `GUESS.search(line)` is false. Add `line` to `seen`, compute `digest = hashlib.sha1(line.encode("utf-8")).hexdigest()[:6]`, and append:
      ```python
      Question(
          id=f"{scene.scene}-{digest}",
          kind="guess",
          scene=scene.scene,
          file=f"scenes/{scene.path.name}",
          line=line,
          question=line,
          answer="",
          status="",
      )
      ```
      The guess `question` text is the stripped line itself; this is the open-question assumption below.
  - Implement `def render_questions(film_name: str, questions: list[Question]) -> str:`
    - First line exactly `# Questions for the author: {film_name}`.
    - Second paragraph exactly `Answer each question by writing after \`Answer:\` and keep the \`Status:\` line.`
    - For each question, emit `## {q.id}` then labels in this order: `Scene:`, `File:`, `Line:`, `Question:`, `Answer:`, `Status:`.
    - Omit a label when its value is empty/whitespace, except always emit `Answer:`; write `Answer: ` with one trailing space when `q.answer` is empty.
    - Put one blank line after each block and return with a final newline.
  - Implement `def read_questions(path: str | Path) -> list[Question]:`
    - Read `Path(path).read_text(encoding="utf-8")`.
    - Split blocks on lines beginning exactly `## `; ignore text before the first block.
    - For each block, take the heading text as `id`; parse known labels `Scene`, `File`, `Line`, `Question`, `Answer`, `Status` with `line.split(":", 1)[1].strip()`.
    - Set `kind` to `"title"` when `id == "title"`; else `"guess"` when parsed `Line` is non-empty; else `"note"`.
    - Return `Question(id, kind, scene, file, line, question, answer, status)` with missing fields as `""`.
- `tests/test_questions.py` (new):
  - Imports: `hashlib`, `json`, `Path`, `pytest`, `from vdlc.questions import GUESS, Question, collect_questions, read_questions, render_questions`, `from vdlc.vault import load_film`.
  - Helper `_film(vault) -> Path` returns `vault / "films/001-walter-dad"`; helper `_load(vault)` returns `load_film(_film(vault))`.
  - `test_collect_title_question(vault)` proves spec behaviour 1: load the fixture film, call `collect_questions`, assert the first question has `id == "title"`, `kind == "title"`, and `question == 'The title is "001 walter-dad", the folder name. What is the story\'s title?'`. Assert title block fields `scene`, `file`, `line` are `""`.
  - `test_no_title_question_when_node_missing(vault)` proves behaviour 2: load `story.canvas` with `json.loads`, remove nodes whose `id == "title"`, write back with `json.dumps(canvas, indent=1, ensure_ascii=False) + "\n"`, reload, and assert no question has `kind == "title"`.
  - `test_no_title_question_when_slug_differs(vault)` proves behaviour 2: change the title node text to `# 999 other · story board`, write the canvas with the same JSON dump shape, reload, and assert no question has `kind == "title"`.
  - `test_collect_guess_questions_order_and_ids(vault)` proves behaviour 3: build expected `(scene.scene, stripped_line, file_name)` pairs by walking `film.scenes` and scene bodies with the same distinct-line rule, then assert `[(q.scene, q.line) for q in questions if q.kind == "guess"]` equals the expected order, and each guess `id == f"{scene}-{hashlib.sha1(line.encode('utf-8')).hexdigest()[:6]}"` with `file == f"scenes/{file_name}"`.
  - `test_equal_guess_lines_in_one_scene_give_one_question(vault)` proves behaviour 4: take `films/001-walter-dad/scenes/s4-elevator.md`, find the first line matching `GUESS`, append the same stripped line once more, reload, and assert exactly one guess question has that `scene` and `line`.
  - `test_scene_without_guess_has_no_guess_question(vault)` proves behaviour 5: pick `scenes/s1-dinner.md`, remove every line matching `GUESS`, reload, and assert no guess question has that scene id.
  - `test_render_questions_shape()` proves behaviour 7: render a list containing one title `Question`, one guess `Question`, and one note `Question`; assert the string starts with `# Questions for the author: 001-walter-dad\n`, contains the how-to sentence, contains `## title`, `## 2A-abc123`, `## note-1` in order, and contains `Scene:`, `File:`, `Line:`, `Question:`, `Answer:`, `Status:` in the required order for the guess and note blocks. Assert the title block omits `Scene:`, `File:`, and `Line:` and still has `Answer:`.
  - `test_read_questions_kinds(tmp_path)` proves behaviour 8: write a temporary `questions.md` with a `## title` block, a `## guess-id` block containing `Line: - a [guess]`, and a `## note-id` block with no `Line:`; call `read_questions`; assert kinds `["title", "guess", "note"]` and the parsed fields match. Use only `tmp_path`; no teardown beyond pytest temp cleanup.

**Definition of done:**
- [ ] `tests/test_questions.py`, `test_collect_title_question`: proves spec behaviour 1 with the exact title sentence and title id/kind.
- [ ] `tests/test_questions.py`, `test_no_title_question_when_node_missing` and `test_no_title_question_when_slug_differs`: prove spec behaviour 2.
- [ ] `tests/test_questions.py`, `test_collect_guess_questions_order_and_ids`: proves spec behaviour 3 with scene-then-line order and SHA-1 ids.
- [ ] `tests/test_questions.py`, `test_equal_guess_lines_in_one_scene_give_one_question`: proves spec behaviour 4.
- [ ] `tests/test_questions.py`, `test_scene_without_guess_has_no_guess_question`: proves spec behaviour 5.
- [ ] `tests/test_questions.py`, `test_render_questions_shape` and `test_read_questions_kinds`: prove spec behaviours 7 and 8.
- [ ] No file is written by this phase's module functions; `questions_film` is intentionally absent until Phase 2.

**Verify:**
```bash
python -m pytest tests/test_questions.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Write, preserve and report
<!-- phase: 2 -->
<!-- targets: vdlc/questions.py, tests/test_questions.py -->
<!-- frozen: tests/test_main.py, tests/test_workflow.py, tests/test_readme.py, tests/test_book.py, tests/test_script.py, tests/test_vault.py -->

**Goal:** `questions_film` writes `questions.md`, preserves answers by id and unapplied notes, drops the rest, and reports open/answered counts.

**Changes:**
- `vdlc/questions.py`:
  - Add imports `from vdlc.report import Report` and `from vdlc.vault import Film, load_film`.
  - Implement `def questions_film(film_path: str | Path) -> tuple[Report, bool]:`
    - `film_dir = Path(film_path)`.
    - If `not film_dir.is_dir()` or `not (film_dir / "scenes").is_dir()`, raise `FileNotFoundError(str(film_dir))` so the existing CLI maps it to exit 2.
    - Load with `film = load_film(film_dir)`.
    - `path = film_dir / "questions.md"`.
    - `existing = read_questions(path) if path.exists() else []`.
    - `answers_by_id = {q.id: q.answer for q in existing if q.kind != "note"}`.
    - `kept_notes = [q for q in existing if q.kind == "note" and q.status.strip() != "applied"]`.
    - `questions = collect_questions(film)`; for each collected question set `question.answer = answers_by_id.get(question.id, "")`.
    - `questions.extend(kept_notes)` so kept note blocks appear after currently collected questions.
    - `text = render_questions(film.path.name, questions)` and `path.write_text(text, encoding="utf-8")`.
    - Count answer lines with `[line for line in text.splitlines() if line.startswith("Answer:")]`; `open_count` is the number whose text after `Answer:` strips to `""`; `answered_count` is the number whose text after `Answer:` strips to a non-empty string.
    - Create `report = Report(f"VDLC questions: {film_dir}")`, add `report.add("ok", "questions", f"{open_count} open, {answered_count} answered")`, and return `(report, True)`.
- `tests/test_questions.py`:
  - Add imports `from vdlc.questions import questions_film`, `from vdlc.report import Report`.
  - Helper `_question_row(report) -> object` returns the row whose `item == "questions"` from `report.rows`.
  - `test_questions_film_creates_file_and_reports(vault)` proves behaviours 6 and 12: call `questions_film(_film(vault))`; assert `clean is True`, `path.exists()`, text starts with `# Questions for the author: 001-walter-dad`, `read_questions(path)` has the same ids as `collect_questions(load_film(film))`, and the row is `status == "ok"`, `item == "questions"`, note `f"{len(collected)} open, 0 answered"`.
  - `test_questions_film_keeps_answer_by_id(vault)` proves behaviour 9: call once, replace the first `Answer: ` with `Answer: A better title`, call again, read back, and assert the `title` question's `answer == "A better title"` and the report note ends with `1 answered`.
  - `test_questions_film_keeps_unapplied_notes_and_drops_applied_and_stale(vault)` proves behaviours 10 and 11: before calling, write a `questions.md` containing `## note-open` with no `Status:`, `## note-applied` with `Status: applied`, and `## stale` with `Line: old [guess]`; call `questions_film`; read back and assert `note-open` is present, `note-applied` is absent, and `stale` is absent.
  - `test_questions_film_no_scenes_writes_without_guess(vault)` proves behaviour 6: delete every file inside `films/001-walter-dad/scenes/` but keep the directory; call `questions_film`; assert the file exists, `read_questions` has no `kind == "guess"` question, and the report row is `ok questions` with a `<n> open, <m> answered` note.
  - `test_questions_film_reports_open_and_answered_counts(vault)` proves behaviour 13: call once, edit the first two `Answer:` lines to `Answer: one` and `Answer: two`, call again, recompute open/answered from the rewritten text, and assert the report note equals `f"{open_count} open, {answered_count} answered"`.
  - Use only `vault`/`tmp_path`; no background processes or manual cleanup.

**Definition of done:**
- [ ] `tests/test_questions.py`, `test_questions_film_creates_file_and_reports`: proves the valid-film write path and `(report, True)`.
- [ ] `tests/test_questions.py`, `test_questions_film_keeps_answer_by_id`: proves answers are kept by id on rerun.
- [ ] `tests/test_questions.py`, `test_questions_film_keeps_unapplied_notes_and_drops_applied_and_stale`: proves note retention and other-block dropping.
- [ ] `tests/test_questions.py`, `test_questions_film_no_scenes_writes_without_guess`: proves the no-scenes case still writes and reports.
- [ ] `tests/test_questions.py`, `test_questions_film_reports_open_and_answered_counts`: proves the exact `"<n> open, <m> answered"` report note from the written file.
- [ ] The file is rewritten on every successful call; no model call and no network access.

**Verify:**
```bash
python -m pytest tests/test_questions.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: CLI and README
<!-- phase: 3 -->
<!-- targets: vdlc/__main__.py, README.md, tests/test_questions.py, tests/test_readme.py -->
<!-- frozen: tests/test_main.py, tests/test_workflow.py, tests/test_book.py, tests/test_script.py, tests/test_vault.py -->

**Goal:** `python -m vdlc questions films/<film>` runs the stage with the existing exit codes, and README documents **Author questions** under quality control.

**Changes:**
- `vdlc/__main__.py`:
  - Add `from vdlc.questions import questions_film` next to the other stage imports.
  - In `build_parser()`, after the `book` parser, add:
    ```python
    questions = commands.add_parser("questions", help="Write the author questions file for a film.")
    questions.add_argument("film")
    ```
    Do not add `--force`.
  - In `main()`, add:
    ```python
    elif args.command == "questions":
        report, clean = questions_film(args.film)
    ```
    before the final `else`. The existing `except (FileNotFoundError, ConfigError, CanvasInputError, RefsInputError, PicturesInputError, BookInputError)` block stays unchanged and catches the `FileNotFoundError` raised by `questions_film`.
- `README.md`:
  - Inside `## Quality control`, add exactly one paragraph with key phrase `**Author questions**`, for example:
    `**Author questions**: after the book PDF is built, the workflow writes \`films/<film>/questions.md\` on \`vdlc/<film>\` with the title question, every \`[guess: …]\` line, and quality-control notes. Answer each question after \`Answer:\`; answers and unapplied notes are kept when the workflow runs again.`
  - Do not add a new `##` heading or change existing headings.
- `tests/test_questions.py`:
  - Add `from vdlc.__main__ import build_parser, main`.
  - `test_build_parser_adds_questions_command()` proves interface: parse `["questions", "films/001-walter-dad"]`, assert `args.command == "questions"`, `args.film == "films/001-walter-dad"`, and `not hasattr(args, "force")`.
  - `test_main_questions_writes_file_and_exits_zero(vault, capsys)` proves behaviour 14: assert `main(["questions", "films/001-walter-dad"]) == 0`, `films/001-walter-dad/questions.md` exists, and `capsys.readouterr().out` contains `ok` and `questions`.
  - `test_main_questions_missing_film_exits_two(tmp_path, monkeypatch, capsys)` proves behaviour 15: `monkeypatch.chdir(tmp_path)`, assert `main(["questions", "films/missing"]) == 2`, output contains `fail` and `input`, and `tmp_path/"films/missing/questions.md"` does not exist.
  - `test_main_questions_without_scenes_exits_two(vault, capsys)` proves behaviour 15: remove `films/001-walter-dad/scenes` entirely, assert `main(["questions", "films/001-walter-dad"]) == 2`, and assert `films/001-walter-dad/questions.md` does not exist.
- `tests/test_readme.py`:
  - Add `test_quality_control_mentions_author_questions()`: `section = _section("Quality control")`; assert `"**Author questions**" in section`.

**Definition of done:**
- [ ] `tests/test_questions.py`, `test_build_parser_adds_questions_command`: proves the CLI parser has `questions` with a positional film and no force flag.
- [ ] `tests/test_questions.py`, `test_main_questions_writes_file_and_exits_zero`: proves spec behaviour 14.
- [ ] `tests/test_questions.py`, `test_main_questions_missing_film_exits_two` and `test_main_questions_without_scenes_exits_two`: prove spec behaviour 15 and that no questions file is written on bad input.
- [ ] `tests/test_readme.py`, `test_quality_control_mentions_author_questions`: proves spec behaviour 19 and 22.
- [ ] README still satisfies existing heading-order and quality-control tests.

**Verify:**
```bash
python -m pytest tests/test_questions.py tests/test_readme.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Book workflow and pull-request summary
<!-- phase: 4 -->
<!-- targets: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py -->
<!-- frozen: tests/test_readme.py, tests/test_main.py, tests/test_questions.py, tests/test_book.py, tests/test_script.py, tests/test_vault.py -->

**Goal:** The book job runs the questions stage after “Run book” and before the commit, and the pull-request job reports open author questions only when `OPEN > 0`.

**Changes:**
- `.github/workflows/vdlc-github-book.yml`:
  - In job `book`, insert a step immediately after the step named `Run book` and before the commit step whose run contains `git add -A "films/$FILM" cards`:
    ```yaml
          - name: Write author questions
            id: questions
            run: python -m vdlc questions "films/${{ needs.resolve.outputs.film }}"
            env:
              PYTHONPATH: ${{ github.workspace }}/.vdlc-engine
    ```
    Match the existing indentation and engine setup style used by sibling stage steps. Do not add `--force`.
  - In job `pull-request`, step `Open pull request`, after the existing QC note append logic and before the pull request is created, add:
    ```bash
          OPEN=$(grep -cE '^Answer:[[:space:]]*$' "films/$FILM/questions.md" 2>/dev/null || true)
          OPEN=${OPEN:-0}
          if [ "$OPEN" -gt 0 ]; then
            PR_BODY="$PR_BODY
    Questions for the author: $OPEN open in films/$FILM/questions.md."
          fi
    ```
    Use the existing `PR_BODY` and `FILM` variables in that step. The appended paragraph text is exactly `Questions for the author: $OPEN open in films/$FILM/questions.md.`.
- `tests/test_workflow.py`:
  - `test_book_job_runs_questions_after_book_before_commit()` proves behaviour 16: `job = _job("book")`; collect `runs = [step.get("run", "") for step in job["steps"]]`; find the index containing `python -m vdlc book`, the index containing `python -m vdlc questions`, and the index containing `git add -A "films/$FILM" cards`; assert `book_i < questions_i < commit_i`, the questions run equals `python -m vdlc questions "films/${{ needs.resolve.outputs.film }}"`, and `"FORCE" not in runs[questions_i]`.
  - `test_pull_request_reports_author_questions()` proves behaviours 17 and 18: `run = _pr_create_run()`; assert the exact `OPEN=$(grep -cE '^Answer:[[:space:]]*$' "films/$FILM/questions.md" 2>/dev/null || true)` line is present; assert `if [ "$OPEN" -gt 0 ]; then` appears before `Questions for the author: $OPEN open in films/$FILM/questions.md.`; assert that paragraph text is present exactly.
  - If `_pr_create_run()` returns the step run text, use it directly; if it returns a tuple, use its first string element consistent with existing tests in the file.
- `tests/test_workflow.py` stays the only workflow test target; do not edit `tests/test_readme.py` or `tests/test_questions.py` in this phase.

**Definition of done:**
- [ ] `tests/test_workflow.py`, `test_book_job_runs_questions_after_book_before_commit`: proves the questions step is in job `book`, after “Run book”, before the commit, and uses the resolved film expression.
- [ ] `tests/test_workflow.py`, `test_pull_request_reports_author_questions`: proves the pull-request step greps open `Answer:` lines and conditionally adds the exact paragraph.
- [ ] `python -m pytest tests/test_workflow.py -v` passes.
- [ ] `python -m pytest -q` passes, proving all pre-existing tests and all phase tests together.

**Verify:**
```bash
python -m pytest tests/test_workflow.py -v
python -m pytest -q
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Title extraction or slug comparison may differ from the fixture’s expected `001 walter-dad` / `001-walter-dad`; Phase 1’s title-present and title-absent tests catch this.
- Guess ordering, duplicate suppression, or SHA-1 id formatting may drift; Phase 1’s order/id and duplicate tests catch this.
- Rerun logic may accidentally drop answers, keep `Status: applied` notes, or keep stale blocks; Phase 2’s preservation and drop tests catch this.
- Open/answered counts may count non-`Answer:` lines; Phase 2’s count test recomputes from the written file.
- CLI bad input may write a file or exit 1 instead of 2; Phase 3’s missing-film and missing-scenes tests catch this.
- Workflow shell quoting or missing-file `grep` behaviour may make `OPEN` empty; Phase 4’s exact snippet test and the `OPEN=${OPEN:-0}` normalization cover this.
- README heading order or quality-control section tests may break; Phase 3’s README test and existing `tests/test_readme.py` cover this.
- Full-suite regressions from the new CLI import or workflow YAML; Phase 4’s full `pytest -q` run catches them.

## Open questions
- Spec behaviour 3 does not name the guess `question` text. Assumption: use the stripped matched line as both `line` and `question`.
- Spec behaviour 7 does not fix the exact how-to-answer sentence. Assumption: use `Answer each question by writing after \`Answer:\` and keep the \`Status:\` line.`; any single non-empty sentence is acceptable if the rest of the shape matches.
- Spec behaviour 7 does not give title `Scene:`, `File:`, or `Line:` values. Assumption: they are empty and therefore omitted by the renderer.
- `read_questions` is specified only for an existing file. Assumption: direct calls on a missing path raise the normal `FileNotFoundError`; `questions_film` treats a missing questions file as empty before writing.
- `Status: applied` matching is assumed to be exact lowercase after stripping. Other statuses, including uppercase variants, are kept as unapplied notes.
- Answers are assumed to be single-line values after `Answer:`. Multi-line answers are not specified and are not parsed as a single answer.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/018-vdlc-loop-piece-1-author-questions/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/018-vdlc-loop-piece-1-author-questions`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

