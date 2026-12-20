<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-7@1648b7d -->
# Intent: Stepped VDLC picture-book workflow

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The picture-book stages already exist as separate `vdlc` commands, but running them for one film still requires a person to sequence the commands, pause for reviews and keep every stage’s output visible. That makes it easy to skip a gate, review stale outputs, or lose the connection between a stage’s results and the branch later stages use.

## Outcome
A GitHub Actions workflow, `.github/workflows/vdlc-github-book.yml` (“VDLC Picture Book”), runs the picture-book stages for a film as numbered jobs on branch `vdlc/<film>`. Each stage commits and pushes its outputs for the next job and for the job summary, review jobs pause the run where the design specifies, and the final job opens a pull request into `main` and uploads `book.pdf` as an artifact. The workflow starts from manual dispatch inputs (`film`, `start`, `force`) or from an issue labelled `vdlc` whose body contains `film: <folder>`.

## Done when
- The workflow supports manual dispatch with `film`, `start` (`auto`, `canvas`, `script`, `refs`, `pictures`, `book`) and `force`, and issue-triggered runs for issues labelled `vdlc` with body line `film: <folder>`.
- The jobs follow the approved order and dependency chain: `resolve`, canvas, review canvas, script, review script, reference sheets, review sheets, scene pictures plus consistency check, book PDF, and open pull request; every review job uses environment `vdlc-review`.
- Each stage job installs `requirements.txt`, runs its `python -m vdlc <command> films/<film>`, commits `films/<film>/` and `cards/refs/`, and pushes `vdlc/<film>`; `start` skips earlier stage jobs with `if:`, but not the gates after them.
- The workflow declares `concurrency: vdlc-<film>`, uses secrets `OLLAMA_API_KEY` and `GEMINI_API_KEY`, model variables plus `VDLC_MAX_IMAGES`, and permissions `contents: write` and `pull-requests: write`; summaries show picture thumbnails from `raw.githubusercontent.com` on the run branch.
- The last job opens a pull request into `main` and uploads `book.pdf` as an artifact.
- `tests/test_workflow.py` loads the workflow YAML, handles PyYAML’s `on:`/`True` key, and checks job names, `needs` order, environments, triggers, and that every stage calls `python -m vdlc`.
- The existing tests still pass.

## Not in scope
- Changing any existing `vdlc` stage’s behaviour, validation rules, output formats or file layout; this piece sequences the commands already provided.
- Changing the sdlc workflows, sdlc repositories or gateways.
- Video, audio, ArcFace or other local ML models, R2/S3 upload, Kling/Veo/Flow, private-repo gates, or `.gitignore` changes.
- New review interfaces or manual editing flows beyond the specified environment gates, branch handoff and pull-request step.
- Editing film content, cards, sketches, scripts, reference sheets, pictures, checks or generated book content.

## Open questions
- The `start` input includes `auto`, but the approved design does not spell out its exact stage-selection semantics; I assume `auto` runs the full sequence.
- The design names the issue label and body line but not how to handle malformed issue bodies; I assume only issues with a readable `film: <folder>` line start a run.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-book.md#rules-for-every-piece`
- `docs/vdlc-book.md#facts-the-plan-must-not-guess`
- `docs/vdlc-book.md#done`
- `docs/vdlc-book.md#piece-7`

