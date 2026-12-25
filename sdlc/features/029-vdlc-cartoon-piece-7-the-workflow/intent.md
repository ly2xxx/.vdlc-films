<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-7@d9a6aa4 -->
# Intent: VDLC Cartoon Piece 7: The Workflow

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The studio's authors and maintainers can run each cartoon step only by assembling the request, review, approval, recording, sound, film and link steps by hand. That makes it easy to start recording or filming before a person has approved the lines, to leave work split across branches or commits, to commit sound and video that belong only in run artifacts, and to lose the reason a run failed. A repeatable GitHub workflow is needed so one approved request drives the cartoon steps and the person can approve, correct or reject it before the media is made.

## Outcome
Once this is done, the cartoon can be driven from GitHub as one request: `vdlc_cartoon` reads a Run-workflow request, an issue's `film:` line or a pull request reply into `do`/`film`/`words`/`number`; strangers, forks and other branches get `nothing`; and failures can be written as `problem` for the workflow. The pull request text shows the replies, the numbered lines and a still of each picture, and one reply can apply several `/line` edits by the numbers the author sees. The reusable workflow runs **Read the request**; lines jobs 1-4 with a person's approval before recording, with `/line` at 2 and `/acting` at 3; film jobs 5-8 at one commit; keeps `films/<film>/cartoon/` on `cartoon/<film>`; keeps sound and video only as artifacts; commits only that folder; and comments what went wrong after a failure. The new request, page and edit behavior belongs in `vdlc_cartoon/`, with the workflow, save action, actionlint allowance and caller template under `.github/` and `templates/`.

## Done when
- `python -m vdlc_cartoon request [--pull FILE]` turns Run-workflow fields, an issue's `film:` line or a reply into `{do, film, words, number}`; strangers, forks and other branches produce `nothing`; `GITHUB_OUTPUT` is written with a random end mark and any failure reason as `problem`.
- `python -m vdlc_cartoon page <film> [--address] [--video] [--run]` prints the pull request's text with the replies, the numbered lines and a still of each picture; `lines.edits(script, reply, terms)` applies several `/line` rows from one reply by the numbers the author sees.
- `.github/workflows/vdlc-github-cartoon.yml` exposes `workflow_call` with `film`, `step`, `note` and the `OLLAMA_API_KEY` secret, runs **Read the request**, lines jobs **1 · Read the book** through **4 · ✋ Open the pull request** (with job 3 planning the acting with the stills, `/line` starting at 2 and `/acting` at 3), film jobs **5 · Record the voices** through **8 · Link the video** at one commit, and comments **Say what went wrong** after a failure; actions are pinned to full commits, the engine is at `job.workflow_sha`, and no `${{ }}` appears inside a script.
- `.github/actions/cartoon-save/action.yml` commits only `films/<film>/cartoon`; `.github/actionlint.yaml` allows the two job fields actionlint doesn't know; `templates/vdlc-cartoon.yml` is the studio caller for Run workflow, the `vdlc-cartoon` label, or `/line`, `/lines`, `/acting`, `/film` on a pull request by an owner, member or collaborator.
- `tests/cartoon/test_request.py`, `tests/cartoon/test_page.py` and `tests/cartoon/test_cartoon_workflow.py` cover the request, page and workflow checks, including jobs, guards, permissions, pinned actions, every script parsing, and nothing committed but the folder.
- The existing tests still pass.

## Not in scope
- Editing `vdlc/`, `vdlc-github-book.yml`, `templates/vdlc-book.yml` or `requirements.txt`; changing Bounce Back and Safe Mode's sound or look.
- Changing the book's words, narration or glosses; added lines remain marked `"added": true` and individually droppable.
- Recording or filming before a person approves the lines and merges.
- Posting a film anywhere; committing sound or video; Chinese voices, YouTube, paid pictures or video, and Gemini.
- Network-dependent tests or live GitHub calls in tests; the workflow shapes are proven with local stand-ins.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-cartoon.md#rules-for-every-piece`
- `docs/vdlc-cartoon.md#facts-the-plan-must-not-guess`
- `docs/vdlc-cartoon.md#done`
- `docs/vdlc-cartoon.md#piece-7`

