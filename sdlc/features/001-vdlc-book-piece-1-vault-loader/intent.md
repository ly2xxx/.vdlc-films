<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#piece-1@d9ccdc5 -->
# Intent: Vault loader and check (VDLC book, piece 1)

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The film vault is written by hand as Obsidian cards, scene files and a JSON Canvas board, so nothing notices when a scene points at a card that was renamed, a sketch crop never landed, a canvas node points at a missing file, or a blocklisted term slipped into a card's prompt text. Those faults are found today only when a later generation step fails or produces something unusable, which costs model calls and a manual hunt through the vault. There is also no shared code yet to read the vault, lint prompts, report results, or talk to the models, so every later piece would re-invent it. This piece builds that foundation and the first command on top of it, `check`, run for film `001-walter-dad`.

## Outcome
`python -m vdlc check films/<film>` reads a film and its cards and reports in Markdown what is there and what is broken, exiting 0 when clean and 1 when not. A `vdlc/` Python package exists at the repository root holding the reusable loader (`vdlc/vault.py`), prompt linting (`vdlc/lint.py`), reporting (`vdlc/report.py`), configuration (`vdlc/config.py`), the Ollama client (`vdlc/ollama.py`) and the argparse entry point (`vdlc/__main__.py`) that later pieces add their commands to. Film `001-walter-dad` checks clean.

## Done when
- `python -m vdlc check films/001-walter-dad` loads the film's scenes sorted by `order`, its cards by id and its `story.canvas` (or `None`), prints a Markdown report, appends it to `GITHUB_STEP_SUMMARY` when that is set, and exits 0.
- A scene link to a missing card, a missing sketch file, a canvas `file` node pointing at a missing file, and a blocklisted term in any card prompt text each fail the check with a named row and exit 1.
- `[guess:` markers are reported as a count per scene, as a warning rather than a failure.
- Every prompt passes `lint_prompt(text, terms)` first, which raises `BlockedTerm(term)` naming the hit; `vdlc/ollama.py`'s `chat(prompt, images=(), model, as_json=True, post_json=...)` parses JSON replies and retries once on invalid JSON; model names, host and keys come from the environment variables in `vdlc/config.py` with the documented defaults.
- pytest tests in `tests/`, one file per module and using the `vault` fixture (`tmp_path` copies of `films/001-walter-dad` and `cards/`) with no network or keys, cover film 001 checking clean, the broken link, missing file and blocked term failures, and `chat` driven by a fake `post_json`.
- The existing tests still pass.

## Not in scope
- The later pieces and their commands (`canvas`, `script`, `refs`, `pictures`, `book`); only `check` is wired up here, though the subcommand structure is left ready for them.
- Any real model call, reference sheet, picture or book output; the Ollama client is built and tested against an injected fake only.
- Video, audio, local ML models, uploads to R2/S3, Kling/Veo/Flow, private-repo gates, and any change to the sdlc workflows or `sdlc` repositories.
- Editing, reformatting or repairing the vault: `check` reports faults, it does not fix them.

## Open questions
- The design lists the four failures but not warnings: assumed warnings (the `[guess:` counts) never change the exit code, so a film with guesses but no faults still exits 0.
- The design does not say how far `resolve_link("[[dad-v2]]")` searches: assumed cards resolve against the repository's shared `cards/` tree loaded for the film, not just cards mentioned in that film's scenes.
- "Retries once on invalid JSON" is assumed to mean exactly one extra attempt with the same prompt, and a second invalid reply is an error that fails the command rather than returning partial data.
- `check` produces no output file, so `--force` and the "exists" skip rule are assumed not to apply to it in this piece.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-book.md#rules-for-every-piece`
- `docs/vdlc-book.md#facts-the-plan-must-not-guess`
- `docs/vdlc-book.md#piece-1`

