<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-9@d0d0cc7 -->
## Approach
Two small phases. Phase 1 rewrites only the title/opening above the engine reference and inserts `## The skills`, `## How they connect` and `## From a page to a film`, with a four-row skill table, four one-line skill paragraphs using the required lead-ins, one Mermaid diagram, and a page-to-film walk; it also extends `tests/test_readme.py` to pin those headings and prove the table, lead-ins, Mermaid block and walk. Phase 2 inserts only `## Cartoon` before `## Exit codes and costs`, adds its link check and heading-order entry, and verifies from the approved tag that everything from `## What it does` down is byte-for-byte unchanged after removing that one allowed insertion.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `README.md` has a `## The skills` section: a table of the four skills — `vdlc-github-setup`, `vdlc-github-book`, `vdlc-github-cartoon`, `vdlc-github-show` — and a short paragraph for each saying when to use it, what to say, what it gives back, and what only a person decides. | 1, 2, 3, 8, 9 | Phase 1 |
| A `## How they connect` section holds one diagram of the skills, the workflows, the engines and the studio and what passes between them, drawn with the archify skill where the session has it, else as Mermaid that GitHub shows by itself. | 1, 4, 5, 8 | Phase 1 |
| `## From a page to a film` follows those two, and the three headings appear in that order above the engine's reference. | 1, 6, 8 | Phase 1 |
| The engine's own reference is unchanged word for word from `## What it does` downward, with a new `## Cartoon` section before `## Exit codes and costs`. | 7, 8 | Phase 2 |
| `tests/test_readme.py` still passes, with a check that every skill is named. | 8, 9 | Phase 1 for the skill-name check; Phase 2 for the final heading list |
| The existing tests still pass. | 8 | Phase 1 and Phase 2; whole suite at final verification |

## Phase 1: Newcomer sections and checks
<!-- phase: 1 -->
<!-- targets: README.md, tests/test_readme.py -->
<!-- frozen: vdlc/**, vdlc_cartoon/**, docs/**, templates/**, .github/workflows/vdlc-github-book.yml -->

**Goal:** A newcomer sees the four `vdlc-github` skills, one Mermaid connection diagram and a page-to-film walk before the unchanged engine reference.

**Changes:**
- `README.md`: replace the current title and opening paragraph before `## What it does` with newcomer-facing text that names the `vdlc-github` plugin and its four skills, says this repository holds the `vdlc` and `vdlc_cartoon` engines, and says studios hold films, cards and books. Do not add archify or any diagram tooling.
- `README.md`: insert `## The skills` after the opening and before `## What it does`. It must contain:
  - A Markdown table with exactly four data rows containing `vdlc-github-setup`, `vdlc-github-book`, `vdlc-github-cartoon` and `vdlc-github-show`; no other row may contain a `vdlc-github-` skill name.
  - Four one-line paragraphs, each starting with `**<skill>** — ` and containing the exact lead-ins `When to use:`, `What to say:`, `What it gives back:` and `What only a person decides:`.
  - Facts to use, not to contradict: setup makes a studio ready for books, cartoons, shows or all, and only the person enters secrets; book turns storyboard photos into a picture-book PDF in a pull request; cartoon turns a finished book with a drawing for every panel into a film and records nothing before the person reads the added lines and says `/film`; show turns a news story of the day into a stand-up episode by itself every day, never uses a book or cartoon, none uses a show, lives in `shows/<show>/` in the studio, and uses `ly2xxx/.vdlc-shows` as its engine.
- `README.md`: insert `## How they connect` immediately after `## The skills`. It must contain exactly one fenced block opened by ```mermaid. Use this diagram shape or an equivalent that names the same things:
  ```mermaid
  flowchart LR
    setup[vdlc-github-setup] --> studio[studio]
    studio --> bookwf[vdlc-github-book.yml]
    book[vdlc-github-book] --> bookwf
    bookwf --> vdlc[vdlc]
    vdlc --> bookpr[picture book PDF pull request]
    bookpr -->|finished book| cartoon[vdlc-github-cartoon]
    cartoon --> cartoonwf[vdlc-github-cartoon.yml]
    cartoonwf --> vdlccartoon[vdlc_cartoon]
    vdlccartoon --> filmpr[cartoon pull request in studio]
    show[vdlc-github-show] --> showwf[show workflow in studio]
    showwf --> shows[vdlc-shows]
    shows --> showpr[episode pull request in studio]
    shows -.->|voices and film code| vdlccartoon
  ```
  The diagram must name all four skills, `vdlc-github-book.yml`, `vdlc-github-cartoon.yml`, `vdlc` and `studio`, and contain at least one `-->`.
- `README.md`: insert `## From a page to a film` immediately after `## How they connect` and before `## What it does`. Write a numbered walk that names all four skills: setup prepares the studio and the person adds secrets; book turns storyboard photos into a picture-book PDF pull request; the person reviews and merges the book; cartoon takes the finished book, proposes added lines, waits for the person to read them and reply `/film`, then records voices and makes the video; show is the separate daily news-episode path that never uses a book or cartoon.
- `README.md`: leave `## What it does` and every byte below it unchanged in this phase.
- `tests/test_readme.py`: in `test_h2_headings_in_order()`, extend the existing expected H2 heading list in place so its first entries are `The skills`, `How they connect`, `From a page to a film`, `What it does`; keep every other existing expected heading after `What it does` unchanged. Do not add `Cartoon` yet.
- `tests/test_readme.py`: add `def test_skills_section_names_every_skill() -> None:` using `_section("The skills")`, asserting each of the four exact skill names is present.
- `tests/test_readme.py`: add `def test_skills_table_lists_exactly_four_skills() -> None:` using `_section("The skills")`, collecting lines that start with `|` and contain `vdlc-github-`, asserting exactly four such lines, and asserting each of the four exact skill names appears in exactly one of those lines.
- `tests/test_readme.py`: add `def test_skills_paragraphs_have_four_lead_ins() -> None:` using `_section("The skills")`, collecting lines that start with `**vdlc-github-`, asserting exactly four such lines, and for each of the four exact skill names finding its line and asserting it contains `When to use:`, `What to say:`, `What it gives back:` and `What only a person decides:`.
- `tests/test_readme.py`: add `def test_how_they_connect_has_one_mermaid_diagram_naming_everything() -> None:` using `_section("How they connect")`, asserting `section.count("```mermaid") == 1`, taking `section.split("```mermaid", 1)[1].split("```", 1)[0]`, asserting it contains each of the four skills, `vdlc-github-book.yml`, `vdlc-github-cartoon.yml`, `vdlc` and `studio`, and asserting `"-->" in diagram`.
- `tests/test_readme.py`: add `def test_from_page_to_film_names_every_skill() -> None:` using `_section("From a page to a film")`, asserting each of the four exact skill names is present.
- No fixture teardown is needed: these tests read `README.md` only and start no threads, servers, mocks or processes.

**Definition of done:**
- [ ] `tests/test_readme.py`, `test_h2_headings_in_order`: the expected H2 list now begins `The skills`, `How they connect`, `From a page to a film`, `What it does`; remainder unchanged; no `Cartoon` yet. Proves spec behaviour 1 for this phase.
- [ ] `tests/test_readme.py`, `test_skills_section_names_every_skill`: `_section("The skills")` contains `vdlc-github-setup`, `vdlc-github-book`, `vdlc-github-cartoon` and `vdlc-github-show`. Proves spec behaviour 9.
- [ ] `tests/test_readme.py`, `test_skills_table_lists_exactly_four_skills`: exactly four table lines contain a `vdlc-github-` skill, and each of the four exact skills appears in exactly one row. Proves spec behaviour 2.
- [ ] `tests/test_readme.py`, `test_skills_paragraphs_have_four_lead_ins`: exactly four one-line skill paragraphs, each carrying all four required lead-ins. Proves spec behaviour 3.
- [ ] `tests/test_readme.py`, `test_how_they_connect_has_one_mermaid_diagram_naming_everything`: exactly one ```mermaid block; it names all four skills, `vdlc-github-book.yml`, `vdlc-github-cartoon.yml`, `vdlc` and `studio`; it contains `-->`. Proves spec behaviours 4 and 5.
- [ ] `tests/test_readme.py`, `test_from_page_to_film_names_every_skill`: the walk names all four exact skills. Proves spec behaviour 6.
- [ ] Observable check: the reference comparison in Verify shows `## What it does` downward is byte-for-byte unchanged from the approved tag when no `## Cartoon` is present.

**Verify:**
```bash
python -m pytest tests/test_readme.py -v
python - <<'PY'
import subprocess
from pathlib import Path

tag = "sdlc/030-vdlc-cartoon-piece-9-the-readme/approved"
approved = subprocess.check_output(["git", "show", f"{tag}:README.md"], text=True)
current = Path("README.md").read_text(encoding="utf-8")
approved_ref = approved[approved.index("## What it does"):]
current_ref = current[current.index("## What it does"):]
if "## Cartoon" in current_ref:
    start = current_ref.index("## Cartoon")
    end = current_ref.index("## Exit codes and costs")
    assert start < end, "Cartoon must be before Exit codes and costs"
    current_ref = current_ref[:start] + current_ref[end:]
assert current_ref == approved_ref, "engine reference changed outside the allowed Cartoon insertion"
PY
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: The Cartoon section
<!-- phase: 2 -->
<!-- targets: README.md, tests/test_readme.py -->
<!-- frozen: vdlc/**, vdlc_cartoon/**, docs/**, templates/**, .github/workflows/vdlc-github-book.yml -->

**Goal:** `## Cartoon` sits after `## What it does` and before `## Exit codes and costs`, links `docs/vdlc-cartoon.md`, and the engine reference is otherwise byte-for-byte the approved version.

**Changes:**
- `README.md`: insert a short `## Cartoon` section immediately before `## Exit codes and costs`. Its first line must be `## Cartoon`; it must contain a Markdown link to `docs/vdlc-cartoon.md`; and it must say that `vdlc-github-cartoon` turns a finished picture book with a drawing for every panel into a film, proposes added lines in a pull request, waits for the person to read them and reply `/film` before recording voices or making video, and treats video as a download that is never committed. Do not change any other text below `## What it does`.
- `tests/test_readme.py`: in `test_h2_headings_in_order()`, add `Cartoon` to the existing expected H2 list between `What it does` and `Exit codes and costs`; keep all other entries unchanged.
- `tests/test_readme.py`: add `def test_cartoon_section_links_the_cartoon_doc() -> None:` asserting `docs/vdlc-cartoon.md` is in `_section("Cartoon")`.
- No fixture teardown is needed: the test reads `README.md` only.

**Definition of done:**
- [ ] `tests/test_readme.py`, `test_h2_headings_in_order`: the expected list now has `Cartoon` after `What it does` and before `Exit codes and costs`; the first three H2 headings remain `The skills`, `How they connect`, `From a page to a film`, and `What it does` follows them. Proves spec behaviours 1, 7 and 8.
- [ ] `tests/test_readme.py`, `test_cartoon_section_links_the_cartoon_doc`: `_section("Cartoon")` contains `docs/vdlc-cartoon.md`. Proves the link half of spec behaviour 7.
- [ ] Observable check in Verify: from the approved tag, remove the new `## Cartoon` section from the current reference and assert the remainder equals the approved reference from `## What it does` downward.

**Verify:**
```bash
python -m pytest tests/test_readme.py -v
python - <<'PY'
import subprocess
from pathlib import Path

tag = "sdlc/030-vdlc-cartoon-piece-9-the-readme/approved"
approved = subprocess.check_output(["git", "show", f"{tag}:README.md"], text=True)
current = Path("README.md").read_text(encoding="utf-8")
approved_ref = approved[approved.index("## What it does"):]
current_ref = current[current.index("## What it does"):]
start = current_ref.index("## Cartoon")
end = current_ref.index("## Exit codes and costs")
assert start < end, "Cartoon must be before Exit codes and costs"
current_ref = current_ref[:start] + current_ref[end:]
assert current_ref == approved_ref, "engine reference changed outside the allowed Cartoon insertion"
PY
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The existing `test_h2_headings_in_order()` expected list is the main coupling. If it is replaced instead of extended, existing headings are lost. Phase 1 and Phase 2 both run `python -m pytest tests/test_readme.py -v`.
- The Mermaid block may be missing, duplicated or missing a required name. Phase 1’s Mermaid test catches this.
- A skill paragraph may wrap across lines, breaking the one-line lead-in format. Phase 1’s paragraph test catches this.
- An extra `vdlc-github-` skill row may enter the table. Phase 1’s table test catches this.
- Inserting `## Cartoon` in the wrong place or changing reference text around it breaks the engine-reference promise. Phase 2’s heading-order test and the approved-tag comparison catch this.
- Existing README assertions outside the new headings may depend on the old opening. Running `python -m pytest tests/test_readme.py -v` in both phases catches that; the final whole-suite run catches any interaction with other existing tests.

## Open questions
- The exact prose of the skill paragraphs, Mermaid labels and page-to-film walk is not fixed by the intent. Assumption: the builder writes it from the Piece 9 facts and the skills’ own files in `ly2xxx/vdlc-plugin`; the tests pin only the names, lead-ins, links and directed edges, and human review covers tone.
- The body of `test_h2_headings_in_order()` is not shown in Facts. Assumption: it holds an ordered list of H2 headings and can be extended in place; if its structure differs, adapt its assertion to the same ordered headings without changing its other checks.
- The exact new test function name in Facts is absent. Assumption: `test_skills_section_names_every_skill()` is added exactly as named in the spec, plus the additional Phase 1 tests for the table, lead-ins, Mermaid block and walk.
- No archify setup is present. Assumption: the committed diagram is Mermaid text only.
- The reference comparison reads `README.md` from the approved tag `sdlc/030-vdlc-cartoon-piece-9-the-readme/approved`. Assumption: that tag exists in the verification checkout, as the Feature section states.
- There are exactly four skills: `vdlc-github-setup`, `vdlc-github-book`, `vdlc-github-cartoon` and `vdlc-github-show`. Assumption: no other skill is added in this piece.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/030-vdlc-cartoon-piece-9-the-readme/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/030-vdlc-cartoon-piece-9-the-readme`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

