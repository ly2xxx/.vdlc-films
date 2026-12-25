<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-9@4734648 -->
## Approach
Insert the three newcomer sections and the `## Cartoon` section into `README.md` without touching the engine reference, then extend `tests/test_readme.py` with the heading-order change and focused structural checks, all in one reviewable documentation phase.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `README.md` has a `## The skills` section: a four-skill table and a paragraph per skill covering when to use, what to say, what it gives back, and what only a person decides. | 2, 3 | 1 |
| `## How they connect` holds one diagram of the skills, workflows, engines and studio and what passes between them, as Mermaid. | 4, 5 | 1 |
| `## From a page to a film` follows those two, and the three headings appear in that order above the engine reference. | 1, 6 | 1 |
| The engine reference from `## What it does` downward is unchanged word for word, with a new `## Cartoon` before `## Exit codes and costs`. | 7 | 1 |
| `tests/test_readme.py` still passes, with a check that every skill is named. | 8, 9 | 1 |
| The existing tests still pass. | 8 | 1 |

## Phase 1: README explains every skill

<!-- phase: 1 -->
<!-- targets: README.md, tests/test_readme.py -->
<!-- frozen: vdlc/**, vdlc_cartoon/**, docs/**, templates/**, .github/**, requirements.txt, requirements-cartoon.txt, sdlc/**, tests/cartoon/**, tests/conftest.py, tests/test_animatic.py, tests/test_answers.py, tests/test_book.py, tests/test_canvas.py, tests/test_config.py, tests/test_gemini.py, tests/test_kit.py, tests/test_layout.py, tests/test_lint.py, tests/test_main.py, tests/test_ollama.py, tests/test_pictures.py, tests/test_questions.py, tests/test_refs.py, tests/test_refs_cli.py, tests/test_report.py, tests/test_script.py, tests/test_shots.py, tests/test_vault.py, tests/test_workflow.py -->

**Goal:** A newcomer can read `README.md` and see all four `vdlc-github` skills, their connections, a page-to-film walk, and a Cartoon section, while the engine reference below `## What it does` stays unchanged apart from that insertion.

**Changes:**
- `README.md`: keep the title and opening paragraph exactly as they are. Immediately after the opening paragraph and before `## What it does`, insert exactly these sections in this order:

````markdown
## The skills

The `vdlc-github` plugin has four skills. Use them in this order when you start from a film idea; each one can also be used on its own.

| Skill | What it makes |
| :-- | :-- |
| `vdlc-github-setup` | A studio repository ready for the other skills: `cards/`, workflow callers, secrets and variables. |
| `vdlc-github-book` | A picture book from a notebook or a written story: `book/<story-name>.pdf` and `book/book.json`. |
| `vdlc-github-cartoon` | A cartoon from a finished picture book: added lines, voices, camera moves, sound and a film. |
| `vdlc-github-show` | A staged show from a finished book or cartoon, with voices and a stage the camera can move through. |

**`vdlc-github-setup`** — **When to use:** you have a new studio repository and no `cards/` or workflow yet. **What to say:** “Set up this repository for VDLC.” **What it gives back:** a `cards/` folder, `.github/workflows/vdlc-book.yml`, optional cartoon and show callers, and a checklist of secrets and variables. **What only a person decides:** which secrets exist, who may review, and whether the repository is public.

**`vdlc-github-book`** — **When to use:** you have a notebook photo, a written story, or a film folder that needs a picture book. **What to say:** “Make a picture book from this notebook” or “Make a picture book from this story.” **What it gives back:** `story.canvas`, `book/script.json`, reference sheets, panel pictures, `book/<story-name>.pdf` and `book/book.json`, with a review gate between stages. **What only a person decides:** the story, the pictures, the wording and the quality-control answers.

**`vdlc-github-cartoon`** — **When to use:** a picture book exists and you want a film made from it. **What to say:** “Make a cartoon from this book” or start the cartoon workflow with the film's folder name. **What it gives back:** added lines marked `"added": true`, a numbered script, voices, camera moves, sound and `films/<film>/cartoon/` with stills and a film in the work folder. **What only a person decides:** which added lines stay, the acting notes and the final film.

**`vdlc-github-show`** — **When to use:** you want a staged show from a finished book or cartoon. **What to say:** “Make a show from this book” or “Make a show from this cartoon.” **What it gives back:** a staged performance with voices and a camera that can move through the stage. **What only a person decides:** the cast, the stage and whether the show is good enough to share.

## How they connect

The four skills sit above one studio repository. The setup skill writes the cards and workflow callers; the book skill writes `book/book.json`; the cartoon skill reads that book and writes the cartoon's script, acting and film; the show skill can read either the book or the cartoon. The engine package `vdlc` is called by the workflows, and `studio` is the content repository where `films/` lives.

```mermaid
flowchart TD
    setup[vdlc-github-setup] -->|cards and callers| studio[studio]
    studio -->|films| book[vdlc-github-book]
    studio -->|films| cartoon[vdlc-github-cartoon]
    studio -->|films| show[vdlc-github-show]
    book -->|book.json| cartoon
    cartoon -->|cartoon files| show
    book -->|book.json| show
    book -->|calls| bookyml[vdlc-github-book.yml]
    cartoon -->|calls| cartoonyml[vdlc-github-cartoon.yml]
    bookyml -->|python -m vdlc| engine[vdlc]
    cartoonyml -->|python -m vdlc cartoon| engine
    engine -->|outputs| studio
```

## From a page to a film

Start with a page: a notebook spread, a sketch, or a written scene. Run `vdlc-github-setup` once in a new studio repository to create `cards/` and the workflow callers. Put the page in `films/<film>/sources/`, then run `vdlc-github-book`; it reads the page, writes `book/script.json`, draws the reference sheets and panel pictures, and lays out `book/<story-name>.pdf`. Review the book at the quality-control gate.

When the book is finished, run `vdlc-github-cartoon` with the film's folder name. It reads the book's words and pictures, asks Ollama for added lines marked `"added": true`, and opens a pull request with a numbered script and a still of each picture. Reply with `/line`, `/lines`, `/acting` or `/film` to change the lines, plan the camera and movement, or record the voices and render the film. A person approves the lines before anything is recorded or filmed. The film goes to `films/<film>/cartoon/` on the branch `cartoon/<film>`.

Finally, run `vdlc-github-show` on the book or the cartoon to stage it as a show. The same cast and stage can be used by both the book and the cartoon.
````

- `README.md`: immediately before `## Exit codes and costs`, and after the section that currently precedes it, insert exactly:

````markdown
## Cartoon

The **VDLC Cartoon** workflow (`.github/workflows/vdlc-github-cartoon.yml`) turns a finished picture book in `films/<film>/book/` into a film. It reads the book's script and illustrations, asks Ollama for added lines marked `"added": true`, waits for a person to approve them, records the voices, plans the camera and movement, adds sound and renders `films/<film>/cartoon/`. The book's words are kept word for word; the fallback has no added lines, so a film is always possible. Start it from an issue labelled `vdlc-cartoon` or by running the workflow with the film's folder name. See [`docs/vdlc-cartoon.md`](docs/vdlc-cartoon.md) for the full flow, commands and rules.
````

- `README.md`: do not change any other line from `## What it does` through the end of the file. The only allowed change below `## What it does` is the inserted `## Cartoon` block above `## Exit codes and costs`.

- `tests/test_readme.py`: ensure `import re` is present at the top; add it only if it is missing.

- `tests/test_readme.py`, existing `def test_h2_headings_in_order()`: keep the body and assertion shape unchanged. In its expected H2 heading list, insert `"The skills"`, `"How they connect"`, `"From a page to a film"` immediately before `"What it does"`, and insert `"Cartoon"` immediately before `"Exit codes and costs"`. Leave every other expected heading and every other line of the test unchanged.

- `tests/test_readme.py`, add these tests exactly:

```python
def test_skills_section_names_every_skill() -> None:
    skills = _section("The skills")
    for name in ("vdlc-github-setup", "vdlc-github-book", "vdlc-github-cartoon", "vdlc-github-show"):
        assert name in skills, f"{name} is not named in ## The skills"


def test_skills_table_has_exactly_four_skill_rows() -> None:
    section = _section("The skills")
    rows = re.findall(
        r"^\|\s*`?(vdlc-github-(?:setup|book|cartoon|show))`?\s*\|",
        section,
        re.MULTILINE,
    )
    assert rows == [
        "vdlc-github-setup",
        "vdlc-github-book",
        "vdlc-github-cartoon",
        "vdlc-github-show",
    ]


def test_skills_paragraphs_have_all_lead_ins() -> None:
    section = _section("The skills")
    for name in ("vdlc-github-setup", "vdlc-github-book", "vdlc-github-cartoon", "vdlc-github-show"):
        start = section.index(f"**`{name}`**")
        end = section.find("\n\n**`", start + 1)
        paragraph = section[start:] if end == -1 else section[start:end]
        for lead in ("When to use", "What to say", "What it gives back", "What only a person decides"):
            assert lead in paragraph, f"{name} paragraph is missing {lead}"


def test_how_they_connect_has_one_mermaid_block_naming_all() -> None:
    section = _section("How they connect")
    blocks = re.findall(r"```mermaid\n(.*?)```", section, re.DOTALL)
    assert len(blocks) == 1
    diagram = blocks[0]
    for name in (
        "vdlc-github-setup",
        "vdlc-github-book",
        "vdlc-github-cartoon",
        "vdlc-github-show",
        "vdlc-github-book.yml",
        "vdlc-github-cartoon.yml",
        "vdlc",
        "studio",
    ):
        assert name in diagram, f"{name} is not named in the Mermaid diagram"
    assert "-->" in diagram


def test_from_page_to_film_names_all_skills() -> None:
    section = _section("From a page to a film")
    for name in ("vdlc-github-setup", "vdlc-github-book", "vdlc-github-cartoon", "vdlc-github-show"):
        assert name in section


def test_cartoon_section_links_to_cartoon_docs() -> None:
    section = _section("Cartoon")
    assert "docs/vdlc-cartoon.md" in section
```

**Definition of done:**
- [ ] `tests/test_readme.py`, `test_h2_headings_in_order`: proves spec behaviour 1 and the Cartoon position in behaviour 7; the expected H2 list has `The skills`, `How they connect`, `From a page to a film` before `What it does`, and `Cartoon` before `Exit codes and costs`.
- [ ] `tests/test_readme.py`, `test_skills_section_names_every_skill`: proves spec behaviour 9 and the intent check that every skill is named; asserts all four exact skill names appear in `_section("The skills")`.
- [ ] `tests/test_readme.py`, `test_skills_table_has_exactly_four_skill_rows`: proves spec behaviour 2; the table row regex returns exactly the four skill names in order.
- [ ] `tests/test_readme.py`, `test_skills_paragraphs_have_all_lead_ins`: proves spec behaviour 3; each of the four skill paragraphs contains `When to use`, `What to say`, `What it gives back` and `What only a person decides`.
- [ ] `tests/test_readme.py`, `test_how_they_connect_has_one_mermaid_block_naming_all`: proves spec behaviours 4 and 5; exactly one `mermaid` fenced block exists and its text names all four skills, `vdlc-github-book.yml`, `vdlc-github-cartoon.yml`, `vdlc` and `studio`, with at least one `-->`.
- [ ] `tests/test_readme.py`, `test_from_page_to_film_names_all_skills`: proves spec behaviour 6; the section names all four skills.
- [ ] `tests/test_readme.py`, `test_cartoon_section_links_to_cartoon_docs`: proves the link part of spec behaviour 7; `_section("Cartoon")` contains `docs/vdlc-cartoon.md`.
- [ ] All other pre-existing test functions in `tests/test_readme.py` pass unchanged.
- [ ] `README.md` from `## What it does` to EOF is byte-for-byte the approved version except for the inserted `## Cartoon` block: the Verify script strips `## Cartoon` from the new tail and compares it with `git show sdlc/030-vdlc-cartoon-piece-9-the-readme/approved:README.md`.

**Verify:**
```bash
python -m pytest tests/test_readme.py -v
python - <<'PY'
import subprocess
from pathlib import Path

tag = "sdlc/030-vdlc-cartoon-piece-9-the-readme/approved"
old = subprocess.check_output(["git", "show", f"{tag}:README.md"], text=True)
new = Path("README.md").read_text(encoding="utf-8")

old_tail = old[old.index("## What it does"):]
new_tail = new[new.index("## What it does"):]

start = new_tail.index("## Cartoon")
end = new_tail.index("## Exit codes and costs")
stripped = new_tail[:start] + new_tail[end:]

assert stripped == old_tail, "engine reference changed below ## What it does"
PY
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The new H2 sections are placed after `## What it does` instead of before it, or `## Cartoon` is not immediately before `## Exit codes and costs`; caught by `test_h2_headings_in_order` and the Verify comparison script.
- The Mermaid section accidentally contains a second fenced code block or lacks a required name; caught by `test_how_they_connect_has_one_mermaid_block_naming_all`.
- The table row regex does not match because the README table formatting differs from the planned backtick-and-pipe shape; caught by `test_skills_table_has_exactly_four_skill_rows`.
- A skill paragraph is split or renamed so the lead-in test cannot find it; caught by `test_skills_paragraphs_have_all_lead_ins`.
- The `## Cartoon` insertion changes nearby whitespace or another line below `## What it does`; caught by the `git show` comparison in Verify.

## Open questions
- The exact existing H2 expected list in `test_h2_headings_in_order` is not reproduced in Facts; assumption: the builder inserts the four named headings at the stated positions and leaves every other expected entry unchanged.
- The approved tag must be available to `git show` during Verify; assumption: the pipeline creates `sdlc/030-vdlc-cartoon-piece-9-the-readme/approved` before the build as stated in Feature.
- No archify setup is present; assumption: the committed diagram is Mermaid text, as the spec allows.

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

