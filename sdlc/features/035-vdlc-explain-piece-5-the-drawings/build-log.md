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

## Phase 2: The Stage draws one still

Status: done.

`Stage(made, plan).svg(t)` draws any second of a film: door, belt, gate, talk, rooms, desk, end, with the traveller, who changes after each part, and the caption at the bottom. `moments(plan)` picks the seconds that show most.

Deviations: the plan is the timeline's. An unknown look of a part or a traveller can't reach the drawings (the map's check allows only the fixed ones); it would be drawn as a plain box. The tests draw the fullest and the emptiest maps there may be.

Checked with `sdlc_stage.py verify --phase 2`: exit code 0.

## Phase 3: The `stills` command

Status: done.

`python -m vdlc_explain stills [--out FOLDER]` draws a picture of each scene of the films that have lines.

Deviations: the pictures are JPEGs drawn by Chrome, like the frames of the film, not SVG files, so that the owner sees what the film will show. The folder is explain-work without --out, as in the design. Nothing refuses a folder inside the repository: the cartoon's and the shows' work folders are there too, and nothing in it is committed.

Checked with `sdlc_stage.py verify --phase 3 --full`: exit code 0.
