<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-qc.md#rules-for-every-piece,docs/vdlc-qc.md#facts-the-plan-must-not-guess,docs/vdlc-qc.md#done,docs/vdlc-qc.md#piece-3@768b62b -->
## Approach
Document the wait first in README and the workflow header so the variable is advertised before it is referenced, then add the `qc` job and the `book` sha hand-off to the workflow, and finally prepend the three QC notes to the pull-request body and make an existing pull request be edited. No Python engine behaviour changes; tests stay in `tests/test_readme.py` and `tests/test_workflow.py`.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| The workflow has a job `6 · ⏸ Quality control` (id `qc`) between `book` and `pull-request`, needing `resolve` and `book`, with no environment, a 360-minute timeout, outputs `qc` and `minutes`, and `VDLC_QC_MINUTES` accepted only as 0–300 with 60 as the default. | 1, 2, 3, 4, 5, 7, 8 | 2 |
| The `book` job exposes the sha of the commit it pushed, and the `qc` job polls `vdlc/<film>` for `films/<film>/book/qc.md` past that sha, fast-forwards to it, and rebuilds the book with `--force` before pushing. | 6, 10, 11, 12, 14, 15, 16 | 2 |
| A rebuild failure fails the `qc` job and no pull request opens; `qc=timeout` and `qc=skipped` (`VDLC_QC_MINUTES=0`) leave the job successful. | 9, 13, 17 | 2 |
| `pull-request` becomes `7 · ✋ Open the pull request`, needs `resolve` and `qc`, and its body starts with the QC note: the `qc.md` text on `done`, "Not quality-checked: no qc.md arrived within N minutes." on `timeout`, "Quality control skipped (VDLC_QC_MINUTES=0)." on `skipped`; with an open pull request it edits the body instead of only echoing. | 18 (Phase 2), 19, 20, 21, 22, 23 (Phase 3) | 2, 3 |
| README has a `## Quality control` section after `## Sketch draft` covering the wait, the 0–300/60 setting, the `qc.md` format and what timeout and skip do, and the workflow header comment lists `VDLC_QC_MINUTES`; the workflow tests pin the new job name, needs chain, gate counts and the three PR notes. | 24 (Phase 2), 25, 26, 27, 28, 30 (Phase 1); 29 (Phases 2 and 3) | 1, 2, 3 |
| The existing tests still pass. | 31 (each phase's Verify runs its tests; the final verification runs the whole suite with `python -m pytest -q`) | 1, 2, 3 |

## Phase 1: Quality-control documentation and header
<!-- phase: 1 -->
<!-- targets: README.md, .github/workflows/vdlc-github-book.yml, tests/test_readme.py -->
<!-- frozen: tests/test_workflow.py, tests/test_book.py -->

**Goal:** README documents the quality-control wait and the workflow header advertises `VDLC_QC_MINUTES`, without changing any workflow job yet.

**Changes:**
- `README.md`, insert `## Quality control` immediately after the body of `## Sketch draft` and before `## Outputs`. The section must contain, as bullet lines only (do not start a line with `#` or `##` at column 0):
  ```markdown
  ## Quality control

  After **5 · Book PDF** pushes the book, **6 · ⏸ Quality control** waits for
  `films/<film>/book/qc.md` on `vdlc/<film>` for up to `VDLC_QC_MINUTES` minutes
  before **7 · ✋ Open the pull request** opens or edits the pull request. Set
  `VDLC_QC_MINUTES` to `0`–`300`; it defaults to `60`. When the file arrives,
  the book is rebuilt with `--force`, pushed, and the report goes to the top of
  the pull-request body.

  The `qc.md` format is one heading and three parts: `# Quality control: <film>`,
  a line `Verdict: ready` or `Verdict: needs author`, then `## Changes made` and
  `## Findings for the author`. The text is not validated.

  - `VDLC_QC_MINUTES=0` skips the wait; the pull-request body says
    `Quality control skipped (VDLC_QC_MINUTES=0).`
  - If no `qc.md` arrives within the timeout the run still opens the pull
    request, and the body says
    `Not quality-checked: no qc.md arrived within N minutes.`
  ```
  `## Changes made` and `## Findings for the author` are inline backticks inside sentence lines, not line-leading headings, so `test_h2_headings_in_order` does not see them.
- `README.md`, `## What it does`, replace the final paragraph's sentence that names `6 · ✋ Open the pull request` with a sentence that names `6 · ⏸ Quality control` (the wait) and `7 · ✋ Open the pull request`. Keep the existing names `1 · Canvas from the sketch` … `5 · Book PDF` verbatim.
- `README.md`, `## One-time setup` variable table, after the `VDLC_MAX_IMAGES` row add:
  `| \`VDLC_QC_MINUTES\` | \`60\` | Minutes to wait for \`book/qc.md\` before opening the pull request; \`0\` skips quality control. |`
- `.github/workflows/vdlc-github-book.yml`, header comment only: change the line that lists optional variables so it ends with `..., VDLC_MAX_IMAGES, VDLC_QC_MINUTES.` Do not add `VDLC_QC_MINUTES` to the top-level `env:` block and do not change any job.
- `tests/test_readme.py`:
  - insert `"Quality control"` after `"Sketch draft"` in `HEADINGS`, so the new list is `["What it does", "Engine and content repositories", "One-time setup", "Run it", "Sketch draft", "Quality control", "Outputs", "Exit codes and costs", "Obsidian vault"]`;
  - in `test_setup_lists_every_vdlc_variable_and_default`, append `("VDLC_QC_MINUTES", "60")` to the expected pairs list;
  - add:
    ```python
    def test_workflow_header_lists_qc_minutes():
        header = WORKFLOW.split("jobs:", 1)[0]
        assert "VDLC_QC_MINUTES" in header

    def test_quality_control_section():
        section = _section("Quality control")
        assert "vdlc/<film>" in section
        assert "films/<film>/book/qc.md" in section
        assert "`VDLC_QC_MINUTES`" in section
        assert "0" in section and "300" in section and "60" in section
        assert "# Quality control: <film>" in section
        assert "Verdict: ready" in section
        assert "Verdict: needs author" in section
        assert "## Changes made" in section
        assert "## Findings for the author" in section
        assert "Not quality-checked: no qc.md arrived within" in section
        assert "Quality control skipped (VDLC_QC_MINUTES=0)." in section
    ```

**Definition of done:**
- [ ] `tests/test_readme.py`, `test_h2_headings_in_order`: proves spec 25 by comparing `re.findall(r"^## (.+)$", README, re.M)` with the updated `HEADINGS` where `Quality control` sits between `Sketch draft` and `Outputs`. No fixtures.
- [ ] `tests/test_readme.py`, `test_quality_control_section`: proves specs 26–27 by reading `_section("Quality control")` and asserting the wait text, the 0–300/60 setting, the four `qc.md` shape strings, the timeout sentence, and the skip sentence. No fixtures, no teardown.
- [ ] `tests/test_readme.py`, `test_workflow_header_lists_qc_minutes`: proves spec 28 by reading everything before `jobs:` in the workflow and asserting `VDLC_QC_MINUTES`. No fixtures.
- [ ] `tests/test_readme.py`, `test_setup_lists_every_vdlc_variable_and_default`: proves the variable is documented with default `60`, and keeps the existing rule that every `VDLC_*` name that appears in the workflow text also appears in the README setup section.

**Verify:**
```bash
python -m pytest tests/test_readme.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Quality-control job and pull-request wiring
<!-- phase: 2 -->
<!-- targets: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py -->
<!-- frozen: README.md, tests/test_readme.py, tests/test_book.py -->

**Goal:** The workflow has a `qc` job that waits for `book/qc.md` after the book commit, rebuilds with `--force` on arrival, and blocks the pull request on invalid input or rebuild failure.

**Changes:**
- `.github/workflows/vdlc-github-book.yml`, `book` job:
  - add `outputs: {sha: ${{ steps.commit.outputs.sha }}}` to the `book` job (right after `name:` or `if:` is fine — top-level job key);
  - add `id: commit` to the existing "Commit and push" step;
  - make that step's `run` end with exactly `echo "sha=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"` on its own line after the existing `git push origin "HEAD:vdlc/$FILM"`.
- `.github/workflows/vdlc-github-book.yml`, insert a new `qc` job in the YAML after `book:` and before `pull-request:` (2-space indented under `jobs:`):
  ```yaml
    qc:
      name: 6 · ⏸ Quality control
      needs: [resolve, book]
      timeout-minutes: 360
      if: ${{ !cancelled() && needs.resolve.result == 'success' && needs.book.result == 'success' }}
      concurrency:
        group: vdlc-${{ needs.resolve.outputs.film }}
        cancel-in-progress: false
      env:
        VDLC_QC_MINUTES: ${{ vars.VDLC_QC_MINUTES || '60' }}
        FILM: ${{ needs.resolve.outputs.film }}
      outputs:
        qc: ${{ steps.wait.outputs.qc }}
        minutes: ${{ steps.wait.outputs.minutes }}
      steps:
        - uses: actions/checkout@v4
          with:
            ref: vdlc/${{ needs.resolve.outputs.film }}
            fetch-depth: 0
        - id: wait
          shell: bash
          env:
            BOOK_SHA: ${{ needs.book.outputs.sha }}
          run: |
            set -euo pipefail
            if ! [[ "$VDLC_QC_MINUTES" =~ ^[0-9]+$ ]]; then
              echo "::error::VDLC_QC_MINUTES must be a whole number from 0 to 300."
              exit 1
            fi
            MINUTES=$((10#$VDLC_QC_MINUTES))
            if [ "$MINUTES" -gt 300 ]; then
              echo "::error::VDLC_QC_MINUTES must be a whole number from 0 to 300."
              exit 1
            fi
            echo "minutes=$MINUTES" >> "$GITHUB_OUTPUT"
            if [ "$MINUTES" -eq 0 ]; then
              echo "qc=skipped" >> "$GITHUB_OUTPUT"
              exit 0
            fi
            START="$BOOK_SHA"
            echo "Waiting up to $MINUTES minutes for films/$FILM/book/qc.md on vdlc/$FILM" >> "$GITHUB_STEP_SUMMARY"
            DEADLINE=$((SECONDS + MINUTES * 60))
            while [ "$SECONDS" -lt "$DEADLINE" ]; do
              if git fetch -q origin "vdlc/$FILM"; then
                FOUND=$(git log --format=%H "$START..FETCH_HEAD" -- "films/$FILM/book/qc.md")
                if [ -n "$FOUND" ]; then
                  git merge --ff-only FETCH_HEAD
                  echo "qc=done" >> "$GITHUB_OUTPUT"
                  exit 0
                fi
              fi
              sleep 30
            done
            echo "qc=timeout" >> "$GITHUB_OUTPUT"
        - if: steps.wait.outputs.qc == 'done'
          uses: actions/setup-python@v5
          with:
            python-version: "3.12"
        - if: steps.wait.outputs.qc == 'done'
          uses: actions/checkout@v4
          with:
            repository: ${{ inputs.engine_repository || 'ly2xxx/.vdlc-films' }}
            ref: ${{ inputs.engine_ref || 'main' }}
            path: .vdlc-engine
        - if: steps.wait.outputs.qc == 'done'
          name: Install dependencies
          run: pip install -r .vdlc-engine/requirements.txt
        - if: steps.wait.outputs.qc == 'done'
          name: Rebuild book
          env:
            PYTHONPATH: ${{ github.workspace }}/.vdlc-engine
          run: python -m vdlc book "films/$FILM" --force
        - if: steps.wait.outputs.qc == 'done'
          name: Commit and push
          shell: bash
          env:
            FILM: ${{ needs.resolve.outputs.film }}
            STAGE: qc
          run: |
            git config user.name "vdlc-bot"
            git config user.email "vdlc-bot@users.noreply.github.com"
            git add -A "films/$FILM" cards
            if ! git diff --cached --quiet; then
              git commit -m "vdlc: $STAGE $FILM"
            fi
            git push origin "HEAD:vdlc/$FILM"
  ```
  Important: omit `environment:` on `qc`, so the gate count of `✋` jobs stays four, and do **not** add `qc` to `STAGES`/`ALL_STAGES` (those live in `tests/test_workflow.py`, not the workflow). The commit script must mirror the book job's existing "Commit and push" step verbatim; copy it from that step rather than inventing a new one if its git config lines differ.
- `.github/workflows/vdlc-github-book.yml`, `pull-request` job:
  - change `name:` to `7 · ✋ Open the pull request`;
  - change `needs:` to `[resolve, qc]`;
  - change `if:` to `${{ !cancelled() && needs.resolve.result == 'success' && needs.qc.result == 'success' }}`.
  Do not change the "Open pull request" step's env or run in this phase.
- `tests/test_workflow.py`:
  - update `EXPECTED_NAMES` so `"6 · ⏸ Quality control"` sits between `"5 · Book PDF"` and the renamed pull-request entry `"7 · ✋ Open the pull request"`; replace every literal `"6 · ✋ Open the pull request"` in the file with `"7 · ✋ Open the pull request"`;
  - if `_simulate(start, failing)` or `test_gates_never_resume_after_a_failed_stage_or_gate` hardcodes the list of stage ids (e.g. `["canvas", "script", "refs", "pictures", "book"]`) rather than walking `jobs_by_name(load_workflow())` in workflow order, extend it: add `"qc"` after `"book"` in the iteration and keep the assertion that `pull-request` is `"skipped"` when `qc` fails;
  - update `test_full_needs_chain`, `test_all_review_and_final_jobs_use_vdlc_review`, and `test_concurrency_groups` only as required by the renamed/added job; `qc` must satisfy the existing "every non-`resolve` job has `concurrency.group == vdlc-${{ needs.resolve.outputs.film }}`" and "every `✋` job has `environment: vdlc-review`" assertions;
  - add:
    ```python
    def test_qc_job_definition():
        qc = _job("qc")
        assert qc["name"] == "6 · ⏸ Quality control"
        assert needs_of(qc) == ["resolve", "book"]
        assert "environment" not in qc
        assert qc["timeout-minutes"] == 360
        assert qc["if"] == "${{ !cancelled() && needs.resolve.result == 'success' && needs.book.result == 'success' }}"
        assert qc["concurrency"] == {"group": "vdlc-${{ needs.resolve.outputs.film }}", "cancel-in-progress": False}
        assert qc["env"]["VDLC_QC_MINUTES"] == "${{ vars.VDLC_QC_MINUTES || '60' }}"
        assert qc["env"]["FILM"] == "${{ needs.resolve.outputs.film }}"
        assert qc["outputs"] == {"qc": "${{ steps.wait.outputs.qc }}", "minutes": "${{ steps.wait.outputs.minutes }}"}

    def test_book_job_exposes_commit_sha():
        book = _job("book")
        assert book["outputs"]["sha"] == "${{ steps.commit.outputs.sha }}"
        step = step_by_id(book, "commit")
        assert step["run"].rstrip().endswith('echo "sha=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"')

    def test_qc_wait_script_polls_and_rebuilds():
        qc = _job("qc")
        wait = step_by_id(qc, "wait")
        assert wait["shell"] == "bash"
        assert wait["env"]["BOOK_SHA"] == "${{ needs.book.outputs.sha }}"
        run = wait["run"]
        for fragment in [
            "set -euo pipefail",
            '[[ "$VDLC_QC_MINUTES" =~ ^[0-9]+$ ]]',
            "::error::VDLC_QC_MINUTES",
            'echo "minutes=$MINUTES" >> "$GITHUB_OUTPUT"',
            'echo "qc=skipped" >> "$GITHUB_OUTPUT"',
            "exit 0",
            'echo "qc=timeout" >> "$GITHUB_OUTPUT"',
            'echo "qc=done" >> "$GITHUB_OUTPUT"',
            "Waiting up to $MINUTES minutes for films/$FILM/book/qc.md on vdlc/$FILM",
            'git fetch -q origin "vdlc/$FILM"',
            'git log --format=%H "$START..FETCH_HEAD" -- "films/$FILM/book/qc.md"',
            "git merge --ff-only FETCH_HEAD",
            "sleep 30",
        ]:
            assert fragment in run, fragment
        rebuild = next(s for s in qc["steps"] if "python -m vdlc book" in s.get("run", ""))
        assert rebuild["if"] == "steps.wait.outputs.qc == 'done'"
        assert rebuild["env"]["PYTHONPATH"] == "${{ github.workspace }}/.vdlc-engine"
        assert 'python -m vdlc book "films/$FILM" --force' in rebuild["run"]
        assert "continue-on-error" not in rebuild
        push = next(s for s in qc["steps"] if s.get("env", {}).get("STAGE") == "qc")
        assert push["if"] == "steps.wait.outputs.qc == 'done'"
        assert qc["steps"].index(rebuild) < qc["steps"].index(push)
        setup = next(s for s in qc["steps"] if s.get("uses", "").startswith("actions/setup-python"))
        assert setup["if"] == "steps.wait.outputs.qc == 'done'"
        engine = next(s for s in qc["steps"] if s.get("with", {}).get("path") == ".vdlc-engine")
        assert engine["if"] == "steps.wait.outputs.qc == 'done'"

    def test_pull_request_job_follows_qc():
        pr = _job("pull-request")
        assert pr["name"] == "7 · ✋ Open the pull request"
        assert needs_of(pr) == ["resolve", "qc"]
        assert pr["if"] == "${{ !cancelled() && needs.resolve.result == 'success' && needs.qc.result == 'success' }}"

    def test_failed_qc_skips_pull_request():
        results = _simulate("auto", "qc")
        assert results["qc"] == "failure"
        assert results["pull-request"] == "skipped"
    ```

**Definition of done:**
- [ ] `tests/test_workflow.py`, `test_qc_job_definition`: proves specs 1–5 and the `VDLC_QC_MINUTES` default by asserting `qc`'s name, position (via `EXPECTED_NAMES`), needs, missing `environment`, `timeout-minutes`, `if`, concurrency, env, and outputs. No fixtures; `load_workflow()` only parses YAML.
- [ ] `tests/test_workflow.py`, `test_book_job_exposes_commit_sha`: proves spec 6 by asserting `book.outputs.sha` and the final `git rev-parse` line in the step with `id: commit`.
- [ ] `tests/test_workflow.py`, `test_qc_wait_script_polls_and_rebuilds`: proves specs 7–16 by statically asserting the exact `wait` script fragments: invalid `VDLC_QC_MINUTES` writes `::error::` and exits 1, `minutes=N` is written to `$GITHUB_OUTPUT`, `0` writes `qc=skipped` and exits 0, the timeout writes `qc=timeout`, polling uses `$BOOK_SHA` with `git log "$START..FETCH_HEAD" -- "films/$FILM/book/qc.md"` and `git merge --ff-only FETCH_HEAD`, the rebuild runs with `--force` and `PYTHONPATH`, and the commit step has `STAGE: qc`. Also proves spec 14's `if: steps.wait.outputs.qc == 'done'` on the post-wait steps. These tests do not run git or sleep; no fixtures or teardown.
- [ ] `tests/test_workflow.py`, `test_pull_request_job_follows_qc`: proves spec 18 by asserting the renamed pull-request job's name, needs, and `if`.
- [ ] `tests/test_workflow.py`, `test_failed_qc_skips_pull_request`: proves spec 17 via `_simulate("auto", "qc")` without starting any process.
- [ ] Existing `tests/test_workflow.py`, `test_exact_job_display_names` and the `✋`/`vdlc-review` count test: prove spec 24 — with `qc` having no `environment`, the count of `✋` jobs on `vdlc-review` is still exactly four.
- [ ] `tests/test_workflow.py`, `test_gates_never_resume_after_a_failed_stage_or_gate`: updated only to include `qc` in its failing set, verifying that failing `qc` skips `pull-request` and every later job.

**Verify:**
```bash
python -m pytest tests/test_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Pull-request quality-control note
<!-- phase: 3 -->
<!-- targets: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py -->
<!-- frozen: README.md, tests/test_readme.py, tests/test_book.py -->

**Goal:** The pull-request body starts with the correct QC note for `done`, `timeout`, and `skipped`, and an existing pull request is edited with that body.

**Changes:**
- `.github/workflows/vdlc-github-book.yml`, existing "Open pull request" step under the `pull-request` job: add to that step's `env:` mapping (alongside `GH_TOKEN`, `FILM`, `BACKEND`):
  ```yaml
            QC: ${{ needs.qc.outputs.qc }}
            QC_MINUTES: ${{ needs.qc.outputs.minutes }}
  ```
- `.github/workflows/vdlc-github-book.yml`, inside the "Open pull request" step's `run:` block: after the existing `PR_BODY` has been fully built (the line ending the current body construction) and before the existing check that decides create-vs-edit, insert exactly:
  ```bash
  case "$QC" in
    done)
      QC_NOTE="$(cat "films/$FILM/book/qc.md")"
      ;;
    timeout)
      QC_NOTE="Not quality-checked: no qc.md arrived within $QC_MINUTES minutes."
      ;;
    skipped)
      QC_NOTE="Quality control skipped (VDLC_QC_MINUTES=0)."
      ;;
    *)
      QC_NOTE=""
      ;;
  esac
  if [ -n "$QC_NOTE" ]; then
    PR_BODY="$(printf '%s\n\n%s' "$QC_NOTE" "$PR_BODY")"
  fi
  ```
- `.github/workflows/vdlc-github-book.yml`, existing-pull-request branch of the "Open pull request" step: replace the branch that only runs `echo "Pull request already exists"` with the same check followed by
  `gh pr edit "vdlc/$FILM" --body "$PR_BODY"`. Keep the create branch (`gh pr create … --body "$PR_BODY"`) unchanged.
- `tests/test_workflow.py`:
  - add:
    ```python
    def test_pull_request_body_starts_with_qc_note():
        pr = _job("pull-request")
        step = next(s for s in pr["steps"] if s.get("name") == "Open pull request")
        assert step["env"]["QC"] == "${{ needs.qc.outputs.qc }}"
        assert step["env"]["QC_MINUTES"] == "${{ needs.qc.outputs.minutes }}"
        run = step["run"]
        assert 'QC_NOTE="$(cat "films/$FILM/book/qc.md")"' in run
        assert 'Not quality-checked: no qc.md arrived within $QC_MINUTES minutes.' in run
        assert 'Quality control skipped (VDLC_QC_MINUTES=0).' in run
        assert '''PR_BODY="$(printf '%s\\n\\n%s' "$QC_NOTE" "$PR_BODY")"''' in run
        assert 'gh pr edit "vdlc/$FILM" --body "$PR_BODY"' in run
    ```
  - update `test_final_job_opens_pr_and_uploads_artifact()` to assert `gh pr edit "vdlc/$FILM" --body "$PR_BODY"` is in the run and to drop any assertion that the existing-PR branch only echoes `Pull request already exists`;
  - keep `test_final_pr_title_and_body_for_sketch_backend()` and `test_final_pr_body_uses_manifest_pdf()` content assertions: the existing body text still appears after the two-newline prefix, so substring checks hold. If any of them compares the start of `PR_BODY`, change it to assert the old body text appears after the `printf` prefix line.

**Definition of done:**
- [ ] `tests/test_workflow.py`, `test_pull_request_body_starts_with_qc_note`: proves specs 19–23 by asserting the two env values, the three exact QC-note strings, the `printf` prefix construction, and `gh pr edit "vdlc/$FILM" --body "$PR_BODY"`. No fixtures, no teardown.
- [ ] `tests/test_workflow.py`, `test_final_job_opens_pr_and_uploads_artifact`: proves the existing-pull-request branch now edits the body with the QC-note prefix instead of only echoing.
- [ ] Existing `test_final_pr_title_and_body_for_sketch_backend` and `test_final_pr_body_uses_manifest_pdf` still pass, proving the original body content survives after the QC-note prefix.

**Verify:**
```bash
python -m pytest tests/test_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Workflow YAML indentation, especially the `wait` block scalar and the `if` expressions, can break parsing. Phase 2's `load_workflow()` tests fail immediately if the YAML is invalid.
- Shell quoting in the PR note `case` and `printf` can corrupt the body. Phase 3's static assertions pin the exact note strings, the `printf` line, and `gh pr edit`; the existing PR body substring tests catch lost content.
- Adding `VDLC_QC_MINUTES` to the workflow makes `tests/test_readme.py::test_setup_lists_every_vdlc_variable_and_default` require it in `## One-time setup`. Phase 1 adds both the header entry and the README row and its default-`60` pair, before Phase 2 references it in the `qc` env.
- The workflow tests inspect scripts statically, so they cannot prove real polling timing or git network behaviour. The review gate must manually inspect the `wait` script; the final suite still catches syntax and naming regressions.
- Inserting `qc` between `book` and `pull-request` changes the `✋` count if `qc` accidentally gets `environment: vdlc-review`. Phase 2's `test_qc_job_definition` asserts `environment` is absent and the existing count test catches a count change.
- If `tests/test_workflow.py::_simulate` or `test_gates_never_resume_after_a_failed_stage_or_gate` hardcodes the set of stage ids instead of walking the workflow in order, adding `qc` without updating it would make `_simulate("auto", "qc")` raise KeyError. Phase 2's `test_failed_qc_skips_pull_request` and the updated gate test catch this; the plan's Phase 2 Changes instruct the builder to extend the loop.

## Open questions
- `VDLC_QC_MINUTES` is assumed to be a repository variable on the content repository, read only by the `qc` job. The top-level workflow `env` block stays unchanged.
- `qc.md` is not validated. The `qc` job only waits for the file and the pull-request job copies its text into the body, so a malformed report still ships.
- The `qc` job's `FILM` env is assumed to be `${{ needs.resolve.outputs.film }}`, matching the other stage jobs' resolved film expression.
- The exact body-construction line in the current `Open pull request` step is not reproduced here; Phase 3 inserts the QC-note block immediately after the current `PR_BODY` construction and relies on the existing substring tests. If the current script uses a single multi-line `PR_BODY=` heredoc rather than a variable assignment, insert the QC-note block after the last line of that heredoc, before the create-or-edit check.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/014-vdlc-qc-piece-3-quality-control/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/014-vdlc-qc-piece-3-quality-control`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

