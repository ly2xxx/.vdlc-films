# Build log

## Phase 4: The timeline and the explain workflow

Status: done.

`timeline(made, film, lines, recorded)` places the scenes, lines, captions, sounds and the moment each claim is told; `silent(lines)` guesses the length of a line from its words. explain-tests.yml runs the guide's tests with the cartoon's packages, the shows' engine and Chrome.

Deviations: this phase is built first, because the drawings and the stills are made from the timeline (the design says so too). The plan it returns is a list of scenes with their cues, lines and captions, not a list of stills, so that the films of piece 6 use the same one. The workflow fails when a package is missing instead of skipping a test.

Checked with `sdlc_stage.py verify --phase 4`: exit code 0.
