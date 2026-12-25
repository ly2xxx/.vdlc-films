<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-2@953aa78 -->
# Intent: VDLC explain piece 2 — the map

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
People meeting a repository cannot quickly see what it is for, which parts matter, how work travels through it, and where to start; reading every tracked file is impractical when real repositories have hundreds of files and millions of characters. Guesses presented as explanation cost review time and can mislead the owner and later readers. The owner needs a sourced map they can approve before any guide is built.

## Outcome
The explain package gains a map step that turns an approved outline and a few selected files into `docs/explain/map.json`, without changing any existing file. The map records the repository and commit, focus, kind, purpose and who it is for, the traveller’s name and look, 3 to 8 parts (an `outside` part only named and never explained), links, a 2-to-6-part journey or an empty journey for a collection, up to three decisions, a start section whose fields may be missing, and up to eight plain-language words. Every claim carries a file path and an exact quote, code adds the line and support, a second model call judges whether the quote supports the claim, unsupported claims are left out and listed, and unclear claims stay marked for the owner. The map fails rather than inventing when there is no purpose, fewer than three supported parts, or nothing to show; `check` can later report quotes that are gone from today’s code without a key. It follows the approved rules for every piece: repository code is never run or imported, repository text is data rather than instructions, private repositories need explicit permission, secret-like text is masked, and the owner approves before anything is merged.

## Done when
- `python -m vdlc_explain map` accepts `--note`, makes the three calls (choose files from the outline, compose the map, judge each claim with 15 lines around its quote), writes `docs/explain/map.json` with the required fields and limits, and retries a broken rule once with the reasons.
- Every claim has `evidence` of a path and an exact quote of at least 12 characters; code adds `line` and `support`; claim names cover purpose, traveller, parts, links, decisions, start and words; `no` claims are absent and listed in `left_out`; `unclear` claims remain marked for the owner.
- The map is refused when there is no purpose, fewer than three supported parts, or nothing to show (no journey and no folders); outside parts are named but not explained.
- `python -m vdlc_explain check` needs no key and reports which stored quotes are gone from today’s tracked code, so an old guide can show it is old.
- Tests demonstrate a made-up quote, a wrong path, a claim answered `no`, a repository that tells the model to ignore its rules, and a map edited by hand; they need no network, keys, voice model or browser.
- The existing tests still pass.

## Not in scope
- Changing `vdlc/`, `vdlc_cartoon/`, their workflows, templates, requirements or the shows; explain may import them, never the reverse.
- Running, installing or importing the repository being explained; only its tracked files are read.
- Producing the final guide, rendering SVG, Markdown or scripts, voices, sound, video, or publication; piece 2 stops at the checked map and the stale-quote check.
- Other languages, a 20-second teaser, several guides in one repository, or watching for changes by itself.
- Accepting a claim without exact file evidence, softening a failed claim into a guess, or letting repository text act as instructions.

## Open questions
- `--note` is named but its meaning is not defined; assumed it records an owner note for the run and never bypasses evidence checks or approval.
- “A broken rule gets one retry” does not say whether one call or all calls are retried; assumed one retry for the call that broke a rule, with the failures passed as reasons.
- `check` is told to report missing quotes; assumed it compares stored evidence with today’s tracked files and does not call a model or rewrite the map.
- A hand-edited map is tested but the expected handling is not stated; assumed hand edits are validated and reported as stale or invalid rather than silently accepted.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-explain.md#rules-for-every-piece`
- `docs/vdlc-explain.md#facts-the-plan-must-not-guess`
- `docs/vdlc-explain.md#done`
- `docs/vdlc-explain.md#piece-2`

