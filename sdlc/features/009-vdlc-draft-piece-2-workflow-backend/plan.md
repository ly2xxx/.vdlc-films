<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-draft.md#rules-for-every-piece,docs/vdlc-draft.md#facts-the-plan-must-not-guess,docs/vdlc-draft.md#done,docs/vdlc-draft.md#piece-2@2bf8a93 -->
## Approach
The smallest change is to catch `OSError` per sketch panel, normalize `existing` to `gemini` in `_manifest_backend`, add one resolved `image_backend` input/output to the workflow, pass that backend to the three image jobs, branch the PR title/body on `sketch`, and rewrite `README.md` with the exact required headings and facts.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| Workflow dispatch exposes `image_backend` as a choice of `auto`, `gemini`, `sketch` with default `auto`; issue runs read an optional `image_backend: <value>` body line and otherwise use `auto`; `resolve` outputs `backend`, prints “Image backend: sketch draft (no GEMINI_API_KEY)” or “Image backend: Gemini”, and fails with a message when `gemini` is requested without a key. | 1–10 | 2 |
| The `refs`, `pictures` and `book` jobs set `VDLC_IMAGE_BACKEND: ${{ needs.resolve.outputs.backend }}` in their job `env`; job names, `needs`, gates and conditions stay unchanged. | 11–12 | 3 |
| For a sketch run, the final pull request title is “VDLC Picture Book (sketch draft): $FILM” and its body says the pictures are the notebook sketches. | 13–15 | 3 |
| `README.md` is rewritten with the `##` headings in this order: “What it does”, “One-time setup”, “Run it”, “Sketch draft”, “Outputs”, “Exit codes and costs”, “Obsidian vault”; it lists required and optional setup, committed and excluded outputs, and drops the wrong “no full-size images” sentence. | 19–28 | 4 |
| Piece 1’s gaps are fixed and covered by tests: an unreadable sketch fails that panel with issue “unreadable sketch for scene <id>”, `passed` false, `backend` `sketch`, continues to the next panel with exit 1; `_manifest_backend` treats `existing` as `gemini`, so all-`existing` is `gemini` and `existing` plus `sketch` is `mixed`. | 16–18 | 1 |
| The existing tests still pass. | 29 | 1–4 |

## Phase 1: Fix sketch-draft defects

<!-- phase: 1 -->
<!-- targets: vdlc/pictures.py, vdlc/book.py, tests/test_pictures.py, tests/test_book.py -->
<!-- frozen: tests/conftest.py, .github/workflows/vdlc-github-book.yml, tests/test_workflow.py, README.md -->

**Goal:** An unreadable sketch file fails only its panel and the run continues, and a book whose checks are all `existing` reports `gemini` instead of `mixed`.

**Changes:**
- `vdlc/pictures.py`: in `_pictures_sketch(film: Film, cfg: Config, panels: list[tuple[str, dict]], force: bool, panel: str | None) -> tuple[Report, bool]`, wrap the `_save_sketch_jpeg(source, target)` call in `try: ... except OSError:`. On `OSError` (which includes `PIL.UnidentifiedImageError`), set `checks[panel_id] = _failed_sketch_entry(scene_id)`, mark the panel as failed so the final `Report` is not clean, and `continue` to the next panel. Do not create a failed check for a readable panel, and leave the existing missing-sketch branch unchanged. Keep the signature unchanged.
- `vdlc/book.py`: in `_manifest_backend(script: dict[str, Any], checks: dict[str, Any]) -> str`, normalize each backend from `_check_backend` so `"existing"` becomes `"gemini"`. Then keep the existing rules: no backends or all `gemini` returns `gemini`, all `sketch` returns `sketch`, otherwise `mixed`. Keep `_check_backend` unchanged and keep the signature unchanged.
- `tests/test_pictures.py`: add `test_pictures_sketch_unreadable_sketch_fails_panel_and_continues` using the existing `_sketch_mode`, `_write_script`, `_panel`, `_pictures`, `_checks`, and `main` imports/helpers. Build a script with scene `2A` panel `p1` and scene `2B` panel `p2`; overwrite `films/001-walter-dad/sketches/s2a-commute.jpg` with `b"not an image"`; run `main(["pictures", str(film)])`; assert return value `1`; assert `checks["p1"]["issues"] == ["unreadable sketch for scene 2A"]`, `checks["p1"]["passed"] is False`, `checks["p1"]["backend"] == "sketch"`, `checks["p2"]["passed"] is True`, and `(film / "book/pictures/p2.jpg").is_file()`.
- `tests/test_book.py`: add `test_manifest_backend_existing_counts_as_gemini` with one script panel and `{"p1": {"backend": "existing"}}`, asserting `_manifest_backend(script, checks) == "gemini"`. Add `test_manifest_backend_existing_and_sketch_is_mixed` with two script panels and backends `existing` and `sketch`, asserting `"mixed"`. Import `_manifest_backend` from `vdlc.book` if the test module does not already do so.

**Definition of done:**
- [ ] `tests/test_pictures.py`, test `test_pictures_sketch_unreadable_sketch_fails_panel_and_continues`: proves a non-image `.jpg` sketch fails that panel with issue `unreadable sketch for scene 2A`, `passed` false, backend `sketch`, continues to panel `p2`, writes `p2.jpg`, and CLI exits `1`.
- [ ] `tests/test_book.py`, test `test_manifest_backend_existing_counts_as_gemini`: proves all-`existing` checks return `gemini`.
- [ ] `tests/test_book.py`, test `test_manifest_backend_existing_and_sketch_is_mixed`: proves `existing` plus `sketch` returns `mixed`.
- [ ] Existing sketch and book tests in `tests/test_pictures.py` and `tests/test_book.py` still pass, including the missing-sketch exit `1` case and the existing sketch/mixed manifest tests.

**Verify:**
```bash
python -m pytest tests/test_pictures.py tests/test_book.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Add workflow image-backend resolution

<!-- phase: 2 -->
<!-- targets: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py -->
<!-- frozen: vdlc/pictures.py, vdlc/book.py, tests/test_pictures.py, tests/test_book.py, tests/conftest.py, README.md -->

**Goal:** Workflow dispatch and issue runs resolve `auto`, `gemini`, or `sketch` into a `backend` output and write exactly one backend summary line, failing when `gemini` has no key or the value is invalid.

**Changes:**
- `.github/workflows/vdlc-github-book.yml`: under `on.workflow_dispatch.inputs`, add:
  ```yaml
  image_backend:
    description: Image backend
    type: choice
    options: [auto, gemini, sketch]
    default: auto
  ```
  Keep all existing dispatch inputs unchanged.
- `.github/workflows/vdlc-github-book.yml`: add `backend: ${{ steps.resolve.outputs.backend }}` to `jobs.resolve.outputs`, alongside `film`, `start`, and `force`.
- `.github/workflows/vdlc-github-book.yml`: add a step-level `env` map to the `resolve` step with:
  ```yaml
  EVENT_NAME: ${{ github.event_name }}
  ISSUE_BODY: ${{ github.event.issue.body }}
  INPUT_FILM: ${{ inputs.film }}
  INPUT_START: ${{ inputs.start }}
  INPUT_FORCE: ${{ inputs.force }}
  INPUT_IMAGE_BACKEND: ${{ inputs.image_backend }}
  ```
  Keep inherited top-level `GEMINI_API_KEY`.
- `.github/workflows/vdlc-github-book.yml`: replace the `resolve` step `run` block with pure bash using those env vars. Preserve the existing film/start/force parsing, add first-line `image_backend:` parsing from `ISSUE_BODY`, default empty/absent values to `auto`, validate `auto|gemini|sketch`, resolve `auto` by checking non-empty `GEMINI_API_KEY`, fail with a non-empty stderr message naming `GEMINI_API_KEY` for explicit `gemini` without a key, fail with `Invalid image_backend: <value>. Expected auto, gemini or sketch.` for any other value, write `backend=<gemini|sketch>` to `GITHUB_OUTPUT`, and write exactly `Image backend: sketch draft (no GEMINI_API_KEY)` or `Image backend: Gemini` to `GITHUB_STEP_SUMMARY`.
- `tests/test_workflow.py`: extend `test_workflow_dispatch_inputs` so it accepts the new `image_backend` input while preserving existing assertions, and add `test_image_backend_input_is_choice_with_defaults`, asserting `type == "choice"`, `options == ["auto", "gemini", "sketch"]`, and `default == "auto"`.
- `tests/test_workflow.py`: add `test_resolve_outputs_include_backend`, asserting `jobs.resolve.outputs["backend"] == "${{ steps.resolve.outputs.backend }}"`.
- `tests/test_workflow.py`: add a helper `_run_resolve(tmp_path, *, event_name, issue_body="", inputs=None, gemini_key=None)` that finds the `resolve` job by job id from `jobs_by_name(load_workflow()).values()`, extracts `step_by_id(job, "resolve")["run"]`, builds an env dict containing `PATH`, `GITHUB_OUTPUT`, `GITHUB_STEP_SUMMARY`, `EVENT_NAME`, `ISSUE_BODY`, `INPUT_FILM`, `INPUT_START`, `INPUT_FORCE`, `INPUT_IMAGE_BACKEND`, sets or removes `GEMINI_API_KEY`, runs `subprocess.run(["bash", "-e", "-o", "pipefail", "-c", script], env=env, text=True, capture_output=True)`, and returns the result plus parsed output-file dict and summary text.
- `tests/test_workflow.py`: add `test_resolve_auto_with_key_uses_gemini`, `test_resolve_auto_without_key_uses_sketch`, `test_resolve_explicit_gemini_without_key_fails`, `test_resolve_explicit_gemini_with_key_uses_gemini`, `test_resolve_explicit_sketch_uses_sketch_even_with_key`, `test_resolve_issue_uses_first_image_backend_line`, `test_resolve_issue_empty_image_backend_uses_auto`, and `test_resolve_invalid_image_backend_fails`. Assert `backend` output, exact summary line, and stderr containing `GEMINI_API_KEY` or `Invalid image_backend` where applicable.

**Definition of done:**
- [ ] `tests/test_workflow.py`, `test_image_backend_input_is_choice_with_defaults`: proves spec behaviour 1.
- [ ] `tests/test_workflow.py`, `test_resolve_outputs_include_backend`: proves spec behaviour 10.
- [ ] `tests/test_workflow.py`, `test_resolve_auto_with_key_uses_gemini` and `test_resolve_auto_without_key_uses_sketch`: prove spec behaviours 4 and 5 with exact summary lines.
- [ ] `tests/test_workflow.py`, `test_resolve_explicit_gemini_with_key_uses_gemini` and `test_resolve_explicit_gemini_without_key_fails`: prove spec behaviours 6 and 7, including a non-empty stderr message naming `GEMINI_API_KEY`.
- [ ] `tests/test_workflow.py`, `test_resolve_explicit_sketch_uses_sketch_even_with_key`: proves spec behaviour 8.
- [ ] `tests/test_workflow.py`, `test_resolve_issue_uses_first_image_backend_line`, `test_resolve_issue_empty_image_backend_uses_auto`, and `test_resolve_invalid_image_backend_fails`: prove spec behaviours 2, 3, and 9.
- [ ] The existing workflow tests for job names, `needs`, environments, gates, and conditions still pass unchanged.

**Verify:**
```bash
python -m pytest tests/test_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Pass backend to jobs and mark sketch PRs

<!-- phase: 3 -->
<!-- targets: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py -->
<!-- frozen: vdlc/pictures.py, vdlc/book.py, tests/test_pictures.py, tests/test_book.py, tests/conftest.py, README.md -->

**Goal:** The `refs`, `pictures`, and `book` jobs receive the resolved backend, and a sketch run opens a PR titled `VDLC Picture Book (sketch draft): $FILM` with the sketch sentence in its body.

**Changes:**
- `.github/workflows/vdlc-github-book.yml`: add `VDLC_IMAGE_BACKEND: ${{ needs.resolve.outputs.backend }}` to the job-level `env` of job ids `refs`, `pictures`, and `book`. Do not change job display names, `needs`, `environment`, or `if` expressions.
- `.github/workflows/vdlc-github-book.yml`: in the final job id `pull-request`, in the step that runs `gh pr create`, add step env `BACKEND: ${{ needs.resolve.outputs.backend }}` and before `gh pr create` add:
  ```bash
  PR_TITLE="VDLC Picture Book: $FILM"
  PR_SKETCH_NOTE=""
  if [ "${BACKEND}" = "sketch" ]; then
    PR_TITLE="VDLC Picture Book (sketch draft): $FILM"
    PR_SKETCH_NOTE="The pictures are the notebook sketches."
  fi
  ```
  If the existing `gh pr create` uses an inline `--body "..."`, assign that exact text to `PR_BODY` immediately before, then prepend the note when non-empty:
  ```bash
  if [ -n "$PR_SKETCH_NOTE" ]; then
    PR_BODY="$PR_SKETCH_NOTE"$'\n\n'"$PR_BODY"
  fi
  ```
  Replace the existing title argument with `--title "$PR_TITLE"` and the existing body argument with `--body "$PR_BODY"`. Keep all other `gh pr create` arguments unchanged.
- `tests/test_workflow.py`: add `test_refs_pictures_book_receive_resolved_backend`, asserting each of job ids `refs`, `pictures`, and `book` has `env["VDLC_IMAGE_BACKEND"] == "${{ needs.resolve.outputs.backend }}"`.
- `tests/test_workflow.py`: add `test_final_pr_title_and_body_for_sketch_backend`, finding the `pull-request` job by job id, selecting the step whose `run` contains `gh pr create`, and asserting the run text contains `VDLC Picture Book (sketch draft): $FILM`, `The pictures are the notebook sketches.`, and `--title "$PR_TITLE"`.
- `tests/test_workflow.py`: add `test_final_pr_title_for_gemini_backend`, asserting the same `gh pr create` step contains `VDLC Picture Book: $FILM`.
- `tests/test_workflow.py`: keep and pass the existing exact-display-name, needs-chain, environment, gate-condition, and concurrency tests.

**Definition of done:**
- [ ] `tests/test_workflow.py`, `test_refs_pictures_book_receive_resolved_backend`: proves spec behaviour 11.
- [ ] Existing `tests/test_workflow.py` tests for display names, `needs`, `environment`, and `if` expressions still pass: prove spec behaviour 12.
- [ ] `tests/test_workflow.py`, `test_final_pr_title_and_body_for_sketch_backend`: proves spec behaviours 13 and 14.
- [ ] `tests/test_workflow.py`, `test_final_pr_title_for_gemini_backend`: proves spec behaviour 15.

**Verify:**
```bash
python -m pytest tests/test_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Rewrite README

<!-- phase: 4 -->
<!-- targets: README.md, tests/test_readme.py -->
<!-- frozen: .github/workflows/vdlc-github-book.yml, vdlc/pictures.py, vdlc/book.py, tests/test_pictures.py, tests/test_book.py, tests/test_workflow.py, tests/conftest.py -->

**Goal:** `README.md` has the exact `##` headings in order and accurately documents setup, run inputs, sketch drafts, committed/excluded outputs, exit codes, costs, and the vault.

**Changes:**
- `README.md`: replace the file with content whose `##` headings are exactly, in order: `What it does`, `One-time setup`, `Run it`, `Sketch draft`, `Outputs`, `Exit codes and costs`, `Obsidian vault`.
- `README.md` `What it does`: list one line for each exact job display name: `1 · Canvas from the sketch`, `2 · Ollama writes the script`, `3 · Reference sheets`, `4 · Scene pictures + consistency check`, `5 · Book PDF`.
- `README.md` `One-time setup`: name `OLLAMA_API_KEY` as required, `GEMINI_API_KEY` as optional, the `vdlc-review` environment with required reviewers, the setting `Allow GitHub Actions to create and approve pull requests`, the `vdlc` label, and every workflow `VDLC_*` variable with its default: `VDLC_IMAGE_BACKEND` `auto`, `VDLC_TEXT_MODEL` `deepseek-v4.1-flash:cloud`, `VDLC_VISION_MODEL` `qwen3-vl:235b-cloud`, `VDLC_IMAGE_MODEL` `gemini-nano-banana-2.1`, and `VDLC_MAX_IMAGES` `40`.
- `README.md` `Run it`: list workflow inputs `film` (required string), `start` (choice `auto`, `canvas`, `script`, `refs`, `pictures`, `book`; default `auto`), `force` (boolean; default `false`), and `image_backend` (choice `auto`, `gemini`, `sketch`; default `auto`); describe an issue labelled `vdlc` with a `film:` line and an optional `image_backend:` line; include the local command form `python -m vdlc <command> films/<film>`.
- `README.md` `Sketch draft`: state that without `GEMINI_API_KEY` the `auto` backend resolves to a sketch draft; sketch runs in `refs`, `pictures`, and `book` make no Gemini or Ollama calls; sketch work does not count toward `VDLC_MAX_IMAGES`; summary and pull-request output identify the draft.
- `README.md` `Outputs`: list committed outputs `films/<film>/book/script.json`, `films/<film>/book/checks.json`, `films/<film>/book/pictures/<panel>.jpg`, `films/<film>/book/book.json`, `films/<film>/book/book.pdf`, and `cards/refs/*.jpg`; state that `*.png`, `*.mp4`, `*.mov`, and `*.wav` are not committed.
- `README.md` `Exit codes and costs`: document exit code `0` for success, `1` for a completed run with failed checks or pictures, `2` for input/config errors, and explain that `VDLC_MAX_IMAGES` limits Gemini image generations.
- `README.md` `Obsidian vault`: say to open the repo folder as a vault and name `cards/` and `films/`.
- `README.md`: ensure the sentence `No video, audio or full-size images go in git` is absent.
- `tests/test_readme.py`: add a new pytest module with `README = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")` and tests: `test_h2_headings_in_order` using `re.findall(r"^## (.+)$", README, re.M)`; `test_stage_display_names`; `test_setup_mentions_secrets_environment_setting_and_label`; `test_setup_lists_every_vdlc_variable_and_default`; `test_run_it_documents_inputs_issue_and_local_command`; `test_sketch_draft_explains_no_key_behavior`; `test_outputs_lists_committed_and_excluded`; `test_wrong_no_full_size_sentence_absent`; `test_exit_codes_and_costs`; `test_obsidian_vault`.
- `tests/test_readme.py`: `test_setup_lists_every_vdlc_variable_and_default` should read `.github/workflows/vdlc-github-book.yml`, collect every `VDLC_*` name with `re.findall(r"\bVDLC_[A-Z_]+\b", workflow_text)`, assert each name appears in `README`, and assert the literal defaults above are present.

**Definition of done:**
- [ ] `tests/test_readme.py`, `test_h2_headings_in_order`: proves spec behaviour 19.
- [ ] `tests/test_readme.py`, `test_stage_display_names`: proves spec behaviour 20.
- [ ] `tests/test_readme.py`, `test_setup_mentions_secrets_environment_setting_and_label` and `test_setup_lists_every_vdlc_variable_and_default`: prove spec behaviour 21.
- [ ] `tests/test_readme.py`, `test_run_it_documents_inputs_issue_and_local_command`: proves spec behaviour 22.
- [ ] `tests/test_readme.py`, `test_sketch_draft_explains_no_key_behavior`: proves spec behaviour 23.
- [ ] `tests/test_readme.py`, `test_outputs_lists_committed_and_excluded`: proves spec behaviours 24 and 25.
- [ ] `tests/test_readme.py`, `test_wrong_no_full_size_sentence_absent`: proves spec behaviour 26.
- [ ] `tests/test_readme.py`, `test_exit_codes_and_costs`: proves spec behaviour 27.
- [ ] `tests/test_readme.py`, `test_obsidian_vault`: proves spec behaviour 28.

**Verify:**
```bash
python -m pytest tests/test_readme.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Catching `OSError` around `_save_sketch_jpeg` could hide an unexpected filesystem error. Phase 1’s unreadable-sketch test and the existing missing-sketch test prove the intended failure path while keeping readable panels working.
- Normalizing `existing` to `gemini` in `_manifest_backend` could change mixed detection. Phase 1’s all-`existing` and `existing`+`sketch` tests catch that.
- Rewriting the `resolve` shell block could break film/start/force parsing. Phase 2’s executed resolve tests plus the existing workflow tests catch that.
- Adding job env or changing the PR shell could change job names, `needs`, gates, or conditions. Phase 3 keeps the existing workflow tests that pin those values.
- The README tests are intentionally literal about headings and required names; Phase 4 fails if any required heading, default, committed path, or exclusion is missing.

## Open questions
- Multiple `image_backend:` lines: assumed the first trimmed line wins; absent or empty means `auto`; invalid values fail with `Invalid image_backend: <value>. Expected auto, gemini or sketch.`
- The sketch PR body sentence is assumed to be the literal `The pictures are the notebook sketches.`, prepended to the existing body with a blank line when the resolved backend is `sketch`.
- The exact workflow failure wording is not specified; the plan uses non-empty messages that name `GEMINI_API_KEY` or `image_backend`, which satisfies the approved behaviour.
- `VDLC_IMAGE_BACKEND` appears in README with default `auto` even though the three image jobs receive the resolved `gemini` or `sketch` value at runtime; this matches the approved interpretation that README lists every `VDLC_*` variable with its default.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/009-vdlc-draft-piece-2-workflow-backend/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/009-vdlc-draft-piece-2-workflow-backend`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

