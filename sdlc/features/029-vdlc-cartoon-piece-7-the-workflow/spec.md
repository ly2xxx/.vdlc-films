<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-7@b21602d -->
## Summary
Adds request/page/edit handling in `vdlc_cartoon/` and a reusable GitHub workflow, save action, actionlint allowance and caller template. Authors and maintainers can drive lines and film from one approved request, while strangers, forks and other branches get `nothing`, and only `films/<film>/cartoon` is committed.

## Behaviour
1. Given Run-workflow fields `FIELD_FILM=002-field-snail`, `FIELD_STEP=lines` and `FIELD_NOTE=make it shorter`, when `python -m vdlc_cartoon request` reads them, then the result has `do=lines`, `film=002-field-snail`, `words=make it shorter` and `number=None`.
2. Given an issue body containing `film: 002-field-snail`, when the request is read, then the result has `do=lines` and `film=002-field-snail`.
3. Given a pull-request reply `/line 3 new words`, when `read_reply` reads it, then the result has `do=line`, `number=3` and `words=new words`.
4. Given a pull-request reply containing only `/lines`, `/acting` or `/film`, when it is read, then `do` is respectively `lines`, `acting` or `film`.
5. Given a request event from a stranger, a pull request from a fork, or a branch other than the accepted repository branch, when the request is read, then `do=nothing`.
6. Given an empty event, missing Run-workflow fields, an issue without a `film:` line, or an empty reply, when the request is read, then `do=nothing` and no exception escapes.
7. Given `GITHUB_OUTPUT` points to a temporary file, when `output(values)` writes values, then the file uses a random end mark that does not occur in any value and the values can be parsed back.
8. Given request processing raises a failure, when the request command finishes, then `GITHUB_OUTPUT` contains `problem` with the failure reason and the command exits nonzero.
9. Given a film with known replies, `script.md` and still files, when `python -m vdlc_cartoon page <film>` prints, then stdout contains those replies, the numbered lines as the author sees them, and a still reference for each picture.
10. Given a film with no replies or no stills, when `page` runs, then it still prints the numbered lines and exits successfully.
11. Given `--address`, `--video` or `--run` is supplied to `page`, when it runs, then the flag is accepted and the required content from criterion 9 remains present.
12. Given one reply contains several `/line` rows, when `lines.edits(script, reply, terms)` runs, then every row is applied using the visible `script.md` numbering.
13. Given an empty reply or a reply with no `/line` rows, when `lines.edits` runs, then the script is returned unchanged.
14. Given a `/line` replacement contains a blocked term from `vdlc.lint`, when `lines.edits` runs, then it raises `LinesError` and makes no change.
15. Given `.github/workflows/vdlc-github-cartoon.yml` is parsed, when its interface is inspected, then it exposes `workflow_call` inputs `film`, `step`, `note` and secret `OLLAMA_API_KEY`, with job names **Read the request**, **1 · Read the book**, **2 · Write the lines**, **3 · Plan the acting**, **4 · ✋ Open the pull request**, **5 · Record the voices**, **6 · Mix the sound**, **7 · Film**, **8 · Link the video**, and **Say what went wrong**.
16. Given a `lines` request, when the workflow runs, then Read the request and jobs 1-4 are the lines path, `/line` is handled at job 2, `/acting` is handled at job 3 with stills available, and jobs 5-8 do not run.
17. Given an authorized `/film` request, when the workflow runs, then jobs 5-8 run in order at one commit, use `job.workflow_sha` for the engine, and write under `films/<film>/cartoon` on `cartoon/<film>`.
18. Given film jobs produce sound or video, when they complete, then sound and video are uploaded as run artifacts and are not committed.
19. Given the cartoon-save action is used, when it commits, then the only committed path is `films/<film>/cartoon`.
20. Given any workflow job fails, when the workflow reaches failure handling, then **Say what went wrong** comments the failure reason on the pull request.
21. Given the workflow YAML, when inspected, then every action `uses:` is pinned to a full commit SHA, the engine ref is `job.workflow_sha`, and no `${{ }}` appears inside any `run` script.
22. Given `.github/actionlint.yaml`, when actionlint runs on the workflow, then the two job fields actionlint does not know are allowed and the workflow lint passes.
23. Given `templates/vdlc-cartoon.yml`, when parsed, then it triggers on Run workflow, the issue label `vdlc-cartoon`, and pull-request replies `/line`, `/lines`, `/acting`, `/film` only for an owner, member or collaborator, and calls the reusable workflow with `film`, `step`, `note` and the inherited `OLLAMA_API_KEY`.
24. Given `tests/cartoon/test_request.py`, `tests/cartoon/test_page.py` and `tests/cartoon/test_cartoon_workflow.py`, when run without network, secrets or manual steps, then they cover request/page/workflow jobs, guards, permissions, pinned actions, every run script parses, and nothing is committed but the folder.
25. Given the existing test suite, when run, then it still passes.

## Interfaces
### `vdlc_cartoon/request.py`
```python
FIELD_FILM: str
FIELD_STEP: str
FIELD_NOTE: str

def read_request(event: dict[str, Any], fields: dict[str, str], pull: str | None) -> dict[str, Any]
def read_reply(text: str) -> dict[str, Any]
def output(values: dict[str, Any]) -> None
```
`read_request` and `read_reply` return a dict with keys `do`, `film`, `words`, `number`. `do` is one of `lines`, `line`, `acting`, `film`, `nothing`; `number` is `int | None`. A failure reason is written by the request command as `problem` in `GITHUB_OUTPUT`.

### `vdlc_cartoon/page.py`
CLI only: `python -m vdlc_cartoon page <film> [--address] [--video] [--run]`. The approved design does not name a Python callable for this module; see Open questions.

### `vdlc_cartoon/__main__.py`
```python
def build_parser() -> argparse.ArgumentParser
def main(argv: list[str] | None = None) -> int
```
Adds the `request [--pull FILE]` and `page <film> [--address] [--video] [--run]` subcommands. Exit codes remain 0/1/2.

### `vdlc_cartoon/lines.py`
```python
def edits(script: dict[str, Any], reply: str, terms: list[str] | tuple[str, ...]) -> dict[str, Any]
```
Applies several `/line` rows from one reply by the numbers the author sees, and returns the updated script dict.

### `.github/workflows/vdlc-github-cartoon.yml`
Reusable workflow with `workflow_call` inputs `film`, `step`, `note` and secret `OLLAMA_API_KEY`. Jobs are named exactly: **Read the request**, **1 · Read the book**, **2 · Write the lines**, **3 · Plan the acting**, **4 · ✋ Open the pull request**, **5 · Record the voices**, **6 · Mix the sound**, **7 · Film**, **8 · Link the video**, **Say what went wrong**.

### `.github/actions/cartoon-save/action.yml`
Commits only `films/<film>/cartoon`. Exact input names are not specified by the approved design; see Open questions.

### `.github/actionlint.yaml`
Allows the two job fields actionlint does not know. The field names are not specified by the approved design; see Open questions.

### `templates/vdlc-cartoon.yml`
Studio caller for Run workflow, the `vdlc-cartoon` issue label, and pull-request replies `/line`, `/lines`, `/acting`, `/film` by an owner, member or collaborator.

### Tests
Add `tests/cartoon/test_request.py`, `tests/cartoon/test_page.py` and `tests/cartoon/test_cartoon_workflow.py`.

## Out of scope
- Editing `vdlc/`, `vdlc-github-book.yml`, `templates/vdlc-book.yml` or `requirements.txt`.
- Changing Bounce Back and Safe Mode's sound or look.
- Changing the book's words, narration or glosses; added lines remain marked `"added": true` and individually droppable.
- Recording or filming before a person approves the lines and merges.
- Posting a film anywhere; committing sound or video.
- Chinese voices, YouTube, paid pictures or video, and Gemini.
- Network-dependent tests or live GitHub calls in tests; workflow shapes are proven with local stand-ins.

## Open questions
- The approved design names only the `page` command, not a Python callable in `vdlc_cartoon/page.py`. Assumption: tests drive the CLI `python -m vdlc_cartoon page ...`; no additional public Python name is required.
- The meanings of `page --address`, `--video` and `--run` are not specified. Assumption: they are accepted and may add optional output, but they never remove the required replies, numbered lines or stills.
- The accepted repository branch is not named. Assumption: non-pull-request requests must come from the repository default branch, and pull-request replies are accepted only in the pull-request context guarded by the caller template.
- `cartoon-save` input names are not specified. Assumption: the action may choose and document its own input names, but its only commit path is `films/<film>/cartoon`.
- The two actionlint job fields are not named. Assumption: `.github/actionlint.yaml` allows exactly the nonstandard job fields used by this workflow.
