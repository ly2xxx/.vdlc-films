<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-7@99fc172 -->
# Intent: VDLC explain piece 7 — the workflow

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Maintainers who want an explain guide and its films have to run the explain stages by hand from a local checkout, remember which stage comes next, and guard the code-reading and key-holding steps themselves. That costs them time and makes the guide hard to start from GitHub, revise from review comments, or trust when a map is missing, a quote has gone stale, or a failure changes the repository. The result is that the explain feature exists but is not usable as a safe, repeatable GitHub workflow.

## Outcome
An owner can start, revise and film an explain guide from GitHub: a workflow dispatch or an issue labelled `vdlc-explain` begins the run, optional focus and audience are carried through, authorized replies on `explain/guide` drive later steps, and the completed films are published only as temporary artifacts with guidance for keeping them. The run separates reading and key access from writing, always maps against the newest default-branch commit, stops instead of guessing when the map or a quote is unusable, and reports a failure as a single comment naming the stage and reason. The request-handling entry point is `vdlc_explain/request.py`, and `templates/vdlc-explain.yml` is the caller for any repository; anything recorded stays on `explain/guide` for the owner's approval, and existing files are not touched.

## Done when
- `.github/workflows/vdlc-github-explain.yml` exists and runs the explain stages named at the top of `docs/vdlc-explain.md`; `templates/vdlc-explain.yml` is the caller for any repository; no existing `vdlc/`, `vdlc_cartoon/`, workflow, template, requirement or show step changes; a run starts from Run workflow or an issue labelled `vdlc-explain` (an empty issue is enough), accepts optional `focus:` and `for:` (`everyone`, `developer`, `both`), and assumes no particular default branch name.
- `python -m vdlc_explain request [--pull FILE]` reads the event and writes the outputs `do` (`start`, `map`, `line`, `lines`, `film` or `nothing`), `words`, `focus`, `for` and `number`; on a failure, `__main__.py` writes the output `problem`.
- Replies `/map note`, `/line`, `/lines note` and `/film` are accepted only on `explain/guide` and only from an owner, member or collaborator; `/map` also writes the lines again.
- The job that reads code and holds the key cannot write to the repository; private repositories are refused unless the caller says `private-ok: true`; secrets are skipped and key-like values hidden; the map is always made from, and checked against, the newest commit of the default branch; `/film` runs `check` first and stops when a quote is gone from the branch's code; a `docs/explain/` without `map.json` stops and says so.
- Films are artifacts for 90 days or the repository's shorter limit; the final comment says to attach a film to a comment where GitHub plays it; a failure leaves one comment with the stage and reason and changes nothing else.
- The existing tests still pass.

## Not in scope
- Changing existing `vdlc/`, `vdlc_cartoon/`, their workflows, templates, requirements, the shows, or the setup's existing book, cartoon and show steps.
- Writing or changing the explain scan, map, page, lines, sound or film stages; this piece exposes them through the workflow and request handling.
- Other languages, a 20-second teaser, several guides in one repository, or watching for changes by itself.
- Committing or automatically posting films, or adding a new guide format.

## Open questions
- The design names `request.py` without a folder; assumed `vdlc_explain/request.py`, because the command is `python -m vdlc_explain request`.
- The design says “the stages at the top of this page” without repeating them; assumed the workflow calls the existing explain stages in the order listed in `docs/vdlc-explain.md`.
- The design says “the final comment” without naming the thread; assumed it is posted to the issue or pull request that started the run.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-explain.md#rules-for-every-piece`
- `docs/vdlc-explain.md#facts-the-plan-must-not-guess`
- `docs/vdlc-explain.md#done`
- `docs/vdlc-explain.md#piece-7`

