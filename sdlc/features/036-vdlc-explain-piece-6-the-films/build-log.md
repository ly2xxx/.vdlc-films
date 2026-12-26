# Build log

## Phase 1: Voices recording and the `voices` command

Status: done.

`voices_repo` records every line of the films that have lines, with the cartoon's voices, into voice/ and voices.json, which also keeps the text that was recorded. Lines that the map no longer supports are named and nothing is recorded.

Deviations: no lines at all is an input error (exit code 2), as in the other commands, not an empty report. Tests that need the sound packages are skipped one by one without them; explain-tests.yml, which has them, runs them all.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.

## Phase 2: Sound mix, timeline guard and the `sound` command

Status: done.

`sound_repo` places the voices with the timeline, adds the effects and a small tune that is softer while somebody speaks, and writes <film>.wav and <film>.timeline.json with the mouth of each line. A line changed since its recording stops it.

Deviations: the mix is its own function on the cartoon's sounds and the shows' loudness, because the cartoon's reads a book's acting plan. A stale line or a missing recording is an input error (exit code 2).

Checked with `sdlc_stage.py verify --phase 2`: exit code 0.

## Phase 3: Film rendering, media checks and the `film` command

Status: done.

`film_repo` draws every frame in Chrome with the cartoon's camera, joins them with the sound with the shows' renderer, makes a film over 10 MB smaller, and checks length, picture, sound and loudness.

Deviations: a film that is still too big, or long, is a warning and is kept: it can be downloaded, only not attached to a comment. One without picture, sound or its whole length fails. The loudness is reported; the mix sets it.

Checked with `sdlc_stage.py verify --phase 3`: exit code 0.

## Phase 4: Lazy imports and unchanged old parts

Status: done.

The command line and every command but voices, sound and film run in a Python where numpy, scipy, soundfile, the shows' engine and Playwright can't be found.

Deviations: no test compares the old parts with the approved tag, because a checkout on GitHub has no tags; the pipeline's scope check proves that only this plan's files changed.

Checked with `sdlc_stage.py verify --phase 4 --full`: exit code 0.
