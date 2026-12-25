<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-9@18e122e -->
## Summary
`README.md` gains a newcomer-facing explanation of all four `vdlc-github` skills, one Mermaid diagram of how the skills, workflows, engines and studio connect, and a page-to-film walk above the engine reference. A `## Cartoon` section is inserted before the exit codes and costs, while the engine reference from `## What it does` onward otherwise stays unchanged, and `tests/test_readme.py` is extended so the new heading order and every skill name are checked.

## Behaviour
1. Given `README.md`, when its `##` headings are read in document order, then the first three H2 headings are `The skills`, `How they connect`, `From a page to a film`, and the next H2 heading is `What it does`.
2. Given the `## The skills` section, when its table is parsed, then it contains exactly four skill rows naming `vdlc-github-setup`, `vdlc-github-book`, `vdlc-github-cartoon` and `vdlc-github-show`, with no other skill row.
3. Given the `## The skills` section, when each of the four skills' paragraphs is inspected, then that paragraph contains the four lead-ins `When to use`, `What to say`, `What it gives back` and `What only a person decides`.
4. Given the `## How they connect` section, when the section is parsed, then it contains exactly one fenced code block whose info string is `mermaid`.
5. Given that Mermaid block, when its text is read, then it names all four skills, `vdlc-github-book.yml`, `vdlc-github-cartoon.yml`, `vdlc` and `studio`, and contains at least one directed edge written as `-->`.
6. Given the `## From a page to a film` section, when it is read, then it contains a walk from a page to a film and names all four skills.
7. Given `README.md`, when the position of `## Cartoon` is checked, then it is after `## What it does` and before `## Exit codes and costs`, and the section contains a link to `docs/vdlc-cartoon.md`.
8. Given `tests/test_readme.py`, when the suite runs, then every pre-existing test function listed in Facts passes, and `test_h2_headings_in_order()` expects `The skills`, `How they connect`, `From a page to a film` before `What it does`, and `Cartoon` before `Exit codes and costs`.
9. Given `tests/test_readme.py`, when `test_skills_section_names_every_skill()` runs, then it passes only if the `## The skills` section contains all four exact skill names `vdlc-github-setup`, `vdlc-github-book`, `vdlc-github-cartoon` and `vdlc-github-show`.

## Interfaces
### `README.md`
No function or type signatures change. The following H2 sections are added or changed in `README.md`:

- `## The skills`: a four-row table naming `vdlc-github-setup`, `vdlc-github-book`, `vdlc-github-cartoon` and `vdlc-github-show`, followed by one short paragraph per skill using the lead-ins `When to use`, `What to say`, `What it gives back` and `What only a person decides`.
- `## How they connect`: exactly one fenced `mermaid` code block naming all four skills, `vdlc-github-book.yml`, `vdlc-github-cartoon.yml`, `vdlc` and `studio`, with directed edges.
- `## From a page to a film`: a walk from a page to a film naming all four skills.
- `## Cartoon`: inserted after `## What it does` and before `## Exit codes and costs`, linking to `docs/vdlc-cartoon.md`.

### `tests/test_readme.py`
- `def test_h2_headings_in_order()` — existing signature; its expected H2 heading list gains `The skills`, `How they connect`, `From a page to a film` before `What it does`, and `Cartoon` before `Exit codes and costs`.
- `def test_skills_section_names_every_skill() -> None` — new test function in `tests/test_readme.py`; no parameters; returns `None`; fails if any of `vdlc-github-setup`, `vdlc-github-book`, `vdlc-github-cartoon` or `vdlc-github-show` is absent from the `## The skills` section.
- `def _section(heading: str) -> str` — existing helper signature is unchanged.

## Out of scope
- Changing any skill, workflow, template, engine behaviour, or documentation other than `README.md`.
- Editing `vdlc/`, `vdlc-github-book.yml`, `templates/vdlc-book.yml` or `requirements.txt`.
- Rewriting or trimming the engine reference below `## What it does`, beyond inserting the one `## Cartoon` section before `## Exit codes and costs`.
- Copying `docs/vdlc-cartoon.md`, `docs/vdlc-book.md` or any other `docs/` page into the README.
- Screenshots, recorded demos, translations, or a second README for content repositories.
- Adding an archify setup or any diagram tooling; the committed diagram is Mermaid text.

## Open questions
- The new test function name is not shown in Facts; assumption: `test_skills_section_names_every_skill()` is added to `tests/test_readme.py`.
- No pre-change copy of `README.md` is checked in for a byte-for-byte comparison of the engine reference; assumption: the existing `tests/test_readme.py` checks plus review of the diff guard the “unchanged word for word” requirement, with only the `## Cartoon` insertion allowed below `## What it does`.
- The exact prose of the skill paragraphs, the Mermaid diagram and the page-to-film walk is not fixed by the intent; assumption: the required names, lead-ins and directed Mermaid edges above are sufficient for the automated checks, and the prose is reviewed for the rest.
