# Build log

## Phase 4: The timeline and the explain workflow

Status: done.

`timeline(made, film, lines, recorded)` places the scenes, lines, captions, sounds and the moment each claim is told; `silent(lines)` guesses the length of a line from its words. explain-tests.yml runs the guide's tests with the cartoon's packages, the shows' engine and Chrome.

Deviations: this phase is built first, because the drawings and the stills are made from the timeline (the design says so too). The plan it returns is a list of scenes with their cues, lines and captions, not a list of stills, so that the films of piece 6 use the same one. The workflow fails when a package is missing instead of skipping a test.

Checked with `sdlc_stage.py verify --phase 4`: exit code 0.

## Phase 1: Measure, shrink and fit a label

Status: done.

`width` measures text with the font it is drawn with, `fit` shrinks it to a minimum, then breaks it into rows, and `label` and `plate` draw it. Never cut, never wider than its shape.

Deviations: `phrases` is in timeline.py, because captions are timed. Texts are measured with the real font file (Vera Bold, which comes with reportlab), not with an average width. A label carries data-wide, the room it has, and the tests check every text against it.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.
