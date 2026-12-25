# Build log

## Phase 1: Book lines and script helpers

Status: done.

The book's narration and spoken lines, numbered, as the film's words, and `script.md` that shows them.

Deviations: the tests have names of their own; each behaviour of the plan's list is in one of them.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.

## Phase 2: Arrange structural rules

Status: done.

`arrange` puts the model's answer together from the book's own lines: every picture and every line once, narration in its place, spoken lines in their scene.

Deviations: the reasons are plain sentences, because the author and the model read them, not rule names with a prefix.

Checked with `sdlc_stage.py verify --phase 2`: exit code 0.
