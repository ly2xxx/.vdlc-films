<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-loop.md#rules-for-every-piece,docs/vdlc-loop.md#facts-the-plan-must-not-guess,docs/vdlc-loop.md#piece-1@73840ac -->
## Summary
Adds a new `vdlc questions` stage that writes `films/<film>/questions.md` as the author’s single place to answer title questions, scene `[guess: …]` questions, and quality-control notes. The book workflow runs it after “Run book”, preserves answers and unapplied notes on rerun, and the pull request reports how many questions remain open.

## Behaviour
1. Given a film whose canvas has a title node and `book_slug(title, film.path.name) == film.path.name`, when `collect_questions(film)` is called, then the first returned question has `id == "title"`, `kind == "title"`, and `question == 'The title is "<title>", the folder name. What is the story\'s title?'` with `<title>` read from that title node.
2. Given a film with no canvas title node or with a title node whose `book_slug(title, film.path.name)` differs from `film.path.name`, when `collect_questions(film)` is called, then no returned question has `kind == "title"`.
3. Given a film’s scenes, when `collect_questions(film)` is called, then for every scene in `film.scenes` and every distinct stripped body line matching `GUESS`, in scene then line order, it returns one `kind == "guess"` question with `scene == scene.scene`, `file == "scenes/<name>.md"`, `line` equal to the stripped line, and `id == f"{scene.scene}-{sha1(stripped_line).hexdigest()[:6]}"`.
4. Given one scene contains the same stripped `GUESS` line more than once, when `collect_questions(film)` is called, then that scene returns exactly one guess question for that line.
5. Given a scene has no line matching `GUESS`, when `collect_questions(film)` is called, then that scene returns no guess question.
6. Given a film with no scenes, when `questions_film(film_path)` is called, then it writes `films/<film>/questions.md` with no guess questions, reports the `ok questions ...` row, and returns `(report, True)`.
7. Given `film_name` and a list of `Question` objects, when `render_questions(film_name, questions)` is called, then the returned string starts with `# Questions for the author: <film_name>`, contains one sentence on how to answer, and renders each question as a `## <id>` block with the lines `Scene:`, `File:`, `Line:`, `Question:`, `Answer:`, `Status:` in that order, omitting empty fields except `Answer:`, which is always present.
8. Given a questions Markdown file whose blocks have id `title`, have a `Line:` line, and have neither, when `read_questions(path)` is called, then the block with id `title` has `kind == "title"`, each block with a `Line:` line has `kind == "guess"`, and each remaining block has `kind == "note"`.
9. Given an existing `films/<film>/questions.md` with an `Answer:` for an id that `collect_questions(film)` still returns, when `questions_film(film_path)` runs, then the rewritten file keeps that `answer` on the same id.
10. Given an existing questions file with a note block whose `Status:` line is absent or is not `applied`, when `questions_film(film_path)` runs, then the rewritten file keeps that note block.
11. Given an existing questions file with a note block whose `Status:` line is `applied`, or with any block that is not a currently collected question and not a kept note, when `questions_film(film_path)` runs, then the rewritten file omits that block.
12. Given a valid film with no existing `questions.md`, when `questions_film(film_path)` runs, then it creates and writes `films/<film>/questions.md` as the current questions, returns `(report, True)`, and the CLI exits 0.
13. Given `questions_film(film_path)` completes for a valid film, when the report is inspected, then it contains the row `ok`, item `questions`, note `<n> open, <m> answered`, where `n` is the number of `Answer:` lines with only whitespace after the colon in the written file and `m` is the number with non-whitespace text.
14. Given a valid film, when `python -m vdlc questions films/<film>` is run, then it invokes `questions_film` for that film, emits its report, and exits 0.
15. Given a missing film folder or a film without `scenes/`, when `python -m vdlc questions <path>` is run, then it emits the existing `fail` `input` report and exits 2 without writing a questions file.
16. Given `.github/workflows/vdlc-github-book.yml`, when job `book` is inspected, then a step running `python -m vdlc questions "films/${{ needs.resolve.outputs.film }}"` appears after the step named `Run book` and before the commit step.
17. Given the questions file contains `OPEN` lines matching `^Answer:[[:space:]]*$` and `OPEN` is above 0, when the `pull-request` job builds `PR_BODY` in step `Open pull request`, then after the existing QC note `PR_BODY` contains the paragraph `Questions for the author: $OPEN open in films/$FILM/questions.md.` with the values expanded.
18. Given the questions file contains 0 lines matching `^Answer:[[:space:]]*$`, when the `pull-request` job builds `PR_BODY`, then the author-questions paragraph is absent.
19. Given `README.md`, when the `## Quality control` section is read, then it contains a paragraph whose key phrase is `**Author questions**`.
20. Given the test suite, when `tests/test_questions.py` is run without network access, secrets, or manual steps, then it covers title question present and absent, stable guess ids, answers kept on rerun, note blocks kept, and file shape.
21. Given the workflow test suite, when `tests/test_workflow.py` is run, then it covers the questions step in job `book` and the `OPEN` paragraph in the pull-request job.
22. Given the README test suite, when `tests/test_readme.py` is run, then it checks the `**Author questions**` key phrase.
23. Given the repository after this change, when the full `pytest` suite is run, then all pre-existing tests still pass.

## Interfaces
**`vdlc/questions.py` (new)**
```python
GUESS = re.compile(r"\[guess(?::[^\]]*)?\]")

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

def collect_questions(film: Film) -> list[Question]: ...
def render_questions(film_name: str, questions: list[Question]) -> str: ...
def read_questions(path: str | Path) -> list[Question]: ...
def questions_film(film_path: str | Path) -> tuple[Report, bool]: ...
```
`collect_questions` uses existing `vdlc.book.book_slug(title, fallback)` with `fallback = film.path.name` for the title check. `questions_film` writes `films/<film>/questions.md` and returns a `vdlc.report.Report` plus success bool.

**`vdlc/__main__.py`**
- Import `questions_film` from `vdlc.questions`.
- In `build_parser() -> argparse.ArgumentParser`, add subcommand `questions` with positional argument `film`, no `--force`.
- In `main(argv: list[str] | None = None) -> int`, add dispatch `elif args.command == "questions": report, clean = questions_film(args.film)`.
- Existing `FileNotFoundError` handling continues to produce exit 2 for bad input.

**`.github/workflows/vdlc-github-book.yml`**
- Job `book`: add a step running `python -m vdlc questions "films/${{ needs.resolve.outputs.film }}"`, after `Run book` and before the commit step, using the existing engine setup and `PYTHONPATH`.
- Job `pull-request`, step `Open pull request`: after the existing QC note, add:
  ```bash
  OPEN=$(grep -cE '^Answer:[[:space:]]*$' "films/$FILM/questions.md" 2>/dev/null || true)
  ```
  When `OPEN` is above 0, append exactly:
  ```text
  Questions for the author: $OPEN open in films/$FILM/questions.md.
  ```

**`README.md`**
- Add an `**Author questions**` paragraph inside `## Quality control`.

**Tests**
- Add `tests/test_questions.py`.
- Extend `tests/test_workflow.py` for the new book step and pull-request paragraph.
- Extend `tests/test_readme.py` for the `**Author questions**` key phrase.

## Out of scope
- Auto-answering questions or changing the script, book, or story based on answers.
- Creating or editing quality-control note blocks; this change only preserves existing notes.
- Changes to page geometry, the existing book/quality-control/lint rules, or stages outside the named questions step.
- The canvas, refs, and pictures stages; Gemini; audio; drawing SVG in the engine; and the vdlc-plugin skills.
- Committing generated MP4/animatic artifacts or adding model calls to the questions stage.

## Open questions
- The exact wording of the one how-to-answer sentence in `questions.md` is not specified; assumption: any single non-empty explanatory sentence is acceptable as long as the rest of the shape matches.
- The design does not give `Scene:`, `File:`, or `Line:` values for the title question; assumption: they are empty and are therefore omitted under the “empty fields omitted” rule.
- The design does not define `read_questions` behavior for a missing file; assumption: `questions_film` treats a missing file as no existing questions and writes a new file, while `read_questions` is specified for an existing file.
- The design does not name the title-reading helper; assumption: use the existing title-node extraction in `vdlc.script.extract_title_logline` and take its title value before comparing with `book_slug`.
