# VDLC quality control and illustrations

Asked for by Yang on Dec 21, 2026, after the first three sketch-draft books.
The book file is named after the story. Before the pull request opens, the
Claude session driving the run checks the story and layout, fixes small text
faults, reports the rest, and where it can draws a comic-style illustration
below each notebook sketch: a storyboard a person can follow before video.
Built in 4 pieces, in order: 1–3 are SDLC features here; 4 is a skill change
in `ly2xxx/vdlc-plugin`, outside the pipeline. Each piece extends the code the
earlier ones merged, never redesigns it.

## Rules for every piece

- **Extend, don't redesign**: the rules in `docs/vdlc-book.md#rules-for-every-piece`
  and `docs/vdlc-draft.md#rules-for-every-piece` still hold (package `vdlc/`, report
  and exit codes 0/1/2, files only inside the repo, "exists" unless `--force`,
  sketch backend makes no model calls). The one change Yang decided: the
  driving Claude session may add SVG illustrations (piece 4). The engine never
  calls a model to draw them; it only lays out files it finds.
- **Who may do what**: the driving session may edit `narration` and `gloss`
  text in `book/script.json`, fix typos, add `book/illustrations/<panel>.svg`
  and write `book/qc.md`. It never changes panel ids, the panel count, speakers,
  dialogue `line`s, scene files or cards. Anything bigger goes into `qc.md` as
  a finding for the author. Yang merges every pull request.
- **Tests**: pytest in `tests/`, one file per module, no network, no keys; use
  the `vault` fixture in `tests/conftest.py` and the helpers in
  `tests/test_book.py` (`_film`, `_write_script`, `_write_checks`,
  `_write_picture`, `_record_draw_text`). Workflow tests go in
  `tests/test_workflow.py` and use `jobs_by_name`, `needs_of`, `_simulate`.
  Every existing test keeps passing; a test that pins `book.pdf` or a job name
  this epic changes is updated in the same piece.
- **Never in scope**: video, paid image calls, an `ANTHROPIC_API_KEY`, the
  engine calling any model for QC or drawing, changing the default vision
  model, `vdlc-review` reviewer settings.

## Facts the plan must not guess

Read from the code on 2026-12-21 (main at c88681f, after piece 2). Use these exactly.

- `vdlc/book.py` `book_film(film_path, force=False, allow_failed=False) ->
  (Report, bool)` reads `book/script.json` first, writes
  `book/<book_slug(title, film name)>.pdf` and `book/book.json`, skips (row
  `ok`, `exists`) only when `_previous_pdf_name(json_path)` equals the new
  name and that file exists, then deletes stale `book.pdf` / old named PDFs.
  The manifest is `{film, title, logline, pages, backend, pdf}`; a page is
  `{page, panel, scene, layer, picture, illustration, narration, dialogue,
  shot, check}`
  with `picture` from `_picture_repo_path(film_name, panel_id)` =
  `films/<film>/book/pictures/<panel>.jpg`. Pages are built by
  `_build_pages(script, checks, film_name)`.
- `vdlc/book.py` `_write_pdf(title, logline, manifest, film_path) ->
  tuple[bytes, list[str]]`, A5, `margin = 36`, `text_width = width - 2 *
  margin`. Every text call goes through the local `draw_checked(page_label,
  text, x, y, font_size=11, italic=False, leading=14, max_width=text_width)
  -> float`, which adds `page_label` to `overflow` when `y_after + leading <
  margin`. Panel page without an illustration (with one: see piece 2):
  `label = str(page["panel"])`; picture
  `book/pictures/<panel>.jpg` fitted by `_fit_size(iw, ih, text_width, 300)`
  from `y = height - margin`, drawn with `c.drawImage(..., mask="auto")`,
  then `y = y - draw_h - 18`; narration `draw_checked(label, narration,
  margin, y, font_size=11, leading=14)`; `y -= 4`; each dialogue item
  `f"{speaker}: {line}"` (11 pt, leading 14) and, when present, the gloss
  italic 10 pt, leading 13, at `margin + 12`, `max_width=text_width - 12`.
  `book_film` turns each overflow label into a `warn` row `panel <id>
  layout` / `title page layout`.
- `_draw_text(c, text, x, y, font_size=11, italic=False, max_width=348,
  leading=14) -> float` draws wrapped lines with `_wrap` and returns the `y`
  below the last line. `_font_for(text, italic)` picks `STSong-Light` for Han.
- `vdlc/report.py`: `Report.add(status, item, note)` is the only way to add
  a row (no `ok`/`warn` methods); rows are `report.rows`, each with `.item`.
- `tests/test_book.py`: `_outputs(film)` returns `(book/<slug>.pdf,
  book/book.json)` from `script.json`'s title; `_valid_book(film,
  panels=("p1", "p2"))` writes title "Test Film" (`test-film.pdf`);
  `_rows(report, item)` lists rows by item; `_record_draw_text(monkeypatch)`
  records `text, x, y, font_size, leading, returned` per `_draw_text` call.
  `requirements.txt` is pinned by `test_requirements_lists_reportlab`.
- `.github/workflows/vdlc-github-book.yml`: job ids in order `resolve`,
  `canvas`, …, `book` ("5 · Book PDF"), `pull-request` ("6 · ✋ Open the pull
  request", `environment: vdlc-review`, `needs: [resolve, book]`, `if: ${{
  !cancelled() && needs.resolve.result == 'success' && needs.book.result ==
  'success' }}`). The book job's steps: `actions/checkout@v4` with `ref:
  vdlc/${{ needs.resolve.outputs.film }}`, `fetch-depth: 0`;
  `actions/setup-python@v5` (`python-version: "3.12"`); "Check out the vdlc
  engine" (`actions/checkout@v4`, `repository: ${{ inputs.engine_repository
  || 'ly2xxx/.vdlc-films' }}`, `ref: ${{ inputs.engine_ref || 'main' }}`,
  `path: .vdlc-engine`); "Install dependencies" (`pip install -r
  .vdlc-engine/requirements.txt`); "Run book" with env `PYTHONPATH: ${{
  github.workspace }}/.vdlc-engine`; "Commit and push" (`shell: bash`, env
  `FILM`, `STAGE`; sets the bot's git name and email, `git add -A
  "films/$FILM" cards`, commit `vdlc: $STAGE $FILM` unless nothing is
  staged, `git push origin "HEAD:vdlc/$FILM"`). Every job but `resolve` has
  `concurrency: {group: vdlc-${{ needs.resolve.outputs.film }},
  cancel-in-progress: false}`. The PR job checks out `vdlc/<film>`, uploads
  `book-pdf` from `films/<film>/book/*.pdf`, and its "Open pull request" step
  (env `GH_TOKEN`, `FILM`, `BACKEND`) builds `PR_TITLE`, `BOOK_PDF` (from
  `book.json`'s `pdf`) and `PR_BODY`; with an open PR it only echoes "Pull
  request already exists". The header comment lists "Optional variables:
  VDLC_TEXT_MODEL, VDLC_VISION_MODEL, VDLC_IMAGE_MODEL, VDLC_MAX_IMAGES."
- `tests/test_workflow.py` pins `EXPECTED_NAMES` (exact names, in order),
  each job needing the one before and `resolve` (`test_full_needs_chain`),
  exactly 4 `✋` jobs on `vdlc-review`, the artifact path, the top-level
  `env` and the `workflow_call` inputs. `STAGES`/`ALL_STAGES` map the five
  stage jobs to `canvas`…`book` and a test asserts exactly those five
  commands. `_simulate(start, failing)` walks every job's `if:`;
  `test_gates_never_resume_after_a_failed_stage_or_gate` expects
  `pull-request` to succeed on a clean run and every later job to skip after
  a failure. `_evaluate` knows only `needs.X.result`,
  `needs.resolve.outputs.start`, `==`, `!=`, `&&`, `||`, `!cancelled()`.
  Helpers: `load_workflow`, `jobs_by_name`, `needs_of`, `step_by_id`, `_job`,
  `_runs`, `_pr_create_run`.
- `tests/test_readme.py` `test_outputs_lists_committed_and_excluded` requires
  `films/<film>/book/<story-name>.pdf` in README `## Outputs`.
- svglib 2.6.0 (installed source `svglib/svglib.py`; requires cssselect2,
  lxml, tinycss2): `svg2rlg(path, resolve_entities=False) -> Drawing | None`.
  It returns `None` for a missing or unparsable file and a Drawing with
  `width == height == 0` for an `<svg>` with no size. Size in px becomes pt
  (400×300 px → 300×225). Scale with `d.scale(s, s); d.width *= s; d.height
  *= s`, draw with `reportlab.graphics.renderPDF.draw(d, c, x, y)` (`x, y` is
  the bottom-left). Works with `reportlab>=5.1.3`.

## Done

- Piece 1 (PR 90, feature 012): `vdlc/book.py`: `book_slug(title, fallback)`,
  `_previous_pdf_name(json_path)`; `book_film` writes `book/<slug>.pdf`,
  `book.json` key `pdf`, removes stale PDFs (plain `*.pdf` names in `book/`
  only); `_write_pdf` returns `(bytes, overflow)` via `draw_checked`, title
  page flows from returned `y` (one-line: `height - 120/158/185`); layout
  warn rows. Workflow artifact `book/*.pdf`, PR body from `BOOK_PDF`. README
  Outputs `<story-name>.pdf`. 312 tests.
- Piece 2 (PR 95, feature 013): `requirements.txt` `svglib>=2.6.0`;
  `vdlc/book.py`: `ILLUSTRATION_MAX_BYTES`, `_illustration_target`,
  `_illustration_repo_path`, `_load_illustration`; manifest pages have
  `illustration` (path or null); `illustrations` ok row and `panel <id>
  illustration` warn row; illustrated pages: sketch (140), SVG (≤220), caption
  box. Test helpers `_write_illustration`, `_write_sized_picture`,
  `_record_svg_draws`, `_record_texts`. 323 tests.
- Piece 3 (PR 101, feature 014): `vdlc-github-book.yml`: book job output
  `sha`; job `qc` (`6 · ⏸ Quality control`, `VDLC_QC_MINUTES`, default 60,
  0 skips) polls `vdlc/<film>` every 30 s for a commit after the book's that
  touches `book/qc.md`, fast-forwards, rebuilds with `--force` and pushes;
  outputs `qc` (`done`, `timeout`, `skipped`) and `minutes`. The pull-request
  job needs `qc` and starts the body with `qc.md` or a not-checked note; an
  open PR is updated with `gh pr edit`. README Quality control section. 338
  tests.
- Piece 4 (ly2xxx/vdlc-plugin PR 4, plugin 0.3.0): `vdlc-github-book` step
  4 Quality control (render pages with pymupdf, check, fix narration and
  glosses only, draw SVGs, write `qc.md`, push one `vdlc: qc <film>` commit,
  follow job 6) and step 5 Report; setup skill lists `VDLC_QC_MINUTES`.
- Live run (Dec 21, 2026, yang_film_studio run 50763987264, film
  003-banking-job, `start: book`): the QC commit landed in under a minute,
  job 6 rebuilt the book with 13 of 13 panels illustrated, job 7 opened
  yang_film_studio PR 7 with `qc.md` first (`Verdict: needs author`).

## Piece 1: Story-named book and a title page that fits

The book is saved as `book/<story-name>.pdf`, and no text overlaps or runs off
the page.

- `book_slug(title: str, fallback: str) -> str` in `vdlc/book.py`: NFKD,
  drop non-ASCII, lowercase, runs of `[^a-z0-9]` become `-`, strip `-`, cut to
  60 characters, strip `-` again; empty → `fallback` (the film folder name).
  "The Banking Job" → `the-banking-job`; a Han-only title → the film name.
- `book_film` writes `book/<slug>.pdf` and adds `"pdf": "<slug>.pdf"` to
  `book.json`. "exists" now means: not `--force`, `book.json` parses, has
  `pdf`, and that file exists; the row reads "<slug>.pdf and book.json already
  exist". An older `book.json` without `pdf` is rebuilt. After writing, it
  deletes `book/book.pdf` and the PDF the previous `book.json` named, when
  either differs from the new name.
- Title page: the title wraps with `_draw_text` at 24 pt, leading 28, from
  `height - 120`. Each later block starts from the `y` the previous
  `_draw_text` call returned (one leading below its last baseline):
  `logline_y = title_bottom - 10`, `draft_y = logline_bottom - 12`. Never
  measure from a baseline: 24 pt descenders reach 5 pt below it. A one-line
  title and logline put the logline at `height - 158` and the draft line at
  `height - 185`. The draft line keeps today's condition,
  `manifest.get("backend", "gemini") != "gemini"`. Nothing is drawn at a
  fixed height after the title.
- Overflow: `_write_pdf` returns `(pdf_bytes, overflow)`, `overflow` a list of
  page labels (`"title"` or the panel id) where text went below `margin`.
  `book_film` adds one `warn` row per entry, item `panel <id> layout` (or
  `title page layout`), detail "text runs past the bottom margin". It never
  changes the exit code.
- The PR job's artifact path becomes `films/<film>/book/*.pdf`, and its body
  names `book.json`'s `pdf` instead of `book.pdf`. README `## Outputs` lists
  `films/<film>/book/<story-name>.pdf` (`tests/test_readme.py` follows).
- Tests (`tests/test_book.py`): slug cases (punctuation, accents, Han only,
  80 characters); `pdf` key and file; legacy `book.pdf` removed; exists and
  force with the new name; a 120-character title and 3-line logline stay on
  the page with the draft line below (`_record_draw_text`); a panel with many
  dialogue lines gives the layout warn row.

## Piece 2: Illustrations in the book

When `book/illustrations/<panel>.svg` exists, its page shows the sketch on top,
the illustration below, and the narration in a comic caption box.

- `requirements.txt` adds `svglib>=2.6.0`.
- `_illustration_target(film_path, panel_id)` =
  `film/book/illustrations/<panel>.svg`; `_illustration_repo_path(film_name,
  panel_id)` = `films/<film>/book/illustrations/<panel>.svg`. Each manifest
  page gets `"illustration"`: that repo path when the file is used, else `null`.
- `_load_illustration(path) -> Drawing | None` calls `svg2rlg(str(path))` and
  returns `None` when the file is over 1 MB, the result is `None`, `width` or
  `height` is not > 0, or any exception is raised. A file that exists but
  loads `None` gives a `warn` row `panel <id> illustration` "unreadable SVG,
  page drawn without it"; the page is drawn as before.
- Illustrated page layout, from `y = height - margin`: sketch fitted by
  `_fit_size(iw, ih, text_width, 140)`, centred, `y -= draw_h + 10`;
  illustration scaled by `s = min(text_width / d.width, 220 / d.height)` (up
  or down), centred, drawn at bottom-left `((width - d.width) / 2, y -
  d.height)`, `y -= d.height + 12`. Caption box: `lines = _wrap(narration,
  _font_for(narration), 11, text_width)`, `box_h = len(lines) * 14 + 12`;
  `c.rect(margin - 4, y - box_h, text_width + 8, box_h, stroke=1, fill=1)`
  with white fill, black stroke, line width 0.75, drawn before the text;
  narration via `draw_checked(label, narration, margin, y - 16, ...)`; then
  `y -= box_h + 8` and dialogue as today. No sketch file: the illustration
  starts at the top. Pages without an illustration are unchanged.
- Illustrations are read only when the book is built: adding one to an
  existing book needs `--force` (the "exists" rule is unchanged).
- `book_film` adds an `ok` row `illustrations` "N of M panels illustrated"
  when N > 0.
- Tests: a 400×300 SVG written by the test → manifest path set and
  `renderPDF.draw` called once (monkeypatch); malformed, size-less and >1 MB
  files → warn row and `null`; no illustrations → layout as piece 1;
  `test_requirements_lists_svglib`.

## Piece 3: Quality-control wait in the workflow

The run pauses before the pull request so the driving session can check the
book, then rebuilds it and opens the pull request with the QC report.

- New job id `qc`, name `6 · ⏸ Quality control`, placed between `book` and
  `pull-request`; `needs: [resolve, book]`, no `environment`, the same
  concurrency block, `timeout-minutes: 360`, `if: ${{ !cancelled() &&
  needs.resolve.result == 'success' && needs.book.result == 'success' }}`.
  Job env `VDLC_QC_MINUTES: ${{ vars.VDLC_QC_MINUTES || '60' }}` and `FILM`;
  the top-level `env` is unchanged. Job outputs `qc` and `minutes` from step
  id `wait`. It is not added to `STAGES`/`ALL_STAGES`.
- The book job's "Commit and push" step gets `id: commit` and ends with
  `echo "sha=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"`; the book job gets
  `outputs: {sha: ${{ steps.commit.outputs.sha }}}`. That commit is where QC
  starts, so a `qc.md` pushed before the qc job starts still counts, and one
  from an earlier run does not.
- Steps: (1) the book job's checkout of `vdlc/<film>`; (2) step `wait`
  (`shell: bash`, `set -euo pipefail`): a value not matching `^[0-9]+$` or
  over 300 → `::error::` naming `VDLC_QC_MINUTES`, exit 1; writes
  `minutes=N`; `0` → `qc=skipped`. Else `START` is env `BOOK_SHA: ${{
  needs.book.outputs.sha }}`,
  appends "Waiting up to N minutes for films/<film>/book/qc.md on
  vdlc/<film>" to `$GITHUB_STEP_SUMMARY`, then until `N * 60` seconds pass:
  `git fetch -q origin "vdlc/$FILM"`; if `git log --format=%H
  "$START..FETCH_HEAD" -- "films/$FILM/book/qc.md"` prints anything, `git
  merge --ff-only FETCH_HEAD`, `qc=done`, stop; else `sleep 30`. No file by
  the deadline → `qc=timeout` (the job still succeeds). (3)–(6), each with
  `if: steps.wait.outputs.qc == 'done'`: the book job's setup-python,
  engine checkout and install steps, then `python -m vdlc book
  "films/$FILM" --force` with the same `PYTHONPATH`, then the book job's
  commit-and-push script with `STAGE: qc`. A failed rebuild fails the job,
  so no PR opens.
- `pull-request` becomes `7 · ✋ Open the pull request`, `needs: [resolve,
  qc]`, `if: ${{ !cancelled() && needs.resolve.result == 'success' &&
  needs.qc.result == 'success' }}`; step env adds `QC: ${{ needs.qc.outputs.qc
  }}` and `QC_MINUTES: ${{ needs.qc.outputs.minutes }}`. Before `PR_BODY` is
  final: `QC=done` → `QC_NOTE="$(cat "films/$FILM/book/qc.md")"`; `timeout`
  → "Not quality-checked: no qc.md arrived within $QC_MINUTES minutes.";
  `skipped` → "Quality control skipped (VDLC_QC_MINUTES=0)."; the body is
  `QC_NOTE`, a blank line, then today's body. With an open PR it runs `gh pr
  edit "vdlc/$FILM" --body "$PR_BODY"` instead of only echoing.
- `qc.md` format: `# Quality control: <film>`, a line `Verdict: ready` or
  `Verdict: needs author`, `## Changes made`, `## Findings for the author`.
- README: a `## Quality control` section after `## Sketch draft` (the wait,
  `VDLC_QC_MINUTES` 0–300 default 60, the `qc.md` format, what timeout and
  skip do); the workflow header comment's optional variables add
  `VDLC_QC_MINUTES`.
- Tests: `EXPECTED_NAMES` gains the qc name and the PR job's new name; the
  needs chain, 4 `✋` jobs and `_simulate` tests keep passing (a failed `qc`
  skips `pull-request`); a qc test checks env, outputs, timeout, no
  environment, the poll text and the `--force` rebuild; the PR test checks
  `QC`, the three notes and `gh pr edit`; `tests/test_readme.py` checks the
  section.

## Piece 4: Quality control in the vdlc-github-book skill (ly2xxx/vdlc-plugin)

The skill that watches a run does the QC and illustrations when the run waits.

- In `plugins/vdlc-github/skills/vdlc-github-book/SKILL.md`, a step "Quality
  control" runs when job `6 · ⏸ Quality control` is in progress: fetch
  `vdlc/<film>`, read `book.json` and its `pdf`, render every page to an image
  and look at it, read `script.json`, the scene files and the sketches.
- Check: text overlap or overflow, title page, narration matching the sketch
  and scene, gloss meaning, typos, story order. Fix only what the rules allow;
  everything else is a finding.
- Illustrations, when the model can: one `book/illustrations/<panel>.svg` per
  panel, drawn after looking at the panel's sketch: `viewBox="0 0 800 600"`
  with `width="800" height="600"`, ink outlines and flat fills in the style
  card's palette, characters as the cards describe; no text, `<filter>`,
  `<image>`, `<script>`, external links or entities; under 200 KB.
- Write `qc.md` in the piece 3 format and push one commit `vdlc: qc <film>` to
  `vdlc/<film>` before the wait ends; then keep watching until the PR opens.
- `tests/test_manifest.py` still passes.
