# Build log

## Phase 1: Newcomer sections and checks

Status: done.

The README now opens for somebody who has never seen the project: the four skills, one Mermaid diagram of how they connect, and the road from a page to a film. The engine's reference is untouched.

Files: `README.md`, `tests/test_readme.py`.

Deviations: each skill's four lead-ins are a short list under its paragraph, not one long line, because a line with four parts is hard to read; the test reads them there. The diagram has a row for each of the three products instead of the plan's flat chart. One test more: a show needs no book and no cartoon.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.
