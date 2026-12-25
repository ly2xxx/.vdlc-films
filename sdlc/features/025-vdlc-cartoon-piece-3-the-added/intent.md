<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-3@cbe5955 -->
# Intent: Cartoon Piece 3 — The Added Lines

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The cartoon team can already build a film from a finished picture book and name its figures, but it cannot yet add short spoken lines that make the panels play while keeping the book’s narration and dialogue exact. Without this, the cartoon is limited to the book’s words, or extra lines are ad hoc: hard to review, easy to let overwrite the book, and unsafe to send to recording or filming. The cost is a weaker cartoon or manual, unrepeatable script editing.

## Outcome
Each film can produce `films/<film>/cartoon/script.json` and `script.md` on the branch `cartoon/<film>`, containing every book line unchanged plus zero or more added lines marked `"added": true`, each of which can be dropped. The script records film, title, source (`ollama`, `book` or `edited`) and lines with id, panel, who, text, mood and added; `who` is a cast name, two joined as `brother+sister`, or `narrator`, and `mood` is `happy`, `excited`, `shock`, `deadpan` or empty. The work belongs in `vdlc_cartoon/lines.py`, with the `lines` command in `vdlc_cartoon/__main__.py` and offline tests in `tests/cartoon/test_lines.py`; new code is confined to `vdlc_cartoon/` and may import `vdlc`, never the reverse, leaving `vdlc/`, the workflows, the shows and `requirements.txt` untouched. The model only references existing book-line ids or adds new lines, model calls go through `vdlc.ollama.chat`, blocked terms through `vdlc.lint`, and deterministic checks decide whether the result is accepted before a person approves and merges the script. A failed reply falls back to the book’s words alone, so a film is always possible; this piece produces no sound or video and posts nothing.

## Done when
- `python -m vdlc_cartoon lines films/<film> [--note TEXT] [--reply "/line …"] [--force]` writes `cartoon/script.json` and `script.md` with the required fields and allowed `who`/`mood` values, keeps an existing script unless there is a note or `--force`, and exits 1 when a supplied note fails while keeping the script.
- `book_lines(book, who)` cuts narration only between sentences and numbers book lines `<panel>.n1` / `<panel>.d1`; the model reply only says existing book-line ids or new `{who, text, mood}` lines; and `arrange(reply, book, cast, terms)` keeps every book line exactly once and unchanged while enforcing: every panel once and in order; every book line once; narration in its panel and order; spoken lines in their scene; at most 5 added lines per panel, 12 words and 90 characters each; no markup, Chinese, link, planning note or blocked term; a known speaker, two joined, or one unseen story-named film voice; added lines never `extra-N` or `narrator`; total `seconds(lines)` at most 1.6 times the book alone; `LinesError` names the first broken rule.
- `lines_film(...)` retries once with the reason, then falls back to the book's words only with a `warn` row, allows 300 seconds for the book-sized reply, and provides `edit`, `show`, `plain_lines` and `read_script`; `/line 3 new words` and `/line 3 drop` work, and `show(script, cast)` numbers added lines through the film in `script.md`.
- Offline tests in `tests/cartoon/test_lines.py` on The Field Snail prove Yang's ten lines of version B pass, each rule is broken once, the retry and fallback work, and every reply is covered.
- A person can review and merge the script before anything is recorded or filmed; no sound or video is produced or committed, and no film is posted.
- The existing tests still pass.

## Not in scope
- Editing `vdlc/`, `vdlc-github-book.yml`, `templates/vdlc-book.yml`, `requirements.txt`, or changing Bounce Back and Safe Mode.
- Changing the book's narration or glosses; added lines are the only new words and each is droppable.
- Recording voices, filming, rendering, mixing, committing sound or video artifacts, or posting a film anywhere.
- Chinese voices, YouTube, paid pictures or video, and Gemini.
- Any work beyond generating, editing and reviewing the cartoon script.

## Open questions
- What exactly are “Yang's ten lines of version B”? Assumed to be the prototype's fixture for The Field Snail, not wording to invent in this intent.
- How is the one unseen voice “whose name the story says” identified? Assumed `arrange` uses the existing cast and book/story text; no new casting behavior or cast-file change is implied.
- Should a failed `--note` partially update the script? Assumed no: the existing script is kept and the command exits 1, as stated in the approved design.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-cartoon.md#rules-for-every-piece`
- `docs/vdlc-cartoon.md#facts-the-plan-must-not-guess`
- `docs/vdlc-cartoon.md#done`
- `docs/vdlc-cartoon.md#piece-3`

