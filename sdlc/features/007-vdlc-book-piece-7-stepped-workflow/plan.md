<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-7@6df5928 -->
## Approach
Add one workflow file and one pytest module that parses it, building the workflow in three small gates: first the triggers, permissions, shared environment, and `resolve` job; then the canvas/script/reference stage jobs and their review gates; finally the pictures, book, thumbnail summary, artifact, and pull-request jobs. The workflow reuses the existing `python -m vdlc` commands and only sequences them, so no existing `vdlc` code, tests, or dependencies change.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| The workflow supports manual dispatch with `film`, `start` (`auto`, `canvas`, `script`, `refs`, `pictures`, `book`) and `force`, and issue-triggered runs for issues labelled `vdlc` with body line `film: <folder>`. | 1, 2, 3, 4, 21 | 1 |
| The jobs follow the approved order and dependency chain: `resolve`, canvas, review canvas, script, review script, reference sheets, review sheets, scene pictures plus consistency check, book PDF, and open pull request; every review job uses environment `vdlc-review`. | 5, 6, 7, 15, 21 | 2, 3 |
| Each stage job installs `requirements.txt`, runs its `python -m vdlc <command> films/<film>`, commits `films/<film>/` and `cards/refs/`, and pushes `vdlc/<film>`; `start` skips earlier stage jobs with `if:`, but not the gates after them. | 8, 9, 10, 11, 12, 13, 14, 15, 16, 21 | 2, 3 |
| The workflow declares `concurrency: vdlc-<film>`, uses secrets `OLLAMA_API_KEY` and `GEMINI_API_KEY`, model variables plus `VDLC_MAX_IMAGES`, and permissions `contents: write` and `pull-requests: write`; summaries show picture thumbnails from `raw.githubusercontent.com` on the run branch. | 17, 19, 20, 21 | 1, 3 |
| The last job opens a pull request into `main` and uploads `book.pdf` as an artifact. | 18, 21 | 3 |
| `tests/test_workflow.py` loads the workflow YAML, handles PyYAML’s `on:`/`True` key, and checks job names, `needs` order, environments, triggers, and that every stage calls `python -m vdlc`. | 1–10, 21 | 1, 2, 3 |
| The existing tests still pass. | 22 | 3 (full-suite final verification) |

## Phase 1: Workflow skeleton, triggers, and resolve
<!-- phase: 1 -->
<!-- targets: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py -->
<!-- frozen: tests/conftest.py, tests/test_book.py, tests/test_canvas.py, tests/test_config.py, tests/test_gemini.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_pictures.py, tests/test_refs.py, tests/test_refs_cli.py, tests/test_report.py, tests/test_script.py, tests/test_vault.py, .github/workflows/sdlc.yml, .github/workflows/sdlc-phase.yml, requirements.txt -->

**Goal:** A valid workflow file parses with the approved triggers, permissions, shared environment, and a `resolve` job that produces `film`, `start`, and `force`.

**Changes:**
- `.github/workflows/vdlc-github-book.yml`: create the file with these exact top-level keys:
  - `name: VDLC Picture Book`.
  - `on:` with two triggers:
    - `workflow_dispatch.inputs.film`: `description: "Film folder name, e.g. 001-walter-dad"`, `required: true`, `type: string`.
    - `workflow_dispatch.inputs.start`: `description: "Stage to start from"`, `required: false`, `default: auto`, `type: choice`, `options: [auto, canvas, script, refs, pictures, book]`.
    - `workflow_dispatch.inputs.force`: `description: "Force stage outputs"`, `required: false`, `default: false`, `type: boolean`.
    - `issues:` with no `types` filter.
  - `permissions:` exact mapping `contents: write` and `pull-requests: write`.
  - `env:` exact mapping:
    - `OLLAMA_API_KEY: ${{ secrets.OLLAMA_API_KEY }}`
    - `GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}`
    - `VDLC_TEXT_MODEL: ${{ vars.VDLC_TEXT_MODEL }}`
    - `VDLC_VISION_MODEL: ${{ vars.VDLC_VISION_MODEL }}`
    - `VDLC_IMAGE_MODEL: ${{ vars.VDLC_IMAGE_MODEL }}`
    - `VDLC_MAX_IMAGES: ${{ vars.VDLC_MAX_IMAGES }}`
  - `jobs.resolve`:
    - `name: resolve`
    - `runs-on: ubuntu-latest`
    - `if: >-` guard containing exactly these substrings: `github.event_name == 'workflow_dispatch'`, `contains(github.event.issue.labels.*.name, 'vdlc')`, and `contains(github.event.issue.body, 'film:')`.
    - `outputs: {film: "${{ steps.resolve.outputs.film }}", start: "${{ steps.resolve.outputs.start }}", force: "${{ steps.resolve.outputs.force }}"}`.
    - `concurrency: {group: "vdlc-${{ inputs.film || github.event.issue.number }}", cancel-in-progress: false}`. This serializes issue-triggered runs before the film is parsed; every later job uses the parsed film in its own job-level concurrency group.
    - Steps:
      1. `uses: actions/checkout@v4` with `with: {ref: main, fetch-depth: 0}`.
      2. Step `name: Resolve film`, `id: resolve`, `shell: bash`, with env:
         - `INPUT_FILM: ${{ inputs.film }}`
         - `INPUT_START: ${{ inputs.start }}`
         - `INPUT_FORCE: ${{ inputs.force }}`
         Run this exact shell shape:
         ```bash
         set -euo pipefail
         if [ "${GITHUB_EVENT_NAME}" = "issues" ]; then
           if ! jq -e '.issue.labels[]?.name | select(. == "vdlc")' "$GITHUB_EVENT_PATH" >/dev/null; then
             echo "Issue is not labelled vdlc" >&2
             exit 1
           fi
           film="$(jq -r '.issue.body // ""' "$GITHUB_EVENT_PATH" | sed -n 's/^[[:space:]]*film:[[:space:]]*\([^[:space:]]*\)[[:space:]]*$/\1/p' | head -n 1)"
           if [ -z "$film" ]; then
             echo "Issue body has no readable film: <folder> line" >&2
             exit 1
           fi
           start="auto"
           force="false"
         else
           film="$INPUT_FILM"
           start="$INPUT_START"
           force="$INPUT_FORCE"
         fi
         if [ -z "$film" ]; then
           echo "film is required" >&2
           exit 1
         fi
         case "$film" in
           */*|.*) echo "film must be a folder name, not a path" >&2; exit 1 ;;
         esac
         printf 'film=%s\n' "$film" >> "$GITHUB_OUTPUT"
         printf 'start=%s\n' "$start" >> "$GITHUB_OUTPUT"
         printf 'force=%s\n' "$force" >> "$GITHUB_OUTPUT"
         ```
      3. Step `name: Check out or create the film branch`, env `FILM: ${{ steps.resolve.outputs.film }}`, shell:
         ```bash
         set -euo pipefail
         git config user.name "github-actions[bot]"
         git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
         git fetch origin
         if git ls-remote --exit-code --heads origin "vdlc/$FILM" >/dev/null 2>&1; then
           git checkout "vdlc/$FILM"
         else
           git checkout -b "vdlc/$FILM" origin/main
           git push origin "vdlc/$FILM"
         fi
         ```
- `tests/test_workflow.py`: create a pytest module with helpers:
  - `ROOT = Path(__file__).resolve().parents[1]`
  - `WORKFLOW = ROOT / ".github/workflows/vdlc-github-book.yml"`
  - `def load_workflow() -> dict:` reads `yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))`.
  - `def triggers(data: dict) -> dict:` returns `data.get("on", data.get(True))`.
  - `def jobs_by_name(data: dict) -> dict[str, tuple[str, dict]]:` maps `job["name"]` to `(job_id, job)`.
  - Tests:
    - `test_name_is_vdlc_picture_book`: `data["name"] == "VDLC Picture Book"`.
    - `test_triggers_include_workflow_dispatch_and_issues`: `set(triggers(data)) >= {"workflow_dispatch", "issues"}`.
    - `test_workflow_dispatch_inputs`: `film["type"] == "string"`, `film["required"] is True`, `start["type"] == "choice"`, `start["options"] == ["auto", "canvas", "script", "refs", "pictures", "book"]`, `start["default"] == "auto"`, `force["type"] == "boolean"`, `force["default"] is False`.
    - `test_resolve_job_outputs_and_issue_guard`: `resolve["name"] == "resolve"`, `"needs" not in resolve`, `resolve["outputs"]["film"] == "${{ steps.resolve.outputs.film }}"`, `resolve["if"]` contains `contains(github.event.issue.labels.*.name, 'vdlc')` and `contains(github.event.issue.body, 'film:')`.
    - `test_resolve_script_reads_film_from_issue_body`: the step with `id == "resolve"` has `run` containing `jq -r '.issue.body`, `GITHUB_OUTPUT`, and `'film=%s\n'`; its env has `INPUT_FILM == "${{ inputs.film }}"`.
    - `test_permissions_and_env_references`: `data["permissions"] == {"contents": "write", "pull-requests": "write"}` and `data["env"]` equals the six exact secret/variable mappings above.

**Definition of done:**
- [ ] `tests/test_workflow.py`, `test_name_is_vdlc_picture_book`: proves spec behaviour 1 by loading the YAML with `yaml.safe_load` and asserting the exact top-level name.
- [ ] `tests/test_workflow.py`, `test_triggers_include_workflow_dispatch_and_issues`: proves spec behaviours 2 and 4 by reading `data.get("on", data.get(True))` and asserting both trigger keys.
- [ ] `tests/test_workflow.py`, `test_workflow_dispatch_inputs`: proves spec behaviour 3 with the exact input types, choice options, and assumed defaults.
- [ ] `tests/test_workflow.py`, `test_resolve_job_outputs_and_issue_guard` and `test_resolve_script_reads_film_from_issue_body`: prove spec behaviours 4 and 8 by asserting the issue label/body guard and the `jq` body-line parser.
- [ ] `tests/test_workflow.py`, `test_permissions_and_env_references`: proves spec behaviours 19 and 20 for the shared environment references and permissions.
- [ ] Any other observable check: `python -m pytest tests/test_workflow.py -v` exits 0 and collects the five phase-1 tests.

**Verify:**
```bash
python -m pytest tests/test_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Canvas, script, reference stages and review gates
<!-- phase: 2 -->
<!-- targets: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py -->
<!-- frozen: tests/conftest.py, tests/test_book.py, tests/test_canvas.py, tests/test_config.py, tests/test_gemini.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_pictures.py, tests/test_refs.py, tests/test_refs_cli.py, tests/test_report.py, tests/test_script.py, tests/test_vault.py, .github/workflows/sdlc.yml, .github/workflows/sdlc-phase.yml, requirements.txt -->

**Goal:** Add the canvas, script, and reference-sheet stage jobs with their three review gates, start-skipping rules, exact commands, commits, pushes, and job-level concurrency.

**Changes:**
- `.github/workflows/vdlc-github-book.yml`: add six jobs after `resolve` in this exact order and with these exact `name` values:
  1. `name: 1 · Canvas from the sketch`
  2. `name: ✋ Review canvas`
  3. `name: 2 · Ollama writes the script`
  4. `name: ✋ Review script`
  5. `name: 3 · Reference sheets`
  6. `name: ✋ Review sheets`
- Use these exact job IDs: `canvas`, `review-canvas`, `script`, `review-script`, `refs`, `review-refs`.
- Every added job:
  - `runs-on: ubuntu-latest`
  - `concurrency: {group: "vdlc-${{ needs.resolve.outputs.film }}", cancel-in-progress: false}`
  - has a job-level `if:` that starts with `${{ !cancelled() && needs.resolve.result == 'success' && ... }}`.
- `canvas` job:
  - `needs: resolve`
  - `if: ${{ !cancelled() && needs.resolve.result == 'success' && (needs.resolve.outputs.start == 'auto' || needs.resolve.outputs.start == 'canvas') }}`
  - steps:
    - `uses: actions/checkout@v4` with `with: {ref: "vdlc/${{ needs.resolve.outputs.film }}", fetch-depth: 0}`
    - `uses: actions/setup-python@v5` with `with: {python-version: "3.12"}`
    - `name: Install dependencies`, `run: pip install -r requirements.txt`
    - `name: Run canvas`, `run: python -m vdlc canvas "films/${{ needs.resolve.outputs.film }}" ${{ needs.resolve.outputs.force == 'true' && '--force' || '' }}`
    - `name: Commit and push`, env `{FILM: "${{ needs.resolve.outputs.film }}", STAGE: canvas}`, shell exactly:
      ```bash
      set -euo pipefail
      git config user.name "github-actions[bot]"
      git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
      git add -A "films/$FILM"
      if [ -d cards/refs ]; then git add -A cards/refs; fi
      if git diff --cached --quiet; then
        echo "No changes to commit"
      else
        git commit -m "vdlc: $STAGE $FILM"
        git push origin "HEAD:vdlc/$FILM"
      fi
      ```
- `review-canvas` job:
  - `needs: canvas`
  - `environment: vdlc-review`
  - `if: ${{ !cancelled() && needs.resolve.result == 'success' && (needs.canvas.result == 'success' || needs.canvas.result == 'skipped') }}`
  - steps: checkout `ref: "vdlc/${{ needs.resolve.outputs.film }}"`, then `run: echo "✋ Review canvas for vdlc/${{ needs.resolve.outputs.film }}" >> "$GITHUB_STEP_SUMMARY"`.
- `script` job:
  - `needs: review-canvas`
  - `if: ${{ !cancelled() && needs.resolve.result == 'success' && needs.review-canvas.result == 'success' && needs.resolve.outputs.start != 'refs' && needs.resolve.outputs.start != 'pictures' && needs.resolve.outputs.start != 'book' }}`
  - steps exactly like `canvas`, but the run step is `python -m vdlc script "films/${{ needs.resolve.outputs.film }}" ${{ needs.resolve.outputs.force == 'true' && '--force' || '' }}`, `STAGE: script`, and summary name `Run script`.
- `review-script` job:
  - `needs: script`
  - `environment: vdlc-review`
  - `if: ${{ !cancelled() && needs.resolve.result == 'success' && (needs.script.result == 'success' || needs.script.result == 'skipped') }}`
  - checkout plus `echo "✋ Review script ..." >> "$GITHUB_STEP_SUMMARY"`.
- `refs` job:
  - `needs: review-script`
  - `if: ${{ !cancelled() && needs.resolve.result == 'success' && needs.review-script.result == 'success' && needs.resolve.outputs.start != 'pictures' && needs.resolve.outputs.start != 'book' }}`
  - steps exactly like `canvas`, but command `python -m vdlc refs "films/${{ needs.resolve.outputs.film }}" ${{ needs.resolve.outputs.force == 'true' && '--force' || '' }}`, `STAGE: refs`, and step name `Run refs`.
- `review-refs` job:
  - `name: ✋ Review sheets`
  - `needs: refs`
  - `environment: vdlc-review`
  - `if: ${{ !cancelled() && needs.resolve.result == 'success' && (needs.refs.result == 'success' || needs.refs.result == 'skipped') }}`
  - checkout plus `echo "✋ Review sheets ..." >> "$GITHUB_STEP_SUMMARY"`.
- `tests/test_workflow.py`: extend with helpers and tests:
  - `test_stage_and_review_names_present`: asserts the six new display names are a subset of `jobs_by_name(data)`.
  - `test_needs_chain_through_review_sheets`: asserts `canvas.needs == "resolve"`, `review-canvas.needs == "canvas"`, `script.needs == "review-canvas"`, `review-script.needs == "script"`, `refs.needs == "review-script"`, `review-refs.needs == "refs"`.
  - `test_review_jobs_use_vdlc_review_environment`: for `✋ Review canvas`, `✋ Review script`, `✋ Review sheets`, asserts `job["environment"] == "vdlc-review"`.
  - `test_stage_commands_install_and_force`: for `1 · Canvas from the sketch`, `2 · Ollama writes the script`, `3 · Reference sheets`, asserts a step run contains `pip install -r requirements.txt`, a later step run contains `python -m vdlc canvas "films/${{ needs.resolve.outputs.film }}"`, `python -m vdlc script ...`, or `python -m vdlc refs ...`, and each command run contains `needs.resolve.outputs.force == 'true' && '--force' || ''`.
  - `test_stage_checkout_and_commit_push`: asserts each stage checkout step has `with.ref == "vdlc/${{ needs.resolve.outputs.film }}"`, and each commit step run contains `git add -A "films/$FILM"`, `cards/refs`, and `git push origin "HEAD:vdlc/$FILM"`.
  - `test_start_skip_conditions_and_review_skip_tolerance`: asserts the canvas `if` contains `needs.resolve.outputs.start == 'auto'` and `== 'canvas'`; script `if` contains `!= 'refs'`, `!= 'pictures'`, `!= 'book'`; refs `if` contains `!= 'pictures'`, `!= 'book'`; each review job `if` contains `!cancelled()` and its stage `result == 'skipped'`.
  - `test_concurrency_groups_for_stage_jobs`: for each new job, asserts `job["concurrency"]["group"] == "vdlc-${{ needs.resolve.outputs.film }}"`.

**Definition of done:**
- [ ] `tests/test_workflow.py`, `test_stage_and_review_names_present` and `test_needs_chain_through_review_sheets`: prove spec behaviours 5 and 6 for the first seven jobs and their `needs` order.
- [ ] `tests/test_workflow.py`, `test_review_jobs_use_vdlc_review_environment`: proves spec behaviour 7 for every `✋` job present in this phase.
- [ ] `tests/test_workflow.py`, `test_stage_commands_install_and_force`: proves spec behaviours 9, 10, 11, and 12 for canvas, script, and refs.
- [ ] `tests/test_workflow.py`, `test_stage_checkout_and_commit_push`: proves spec behaviours 13 and 16 for the added stage jobs.
- [ ] `tests/test_workflow.py`, `test_start_skip_conditions_and_review_skip_tolerance`: proves spec behaviours 14 and 15 for the added stages and gates.
- [ ] `tests/test_workflow.py`, `test_concurrency_groups_for_stage_jobs`: proves spec behaviour 19 for the added jobs.
- [ ] Any other observable check: `python -m pytest tests/test_workflow.py -v` exits 0 and collects the phase-1 plus phase-2 tests.

**Verify:**
```bash
python -m pytest tests/test_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Pictures, book, PR, artifact, and final workflow checks
<!-- phase: 3 -->
<!-- targets: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py -->
<!-- frozen: tests/conftest.py, tests/test_book.py, tests/test_canvas.py, tests/test_config.py, tests/test_gemini.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_pictures.py, tests/test_refs.py, tests/test_refs_cli.py, tests/test_report.py, tests/test_script.py, tests/test_vault.py, .github/workflows/sdlc.yml, .github/workflows/sdlc-phase.yml, requirements.txt -->

**Goal:** Complete the workflow with pictures, book PDF, thumbnail summaries, pull request, artifact upload, and full structural pytest coverage.

**Changes:**
- `.github/workflows/vdlc-github-book.yml`: add three jobs after `review-refs` in this order:
  1. `name: 4 · Scene pictures + consistency check`, job ID `pictures`
  2. `name: 5 · Book PDF`, job ID `book`
  3. `name: 6 · ✋ Open the pull request`, job ID `pull-request`
- Every added job has `runs-on: ubuntu-latest`, `concurrency: {group: "vdlc-${{ needs.resolve.outputs.film }}", cancel-in-progress: false}`, and an `if:` starting with `${{ !cancelled() && needs.resolve.result == 'success' && ... }}`.
- `pictures` job:
  - `needs: review-refs`
  - `if: ${{ !cancelled() && needs.resolve.result == 'success' && needs.review-refs.result == 'success' && needs.resolve.outputs.start != 'book' }}`
  - steps:
    - checkout `ref: "vdlc/${{ needs.resolve.outputs.film }}"`, `fetch-depth: 0`
    - setup-python 3.12
    - `run: pip install -r requirements.txt`
    - `name: Run pictures`, `run: python -m vdlc pictures "films/${{ needs.resolve.outputs.film }}" ${{ needs.resolve.outputs.force == 'true' && '--force' || '' }}`
    - `name: Add picture thumbnails to summary`, `run:` this exact shell shape:
      ```bash
      set -euo pipefail
      {
        echo "### Scene pictures"
        find "films/${{ needs.resolve.outputs.film }}/book/pictures" -maxdepth 1 -name '*.jpg' -print0 2>/dev/null |
          sort -z |
          while IFS= read -r -d '' picture; do
            panel="$(basename "$picture" .jpg)"
            echo "![$panel](https://raw.githubusercontent.com/${{ github.repository }}/vdlc/${{ needs.resolve.outputs.film }}/films/${{ needs.resolve.outputs.film }}/book/pictures/$panel.jpg)"
          done
      } >> "$GITHUB_STEP_SUMMARY"
      ```
    - commit and push step exactly like phase 2 with `STAGE: pictures`.
- `book` job:
  - `needs: pictures`
  - `if: ${{ !cancelled() && needs.resolve.result == 'success' && (needs.pictures.result == 'success' || needs.pictures.result == 'skipped') }}`
  - steps:
    - checkout `ref: "vdlc/${{ needs.resolve.outputs.film }}"`, `fetch-depth: 0`
    - setup-python 3.12
    - `run: pip install -r requirements.txt`
    - `name: Run book`, `run: python -m vdlc book "films/${{ needs.resolve.outputs.film }}" ${{ needs.resolve.outputs.force == 'true' && '--force' || '' }}`
    - commit and push step exactly like phase 2 with `STAGE: book`.
- `pull-request` job:
  - `needs: book`
  - `environment: vdlc-review`
  - `if: ${{ !cancelled() && needs.resolve.result == 'success' && needs.book.result == 'success' }}`
  - steps:
    - checkout `ref: "vdlc/${{ needs.resolve.outputs.film }}"`, `fetch-depth: 0`
    - `uses: actions/upload-artifact@v4` with `with: {name: book-pdf, path: "films/${{ needs.resolve.outputs.film }}/book/book.pdf"}`.
    - `name: Open pull request`, env `{GH_TOKEN: "${{ secrets.GITHUB_TOKEN }}", FILM: "${{ needs.resolve.outputs.film }}"}`, shell:
      ```bash
      set -euo pipefail
      if gh pr view "vdlc/$FILM" --json number >/dev/null 2>&1; then
        echo "Pull request already exists for vdlc/$FILM"
      else
        gh pr create --base main --head "vdlc/$FILM" --title "VDLC Picture Book: $FILM" --body "Automated picture-book build for films/$FILM."
      fi
      ```
- `tests/test_workflow.py`: extend with:
  - `EXPECTED_NAMES` list exactly:
    ```python
    [
        "resolve",
        "1 · Canvas from the sketch",
        "✋ Review canvas",
        "2 · Ollama writes the script",
        "✋ Review script",
        "3 · Reference sheets",
        "✋ Review sheets",
        "4 · Scene pictures + consistency check",
        "5 · Book PDF",
        "6 · ✋ Open the pull request",
    ]
    ```
  - `test_exact_job_display_names`: asserts `{job["name"] for job in data["jobs"].values()} == set(EXPECTED_NAMES)` and `len(data["jobs"]) == len(EXPECTED_NAMES)`.
  - `test_full_needs_chain`: maps names to job IDs and asserts each consecutive pair in `EXPECTED_NAMES` has the current job’s `needs` containing the previous job ID; `resolve` has no `needs`.
  - `test_all_review_and_final_jobs_use_vdlc_review`: for every `EXPECTED_NAMES` entry starting with `✋`, asserts `job["environment"] == "vdlc-review"`.
  - `test_pictures_and_book_commands`: asserts pictures step run contains `python -m vdlc pictures "films/${{ needs.resolve.outputs.film }}"` and book step run contains `python -m vdlc book "films/${{ needs.resolve.outputs.film }}"`; both contain the `force` expression; both have a prior `pip install -r requirements.txt` step.
  - `test_picture_summary_thumbnails`: finds the pictures summary step and asserts its run contains `raw.githubusercontent.com`, `vdlc/${{ needs.resolve.outputs.film }}`, `films/${{ needs.resolve.outputs.film }}/book/pictures/`, `.jpg`, and `GITHUB_STEP_SUMMARY`.
  - `test_final_job_opens_pr_and_uploads_artifact`: asserts the final job’s upload-artifact step has `name == "book-pdf"` and `path == "films/${{ needs.resolve.outputs.film }}/book/book.pdf"`; asserts the final run contains `gh pr create --base main --head "vdlc/$FILM"` and `--title "VDLC Picture Book: $FILM"`.
  - `test_concurrency_groups`: for every job except `resolve`, asserts `job["concurrency"]["group"] == "vdlc-${{ needs.resolve.outputs.film }}"`; for `resolve`, asserts `job["concurrency"]["group"].startswith("vdlc-")`.
  - `test_every_stage_calls_python_m_vdlc`: maps the five stage display names to `canvas`, `script`, `refs`, `pictures`, `book`; asserts each job has a step run containing `python -m vdlc <command> "films/${{ needs.resolve.outputs.film }}"`.
  - `test_existing_suite_unchanged`: asserts no frozen file path appears in any phase target list and that `requirements.txt` was not modified (this is documentation-only; the real proof is the final `python -m pytest -q` run).

**Definition of done:**
- [ ] `tests/test_workflow.py`, `test_exact_job_display_names` and `test_full_needs_chain`: prove spec behaviours 5 and 6 for the complete job list.
- [ ] `tests/test_workflow.py`, `test_all_review_and_final_jobs_use_vdlc_review`: proves spec behaviour 7 for all `✋` jobs, including the final PR job.
- [ ] `tests/test_workflow.py`, `test_pictures_and_book_commands` and `test_every_stage_calls_python_m_vdlc`: prove spec behaviours 9, 10, 11, and 12 for all five stage jobs.
- [ ] `tests/test_workflow.py`, `test_picture_summary_thumbnails`: proves spec behaviour 17 with the exact `raw.githubusercontent.com` branch URL and panel JPEG path.
- [ ] `tests/test_workflow.py`, `test_final_job_opens_pr_and_uploads_artifact`: proves spec behaviour 18 with `book-pdf` artifact path and `gh pr create --base main --head "vdlc/$FILM"`.
- [ ] `tests/test_workflow.py`, `test_concurrency_groups`: proves spec behaviour 19 for all jobs after `resolve`.
- [ ] `tests/test_workflow.py`, `test_existing_suite_unchanged`: records that existing tests and `requirements.txt` are frozen; the final feature verification runs `python -m pytest -q` and must pass.
- [ ] Any other observable check: `python -m pytest tests/test_workflow.py -v` exits 0 and collects all workflow tests.

**Verify:**
```bash
python -m pytest tests/test_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- PyYAML parses `on:` as `True`; Phase 1’s `triggers()` helper uses `data.get("on", data.get(True))` and every trigger test uses it.
- GitHub Actions skips jobs whose `needs` are skipped; Phases 2 and 3 use explicit `!cancelled()` plus `result == 'skipped'` checks for review gates and allow later stages to run after intentionally skipped earlier stages.
- The film branch may not exist on the first run; Phase 1’s `resolve` job creates and pushes `vdlc/<film>`, and Phase 2/3 stage checkouts use that branch.
- `cards/refs/` may not exist yet; every commit step guards with `if [ -d cards/refs ]` before `git add`.
- Issue body parsing is shell-level, not an Actions expression; Phase 1’s resolve step fails fast when the label or a non-empty `film: <folder>` line is absent.
- Final PR creation assumes `gh` and `GITHUB_TOKEN`; Phase 3’s final job sets `GH_TOKEN` and the test checks the exact `gh pr create` shape.
- Thumbnail URLs contain a branch with a slash; Phase 3 checks the exact string construction rather than fetching the URL.

## Open questions
- Concurrency for issue-triggered runs cannot be parsed at workflow level, so the plan uses job-level concurrency after `resolve` with `vdlc-${{ needs.resolve.outputs.film }}`; `resolve` itself uses `vdlc-${{ inputs.film || github.event.issue.number }}` to serialize dispatches. Assumption: this satisfies `concurrency: vdlc-<film>` for every stage job.
- `start=auto` is assumed to run the full sequence with no stage skipped by `start`.
- Malformed issue bodies are assumed to fail the `resolve` job instead of silently starting a run with an empty film.
- The final PR is assumed to use the GitHub CLI (`gh pr create`) and an artifact named `book-pdf`.
- No dependency change is needed because `PyYAML` is already in `requirements.txt`; `requirements.txt` is frozen in every phase.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/007-vdlc-book-piece-7-stepped-workflow/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/007-vdlc-book-piece-7-stepped-workflow`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

