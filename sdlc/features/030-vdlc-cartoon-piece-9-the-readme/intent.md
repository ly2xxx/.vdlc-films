<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-9@1774cd0 -->
# Intent: A README for every skill

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Someone who has never seen this project meets it through `README.md`, and today that file explains only the picture-book engine. The four skills of the `vdlc-github` plugin — setup, book, cartoon and show — are never named or described, and nothing shows how the skills, the workflows, the engines and the studio hand work to each other. A newcomer cannot tell which skill to reach for, what to say to it, or that a finished book can become a cartoon at all, so they guess, ask, or run the wrong thing.

## Outcome
`README.md` explains every skill of the `vdlc-github` plugin and how they connect, for a reader who has never seen the project: what you get and which skill makes it, one diagram of the connections, and a walk from a page to a film. The engine's own reference stays word for word below that, with a new `## Cartoon` section before the exit codes and costs, and the test that guards the README keeps passing while also checking that every skill is named.

## Done when
- `README.md` has a `## The skills` section: a table of the four skills — `vdlc-github-setup`, `vdlc-github-book`, `vdlc-github-cartoon`, `vdlc-github-show` — and a short paragraph for each saying when to use it, what to say, what it gives back, and what only a person decides.
- A `## How they connect` section holds one diagram of the skills, the workflows, the engines and the studio and what passes between them, drawn with the archify skill where the session has it, else as Mermaid that GitHub shows by itself.
- `## From a page to a film` follows those two, and the three headings appear in that order above the engine's reference.
- The engine's own reference is unchanged word for word from `## What it does` downward, with a new `## Cartoon` section before `## Exit codes and costs`.
- `tests/test_readme.py` still passes, with a check that every skill is named.
- The existing tests still pass.

## Not in scope
- Changing any skill, workflow, template, engine behaviour or documentation other than `README.md`; nothing in `vdlc/`, `vdlc-github-book.yml`, `templates/vdlc-book.yml` or `requirements.txt` is edited.
- Rewriting or trimming the engine reference below `## What it does`, beyond inserting the one `## Cartoon` section.
- Copying `docs/vdlc-cartoon.md`, `docs/vdlc-book.md` or the other `docs/` pages into the README.
- Screenshots, recorded demos, translations, or a second README for the content repositories.

## Open questions
- `tests/test_readme.py` today pins the exact list of `##` headings, so the new sections cannot sit above the reference without it — assumption: its expected heading list is extended with the three new headings in their order and a check that every skill is named, and its other checks stay as they are.
- "Every skill" names four skills — assumption: exactly `vdlc-github-setup`, `vdlc-github-book`, `vdlc-github-cartoon`, `vdlc-github-show`, with no others.
- The diagram's tool depends on the session — assumption: this repository has no archify setup, so the diagram is committed as Mermaid text.
- How much the `## Cartoon` section says — assumption: what the cartoon workflow does and gives back, pointing at `docs/vdlc-cartoon.md` for the rest, rather than repeating that page.
- Where the new sections meet the current opening — assumption: the title and its opening paragraph stay first, the three new sections follow them, and the reference begins after them at `## What it does`.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-cartoon.md#rules-for-every-piece`
- `docs/vdlc-cartoon.md#facts-the-plan-must-not-guess`
- `docs/vdlc-cartoon.md#done`
- `docs/vdlc-cartoon.md#piece-9`

