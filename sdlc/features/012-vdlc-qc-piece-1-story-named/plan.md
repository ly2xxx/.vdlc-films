<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-qc.md#rules-for-every-piece,docs/vdlc-qc.md#facts-the-plan-must-not-guess,docs/vdlc-qc.md#piece-1@38677d2 -->
## Approach
Extend `vdlc/book.py` in place: add `book_slug`, write `book/<slug>.pdf` with `"pdf"` in `book.json`, clean stale PDFs, change `_write_pdf` to wrap the title page from measured baselines and return text-overflow labels, and add warn rows without changing exit status. Then update the workflow artifact/PR body and README to the slugged PDF, changing only the tests that pin the old `book.pdf` name or fixed title-page height.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `book_slug(title, fallback)` normalises a title as specified and returns the fallback film folder name when empty | 1-6 | Phase 1 |
| `book_film` writes `book/<slug>.pdf`, adds `"pdf"` to `book.json`, implements the new exists rule, rebuilds missing/legacy manifests, and removes stale PDFs | 7-16 | Phase 1 |
| The title page wraps the title at 24 pt, leading 28, from `height - 120`; logline starts 10 pt below the title's last line; draft line starts 12 pt below the logline's last line; no fixed height after the title | 17-22 | Phase 2 |
| `_write_pdf` returns `(pdf_bytes, overflow)` and `book_film` adds one warn row per overflow entry without changing exit code | 23-28 | Phase 2 |
| The PR job's artifact path is `films/<film>/book/*.pdf`, its body names `book.json`'s `pdf`, and README `## Outputs` lists `films/<film>/book/<story-name>.pdf` | 29-31 | Phase 3 |
| The existing tests still pass | 32 | Phases 1-3 |

## Phase 1: Story-named PDF and manifest
<!-- phase: 1 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: tests/test_readme.py, tests/test_workflow.py, tests/conftest.py, .github/workflows/vdlc-github-book.yml, README.md -->

**Goal:** A book written from a script titled “The Banking Job” lands at `book/the-banking-job.pdf`, `book.json` records that name, and stale PDFs are removed.

**Changes:**
- `vdlc/book.py`: add `import re` and `import unicodedata`. Add `def book_slug(title: str, fallback: str) -> str:` before `_read_script`. It must normalise with `unicodedata.normalize("NFKD", title)`, encode ASCII with `errors="ignore"`, decode back to `str`, lower-case, replace runs of `[^a-z0-9]+` with `"-"`, strip leading/trailing `"-"`, slice to `[:60]`, strip `"-"` again, and return `fallback` when the result is empty. Do not normalise `fallback`.
- `vdlc/book.py`: in `book_film(film_path: str | Path, force: bool = False, allow_failed: bool = False) -> tuple[Report, bool]`, convert `film_path` to `Path`, keep the existing `_read_script` / `_read_checks` / `_build_pages` flow, and set `pdf_name = f"{book_slug(script['title'], film_path.name)}.pdf"`.
- `vdlc/book.py`: read the existing `film_path / "book" / "book.json"` before deciding “exists”. Let `previous_pdf: str | None` be the manifest’s `pdf` only when the file parses as a JSON object and `pdf` is a non-empty string; otherwise `previous_pdf = None`. An unreadable manifest must not fail the run.
- `vdlc/book.py`: replace the exists rule with: `if not force and previous_pdf is not None and (film_path / "book" / previous_pdf).is_file():` add an `ok` `Report` row with item `exists` and detail `f"{previous_pdf} and book.json already exist"`, then return `(report, True)` without writing either output.
- `vdlc/book.py`: after building a book, write `book/<pdf_name>` instead of `book/book.pdf`; write `book.json` with the existing keys `film`, `title`, `logline`, `pages`, `backend` plus the new top-level string key `"pdf": pdf_name`.
- `vdlc/book.py`: after writing the new PDF and manifest, build `stale = [film_path / "book" / "book.pdf"]`; if `previous_pdf` is not `None`, append `film_path / "book" / previous_pdf`. For each path where `path.name != pdf_name` and `path.is_file()`, call `path.unlink()`. This keeps the current PDF when the name is unchanged and removes legacy `book.pdf`.
- `tests/test_book.py`: add `from vdlc.book import book_slug` and make `_outputs(film: Path) -> tuple[Path, Path]` non-raising: prefer a parsed `book.json["pdf"]`; otherwise compute `book_slug` from a parsed `script.json["title"]` and `film.name`; otherwise fall back to `film / "book" / "test-film.pdf"`. Return `(pdf_path, film / "book" / "book.json")`. Replace every hard-coded `book/book.pdf` path in this file with `_outputs(film)[0]`.

**Definition of done:**
- [ ] `tests/test_book.py`, test `test_book_slug_normalises_titles`: proves spec 1-5. Assert `book_slug("The Banking Job", "001-walter-dad") == "the-banking-job"`, `book_slug("Café Noir!!", "001-walter-dad") == "cafe-noir"`, `book_slug("瓦尔特", "001-walter-dad") == "001-walter-dad"`, `book_slug("", "001-walter-dad") == "001-walter-dad"`, and `book_slug("!!!", "001-walter-dad") == "001-walter-dad"`. Uses the `vault`-free `tmp_path` only through pytest; no teardown beyond pytest.
- [ ] `tests/test_book.py`, test `test_book_slug_truncates_to_60_and_strips_trailing_hyphen`: proves spec 6. Assert `book_slug("a" * 80, "fallback") == "a" * 60`, and `book_slug("a" * 59 + " b", "fallback") == "a" * 59`; assert `len(slug) <= 60` and `not slug.endswith("-")`.
- [ ] `tests/test_book.py`, test `test_book_film_writes_story_named_pdf_and_manifest_pdf`: proves spec 7. Call `_film(vault)`, `_valid_book(film, panels=("p1", "p2"))`, then `_write_script(film, [_scene(_panel("p1"), _panel("p2"))], title="The Banking Job")`. Call `book_film(film)`. Assert `(film / "book" / "the-banking-job.pdf").is_file()` and `_manifest(film)["pdf"] == "the-banking-job.pdf"`.
- [ ] `tests/test_book.py`, test `test_book_film_exists_row_and_force_bypass`: proves spec 8-9. After the first write, call `book_film(film)` and assert `ok is True`, the report contains an `exists` row with detail `"the-banking-job.pdf and book.json already exist"`, and neither output changed. Then call `book_film(film, force=True)` and assert no `exists` row is present.
- [ ] `tests/test_book.py`, test `test_book_film_rebuilds_manifest_without_pdf`: proves spec 10. After a first write, load `book.json`, delete `pdf`, write it back, call `book_film(film)` without `force`, and assert no `exists` row and `_manifest(film)["pdf"]` is present.
- [ ] `tests/test_book.py`, test `test_book_film_rebuilds_when_named_pdf_missing`: proves spec 11. After a first write, unlink the PDF named by `book.json`, call `book_film(film)` without `force`, and assert no `exists` row and the named PDF exists again.
- [ ] `tests/test_book.py`, test `test_book_film_rebuilds_when_manifest_unreadable`: proves spec 12. After a first write, overwrite `book.json` with `"{"`, call `book_film(film)` without `force`, and assert no `exists` row and `book.json` parses with a `pdf` key.
- [ ] `tests/test_book.py`, test `test_book_film_removes_stale_pdfs`: proves spec 13-14. Write once with title `"Old Story"`, assert `book/old-story.pdf` exists; create a legacy `book/book.pdf`; rewrite the script with title `"New Story"`, call `book_film(film, force=True)`, and assert `book/new-story.pdf` exists, `book/old-story.pdf` does not, and `book/book.pdf` does not.
- [ ] `tests/test_book.py`, test `test_book_film_keeps_same_pdf`: proves spec 15. Write once, record the PDF path and bytes, call `book_film(film, force=True)`, and assert the same PDF still exists and `book.json["pdf"]` is unchanged.
- [ ] `tests/test_book.py`, test `test_book_film_unreadable_manifest_removes_only_legacy_book_pdf`: proves spec 16. Write once with title `"Old Story"`, confirm `book/old-story.pdf`; corrupt `book.json`; create `book/book.pdf`; rewrite the script with title `"New Story"`; call `book_film(film, force=True)`; assert `book/book.pdf` is gone, `book/old-story.pdf` remains, and `book/new-story.pdf` exists.
- [ ] Any other observable check: all of the above use the `vault` tmp path and monkeypatch-free direct calls; no background threads or servers are started, so pytest’s `tmp_path` cleanup is the only teardown.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Title page fit and overflow warnings
<!-- phase: 2 -->
<!-- targets: vdlc/book.py, tests/test_book.py -->
<!-- frozen: tests/test_readme.py, tests/test_workflow.py, tests/conftest.py, .github/workflows/vdlc-github-book.yml, README.md -->

**Goal:** A long title and a three-line logline stay above the bottom margin with the draft line below them, and text that goes lower becomes a warning row without failing the book run.

**Changes:**
- `vdlc/book.py`: change the signature to `def _write_pdf(title: str, logline: str, manifest: dict[str, Any], film_path: Path) -> tuple[bytes, list[str]]:`. Keep `A5`, `margin = 36`, and `text_width = width - 2 * margin`.
- `vdlc/book.py`: replace the title-page fixed draws with measured calls. Let `title_bottom = _draw_text(c, title, margin, height - 120, font_size=24, max_width=text_width, leading=28)`; the last title baseline is `title_bottom + 28`. Let `logline_y = (title_bottom + 28) - 10`; call `logline_bottom = _draw_text(c, logline, margin, logline_y, font_size=12, max_width=text_width, leading=15)`; the last logline baseline is `logline_bottom + 15`. When `manifest.get("backend") != "gemini"`, call `draft_bottom = _draw_text(c, "Sketch draft: pictures are the notebook sketches", margin, (logline_bottom + 15) - 12, font_size=11, max_width=text_width)`; the draft-line baseline is the passed `y`, and its last baseline is `draft_bottom + 14`. When the backend is `"gemini"`, draw no draft line. Do not draw any title-page text at a fixed `height - 150` or `height - 180`.
- `vdlc/book.py`: start `overflow: list[str] = []`. On the title page, append `"title"` once if `title_bottom + 28 < margin` or `logline_bottom + 15 < margin` or, when the draft line was drawn, `draft_bottom + 14 < margin`.
- `vdlc/book.py`: keep picture fitting unchanged and do not count the fitted image as overflow. On each panel page, track `page_overflow = False`. After the narration `_draw_text(..., font_size=11, max_width=text_width, leading=14)` call, set `page_overflow = True` when `narration_bottom + 14 < margin`. After each dialogue `_draw_text(c, f"{item['speaker']}: {item['line']}", margin, y, font_size=11, max_width=text_width, leading=14)` call, set `page_overflow = True` when `dialogue_bottom + 14 < margin`. After each gloss `_draw_text(..., font_size=10, italic=True, max_width=text_width - 12)` call, set `page_overflow = True` when `gloss_bottom + 14 < margin`. Append `page["panel"]` to `overflow` once when `page_overflow` is true.
- `vdlc/book.py`: at the end of `_write_pdf`, return `(buffer.getvalue(), overflow)`.
- `vdlc/book.py`: in `book_film`, unpack `pdf_bytes, overflow = _write_pdf(title, logline, manifest, film_path)`. After writing the PDF and manifest, for each `label` in `overflow`, add one `warn` row using the existing `Report` warn-row API: item `"title page layout"` when `label == "title"`, otherwise `f"panel {label} layout"`; detail exactly `"text runs past the bottom margin"`. Warnings must not change the returned success boolean or the CLI exit code.
- `tests/test_book.py`: update `test_manifest_backend_sketch_and_draft_line` so it no longer asserts `y == A5[1] - 180`; instead assert the recorded draft call starts at `last_logline_baseline - 12`.

**Definition of done:**
- [ ] `tests/test_book.py`, test `test_title_page_wraps_title_and_stacks_logline_and_draft_line`: proves spec 17-20. Record `_draw_text` calls with the existing `_record_draw_text` style; assert the title call uses `font_size == 24`, `y == A5[1] - 120`, `leading == 28`, and `max_width == A5[0] - 72`; compute `last_title = (A5[1] - 120) - 28 * (len(_wrap(title, _font_for(title), 24, A5[0] - 72)) - 1)` and assert the logline call `y == last_title - 10`; compute `last_logline` from `_wrap(logline, _font_for(logline), 12, A5[0] - 72)` and assert the draft call `y == last_logline - 12`. No server or thread teardown.
- [ ] `tests/test_book.py`, test `test_title_page_gemini_has_no_draft_line`: proves spec 21. Use a manifest with `backend: "gemini"` and assert no recorded `_draw_text` call has text `"Sketch draft: pictures are the notebook sketches"`.
- [ ] `tests/test_book.py`, test `test_long_title_and_three_line_logline_fit_above_margin`: proves spec 22. Call `_write_pdf` directly with a 120-character title, a three-line logline, backend `"sketch"`, and an empty `pages` list; assert `"title" not in overflow` and every recorded title/logline/draft baseline is `>= margin`.
- [ ] `tests/test_book.py`, test `test_overflow_marks_title_page_when_text_below_margin`: proves spec 23. Call `_write_pdf` directly with a very long title such as `"word " * 500`, and assert `"title" in overflow`.
- [ ] `tests/test_book.py`, test `test_overflow_marks_panel_when_dialogue_below_margin`: proves spec 24. Build a manifest with one page `{"panel": "p1", ...}` containing many dialogue items; call `_write_pdf` directly and assert `"p1" in overflow`. The fitted picture path may be absent; the check must be text-only.
- [ ] `tests/test_book.py`, test `test_no_overflow_for_short_panel`: proves spec 25. Build a manifest with one short panel page and assert `"p1" not in overflow`.
- [ ] `tests/test_book.py`, test `test_book_film_adds_layout_warn_rows_without_changing_exit_code`: proves spec 26-28. Monkeypatch `vdlc.book._write_pdf` to return `(b"%PDF-1.4\n", ["title", "p1"])`, call `book_film` on a valid film, and assert `ok is True`; assert the report contains `warn` rows with items `"title page layout"` and `"panel p1 layout"`, each detail `"text runs past the bottom margin"`. Monkeypatch is auto-undone by pytest.
- [ ] Any other observable check: `tests/test_book.py` still calls `book_film` directly and through `main`, so the CLI exit-code tests remain the observable command path; no background process is started.

**Verify:**
```bash
python -m pytest tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Workflow artifact, PR body, and README
<!-- phase: 3 -->
<!-- targets: .github/workflows/vdlc-github-book.yml, README.md, tests/test_workflow.py, tests/test_readme.py -->
<!-- frozen: vdlc/book.py, tests/test_book.py, tests/conftest.py, requirements.txt -->

**Goal:** The book workflow uploads every slugged book PDF, the pull request body names the PDF recorded in `book.json`, and the README output list uses the story-named path.

**Changes:**
- `.github/workflows/vdlc-github-book.yml`: in the `pull-request` job, change the `book-pdf` upload step’s `with.path` from `films/${{ needs.resolve.outputs.film }}/book/book.pdf` to `films/${{ needs.resolve.outputs.film }}/book/*.pdf`.
- `.github/workflows/vdlc-github-book.yml`: in the `pull-request` job, ensure the checked-out ref is `vdlc/${{ needs.resolve.outputs.film }}` before reading the manifest. Add a step before PR-body construction only if that checkout is absent:
  `- id: book_manifest` with `run: |`, `PDF=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["pdf"])' "films/${{ needs.resolve.outputs.film }}/book/book.json")`, and `echo "pdf=$PDF" >> "$GITHUB_OUTPUT"`.
- `.github/workflows/vdlc-github-book.yml`: replace the literal `book.pdf` in the pull-request body with `${{ steps.book_manifest.outputs.pdf }}`. Where the body names the full path, write `films/${{ needs.resolve.outputs.film }}/book/${{ steps.book_manifest.outputs.pdf }}`.
- `README.md`: in `## Outputs`, change the bullet `- films/<film>/book/book.pdf: the book.` to `- films/<film>/book/<story-name>.pdf: the book, named from the script title.` Keep the other bullets unchanged.
- `tests/test_workflow.py`: update `test_final_job_opens_pr_and_uploads_artifact` to assert the `book-pdf` artifact step’s path is exactly `films/${{ needs.resolve.outputs.film }}/book/*.pdf`. Add or extend a body assertion to assert the PR job reads `book.json`’s `pdf` and that the body contains `${{ steps.book_manifest.outputs.pdf }}` and not the literal `book.pdf`. Update `test_final_pr_title_and_body_for_sketch_backend` only where it currently pins `book.pdf`.
- `tests/test_readme.py`: in `test_outputs_lists_committed_and_excluded`, replace the expected `films/<film>/book/book.pdf` path with `films/<film>/book/<story-name>.pdf`; assert the new path is present and the old `films/<film>/book/book.pdf` path is absent.

**Definition of done:**
- [ ] `tests/test_workflow.py`, test `test_final_job_opens_pr_and_uploads_artifact`: proves spec 29. Parse the workflow with `load_workflow()` and `jobs_by_name()`; locate the `book-pdf` artifact upload step; assert `with.path == "films/${{ needs.resolve.outputs.film }}/book/*.pdf"`.
- [ ] `tests/test_workflow.py`, test `test_pr_body_names_manifest_pdf`: proves spec 30. Parse the `pull-request` job; assert its runs include `book.json`, `steps.book_manifest.outputs.pdf`, and do not contain the literal `book.pdf` as the book name. If `_pr_create_run()` returns the body step, assert the returned `run` text contains the output expression.
- [ ] `tests/test_workflow.py`, update `test_final_pr_title_and_body_for_sketch_backend`: re-run the existing simulated PR-body assertion and replace any old `book.pdf` expectation with the `book_manifest` output expression or the resolved `the-banking-job.pdf` value where the simulation substitutes it.
- [ ] `tests/test_readme.py`, test `test_outputs_lists_committed_and_excluded`: proves spec 31. Assert `` `films/<film>/book/<story-name>.pdf` `` is in the `## Outputs` section and `` `films/<film>/book/book.pdf` `` is not.
- [ ] Any other observable check: the workflow YAML is read directly by `tests/test_workflow.py`; no GitHub run, server, network, or secret is needed.

**Verify:**
```bash
python -m pytest tests/test_workflow.py tests/test_readme.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The new slugged filename breaks any test or helper still hard-coding `book/book.pdf`; Phase 1’s `tests/test_book.py` run catches this before later phases.
- The exists rule can skip a rebuild when the manifest is valid but the title changed; this is intentional per spec 8, and Phase 1’s exists/force tests pin it.
- Cleanup can delete the newly written PDF if `previous_pdf` is mishandled; Phase 1’s stale-PDF and same-PDF tests catch this.
- Changing `_write_pdf` to return a tuple breaks `book_film` or tests expecting bytes; Phase 2’s `tests/test_book.py` run catches this.
- Overflow false positives from pictures would be wrong; Phase 2’s short-panel and title-page tests prove only text is measured.
- The PR job may already check out a different ref, making `book.json` absent at body construction; Phase 3’s workflow tests catch the YAML shape, and the plan adds the `vdlc/<film>` checkout if it is missing.
- README and workflow tests can drift from the code’s actual slug field; Phase 3’s `tests/test_readme.py` and `tests/test_workflow.py` run catches the pinned paths.

## Open questions
- The design does not say whether a picture that extends below the margin counts as overflow. Assumption: only text is measured: title, logline, draft line, narration, dialogue and gloss, not the fitted image.
- The design does not say how the PR body gets the slug. Assumption: the `pull-request` job checks out `vdlc/<film>` and reads `book.json`’s `pdf`; Phase 3 adds that checkout if the existing job does not already have it.
- The design does not say what happens when the previous `book.json` is unreadable while deciding what to delete. Assumption: an unreadable manifest is treated as naming no PDF, so only `book/book.pdf` is a candidate for removal.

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

