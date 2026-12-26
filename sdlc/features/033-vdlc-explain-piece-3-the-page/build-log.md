# Build log

## Phase 1: README rendering

Status: done.

`page(made)` writes the guide's page from the map alone: what it is for, the way through as a Mermaid diagram, the parts, who decides, the first day, words to know, what was left out, the commit. Every text of the map is escaped for Markdown, code or Mermaid.

Deviations: the function is `page`, not `readme`, and it reads the map as the dict it is, without the duck-typed fields. A heading is left out with its section when the map has nothing for it, instead of an empty table. Text is escaped with backslashes and, in Mermaid, with character numbers, instead of HTML entities. Without a journey but with links there is still a diagram; without links there is none. What is unclear is marked (?) where it stands. Tests use a checked map of the invented repository, not a SimpleNamespace.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.
