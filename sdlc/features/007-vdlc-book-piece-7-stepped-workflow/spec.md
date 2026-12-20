<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-7@bf17341 -->
## Summary
Adds `.github/workflows/vdlc-github-book.yml` (“VDLC Picture Book”), a stepped GitHub Actions workflow that runs the existing `vdlc` picture-book commands for a film, pauses at the approved review gates, commits and pushes stage outputs, and finishes by opening a pull request into `main` and uploading `book.pdf`. Adds `tests/test_workflow.py` to validate the workflow YAML without network access, secrets or manual steps. No existing `vdlc` stage behaviour, validation rules, output formats or file layout changes.

## Behaviour
1. Given the repository, when `.github/workflows/vdlc-github-book.yml` is parsed as YAML, then its top-level `name` is `VDLC Picture Book`.
2. Given the parsed workflow, when the trigger key is read as `data.get("on", data.get(True))`, then that mapping contains `workflow_dispatch` and `issues`.
3. Given the parsed `workflow_dispatch` trigger, when its inputs are read, then `film` is a string input, `start` is a choice input whose options are exactly `auto`, `canvas`, `script`, `refs`, `pictures`, `book`, and `force` is a boolean input.
4. Given the parsed workflow, when the `issues` trigger is inspected, then it is present and the jobs include a guard requiring label `vdlc` and a readable non-empty body line `film: <folder>` before any stage job runs.
5. Given the parsed workflow, when job display names are read, then they are exactly `resolve`, `1 · Canvas from the sketch`, `✋ Review canvas`, `2 · Ollama writes the script`, `✋ Review script`, `3 · Reference sheets`, `✋ Review sheets`, `4 · Scene pictures + consistency check`, `5 · Book PDF`, `6 · ✋ Open the pull request`.
6. Given the parsed jobs, when each job’s `needs` is resolved to the required job’s display name, then the dependency chain is `resolve` → `1 · Canvas from the sketch` → `✋ Review canvas` → `2 · Ollama writes the script` → `✋ Review script` → `3 · Reference sheets` → `✋ Review sheets` → `4 · Scene pictures + consistency check` → `5 · Book PDF` → `6 · ✋ Open the pull request`.
7. Given the parsed jobs, when every job whose display name begins with `✋` is inspected, then it declares `environment: vdlc-review`.
8. Given the parsed workflow, when the `resolve` job is inspected, then it has no `needs` and determines the film from the manual `film` input or from an issue body line `film: <folder>`.
9. Given the parsed workflow, when a stage job for canvas, script, refs, pictures or book is inspected, then its steps install dependencies with `pip install -r requirements.txt` before running that stage’s command.
10. Given the parsed workflow, when a stage job runs its command, then the command is `python -m vdlc canvas films/<film>`, `python -m vdlc script films/<film>`, `python -m vdlc refs films/<film>`, `python -m vdlc pictures films/<film>`, or `python -m vdlc book films/<film>` for its corresponding job.
11. Given the parsed workflow, when `force` is true, then every stage command includes `--force`.
12. Given the parsed workflow, when `force` is false, then no stage command includes `--force`.
13. Given the parsed workflow, when a stage job’s commit step is inspected, then it commits `films/<film>/` and `cards/refs/` and pushes branch `vdlc/<film>`.
14. Given the parsed workflow, when `start` is `canvas`, `script`, `refs`, `pictures` or `book`, then stage jobs before that stage have an `if:` that skips them and stage jobs from that stage onward are not skipped by `start`; `auto` does not skip any stage job.
15. Given the parsed workflow, when review jobs are inspected, then they are not skipped solely because an earlier stage job was skipped by `start`, so the gates after skipped stages still run.
16. Given the parsed workflow, when stage checkout, commit, push and summary steps are inspected, then they use branch `vdlc/<film>` for the resolved film.
17. Given the parsed workflow, when summary-writing steps are inspected, then picture thumbnails reference `raw.githubusercontent.com` on branch `vdlc/<film>` and point at `films/<film>/book/pictures/<panel-id>.jpg`.
18. Given the parsed workflow, when the final job is inspected, then it opens a pull request from `vdlc/<film>` into `main` and uploads `films/<film>/book/book.pdf` as an artifact.
19. Given the parsed workflow, when the concurrency setting is inspected, then its group resolves to `vdlc-<film>` for the film being processed.
20. Given the parsed workflow, when permissions and secret/variable references are inspected, then permissions are `contents: write` and `pull-requests: write`, `OLLAMA_API_KEY` and `GEMINI_API_KEY` come from secrets, and `VDLC_TEXT_MODEL`, `VDLC_VISION_MODEL`, `VDLC_IMAGE_MODEL` and `VDLC_MAX_IMAGES` come from variables.
21. Given `tests/test_workflow.py`, when pytest runs it, then it loads the workflow YAML with PyYAML, reads triggers with `data.get("on", data.get(True))`, and asserts the job display names, `needs` order, review environments, triggers and stage commands from criteria 2–10.
22. Given the full test suite, when `python -m pytest -q` runs without network access, secrets or manual steps, then all existing tests and the new workflow test pass.

## Interfaces
**`.github/workflows/vdlc-github-book.yml`**
- `name`: `VDLC Picture Book`.
- `on.workflow_dispatch.inputs.film`: string.
- `on.workflow_dispatch.inputs.start`: choice with values exactly `auto`, `canvas`, `script`, `refs`, `pictures`, `book`.
- `on.workflow_dispatch.inputs.force`: boolean.
- `on.issues`: issue event trigger.
- `concurrency.group`: `vdlc-<film>`.
- `permissions.contents`: `write`.
- `permissions.pull-requests`: `write`.
- Environment references: `OLLAMA_API_KEY` ← `${{ secrets.OLLAMA_API_KEY }}`, `GEMINI_API_KEY` ← `${{ secrets.GEMINI_API_KEY }}`, `VDLC_TEXT_MODEL` ← `${{ vars.VDLC_TEXT_MODEL }}`, `VDLC_VISION_MODEL` ← `${{ vars.VDLC_VISION_MODEL }}`, `VDLC_IMAGE_MODEL` ← `${{ vars.VDLC_IMAGE_MODEL }}`, `VDLC_MAX_IMAGES` ← `${{ vars.VDLC_MAX_IMAGES }}`.
- Job display names, exactly: `resolve`, `1 · Canvas from the sketch`, `✋ Review canvas`, `2 · Ollama writes the script`, `✋ Review script`, `3 · Reference sheets`, `✋ Review sheets`, `4 · Scene pictures + consistency check`, `5 · Book PDF`, `6 · ✋ Open the pull request`.
- `needs` on each job after `resolve` points to the preceding job in the display-name order above.
- Review and final jobs whose display name begins with `✋` declare `environment: vdlc-review`.

**`tests/test_workflow.py`**
- New pytest module; no public Python functions, parameters or return types are added or changed.
- The module loads the workflow with `yaml.safe_load` and reads triggers with `data.get("on", data.get(True))`.
- It asserts the workflow structure described in Behaviour criteria 2–10.

## Out of scope
- Changing any existing `vdlc` stage’s behaviour, validation rules, output formats or file layout.
- Changing the sdlc workflows, sdlc repositories or gateways.
- Video, audio, ArcFace or other local ML models, R2/S3 upload, Kling/Veo/Flow, private-repo gates, or `.gitignore` changes.
- New review interfaces or manual editing flows beyond the specified environment gates, branch handoff and pull-request step.
- Editing film content, cards, sketches, scripts, reference sheets, pictures, checks or generated book content.

## Open questions
- The approved design does not name GitHub job IDs for the non-`resolve` jobs. Assumption: the exact display names above are authoritative, and job IDs may be any valid kebab-case identifiers; `tests/test_workflow.py` maps IDs to display names before checking `needs`.
- Manual dispatch defaults and requiredness are not specified. Assumption: `film` is required, `start` defaults to `auto`, and `force` defaults to `false`.
- `start=auto` semantics are not spelled out beyond the intent’s assumption. Assumption: `auto` runs the full sequence with no stage skipped by `start`.
- Issue event types and body parsing are not specified. Assumption: `on.issues` has no `types` filter, and only a non-empty `film: <folder>` line on an issue labelled `vdlc` produces a run.
- The exact GitHub expression for `concurrency.group` with an issue-triggered film is not specified. Assumption: the group evaluates to `vdlc-<film>` from the resolved film, using job-level concurrency if necessary.
- Artifact name and PR-creation action are not specified. Assumption: the upload path is `films/<film>/book/book.pdf`, and any GitHub action or CLI step may open the pull request from `vdlc/<film>` into `main`.
- `force` pass-through is implied but not written out. Assumption: `force: true` appends `--force` to every stage command.
