# Build log

## Phase 1: README rendering

Status: done.

`page(made)` writes the guide's page from the map alone: what it is for, the way through as a Mermaid diagram, the parts, who decides, the first day, words to know, what was left out, the commit. Every text of the map is escaped for Markdown, code or Mermaid.

Deviations: the function is `page`, not `readme`, and it reads the map as the dict it is, without the duck-typed fields. A heading is left out with its section when the map has nothing for it, instead of an empty table. Text is escaped with backslashes and, in Mermaid, with character numbers, instead of HTML entities. Without a journey but with links there is still a diagram; without links there is none. What is unclear is marked (?) where it stands. Tests use a checked map of the invented repository, not a SimpleNamespace.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.

## Phase 2: Pull-request text

Status: done.

`pull_text(made, films, stills)` lists every claim with its links, the unclear ones first, then the numbered lines of the films, the stills and the replies. `film_lines(root)` reads the lines that are written.

Deviations: films and stills are arguments: with none (as until piece 4) their sections are absent instead of saying "unclear", and /line and /film are not offered. `/map` always is.

Checked with `sdlc_stage.py verify --phase 2`: exit code 0.

## Phase 3: `page` command and CLI

Status: done.

`python -m vdlc_explain page [--pull FILE] [--stills TEXT]` writes docs/explain/README.md without a model.

Deviations: the pull request's text goes to the file of --pull, for the workflow, instead of into the report. A broken map.json keeps read_map's own reason; one that lacks fields is an input error that points to check.

Checked with `sdlc_stage.py verify --phase 3 --full`: exit code 0.
