<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-qc.md#rules-for-every-piece,docs/vdlc-qc.md#facts-the-plan-must-not-guess,docs/vdlc-qc.md#piece-1@48c610e -->
## Approach
Make the smallest change that puts every book under `book/<slug>.pdf`, records that name in `book.json`, cleans stale PDFs, lays the title page out from `_draw_text` return values, reports text overflow as warnings, and updates the workflow/README/tests that pin the old filename. Split into four reviewable phases: slug helper, book filename/manifest, title layout/overflow, then workflow/README.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `book_slug(title, fallback)` normalises a title as specified and returns the fallback when empty. | 1–4 | Phase 1 |
| `book_film` writes `book/<slug>.pdf`, adds `"pdf"` to `book.json`, uses the new “exists” rule, rebuilds a manifest without `pdf`, and removes stale PDFs. | 5–10 | Phase 2 |
| The title page wraps the title and places the logline and draft line from `_draw_text` return values, never at fixed heights. | 11–15 | Phase 3 |
| `_write_pdf` returns `(pdf_bytes, overflow)` and `book_film` adds one `warn` row per overflow entry without changing the exit code. | 16–18 | Phase 3 |
| The PR job uploads `films/<film>/book/*.pdf`, its body names `book.json`’s `pdf`, and README `## Outputs` lists `films/<film>/book/<story-name>.pdf`. | 19–21 | Phase 4 |
| The existing tests still pass, updated only where this feature changes the filename or layout assertions. | 22 | Phase 4, with the final full-suite run covering Phases 1–4 |

## Phase 1: Add book_slug

<!-- phase: 1 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: tests/conftest.py, tests/test_workflow.py, tests/test_readme.py -->

**Goal:** `book_slug` turns a title into the exact slug the intent specifies, or returns the film folder name.

**Changes:**
- `vdlc/book.py`: add `import re` and `import unicodedata` near the existing standard-library imports.
- `vdlc/book.py`: add this public function before `BookInputError`, with the exact signature:
  ```python
  def book_slug(title: str, fallback: str) -> str:
      ascii_title = (
          unicodedata.normalize("NFKD", title)
          .encode("ascii", "ignore")
          .decode("ascii")
      )
      slug = re.sub(r"[^a-z0-9]+", "-", ascii_title.lower()).strip("-")
      return slug[:60].strip("-") or fallback
  ```
  The fallback is returned unchanged; do not normalise it.
- `tests/test_book.py`: import `book_slug` from `vdlc.book` and add three tests:
  - `test_book_slug_normalises_title`: assert `book_slug("The Banking Job", "001-walter-dad") == "the-banking-job"` and `book_slug("Café: Déjà Vu!", "001-walter-dad") == "cafe-deja-vu"`.
  - `test_book_slug_falls_back_for_empty_normalised_title`: parametrize `["", "!!!", "漢字"]`; each returns `"001-walter-dad"`.
  - `test_book_slug_cuts_to_60_without_edge_hyphens`: use `"A" * 30 + " " + "B" * 40`; assert `len(slug) <= 60`, `not slug.startswith("-")`, and `not slug.endswith("-")`. Also assert `book_slug("x" * 61, "fallback") == "x" * 60`.

**Definition of done:**
- [ ] `tests/test_book.py`, `test_book_slug_normalises_title`: proves behaviours 1–2 with the exact string assertions above.
- [ ] `tests/test_book.py`, `test_book_slug_falls_back_for_empty_normalised_title`: proves behaviour 3 for empty, punctuation-only and Han-only titles.
- [ ] `tests/test_book.py`, `test_book_slug_cuts_to_60_without_edge_hyphens`: proves behaviour 4.
- [ ] Existing book tests still pass; no output path changes yet.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Story-named book and stale cleanup

<!-- phase: 2 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: tests/conftest.py, tests/test_workflow.py, tests/test_readme.py, .github/workflows/vdlc-github-book.yml, README.md -->

**Goal:** A successful `book_film` writes `book/<slug>.pdf`, records `"pdf"` in `book.json`, skips only a real matching pair, and removes stale legacy/previous PDFs.

**Changes:**
- `vdlc/book.py` `book_film`: keep the signature unchanged:
  ```python
  def book_film(film_path: str | Path, force: bool = False, allow_failed: bool = False) -> tuple[Report, bool]:
  ```
- In `book_film`, after reading `script`, compute:
  ```python
  film_root = Path(film_path)
  book_dir = film_root / "book"
  new_name = f"{book_slug(script['title'], film_root.name)}.pdf"
  new_pdf = book_dir / new_name
  manifest_path = book_dir / "book.json"
  ```
- Read the previous manifest before deciding to skip:
  ```python
  previous_pdf_name: str | None = None
  if manifest_path.is_file():
      try:
          previous = json.loads(manifest_path.read_text(encoding="utf-8"))
      except (OSError, json.JSONDecodeError):
          previous = None
      if isinstance(previous, dict) and isinstance(previous.get("pdf"), str):
          previous_pdf_name = previous["pdf"]
  ```
- Replace the old skip condition with: not `force`, `previous_pdf_name == new_name`, and `new_pdf.is_file()`. On skip, use the same Report row helper that currently emits `ok`/`exists`, with item `"exists"` and detail:
  ```python
  f"{new_name} and book.json already exist"
  ```
  Then return the existing `(Report, bool)` skip result without writing. This means a legacy manifest without `pdf`, a malformed/missing manifest, a different `pdf`, or a missing named PDF all rebuild.
- In the manifest dictionary, add top-level:
  ```python
  manifest["pdf"] = new_name
  ```
  Keep the existing keys `film`, `title`, `logline`, `pages`, `backend`.
- Keep `_write_pdf` returning `bytes` in this phase. After `_write_pdf` succeeds, write the PDF to `new_pdf` and `book.json` with the existing JSON formatting.
- After writing both, remove stale candidates whose name differs from `new_name`:
  ```python
  for stale_name in { "book.pdf", previous_pdf_name }:
      if stale_name and stale_name != new_name:
          stale_path = book_dir / stale_name
          if stale_path.is_file():
              stale_path.unlink()
  ```
  Do not delete `new_pdf` when the slug happens to be `book.pdf`.
- `tests/test_book.py`: update `_outputs` to return the story-named PDF:
  ```python
  def _outputs(film: Path) -> tuple[Path, Path]:
      script = json.loads((film / "book/script.json").read_text(encoding="utf-8"))
      slug = book_slug(script["title"], film.name)
      return film / "book" / f"{slug}.pdf", film / "book" / "book.json"
  ```
  Import `book_slug` if not already imported. Update every existing test/helper that hard-codes `book/book.pdf` or `book.pdf`; in particular update `test_skip_when_both_outputs_exist`, `test_rebuild_when_one_output_exists`, `test_force_replaces_existing_outputs`, `test_manifest_shape_and_repo_relative_paths`, `_pdf`, and any manifest dictionary key-set assertion to include `"pdf"`.
- Add tests:
  - `test_book_filename_and_manifest_pdf`: `_valid_book(film)`, rewrite `book/script.json` title to `"The Banking Job"`, run `book_film(film)`, assert `film / "book/the-banking-job.pdf"` exists, `_manifest(film)["pdf"] == "the-banking-job.pdf"`, and `film / "book/book.pdf"` does not exist.
  - `test_existing_named_pdf_skips`: run `book_film` once, save the PDF bytes, run again without `--force`, assert bytes unchanged and the `exists` row has detail `"<slug>.pdf and book.json already exist"` using the same row sequence/field names as `_backend_rows`.
  - `test_manifest_without_pdf_rebuilds`: run once, remove `"pdf"` from `book.json`, run again, assert no `exists` row and `_manifest(film)["pdf"]` is restored.
  - `test_missing_bad_or_wrong_manifest_rebuilds`: parametrize three states: missing `book.json`, malformed JSON, and `{"pdf": "missing.pdf"}`. Each run must not add `exists` and must restore `_manifest(film)["pdf"]` to the new slug.
  - `test_stale_pdfs_removed`: create `book/book.pdf` and `book/old.pdf`; write `book.json` containing `{"pdf": "old.pdf"}`; run `book_film` on a valid film whose title slug is `new`; assert `book/new.pdf` exists, `book/old.pdf` is absent, and `book/book.pdf` is absent.
  - `test_unreadable_manifest_removes_legacy_book_pdf`: create `book/book.pdf`, write malformed `book.json`, run `book_film`; assert it succeeds, writes the new PDF, and removes `book/book.pdf`.

**Definition of done:**
- [ ] `test_book_filename_and_manifest_pdf`: proves behaviours 5 and the `book/<slug>.pdf` outcome.
- [ ] `test_existing_named_pdf_skips`: proves behaviour 6 with byte comparison and the exact `exists` detail.
- [ ] `test_manifest_without_pdf_rebuilds` and `test_missing_bad_or_wrong_manifest_rebuilds`: prove behaviours 7–8.
- [ ] `test_stale_pdfs_removed`: proves behaviour 9.
- [ ] `test_unreadable_manifest_removes_legacy_book_pdf`: proves behaviour 10.
- [ ] No test in `tests/test_book.py` still expects a fixed `book/book.pdf` output.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Lay out title text and report overflow

<!-- phase: 3 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: tests/conftest.py, tests/test_workflow.py, tests/test_readme.py, .github/workflows/vdlc-github-book.yml, README.md -->

**Goal:** The title page flows title → logline → draft line from returned `y` values, and any page with text below `margin` produces one warning row without failing.

**Changes:**
- `vdlc/book.py`: change `_write_pdf` exactly to:
  ```python
  def _write_pdf(title: str, logline: str, manifest: dict[str, Any], film_path: Path) -> tuple[bytes, list[str]]:
  ```
- Inside `_write_pdf`, keep the existing A5 setup, `margin = 36`, `text_width = width - 2 * margin`, picture fitting and panel page flow. Add a local helper:
  ```python
  overflow: list[str] = []

  def draw_checked(page_label: str, text: str, x: float, y: float, font_size: float = 11, italic: bool = False, leading: float = 14) -> float:
      y_after = _draw_text(
          c, text, x, y,
          font_size=font_size, italic=italic, max_width=text_width, leading=leading,
      )
      if y_after + leading < margin and page_label not in overflow:
          overflow.append(page_label)
      return y_after
  ```
- Replace the title-page drawing block with:
  ```python
  y = draw_checked("title", title, margin, height - 120, font_size=24, leading=28)
  y = draw_checked("title", logline, margin, y - 10, font_size=12, leading=15)
  if manifest.get("backend", "gemini") != "gemini":
      draw_checked(
          "title",
          "Sketch draft: pictures are the notebook sketches",
          margin,
          y - 12,
          font_size=11,
          leading=14,
      )
  ```
  Remove the old `c.drawString(margin, height - 120, title)`, the fixed `height - 150` logline, and the fixed `height - 180` draft line. Preserve the existing rule that a missing backend behaves as `"gemini"` and draws no draft line.
- On panel pages, replace each existing `_draw_text` call with `draw_checked(page["panel"], ...)`, preserving the current x/y/font/italic/leading arguments for narration, dialogue, and gloss. Keep the existing picture fit and `y -= draw_h + 18` / `y -= 4` steps unchanged. Do not count the picture as overflow.
- End `_write_pdf` with:
  ```python
  c.save()
  return buffer.getvalue(), overflow
  ```
- In `book_film`, change the call site to:
  ```python
  pdf_bytes, overflow = _write_pdf(script["title"], script["logline"], manifest, film_root)
  ```
  After writing the PDF and manifest, add one Report row per overflow entry, using the same row helper as `ok` but with level `"warn"`:
  ```python
  for label in overflow:
      item = "title page layout" if label == "title" else f"panel {label} layout"
      # add row: level "warn", item=item, detail="text runs past the bottom margin"
  ```
  Do not alter the boolean/exit result because of these warnings.
- `tests/test_book.py`: extend `_record_draw_text` so each recorded call also stores `"returned": returned_y` and `"leading": leading`, while still returning the original `y`.
- Update and add tests:
  - `test_title_page_draw_text_layout`: call `_write_pdf(title, logline, {"backend": "sketch", "pages": []}, film)` with `title = "W" * 120` and `logline = "W" * 80`. Assert the title call has `x == 36`, `y == A5[1] - 120`, `font_size == 24`, `leading == 28`; assert `len(_wrap(logline, _font_for(logline), 12, 348)) == 3`; assert the logline call `y == title_call["returned"] - 10`; assert the draft call `y == logline_call["returned"] - 12`; assert neither logline nor draft `y` equals `A5[1] - 150` or `A5[1] - 180`; assert `title_call["returned"] + 28 >= 36`, `logline_call["returned"] + 15 >= 36`, and `draft_call["returned"] + 14 >= 36`.
  - `test_gemini_title_page_has_no_draft_line`: call `_write_pdf("Title", "Logline", {"backend": "gemini", "pages": []}, film)` and assert no recorded text equals `"Sketch draft: pictures are the notebook sketches"`.
  - `test_write_pdf_returns_title_and_panel_overflow`: monkeypatch `vdlc.book._draw_text` to `lambda *args, **kwargs: 0.0`; call `_write_pdf("Title", "Logline", {"backend": "gemini", "pages": [{"panel": "p1", "picture": "", "narration": "N", "dialogue": []}]}, film)`; assert `overflow == ["title", "p1"]`.
  - `test_book_film_adds_layout_warnings`: monkeypatch `vdlc.book._write_pdf` to return `(b"%PDF-1.4\n", ["title", "p1"])`; run `book_film` on a valid film; assert two `warn` rows with items `"title page layout"` and `"panel p1 layout"`, each detail exactly `"text runs past the bottom margin"`, and assert the returned `ok` value is unchanged from the same run without warnings.
  - `test_panel_overflow_warns_and_exits_0`: use `_valid_book(film, panels=("p1",))`, edit `book/script.json` to give panel `p1` at least 60 dialogue items, run the CLI with the same invocation style as `test_cli_allow_failed_exits_0` plus `--force` if needed, assert exit `0` and captured output contains `panel p1 layout` and `text runs past the bottom margin`. Also run `book_film(film)` and assert the report has the same `warn` row.
  - Update `test_manifest_backend_sketch_and_draft_line`, `test_manifest_backend_mixed_and_draft_line`, and `test_manifest_backend_missing_counts_as_gemini` to assert draft-line presence/absence by text and, where present, `draft_y == logline_call["returned"] - 12` instead of the old fixed `A5[1] - 180`.

**Definition of done:**
- [ ] `test_title_page_draw_text_layout`: proves behaviours 11–13 and 15, including no fixed heights and all baselines at or above `margin`.
- [ ] `test_gemini_title_page_has_no_draft_line`: proves behaviour 14.
- [ ] `test_write_pdf_returns_title_and_panel_overflow`: proves behaviour 16.
- [ ] `test_book_film_adds_layout_warnings`: proves behaviour 17.
- [ ] `test_panel_overflow_warns_and_exits_0`: proves behaviour 18.
- [ ] Existing PDF-content tests still pass with the new title-page text positions.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Workflow and README follow the manifest PDF

<!-- phase: 4 -->
<!-- targets: .github/workflows/vdlc-github-book.yml, README.md, tests/test_workflow.py, tests/test_readme.py -->
<!-- frozen: vdlc/book.py, tests/test_book.py, tests/conftest.py -->

**Goal:** CI uploads the story-named PDF, the pull request body names `book.json`’s `pdf`, and README outputs no longer claim `book.pdf`.

**Changes:**
- `.github/workflows/vdlc-github-book.yml`, `pull-request` job: in the `actions/upload-artifact` step keep `name: book-pdf` and change only the path to:
  ```yaml
  path: films/${{ needs.resolve.outputs.film }}/book/*.pdf
  ```
- `.github/workflows/vdlc-github-book.yml`, `pull-request` job: in the step that creates the PR, read the manifest before building the body:
  ```bash
  BOOK_JSON="films/${{ needs.resolve.outputs.film }}/book/book.json"
  BOOK_PDF=$(python -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["pdf"])' "$BOOK_JSON")
  ```
  Replace the literal `book.pdf` in the PR body with `${BOOK_PDF}`. Use an unquoted heredoc delimiter if the body is written through a heredoc so the variable expands. The PR-create run must not contain the literal `book.pdf` in its body text.
- `README.md` `## Outputs`: replace:
  ```markdown
  - `films/<film>/book/book.pdf`: the book.
  ```
  with:
  ```markdown
  - `films/<film>/book/<story-name>.pdf`: the book.
  ```
  Do not rewrite other README sections.
- `tests/test_readme.py`: in `test_outputs_lists_committed_and_excluded`, replace the expected `films/<film>/book/book.pdf` with `films/<film>/book/<story-name>.pdf`.
- `tests/test_workflow.py`: update `test_final_job_opens_pr_and_uploads_artifact` to assert the upload artifact name is still `book-pdf` and the upload path is exactly `films/${{ needs.resolve.outputs.film }}/book/*.pdf`.
- `tests/test_workflow.py`: update `test_final_pr_title_and_body_for_sketch_backend` and/or add `test_final_pr_body_uses_manifest_pdf` using `_pr_create_run()`. Assert the PR-create run:
  - contains `book.json`;
  - reads/uses `pdf` (for example contains `BOOK_PDF` and `["pdf"]` or `.get("pdf")` matching the chosen shell);
  - contains `$BOOK_PDF` or `${BOOK_PDF}` in the body construction;
  - does not contain the literal `book.pdf`.

**Definition of done:**
- [ ] `tests/test_workflow.py`, `test_final_job_opens_pr_and_uploads_artifact`: proves behaviour 19 with the exact path string.
- [ ] `tests/test_workflow.py`, `test_final_pr_title_and_body_for_sketch_backend` / `test_final_pr_body_uses_manifest_pdf`: proves behaviour 20 at the workflow-command level by requiring `book.json`’s `pdf` source and forbidding literal `book.pdf`.
- [ ] `tests/test_readme.py`, `test_outputs_lists_committed_and_excluded`: proves behaviour 21.
- [ ] `README.md` and the workflow are the only documentation/automation files changed in this phase.

**Verify:**
```bash
python -m pytest tests/test_workflow.py tests/test_readme.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Phase 2’s “exists” check could wrongly skip after a title change if it ignores the manifest’s `pdf` name. `test_stale_pdfs_removed` catches that because it pre-creates `old.pdf` and still requires `new.pdf`.
- Phase 2’s cleanup could delete `new.pdf` when the slug is literally `book.pdf`. The guard `stale_name != new_name` prevents it; `test_stale_pdfs_removed` and the existing force tests cover the deletion path.
- Phase 2 changes many `tests/test_book.py` expectations around `_outputs` and `book.json`. A missed hard-coded `book/book.pdf` fails in Phase 2’s Verify block.
- Phase 3’s overflow check depends on `_draw_text` returning the `y` below its last drawn line. The tests use `returned + leading` for the last baseline and would fail if that contract is changed accidentally.
- Phase 3 can add false-positive warnings if text inside the bottom leading area is counted. `test_title_page_draw_text_layout` keeps the long title/logline above `margin`, and `test_panel_overflow_warns_and_exits_0` only expects overflow after many lines.
- Phase 4’s workflow body edit can leave a literal `book.pdf` in a heredoc or echo. `tests/test_workflow.py` source assertions catch that, and the final full-suite run catches README/table drift.

## Open questions
- Assumption: “exists” in Phase 2 requires the parsed `book.json`’s `pdf` to equal the newly computed `<slug>.pdf`; otherwise a retitled film with an existing old PDF would skip and leave the wrong filename. This is needed to satisfy behaviour 9.
- Assumption: `_draw_text` returns the baseline after the last drawn line, so the last drawn baseline is `returned_y + leading`. Overflow is measured only for text calls, not the fitted picture.
- Assumption: the PR body is built from a shell variable expanded from `book.json`; the workflow test is source-level and does not execute `gh pr create`.
- Assumption: an unreadable previous `book.json` names no PDF, so only `book/book.pdf` is considered for stale removal.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/012-vdlc-qc-piece-1-story-named/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/012-vdlc-qc-piece-1-story-named`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

