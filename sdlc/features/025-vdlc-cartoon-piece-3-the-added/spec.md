<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-3@9d5bda5 -->
## Summary
Piece 3 adds a `lines` command and `vdlc_cartoon/lines.py` so each film can produce a reviewable `films/<film>/cartoon/script.json` and `script.md` on `cartoon/<film>`, containing every book line unchanged plus optional droppable added lines. The script supports Ollama-generated lines with deterministic validation, retry and fallback, plus manual `/line` edits, so a person can review and merge it before any recording or filming. This piece produces no sound or video and posts nothing.

## Behaviour
1. Given a film with a readable book script, cast and no existing script, when `python -m vdlc_cartoon lines films/<film>` runs and the accepted script has no warn or fail row, then it writes `films/<film>/cartoon/script.json` and `films/<film>/cartoon/script.md` and exits 0.
2. Given `cartoon/script.json` was written, when it is parsed, then it has top-level fields `film`, `title`, `source` and `lines`, and `source` is one of `ollama`, `book` or `edited`.
3. Given any line in `script.json`, when it is inspected, then it has fields `id`, `panel`, `who`, `text`, `mood` and `added`; `added` is a JSON boolean, `who` is a cast name, two cast names joined by `+`, or `narrator`, and `mood` is `happy`, `excited`, `shock`, `deadpan` or `""`.
4. Given `cartoon/script.md` was written, when it is read, then it is the output of `show(script, cast)` and added lines are numbered sequentially through the film starting at 1.
5. Given a book script, when `book_lines(book, who)` runs, then narration line ids are `<panel>.n1`, `<panel>.n2`, and dialogue line ids are `<panel>.d1`, `<panel>.d2`, numbered from 1 within each panel and kind, and empty narration or empty dialogue creates no line.
6. Given panel narration containing multiple sentences, when `book_lines` cuts it, then it cuts only between sentences and each resulting text is unchanged from the book.
7. Given a model reply, when `arrange` accepts it, then the reply has the shape `{"panels": [{"id", "lines": [{"say": "<book-line-id>"} or {"who", "text", "mood"}]}]}` and every `say` references an existing book-line id.
8. Given a reply line with an unknown `say`, an extra field, or a new line missing `who`, `text` or `mood`, when `arrange` validates it, then it raises `LinesError` naming the reply-shape rule as the first broken rule.
9. Given a reply that omits a book panel, repeats a panel, or orders panels differently from the book, when `arrange` validates it, then it raises `LinesError` naming the every-panel-once-and-in-order rule as the first broken rule.
10. Given a reply that omits, repeats or changes a book line, when `arrange` validates it, then it raises `LinesError` naming the every-book-line-once-and-unchanged rule as the first broken rule.
11. Given narration is placed under a different panel from its source or out of source order, when `arrange` validates it, then it raises `LinesError` naming the narration-panel-and-order rule as the first broken rule.
12. Given a book dialogue line is placed in a panel outside its source scene, when `arrange` validates it, then it raises `LinesError` naming the spoken-line-scene rule as the first broken rule.
13. Given a panel has more than five added lines, or an added line exceeds 12 words or 90 characters, when `arrange` validates it, then it raises `LinesError` naming the added-line-limit rule as the first broken rule.
14. Given an added line contains markup, Chinese characters, a link, a planning note, or a term rejected by `vdlc.lint.lint_prompt(text, terms)`, when `arrange` validates it, then it raises `LinesError` naming the text-content rule as the first broken rule.
15. Given an added line has an unknown speaker, more than two joined speakers, an `extra-N` speaker, or `narrator`, when `arrange` validates it, then it raises `LinesError` naming the speaker rule as the first broken rule, unless the speaker is exactly one unseen story-named film voice.
16. Given arranged lines and the book lines alone, when `seconds(lines)` is compared, then the arranged lines last at most 1.6 times the book-alone duration, otherwise `arrange` raises `LinesError` naming the duration rule as the first broken rule.
17. Given `arrange` succeeds, when its output is inspected, then every book line appears exactly once unchanged, every added line has `"added": true`, and no book line has `"added": true`.
18. Given the first model reply fails `arrange`, when `lines_film` runs, then it calls `vdlc.ollama.chat` once more with the `LinesError` reason, accepts the second reply only if it passes, and writes it with source `ollama`.
19. Given both model replies fail or no valid reply is produced, when `lines_film` runs, then it writes `cartoon/script.json` and `script.md` with the book’s words alone, sets source to `book`, and adds a `warn` row to the report.
20. Given the default model POST path in `lines_film`, when it sends a book-sized reply request, then it uses a 300-second timeout.
21. Given `cartoon/script.json` already exists and neither `--note` nor `--force` is supplied, when `lines` runs, then `cartoon/script.json` and `cartoon/script.md` are unchanged.
22. Given `--force` is supplied, when `lines` runs, then it regenerates the script even if `cartoon/script.json` exists.
23. Given a note is supplied and accepted, when `lines` runs, then the script is updated, both `cartoon/script.json` and `script.md` are written, and `source` remains one of `ollama`, `book` or `edited`.
24. Given a supplied note fails validation, when `lines` runs, then the existing `cartoon/script.json` and `cartoon/script.md` are unchanged and the command exits 1.
25. Given `/line 3 new words` is passed as `--reply`, when `lines` runs, then `edit` replaces the text of the third added line in `show` order, keeps `added: true`, sets source to `edited`, and writes both script files.
26. Given `/line 3 drop` is passed as `--reply`, when `lines` runs, then `edit` removes the third added line in `show` order, sets source to `edited`, and writes both script files.
27. Given `/line N` is malformed or out of range, when `edit(script, reply, terms=())` is called, then it raises `LinesError`.
28. Given `cartoon/script.json` exists, when `read_script(film_path)` is called, then it returns the parsed script from that file.
29. Given the film path, book script or cast file is missing or unreadable, when `lines` runs, then it reports an input failure and exits 2 without writing `script.json` or `script.md`.
30. Given the `lines` command completes, when the working tree is inspected, then no sound or video artifact has been produced or committed and no film has been posted.
31. Given `tests/cartoon/test_lines.py` runs offline without network access, secrets or manual steps, then it covers The Field Snail, Yang’s ten version-B lines passing, each `arrange` rule broken once, the retry, the fallback, and every reply form from the approved design.
32. Given the existing test suite, when it is run, then it still passes.

## Interfaces

### `vdlc_cartoon/lines.py`
Add:

```python
class LinesError(Exception): ...

def book_lines(book, who): ...

def arrange(reply, book, cast, terms): ...

def seconds(lines): ...

def edit(script, reply, terms=()): ...

def show(script, cast): ...

def plain_lines(...): ...  # exact parameters are not given in the approved design

def read_script(film_path): ...

def lines_film(
    film_path,
    note: str = "",
    reply: str = "",
    force: bool = False,
    post_json=None,
    root=None,
) -> tuple[Report, bool]: ...
```

`lines_film` returns `(Report, bool)` as required by the step contract. `slow_post` is the internal POST helper used by `lines_film`; its 300-second timeout is required, but its exact signature is not specified in the approved design. Return types for `book_lines`, `arrange`, `seconds`, `edit`, `show`, `plain_lines` and `read_script` are not fixed by the approved design; see Open questions.

### `vdlc_cartoon/__main__.py`
Keep:

```python
def build_parser() -> argparse.ArgumentParser: ...
def main(argv: list[str] | None = None) -> int: ...
```

Add a `lines` subcommand accepting:

- positional `film`
- `--note` as text, default `""`
- `--reply` as text, default `""`
- `--force` as a flag, default `False`

### `tests/cartoon/test_lines.py`
Add offline tests for the behaviour above. No new public interface is required.

## Out of scope
- Editing `vdlc/`, `vdlc-github-book.yml`, `templates/vdlc-book.yml`, `requirements.txt`, or making `vdlc/` import `vdlc_cartoon`.
- Changing the book’s narration or glosses; added lines are the only new words and each one is droppable.
- Recording voices, filming, rendering, mixing, committing sound or video artifacts, or posting a film anywhere.
- Chinese voices, YouTube, paid pictures or video, and Gemini.
- Changing Bounce Back and Safe Mode.
- Any work beyond generating, editing and reviewing the cartoon script.
- Adding new casting behavior or changing cast files for the unseen story-named film voice.

## Open questions
- What exactly are “Yang’s ten lines of version B”? Assumed to be the prototype fixture for The Field Snail, not wording to invent here.
- How is the one unseen voice “whose name the story says” identified? Assumed `arrange` uses the existing cast and book or story text; no new casting behavior or cast-file change is implied.
- Should a failed `--note` partially update the script? Assumed no: the existing script is kept and the command exits 1.
- The approved design does not give return types for `book_lines`, `arrange`, `seconds`, `edit`, `show`, `plain_lines` or `read_script`. Assumed script helpers return JSON-shaped Python values and `show` returns Markdown text; exact annotations must be fixed in planning.
- The approved design names `plain_lines` without parameters or behaviour. Assumed it takes the script and returns playback-order lines; implementation must confirm.
- Word counting for the 12-word limit and the `seconds(lines)` duration algorithm are not specified. Assumed deterministic definitions shared by checks and tests.
- Exact detection patterns for markup, Chinese text, links and planning notes are not specified. Assumed deterministic patterns in `lines.py`, with blocked terms still going through `vdlc.lint`.
- Whether an empty `--note` or empty `--reply` counts as supplied is not specified. Assumed empty string means no note or no reply.
- The source value after a successful `--note` is not specified. Assumed it stays within `ollama`, `book` or `edited`, with `book` reserved for fallback.
- The ordering used to choose the “first broken rule” is not specified beyond the rule list. Assumed the check order above is the reporting order.
