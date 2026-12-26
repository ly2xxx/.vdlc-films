# Build log

## Phase 1: Voices recording and the `voices` command

Status: done.

`voices_repo` records every line of the films that have lines, with the cartoon's voices, into voice/ and voices.json, which also keeps the text that was recorded. Lines that the map no longer supports are named and nothing is recorded.

Deviations: no lines at all is an input error (exit code 2), as in the other commands, not an empty report. Tests that need the sound packages are skipped one by one without them; explain-tests.yml, which has them, runs them all.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.
