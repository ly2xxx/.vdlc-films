<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/usage-tracking.md#rules-for-every-piece,docs/usage-tracking.md#facts-the-plan-must-not-guess,docs/usage-tracking.md#piece-1@16f7fd5 -->
# Intent: Usage tracking piece 1: every run reports its repository

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The licensor has no reliable view of how widely the engine is used across repositories, and people who run or copy the templates lack clear notice that a run reports the repository name. Without that notice and report, usage is invisible and the condition of use is easy to miss. This piece makes the report and the notice visible together for the three workflows it covers.

## Outcome
Each workflow run that does something reports exactly the repository name and `vdlc`, including a reply in a pull request, without stopping the run. `LICENSING.md`, the README’s Licence section, and the three templates all tell users the same thing, and tests prove the report’s contents and failure behavior without contacting the real endpoint.

## Done when
- `LICENSING.md` is added with the approved Licensing and Usage tracking text, the README’s Licence section gains the single sentence linking to `LICENSING.md#usage-tracking`, and each template’s opening comment names the usage-tracking notice.
- In `vdlc-github-book.yml`, `vdlc-github-cartoon.yml`, and `vdlc-github-explain.yml`, the approved report step is the first step of the first job, before the checkout; the book step supplies `REPO` in its own `env`, while the cartoon and explain steps rely on their workflow-level `REPO`.
- The report step sends only `repository` and `product` (`vdlc`), names no secret, has no `if`, uses one attempt of at most 10 seconds, and on failure prints a warning while the run exits successfully; success prints `Usage ping sent: repository name <owner/repo>`.
- The three workflows’ ping scripts and URLs are identical, no other step uses `PING_URL`, and a new `tests/test_usage_ping.py` checks the workflows, docs, and templates using a stand-in `curl` first in `PATH` so tests never send a real ping.
- The existing tests still pass.

## Not in scope
Any data beyond the repository name and product, a switch to turn tracking off, retries, counting each workflow separately, changing the endpoint, real network calls in tests, workflows or templates beyond the three named, changes to the README’s headings, and changes to template files outside their opening comment.

## Open questions
Does the word “show” in the approved licensing text require a fourth workflow change here? Assumption: no; piece 1 changes only the three named workflows and templates, while the licensing text keeps the approved wording.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/usage-tracking.md#rules-for-every-piece`
- `docs/usage-tracking.md#facts-the-plan-must-not-guess`
- `docs/usage-tracking.md#piece-1`

