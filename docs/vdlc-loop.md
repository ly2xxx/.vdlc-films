# VDLC author loop, character kit and animatic

Asked for by Yang on Dec 21, 2026. Every book so far ended "needs author" with
the same questions (the `[guess: …]` markers, a working title), drawn
characters were redrawn for every film, and nothing showed the pacing before
paid video work. This epic closes those gaps: the author answers questions in a
file and the next run applies them (Ollama), Opus's character drawings become a
shared kit shown on a cast page, and Ollama plans a silent animatic that ffmpeg
renders. Built in 5 pieces, in order. Each extends the code earlier pieces
merged and never redesigns it.

## Rules for every piece

- **Extend, don't redesign**: the Rules of `docs/vdlc-book.md`,
  `docs/vdlc-qc.md` and `docs/vdlc-lint.md` still hold: package `vdlc/`, one
  module per stage with `<stage>_film(film_path, …) -> tuple[Report, bool]`,
  a CLI subcommand in `vdlc/__main__.py`, Markdown report, exit 0/1/2, files
  only inside the repository, model calls only through `vdlc.ollama.chat`.
- **Never block the book**: questions, answers, the kit and the animatic add
  `ok`/`warn` rows. Only bad input (exit 2) or a missing tool the stage needs
  (exit 1) fails.
- **Deterministic checks decide**: Ollama output is validated by fixed rules;
  an invalid reply gets one retry, then a fallback or a `warn` row.
- **Answers live in a file**: `films/<film>/questions.md` on `vdlc/<film>`.
  The author edits it, then runs the workflow from `script`.
- **The kit is shared**: `cards/kit/<card-id>.svg`, one per card, reused by
  every film. The engine never draws a kit; the quality-control session does.
- **The animatic MP4 is never committed** (`.gitignore` has `*.mp4`); it is the
  run artifact `animatic`. `book/shots.json` is committed.
- **Tests**: pytest, one file per new module (`tests/test_<module>.py`), no
  network, no keys, Ollama faked with `post_json`. Existing tests keep passing;
  a piece may edit an existing test only where its section names that test.
- **README**: each piece adds the paragraph or bullet its section names, and a
  `tests/test_readme.py` test for its key phrase. No new `##` heading.
- **Never in scope**: the canvas, refs and pictures stages; Gemini; audio;
  drawing SVG in the engine; the vdlc-plugin skills (changed outside the
  pipeline).

## Facts the plan must not guess

Read from the code on Dec 21, 2026 (main at 5fb22e7). Use these exactly.

- `vdlc/vault.py`: `load_film(path) -> Film(path, root, scenes, cards, canvas)`;
  `scenes` sorted by `order`; `Scene.scene` is the id ("1", "2A", "outro"),
  `Scene.path` the file, `Scene.body` the text after front matter;
  `_read_front_matter(path) -> (meta: dict, body: str)`; `_sections(body)`
  maps each `## ` heading to its text. Cards' front matter has `name`, which
  `Card` does not keep.
- `vdlc/script.py`: `extract_title_logline(canvas)` uses the node with
  `id == "title"`, its first `# ` line (cut at `" · "`) and the next non-empty
  line; `scene_prompt(scene, film, title, logline, previous_panels)` returns
  `"\n\n".join(parts) + "\n" + NARRATION_RULE`; `dialogue_lines(section)`.
- `vdlc/book.py`: `book_slug(title, fallback)`; `_load_illustration(path)`
  returns a Drawing or None; `_write_pdf(title, logline, manifest, film_path,
  problems=None) -> (bytes, overflow)` ends each page with
  `finish_page(label)`; `book_film` turns label "title" into item
  "title page layout", any other into `panel <label> layout`. Manifest keys:
  film, title, logline, pages, backend, pdf; page numbers start at 2.
- `vdlc/refs.py`: `selected_ids(script) -> (character_ids, prop_ids)`, unique,
  in script order.
- `vdlc/ollama.py`: `chat(prompt, model, as_json=True, post_json=…)` returns
  parsed JSON; the prompt is `body["messages"][0]["content"]`. Model:
  `load_config().text_model`. `vdlc/lint.py`: `blocklist(root)`,
  `lint_prompt(text, terms)` raises `BlockedTerm(term)`.
- Canvas files are written `json.dumps(canvas, indent=1, ensure_ascii=False) + "\n"`.
- Fixture film (`vault` fixture, tests/conftest.py): title node text starts
  `# 001 walter-dad · story board`; `scenes/s4-elevator.md` has the line
  `- Co-worker 1: Hi dummy [guess]`; `scenes/outro.md` has a
  `[guess: the notebook only gives the line, not the picture]` line.
- Test helpers: tests/test_script.py `_fake_post(replies, calls)`,
  `_reply_for(scene)`; tests/test_book.py `_film(vault)`, `_valid_book(film,
  panels)`, `_write_script`, `_scene`, `_panel`, `_outputs(film) -> (pdf, json)`;
  tests/test_workflow.py `load_workflow()`, `_job(id)`, `step_by_id`, `_runs`,
  `FILM_EXPR`, `FORCE_EXPR`, `EXPECTED_NAMES`, `_simulate(start, failing)`.
- `.github/workflows/vdlc-github-book.yml`: each stage job checks out
  `vdlc/<film>`, sets up Python 3.12, checks the engine out to `.vdlc-engine`,
  runs `pip install -r .vdlc-engine/requirements.txt`, runs
  `python -m vdlc <stage> "films/${{ needs.resolve.outputs.film }}" ${{ FORCE }}`
  with `PYTHONPATH: ${{ github.workspace }}/.vdlc-engine`, then a commit step
  (env `STAGE`) doing `git add -A "films/$FILM" cards`. Job ids: resolve,
  canvas, script, book, qc, pull-request ("7 · ✋ Open the pull request",
  builds `PR_BODY` in step "Open pull request").
- ffmpeg is not on the Ubuntu 24.04 runner image: install with
  `sudo apt-get install -y ffmpeg` (6.1.1, decodes SVG via librsvg, has
  `zoompan` and `subtitles`). Verified locally: a segment is
  `ffmpeg -y -i <frame> -vf "scale=1920:1440:force_original_aspect_ratio=decrease,pad=1920:1440:(ow-iw)/2:(oh-ih)/2:color=white,zoompan=<z,x,y>:d=<N>:s=960x720:fps=24,format=yuv420p" -frames:v <N> -c:v libx264 <seg>.mp4`;
  segments join with `ffmpeg -y -f concat -safe 0 -i list.txt -vf "subtitles=subs.srt" -c:v libx264 -pix_fmt yuv420p -movflags +faststart <out>.mp4`
  run in the folder holding `list.txt` and `subs.srt`.

## Done

- Piece 1 (PR 126, feature 018): `vdlc/questions.py` with `GUESS`,
  `Question(id, kind, scene, file, line, question, answer, status)`,
  `collect_questions(film)`, `render_questions(film_name, questions)`,
  `read_questions(path)` and `questions_film(film_path)`; a guess question's
  `question` is its line. CLI `questions`. Job `book` has step
  "Write author questions" (`id: questions`); "Open pull request" adds the
  open-question count. README **Author questions** paragraph. 427 tests.
- Piece 2 (PR 133, feature 019): `vdlc/answers.py` with
  `answers_film(film_path, post_json=None)`; title, guess (`yes`/`keep`/
  `correct`, or checked Ollama changes, one retry) and note answers (only
  `scenes/*.md`, found by `File:` or `Scene:`); applied questions get
  `Status: applied`. `scene_prompt` adds `Author notes (follow them):` when a
  scene has that section. CLI `answers`. Job `script` runs step "Apply author
  answers" (`id: answers`) and forces the script when scenes or the canvas
  changed. README **Answering questions** paragraph. 469 tests.
- Piece 3 (PR 142, feature 020): `vdlc/kit.py` with `KIT_MAX_BYTES`,
  `ALLOWED_TAGS`, `kit_path(root, card_id)` and `svg_problems(path)` (stops at
  entities without parsing). `book.json` has `cast`: `[{"card", "kit"}]`,
  characters then props; rows `ok cast "<k> of <n> cards have a kit[; missing:
  …]"` and `warn card <id> kit <problem>`. Problem-free kits are drawn on Cast
  pages (2 × 3) after the title page, labelled with the card's `name`; panel
  `page` numbers shift by the Cast page count; label `cast` maps to
  `cast page layout`. README **Character kit** paragraph. 503 tests.
- Piece 4 (PR 149, feature 021): `vdlc/shots.py` with `MOVES`,
  `ShotsValidationError(ValueError)`, `shots_prompt`, `validate_shots`,
  `default_shots` and `shots_film(film_path, force=False, post_json=None)`; it
  reads the script with `vdlc.book._read_script` and writes
  `book/shots.json` `{"film", "source", "seconds", "shots"}` (`indent=2`).
  Rows: `ok shots "exists"`, `ok shots "<n> shots, <t> s"` (Ollama or zero
  panels) or `warn shots "<reason>; default plan"` alone. CLI
  `shots [--force]`. README Outputs bullet. 559 tests.
- Piece 5 (PR 156, feature 022): `vdlc/animatic.py` with `FPS`, `WHITE_FRAME`,
  `AnimaticInputError(ValueError)`, `zoom_expr(move, n)` (n as a number;
  `pan-left`/`pan-right`), `srt`, `segment_command` (named, quoted zoompan
  options), `concat_command` and `animatic_film(film_path, force=False,
  run=subprocess.run)`; frame = `book/illustrations/<panel>.svg`, else
  `book/pictures/<panel>.jpg`, else white; slug from `script.json`'s title. CLI
  `animatic [--force]`. Workflow job `animatic` "7 · Silent animatic" (shots,
  animatic, artifact `animatic`, commit `shots.json`); `pull-request` is
  "8 · ✋ Open the pull request" and still runs when job 7 fails. README stages,
  Outputs and local commands. 594 tests.

## Piece 1: Author questions file

The book run writes the author's open questions to `films/<film>/questions.md`.

- New `vdlc/questions.py`: `Question(id, kind, scene, file, line, question,
  answer, status)` dataclass; `GUESS = re.compile(r"\[guess(?::[^\]]*)?\]")`.
- `collect_questions(film) -> list[Question]`: first a `title` question when
  the title node exists and `book_slug(title, film.path.name) == film.path.name`
  (question: `The title is "<title>", the folder name. What is the story's
  title?`); then one `guess` question per body line holding a GUESS match, in
  scene then line order, id `f"{scene.scene}-{sha1(line.strip())[:6]}"`
  (hex), `file` = `scenes/<name>.md`, `line` = the stripped line. Equal
  lines in one scene give one question. No title node: no title question.
- `render_questions(film_name, questions) -> str`: `# Questions for the
  author: <film>`, one sentence on how to answer, then per question a block
  `## <id>` followed by `Scene:`, `File:`, `Line:`, `Question:`, `Answer:`,
  `Status:` lines (empty fields omitted, except `Answer:`, always present).
- `read_questions(path) -> list[Question]` parses that shape; kind is `title`
  for id `title`, `guess` when a `Line:` is present, else `note` (a question
  the quality-control session added, with `Scene:` and `Question:`).
- `questions_film(film_path) -> (Report, bool)`: collects, keeps each existing
  answer by id, keeps `note` blocks without `Status: applied`, drops the rest,
  writes the file, reports `ok questions "<n> open, <m> answered"`. Exit 0.
- CLI `python -m vdlc questions films/<film>`.
- Workflow: in job `book`, a step running the questions command after "Run
  book" and before the commit. In "Open pull request", after the QC note:
  `OPEN=$(grep -cE '^Answer:[[:space:]]*$' "films/$FILM/questions.md" 2>/dev/null || true)`;
  when it is above 0, add a paragraph
  `Questions for the author: $OPEN open in films/$FILM/questions.md.`
- README: a **Author questions** paragraph in `## Quality control`.
- Tests: `tests/test_questions.py` (title question present and absent, guess
  ids stable, answers kept on rerun, note blocks kept, file shape); workflow
  and README tests.

## Piece 2: Apply author answers

A run from `script` applies the answered questions, then writes the script.

- New `vdlc/answers.py`, `answers_film(film_path, post_json=None) -> (Report,
  bool)`. No questions file: `ok answers "no questions"`, exit 0. Only
  questions with an answer and no `Status: applied` are applied; each applied
  one gets `Status: applied` in the rewritten file.
- `title`: replace the title node heading's title part, keeping any
  `" · …"` suffix; the answer must be one line of 1–80 characters.
- `guess`, answer `yes`, `keep` or `correct` (any case, trailing `.!`
  ignored): remove `r" ?\[guess(?::[^\]]*)?\]"` from that line only.
- `guess`, other answers: Ollama gets the scene file's body, the line, the
  question and the answer, and replies `{"changes": [{"old", "new"}]}`. Valid
  when: 1–6 changes; each `old` is a whole body line found exactly once; the
  asked line is one `old`; no `new` holds `[guess`; each `new` keeps its
  `old`'s first character and `|` count; no `#` heading or front-matter line
  changes; `lint_prompt` passes. An `OSError` or `ValueError` from `chat`
  counts as invalid. One retry with the error appended; then
  `warn question <id> "answer not applied: <reason>"`, file unchanged.
- `note`: append `- <question> <answer>` to a `## Author notes` section at
  the end of the scene file (created if missing). `scene_prompt` adds a part
  `Author notes (follow them):\n<section>` when the section exists.
- A line no longer found: `warn question <id> "line changed"`.
- CLI `python -m vdlc answers films/<film>`.
- Workflow: job `script` gets a step `id: answers` before "Run script" that
  runs the command and, when `git diff --quiet -- "films/$FILM/scenes"
  "films/$FILM/story.canvas"` fails, writes `flag=--force` to
  `$GITHUB_OUTPUT`; "Run script" appends `${{ steps.answers.outputs.flag }}`
  after the existing force expression.
- README: a **Answering questions** paragraph in `## Quality control`, and
  the **Author questions** paragraph says equal lines in one scene share one
  question.
- Tests: `tests/test_answers.py`; a `scene_prompt` test in
  tests/test_script.py; workflow and README tests.

## Piece 3: Character kit and cast page

The book opens with a cast page drawn from `cards/kit/<card-id>.svg`.

- New `vdlc/kit.py`: `KIT_MAX_BYTES = 200_000`; `ALLOWED_TAGS = {"svg", "g",
  "rect", "circle", "ellipse", "line", "polyline", "polygon", "path"}`;
  `kit_path(root, card_id)`; `svg_problems(path) -> list[str]`: "larger than
  200 KB", "entities are not allowed" (text has `<!DOCTYPE` or `<!ENTITY`),
  "not readable SVG" (parse fails, root not `svg`, or `svg2rlg` gives None
  or a zero size), `element <tag> not allowed` per other tag (sorted, once),
  "links are not allowed" (any `href` attribute).
- `book_film`: cast = `selected_ids(script)` characters then props. When at
  least one has a kit without problems, a cast page follows the title page:
  heading "Cast", kits in a 2 × 3 grid (more pages past 6), each scaled into
  its cell with the card's front-matter `name` (from
  `_read_front_matter(card.path)` over `load_film(film).cards`; else its id)
  below. `vdlc/kit.py` imports nothing from `vdlc/book.py`.
  `finish_page("cast")`; `book_film` maps label "cast" to item
  "cast page layout". Panel page numbers shift by the cast page count.
- Manifest key `cast`: `[{"card": id, "kit": "cards/kit/<id>.svg" or null}]`.
- Rows: `ok cast "<k> of <n> cards have a kit"` plus `; missing: <ids>` when
  any lack one; `warn card <id> kit "<problem>"` for a kit with problems.
- README: a **Character kit** paragraph in `## Quality control`.
- Tests: `tests/test_kit.py`; cast tests in tests/test_book.py (page present,
  absent without kits, page shift, bad kit warned and left out).

## Piece 4: Shot plan

Ollama plans a duration and a camera move for every panel.

- New `vdlc/shots.py`: `MOVES = ("hold", "zoom-in", "zoom-out", "pan-left",
  "pan-right")`, seconds 2–8 whole numbers. `shots_prompt(script)` lists each
  panel's id, narration, shot and dialogue count, and asks for
  `{"shots": [{"panel", "seconds", "move"}]}`.
- `validate_shots(reply, panel_ids)`: exact keys, every panel once in script
  order, seconds and move in range; raises `ShotsValidationError`.
- `default_shots(script)`: `seconds = min(8, max(3, round(words / 3)))` of the
  narration, move `hold`.
- `shots_film(film_path, force=False, post_json=None)`: "exists" unless
  `force` or the panel ids changed; one retry; still invalid, or an
  `OSError`/`ValueError` from `chat`: the default plan and `warn shots "<reason>; default plan"`.
  Writes `book/shots.json`: `{"film", "source": "ollama"|"default",
  "seconds": total, "shots": [...]}`; `ok shots "<n> shots, <t> s"`.
- CLI `python -m vdlc shots films/<film> [--force]`.
- README: an Outputs bullet for `book/shots.json`.
- Tests: `tests/test_shots.py`.

## Piece 5: Silent animatic

ffmpeg turns the frames, the shot plan and the narration into an MP4.

- New `vdlc/animatic.py`: frame per panel = the illustration when
  `_load_illustration` reads it, else `book/pictures/<panel>.jpg`, else a
  white `lavfi` `color=c=white:s=960x720` input. `zoom_expr(move, n)` gives the
  zoompan `z`, `x`, `y`: hold z=1; zoom-in `min(1+0.15*on/n,1.15)`; zoom-out
  `max(1.15-0.15*on/n,1)`; pans z=1.15 with x moving across. `srt(shots,
  script)` times each narration to its shot. `segment_command(...)` and
  `concat_command(...)` return the Facts commands as lists.
- `animatic_film(film_path, force=False, run=subprocess.run)`: needs
  `book/shots.json` (else exit 2); no `ffmpeg` on PATH: `fail animatic
  "ffmpeg not found"`, exit 1; writes `book/<slug>-animatic.mp4` in a temp
  folder first; `ok animatic "<file>, <n> shots, <t> s"`.
- CLI `python -m vdlc animatic films/<film> [--force]`.
- Workflow: job `animatic`, "7 · Silent animatic", needs resolve and qc, `if`
  qc succeeded; installs ffmpeg, runs `shots` then `animatic --force`, uploads
  artifact `animatic`, commits (`STAGE: animatic`). Job `pull-request` becomes
  "8 · ✋ Open the pull request", needs resolve, qc, animatic, same `if`; the
  body says `Silent animatic: the animatic artifact of run <id>.` when
  `needs.animatic.result == 'success'`. Update `EXPECTED_NAMES` and the tests
  that name the pull-request job.
- README: the stage in `## What it does`; an Outputs bullet.
- Tests: `tests/test_animatic.py` (commands, zoom, SRT; one real render
  skipped without ffmpeg, checking 960×720 and total length); workflow tests.
