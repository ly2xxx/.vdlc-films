<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-draft.md#rules-for-every-piece,docs/vdlc-draft.md#facts-the-plan-must-not-guess,docs/vdlc-draft.md#done,docs/vdlc-draft.md#piece-2@1184da1 -->
## Summary
Adds a resolved `image_backend` choice to the VDLC book workflow, passes the resolved `gemini`/`sketch` backend to the `refs`, `pictures` and `book` jobs, and makes sketch drafts unmistakable in summaries and pull requests. Rewrites `README.md` as the accurate setup and use reference, and fixes the two piece-1 sketch-draft defects: an unreadable sketch fails one panel instead of crashing, and a book of only kept pictures is reported as `gemini` rather than `mixed`.

## Behaviour
1. Given `.github/workflows/vdlc-github-book.yml`, when `workflow_dispatch` inputs are parsed, then `image_backend` exists as a `choice` input with options `auto`, `gemini`, `sketch` and default `auto`.
2. Given an issue-triggered run, when the issue body has no `image_backend:` line or the first such line has an empty value after trimming, then `resolve` uses `auto`.
3. Given an issue-triggered run, when the issue body contains one or more `image_backend:` lines, then `resolve` uses the first line’s value after trimming.
4. Given `resolve` uses `auto`, when `GEMINI_API_KEY` is set and not empty, then the `backend` output is `gemini` and the GitHub step summary contains exactly `Image backend: Gemini`.
5. Given `resolve` uses `auto`, when `GEMINI_API_KEY` is unset or empty, then the `backend` output is `sketch` and the GitHub step summary contains exactly `Image backend: sketch draft (no GEMINI_API_KEY)`.
6. Given `resolve` uses `gemini`, when `GEMINI_API_KEY` is set and not empty, then the `backend` output is `gemini` and the GitHub step summary contains exactly `Image backend: Gemini`.
7. Given `resolve` uses `gemini`, when `GEMINI_API_KEY` is unset or empty, then `resolve` fails with a non-empty message that names `GEMINI_API_KEY`.
8. Given `resolve` uses `sketch`, when it completes, then the `backend` output is `sketch` and the GitHub step summary contains exactly `Image backend: sketch draft (no GEMINI_API_KEY)`.
9. Given an issue-triggered run, when the first trimmed `image_backend:` value is not `auto`, `gemini`, or `sketch`, then `resolve` fails with a non-empty message.
10. Given the workflow YAML, when `jobs.resolve.outputs` is read, then `backend` equals `${{ steps.resolve.outputs.backend }}`.
11. Given the workflow YAML, when jobs `refs`, `pictures`, and `book` are read, then each job’s `env.VDLC_IMAGE_BACKEND` equals `${{ needs.resolve.outputs.backend }}`.
12. Given the workflow YAML, when job display names, `needs` entries, `environment` values, and `if` expressions are compared with the current pinned workflow expectations, then they are unchanged.
13. Given the final `pull-request` job runs with resolved backend `sketch`, when `gh pr create` is invoked, then the title is exactly `VDLC Picture Book (sketch draft): $FILM`.
14. Given the final `pull-request` job runs with resolved backend `sketch`, when `gh pr create` is invoked, then the body contains the sentence `The pictures are the notebook sketches.`
15. Given the final `pull-request` job runs with resolved backend `gemini`, when `gh pr create` is invoked, then the title remains `VDLC Picture Book: $FILM`.
16. Given sketch backend and a panel whose existing sketch file cannot be read as an image, when that panel is processed, then its checks entry has issue exactly `unreadable sketch for scene <id>` with the panel’s scene id, `passed` false, and `backend` `sketch`, and the run continues to later panels and exits 1.
17. Given checks for every panel have backend `existing`, when `_manifest_backend` is called, then it returns `gemini`.
18. Given checks include backend `existing` and backend `sketch`, when `_manifest_backend` is called, then it returns `mixed`.
19. Given `README.md`, when `##` headings are read, then they are exactly `What it does`, `One-time setup`, `Run it`, `Sketch draft`, `Outputs`, `Exit codes and costs`, `Obsidian vault` in that order.
20. Given README `What it does`, when read, then it lists one line for each stage job display name `1 · Canvas from the sketch`, `2 · Ollama writes the script`, `3 · Reference sheets`, `4 · Scene pictures + consistency check`, and `5 · Book PDF`.
21. Given README `One-time setup`, when read, then it names `OLLAMA_API_KEY` as required, `GEMINI_API_KEY` as optional, the `vdlc-review` environment with required reviewers, the setting `Allow GitHub Actions to create and approve pull requests`, the `vdlc` label, and every workflow `VDLC_*` variable with its default: `VDLC_IMAGE_BACKEND` `auto`, `VDLC_TEXT_MODEL` `deepseek-v4.1-flash:cloud`, `VDLC_VISION_MODEL` `qwen3-vl:235b-cloud`, `VDLC_IMAGE_MODEL` `gemini-nano-banana-2.1`, and `VDLC_MAX_IMAGES` `40`.
22. Given README `Run it`, when read, then it lists workflow inputs `film` (required string), `start` (choice `auto`, `canvas`, `script`, `refs`, `pictures`, `book`; default `auto`), `force` (boolean; default `false`), and `image_backend` (choice `auto`, `gemini`, `sketch`; default `auto`), an issue labelled `vdlc` with a `film:` line and an optional `image_backend:` line, and the local command form `python -m vdlc <command> films/<film>`.
23. Given README `Sketch draft`, when read, then it states that without `GEMINI_API_KEY` the `auto` backend resolves to a sketch draft, that sketch runs in `refs`, `pictures`, and `book` make no Gemini or Ollama calls, that sketch work does not count toward `VDLC_MAX_IMAGES`, and that summary and pull-request output identify the draft.
24. Given README `Outputs`, when read, then it lists as committed outputs `films/<film>/book/script.json`, `films/<film>/book/checks.json`, `films/<film>/book/pictures/<panel>.jpg`, `films/<film>/book/book.json`, `films/<film>/book/book.pdf`, and `cards/refs/*.jpg`.
25. Given README `Outputs`, when read, then it states that `*.png`, `*.mp4`, `*.mov`, and `*.wav` are not committed.
26. Given `README.md`, when searched, then the sentence `No video, audio or full-size images go in git` is absent.
27. Given README `Exit codes and costs`, when read, then it documents exit code 0 for success, 1 for a completed run with failed checks or pictures, 2 for input/config errors, and explains that `VDLC_MAX_IMAGES` limits Gemini image generations.
28. Given README `Obsidian vault`, when read, then it says to open the repo folder as a vault and names `cards/` and `films/`.
29. Given the repository test suite, when run without network access, real secrets, or manual steps, then all existing and added tests pass.

## Interfaces
- `.github/workflows/vdlc-github-book.yml`
  - Add `on.workflow_dispatch.inputs.image_backend` with `type: choice`, `options: [auto, gemini, sketch]`, `default: auto`; existing dispatch inputs are unchanged.
  - Add `jobs.resolve.outputs.backend` = `${{ steps.resolve.outputs.backend }}`; step `id: resolve` writes `backend=<gemini|sketch>` to `$GITHUB_OUTPUT` alongside the existing `film`, `start` and `force`.
  - Add job-level env to job ids `refs`, `pictures`, `book`: `VDLC_IMAGE_BACKEND: ${{ needs.resolve.outputs.backend }}`.
  - Final job id `pull-request`: `gh pr create` title is `VDLC Picture Book (sketch draft): $FILM` when `needs.resolve.outputs.backend == 'sketch'`, otherwise the existing `VDLC Picture Book: $FILM`; the sketch body includes the assumed sketch sentence.

- `vdlc/pictures.py`
  - Existing signature remains unchanged:
    ```python
    def _pictures_sketch(
        film: Film, cfg: Config, panels: list[tuple[str, dict]], force: bool, panel: str | None
    ) -> tuple[Report, bool]
    ```
  - Semantics: an unreadable sketch file records `_failed_sketch_entry(scene_id)` for that panel, marks the panel failed with issue `unreadable sketch for scene <id>`, `passed` false, `backend` `sketch`, and processing continues.

- `vdlc/book.py`
  - Existing signature remains unchanged:
    ```python
    def _manifest_backend(script: dict[str, Any], checks: dict[str, Any]) -> str
    ```
  - Return values remain `gemini`, `sketch`, or `mixed`; a check backend of `existing` counts as `gemini`.

- `README.md`
  - Required `##` headings in order: `What it does`, `One-time setup`, `Run it`, `Sketch draft`, `Outputs`, `Exit codes and costs`, `Obsidian vault`.

- Test coverage files (no public API):
  - `tests/test_workflow.py`: new input/options, `resolve` output `backend`, the three job env entries, and sketch PR title.
  - `tests/test_readme.py`: new file for README heading order and workflow secret/`VDLC_*` name coverage.
  - `tests/test_pictures.py`: non-image `.jpg` sketch case.
  - `tests/test_book.py`: all-`existing` and `existing` + `sketch` manifest backend cases.

## Out of scope
- Claude-drawn SVG pictures, an `ANTHROPIC_API_KEY`, video, moving the workflow into a reusable workflow, or any call to an sdlc repository.
- Changing workflow job names, `needs`, gates or conditions.
- Redesigning the sketch backend beyond the two named piece-1 fixes, or changing the `canvas` and `script` stages.
- Changing card files or scene files in sketch mode.
- Adding any image backend other than `gemini` and `sketch`.

## Open questions
- Multiple `image_backend:` lines: assumed the first wins; values are trimmed; absent or empty values mean `auto`; invalid values are bad input.
- The exact sketch PR body wording is not specified; assumed the literal sentence `The pictures are the notebook sketches.` is used while preserving the existing `gh pr create` command structure.
- The exact workflow failure text for an invalid `image_backend` value is not specified; assumed a non-empty resolve failure message is sufficient.
- README’s “every `VDLC_*` variable” is interpreted to include the new job-level `VDLC_IMAGE_BACKEND` with default `auto`, in addition to the variables already in the workflow `env`.
- The approved summary string is assumed to be used for every resolved `sketch` backend, including an explicit `sketch` request when a key is present, because no alternative string is specified.
