<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-qc.md#rules-for-every-piece,docs/vdlc-qc.md#facts-the-plan-must-not-guess,docs/vdlc-qc.md#piece-1@fc66c05 -->
## Approach

Add `book_slug` and move the book write to `book/<slug>.pdf` with a `pdf` manifest field, guarded "exists" logic and stale-PDF cleanup; then reflow the title page from `_draw_text` baselines and return below-margin page labels as non-fatal warnings; finally point the workflow artifact/PR body and README at `book.json`'s `pdf`.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `book_slug(title, fallback)` in `vdlc/book.py` normalises a title as specified (NFKD, ASCII only, lower-cased, non-alphanumeric runs to `-`, trimmed, cut to 60 characters, trimmed again) and returns the fallback film folder name when the result is empty, so "The Banking Job" gives `the-banking-job` and a Han-only title gives the film name. | 1, 2, 3, 4, 5, 6 | Phase 1 |
| `book_film` writes `book/<slug>.pdf`, adds `"pdf": "<slug>.pdf"` to `book.json`, treats "exists" as: not `--force`, `book.json` parses, has `pdf`, and that file exists (row reads "<slug>.pdf and book.json already exist"), rebuilds a `book.json` without `pdf`, and removes `book/book.pdf` and the PDF the previous `book.json` named when either differs from the new name. | 7, 8, 9, 10, 11, 12, 13, 14, 15, 16 | Phase 1 |
| The title page wraps the title with `_draw_text` at 24 pt, leading 28, from `height - 120`; the logline starts 10 pt below the title's last line; the draft line starts 12 pt below the logline's last line; nothing is drawn at a fixed height after the title, so a 120-character title and a 3-line logline stay on the page with the draft line below. | 17, 18, 19, 20, 21 | Phase 2 |
| `_write_pdf` returns `(pdf_bytes, overflow)`, where `overflow` lists page labels (`"title"` or the panel id) whose text went below `margin`; `book_film` adds one `warn` row per entry, item `panel <id> layout` or `title page layout`, detail "text runs past the bottom margin", and the exit code is unchanged. | 22, 23, 24, 25, 26, 27, 28 | Phase 3 |
| The PR job's artifact path is `films/<film>/book/*.pdf`, its body names `book.json`'s `pdf` instead of `book.pdf`, and README `## Outputs` lists `films/<film>/book/<story-name>.pdf`. | 29, 30, 31 | Phase 4 |
| The existing tests still pass. | 32 | Phase 4 |

## Phase 1: Story-named PDF and manifest

<!-- phase: 1 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: tests/test_readme.py, tests/test_workflow.py, .github/workflows/vdlc-github-book.yml, README.md -->

**Goal:** A film's book is written to `book/<slug>.pdf`, the manifest records that file as `pdf`, and stale `book.pdf` / previously named PDFs are removed only when safe.

**Changes:**
- `vdlc/book.py`: add `import re` and `import unicodedata`.
- `vdlc/book.py`: add:
  ```python
  def book_slug(title: str, fallback: str) -> str:
      ascii_title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii")
      slug = re.sub(r"[^a-z0-9]+", "-", ascii_title.lower()).strip("-")[:60].strip("-")
      return slug or fallback
  ```
- `vdlc/book.py`: keep `def book_film(film_path: str | Path, force: bool = False, allow_failed: bool = False) -> tuple[Report, bool]:`. Reorder it to:
  1. `film_path = Path(film_path)`, `book_dir = film_path / "book"`, `manifest_path = book_dir / "book.json"`.
  2. Read the previous manifest before any write: `previous_pdf_name: str | None = None`; if `manifest_path.is_file()`, `json.loads(manifest_path.read_text(encoding="utf-8"))` inside `try/except (OSError, json.JSONDecodeError)`; when the parsed value is a dict and `isinstance(previous.get("pdf"), str)` and the string is non-empty, set `previous_pdf_name = previous["pdf"]`; otherwise leave it `None`.
  3. Read the script with `script = _read_script(film_path)`, compute `pdf_name = f"{book_slug(script['title'], film_path.name)}.pdf"`, `pdf_path = book_dir / pdf_name`.
  4. If `not force` and `previous_pdf_name == pdf_name` and `pdf_path.is_file()`: call `report.ok("exists", f"{pdf_name} and book.json already exist")`, return `(report, True)` immediately without writing PDF or manifest.
  5. Continue the existing checks/pages/backend/manifest construction, then set `manifest["pdf"] = pdf_name` before serialising. Keep the existing JSON write format and `_write_pdf(title, logline, manifest, film_path)` call (still returning bytes in this phase).
  6. After writing the PDF and manifest, build cleanup candidates `[book_dir / "book.pdf"]` and, when `previous_pdf_name` is not `None`, `[book_dir / previous_pdf_name]`. For each candidate, if `candidate != pdf_path` and `candidate.is_file()`, call `candidate.unlink()`. If `previous_pdf_name` equals the new `pdf_name`, keep it.
- `tests/test_book.py`: update `_outputs(film)` to read `book.json`'s `pdf` when present:
  ```python
  def _outputs(film: Path) -> tuple[Path, Path]:
      manifest = film / "book" / "book.json"
      if manifest.is_file():
          try:
              data = json.loads(manifest.read_text(encoding="utf-8"))
              if isinstance(data, dict) and isinstance(data.get("pdf"), str):
                  return film / "book" / data["pdf"], manifest
          except (OSError, json.JSONDecodeError):
              pass
      return film / "book" / "book.pdf", manifest
  ```
- `tests/test_book.py`: update tests that manually create `book/book.pdf`/`book/book.json` to create the manifest `pdf` key and the slug path. Update `test_manifest_shape_and_repo_relative_paths` to assert `manifest["pdf"] == "test-film.pdf"` for the default `_valid_book` title. Update `_pdf(film)` indirectly through `_outputs`.
- `tests/test_book.py`: add tests:
  - `test_book_slug_normalises_and_falls_back`, parametrised: `("The Banking Job", "001-walter-dad", "the-banking-job")`, `("Café Noir!!", "001-walter-dad", "cafe-noir")`, `("银行", "001-walter-dad", "001-walter-dad")`, `("!!!", "001-walter-dad", "001-walter-dad")`, `("", "001-walter-dad", "001-walter-dad")`, `("A" * 80, "001-walter-dad", "a" * 60)`, and a 60-character-cut case `("A" * 59 + "-B", "fallback", "a" * 59)`; assert length is at most 60 and the result never ends with `-`.
  - `test_book_film_writes_story_named_pdf_and_manifest`: `_valid_book(film, panels=("p1",))`, rewrite script with `title="The Banking Job"` and one `p1` scene, run `book_film(film)`; assert `film/"book"/"the-banking-job.pdf"` exists, `_manifest(film)["pdf"] == "the-banking-job.pdf"`, and `film/"book"/"book.pdf"` does not exist.
  - `test_book_film_exists_uses_manifest_pdf`: run `book_film` once, capture PDF bytes, run again; assert `ok is True`, the PDF bytes are unchanged, and there is one `exists` row whose detail is `f"{pdf_name} and book.json already exist"` using the existing report-row accessor pattern from `_backend_rows`.
  - `test_book_film_exists_requires_matching_pdf_name`: run once with default title, then `_write_script(film, [_scene(_panel("p1"))], title="Another Story")`, run again without `force`; assert no `exists` row, `another-story.pdf` exists, and `test-film.pdf` is gone.
  - `test_book_film_force_rewrites_without_exists`: run once, run again with `force=True`; assert no `exists` row and `pdf` still points at the same file.
  - `test_book_film_rebuilds_without_pdf_key`: run once, remove `pdf` from `book.json`, write it back, run without `force`; assert no `exists` row and `pdf` is restored.
  - `test_book_film_rebuilds_when_manifest_pdf_missing`: run once, point `pdf` at `missing.pdf`, run without `force`; assert no `exists` row and the real slug PDF is rebuilt.
  - `test_book_film_rebuilds_when_manifest_unreadable`: write invalid JSON to `book.json`, create `book/book.pdf`, run; assert no `exists` row, new slug PDF exists, and `book/book.pdf` is removed.
  - `test_book_film_removes_legacy_and_previous_pdfs`: run once with `title="Old Title"`, create `book/book.pdf`, rewrite script with `title="New Title"`, run without `force`; assert `new-title.pdf` exists and both `old-title.pdf` and `book.pdf` are gone.
  - `test_book_film_keeps_pdf_when_name_unchanged`: run once, run again with `force=True`; assert the same PDF path still exists and the manifest still names it.
  - `test_book_film_unreadable_manifest_removes_only_legacy_pdf`: create `book/old.pdf` and invalid `book.json`, create `book/book.pdf`, run; assert `old.pdf` remains, `book.pdf` is removed, and the new slug PDF exists.

**Definition of done:**
- [ ] `tests/test_book.py::test_book_slug_normalises_and_falls_back` proves spec behaviours 1–6 with the parametrised cases above.
- [ ] `tests/test_book.py::test_book_film_writes_story_named_pdf_and_manifest` proves behaviours 7 and 13–15 with real files under the `vault` fixture.
- [ ] `tests/test_book.py::test_book_film_exists_uses_manifest_pdf` proves behaviour 8, including the exact `exists` row detail.
- [ ] `tests/test_book.py::test_book_film_force_rewrites_without_exists` proves behaviour 9.
- [ ] `tests/test_book.py::test_book_film_rebuilds_without_pdf_key`, `..._when_manifest_pdf_missing`, `..._when_manifest_unreadable` prove behaviours 10–12.
- [ ] `tests/test_book.py::test_book_film_removes_legacy_and_previous_pdfs` and `..._unreadable_manifest_removes_only_legacy_pdf` prove behaviours 13–16.
- [ ] No background process or server is started; every test uses the `vault` temporary repo, and PDF/manifest cleanup happens in the same fixture directory.
- [ ] Existing `tests/test_book.py` tests that used the fixed `book/book.pdf` name still pass after the helper and fixture updates.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Title page stacks from real text baselines

<!-- phase: 2 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: tests/test_readme.py, tests/test_workflow.py, .github/workflows/vdlc-github-book.yml, README.md -->

**Goal:** The title page has no fixed-height draft line; title, logline and draft line are stacked from the returned `_draw_text` baselines.

**Changes:**
- `vdlc/book.py`: change the signature to:
  ```python
  def _write_pdf(
      title: str,
      logline: str,
      manifest: dict[str, Any],
      film_path: Path,
  ) -> tuple[bytes, list[str]]:
  ```
  In this phase return `(pdf_bytes, [])`; overflow is added in Phase 3.
- `vdlc/book.py`: replace the title-page drawing with:
  ```python
  width, height = A5
  title_bottom = _draw_text(
      c, title, margin, height - 120,
      font_size=24, leading=28, max_width=text_width,
  )
  logline_y = title_bottom + 28 - 10
  logline_bottom = _draw_text(
      c, logline, margin, logline_y,
      font_size=12, leading=15, max_width=text_width,
  )
  draft_y = logline_bottom + 15 - 12
  if manifest.get("backend") != "gemini":
      _draw_text(
          c, "Sketch draft: pictures are the notebook sketches",
          margin, draft_y, font_size=11, leading=14, max_width=text_width,
      )
  ```
  The `+ 28` and `+ 15` restore the last line baseline because `_draw_text` returns the y one leading below the last drawn line. Remove the old fixed `height - 180` draft-line call.
- `vdlc/book.py`: in `book_film`, unpack `pdf_bytes, _overflow = _write_pdf(...)`; ignore `_overflow` in this phase.
- `tests/test_book.py`: add a local helper:
  ```python
  def _draw_calls(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, object]]:
      calls: list[dict[str, object]] = []
      import vdlc.book as book_module
      original = book_module._draw_text
      def recording(c, text, x, y, font_size=11, *args, **kwargs):
          calls.append({
              "text": text, "x": x, "y": y,
              "font_size": font_size,
              "leading": kwargs.get("leading", 14),
          })
          return original(c, text, x, y, font_size=font_size, *args, **kwargs)
      monkeypatch.setattr(book_module, "_draw_text", recording)
      return calls
  ```
- `tests/test_book.py`: update any assertion that pins the draft line at `A5[1] - 180` to `A5[1] - 142` for a one-line title and one-line logline; keep the gemini test asserting no draft-line call.
- `tests/test_book.py`: add `test_title_page_wraps_title_and_stacks_logline_and_draft` using `_draw_calls(monkeypatch)`, `_film(vault)`, `manifest = {"backend": "sketch", "pages": []}`, `title = "A" * 120`, and a logline that `book._wrap(logline, book._font_for(logline), 12, text_width)` reports as at least three lines. Assert:
  - the first recorded call is the title at `y == A5[1] - 120`, `font_size == 24`, and `len(book._wrap(title, book._font_for(title), 24, text_width)) > 1`;
  - the logline call starts at `last_title_y - 10`, where `last_title_y = (A5[1] - 120) - (len(title_lines) - 1) * 28`;
  - the draft call text is `Sketch draft: pictures are the notebook sketches` and starts at `last_logline_y - 12`, where `last_logline_y = logline_y - (len(logline_lines) - 1) * 15`;
  - every computed title, logline and draft baseline is `>= 36` (`margin`).

**Definition of done:**
- [ ] `tests/test_book.py::test_title_page_wraps_title_and_stacks_logline_and_draft` proves behaviours 17–20 and the 120-character/three-line part of behaviour 22, using `_draw_calls` and `_wrap` and no real PDF viewer.
- [ ] The existing gemini draft-line test still proves behaviour 21: `manifest["backend"] == "gemini"` produces no `Sketch draft:` `_draw_text` call.
- [ ] Existing `tests/test_book.py` PDF page-count and text tests still pass with the new `_write_pdf` return tuple.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Bottom-margin overflow warnings

<!-- phase: 3 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: tests/test_readme.py, tests/test_workflow.py, .github/workflows/vdlc-github-book.yml, README.md -->

**Goal:** `_write_pdf` reports below-margin text page labels, and `book_film` turns each label into one non-fatal warning row.

**Changes:**
- `vdlc/book.py`: in `_write_pdf`, initialise `overflow: list[str] = []` before drawing pages, with a local helper:
  ```python
  def note(label: str, bottom: float, leading: float) -> None:
      if bottom + leading < margin and label not in overflow:
          overflow.append(label)
  ```
- `vdlc/book.py`: call `note("title", title_bottom, 28)` after the title, `note("title", logline_bottom, 15)` after the logline, and `note("title", draft_bottom, 14)` after the draft line (only when the draft line is drawn). Use `draft_bottom = _draw_text(...)` for the draft call.
- `vdlc/book.py`: in the panel-page loop, keep the existing picture/narration/dialogue/gloss order. Capture each `_draw_text` return as `bottom` and call `note(str(page["panel"]), bottom, leading)` with `leading=14` for narration and dialogue and `leading=12` for the gloss. Do not add a label twice for the same panel.
- `vdlc/book.py`: return `(buf.getvalue(), overflow)` from `_write_pdf`.
- `vdlc/book.py`: in `book_film`, change to `pdf_bytes, overflow = _write_pdf(...)`. After writing the PDF and manifest, and before returning, loop:
  ```python
  for label in overflow:
      item = "title page layout" if label == "title" else f"panel {label} layout"
      report.warn(item, "text runs past the bottom margin")
  ```
  Warnings must not change `allow_failed` handling or the final success boolean.
- `tests/test_book.py`: add `test_write_pdf_returns_title_and_panel_overflow`, which builds a film with `_valid_book(film, panels=("p1",))`, rewrites the script with a 200-character title, a very long logline and many long `p1` dialogue lines, calls `book_film(film)`, reads `_manifest(film)`, then calls `book._write_pdf(manifest["title"], manifest["logline"], manifest, film)` and asserts `"title" in overflow` and `"p1" in overflow`.
- `tests/test_book.py`: add `test_title_page_overflow_warns_without_failing`, which runs `book_film` with the same oversized title/logline; assert `ok is True`, there is exactly one row with item `title page layout`, its status is `warn`, and its detail is `text runs past the bottom margin`.
- `tests/test_book.py`: add `test_panel_overflow_warns_per_panel`, using `_valid_book(film, panels=("p1", "p2"))`, a script with long dialogue for both panels, and `book_film`; assert there is one `panel p1 layout` row and one `panel p2 layout` row, both `warn` with detail `text runs past the bottom margin`, and `ok is True`.
- `tests/test_book.py`: add `test_panel_text_above_margin_has_no_layout_warn`, using `_valid_book` and `book_film`; assert no row item ends with ` layout`.
- `tests/test_book.py`: add `test_title_page_120_chars_and_three_line_logline_has_no_overflow`, calling `book._write_pdf` directly with `title = "A" * 120`, a logline whose `_wrap` length is exactly 3, and `manifest = {"backend": "sketch", "pages": []}`; assert `"title" not in overflow`.

**Definition of done:**
- [ ] `tests/test_book.py::test_write_pdf_returns_title_and_panel_overflow` proves behaviours 23 and 24 directly from the returned `overflow` list.
- [ ] `tests/test_book.py::test_title_page_120_chars_and_three_line_logline_has_no_overflow` proves behaviour 22.
- [ ] `tests/test_book.py::test_panel_text_above_margin_has_no_layout_warn` proves behaviour 25.
- [ ] `tests/test_book.py::test_title_page_overflow_warns_without_failing` proves behaviour 26 and that the exit code is unchanged.
- [ ] `tests/test_book.py::test_panel_overflow_warns_per_panel` proves behaviours 27 and 28, including one row per overflow entry.
- [ ] All report-row assertions use the same existing row accessor pattern already used by `_backend_rows`; no `vdlc/report.py` change is made.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Workflow artifact, PR body and README

<!-- phase: 4 -->
<!-- targets: .github/workflows/vdlc-github-book.yml, README.md, tests/test_workflow.py, tests/test_readme.py -->
<!-- frozen: vdlc/book.py, tests/test_book.py -->

**Goal:** The PR job uploads `book/*.pdf` and names the manifest's `pdf` in the PR body, and README's `## Outputs` lists the story-named PDF.

**Changes:**
- `.github/workflows/vdlc-github-book.yml`: in the `pull-request` job, change the `book-pdf` upload path to exactly:
  ```yaml
  path: films/${{ needs.resolve.outputs.film }}/book/*.pdf
  ```
- `.github/workflows/vdlc-github-book.yml`: add a step before the `gh pr create` step:
  ```yaml
  - name: Read book PDF name
    id: book-file
    run: |
      python - <<'PY'
      import json, os
      from pathlib import Path
      film = os.environ["FILM"]
      manifest = json.loads(Path(f"films/{film}/book/book.json").read_text(encoding="utf-8"))
      pdf = manifest["pdf"]
      with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
          fh.write(f"pdf={pdf}\n")
      PY
    env:
      FILM: ${{ needs.resolve.outputs.film }}
  ```
- `.github/workflows/vdlc-github-book.yml`: in the existing `gh pr create` body, replace the literal `book.pdf` with `${{ steps.book-file.outputs.pdf }}`. Keep the rest of the body unchanged.
- `README.md`: in `## Outputs`, replace the bullet `films/<film>/book/book.pdf` with `films/<film>/book/<story-name>.pdf`; leave the other output bullets unchanged.
- `tests/test_workflow.py`: update `test_final_job_opens_pr_and_uploads_artifact` to assert the artifact path is `films/${{ needs.resolve.outputs.film }}/book/*.pdf`.
- `tests/test_workflow.py`: add `test_final_pr_body_uses_book_json_pdf`, using `_job("pull-request")`, `step_by_id(job, "book-file")`, and `_pr_create_run()`; assert the `book-file` step's `run` reads `book.json` and `manifest["pdf"]`, the PR create run contains `${{ steps.book-file.outputs.pdf }}`, and it does not contain `book.pdf`.
- `tests/test_readme.py`: update `test_outputs_lists_committed_and_excluded` to require `` `films/<film>/book/<story-name>.pdf` `` in `## Outputs` and to assert `` `films/<film>/book/book.pdf` `` is absent from that section.

**Definition of done:**
- [ ] `tests/test_workflow.py::test_final_job_opens_pr_and_uploads_artifact` proves behaviour 29.
- [ ] `tests/test_workflow.py::test_final_pr_body_uses_book_json_pdf` proves behaviour 30 through the real workflow job/step lookup and `_pr_create_run()`.
- [ ] `tests/test_readme.py::test_outputs_lists_committed_and_excluded` proves behaviour 31 and rejects the old `book.pdf` output bullet.
- [ ] `python -m pytest -q` passes, proving behaviour 32 and that the existing suite still passes after the earlier phase test updates.

**Verify:**
```bash
python -m pytest tests/test_book.py tests/test_readme.py tests/test_workflow.py -v
python -m pytest -q
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks

- Slug normalisation mistakes can leave empty or trailing-hyphen slugs, or return the wrong fallback for Han-only titles; Phase 1's `test_book_slug_normalises_and_falls_back` catches this.
- The "exists" rule can skip a title rename if it checks only whether any manifest PDF exists; Phase 1's `test_book_film_exists_requires_matching_pdf_name` and stale-PDF tests catch that.
- Stale cleanup can delete the newly written PDF when names match; Phase 1's `test_book_film_keeps_pdf_when_name_unchanged` catches it.
- `_write_pdf` returning a tuple can break callers; Phase 2's full `tests/test_book.py` run catches unpacking errors.
- Using the wrong `_draw_text` return interpretation can place the logline 28 pt instead of 10 pt below the title, or overprint the draft line; Phase 2's recorded-baseline test catches this.
- Overflow detection can produce false positives because `_draw_text` returns the y below the last line; Phase 3's exact title/panel warn tests and the 120-character/three-line no-overflow test catch this.
- Warnings accidentally flipping success to failure would break the exit-code contract; Phase 3 asserts `ok is True` with warn rows.
- Workflow body expressions can be quoted so GitHub does not substitute `pdf`; Phase 4's `test_final_pr_body_uses_book_json_pdf` catches a missing `${{ steps.book-file.outputs.pdf }}`.
- README and workflow tests still pinning `book.pdf` would fail after the change; Phase 4 updates both in the same phase.

## Open questions

- Whether a picture that extends below `margin` counts as overflow is unresolved; assumption: only text is measured (title, logline, draft line, narration, dialogue, gloss), not the fitted image.
- How the PR body obtains the slug is unresolved; assumption: it reads `book.json`'s `pdf` from the checked-out film folder, so no new workflow output is needed.
- What happens when the previous `book.json` is unreadable while deciding what to delete is unresolved; assumption: an unreadable manifest names no PDF, so only `book/book.pdf` is a cleanup candidate besides the newly written file.
- The supplied facts do not spell out the `Report` row container or warning method; assumption: use the existing `report.ok(...)`/`report.warn(...)` methods and the same row accessor already used by `_backend_rows`, without changing `vdlc/report.py`.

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

