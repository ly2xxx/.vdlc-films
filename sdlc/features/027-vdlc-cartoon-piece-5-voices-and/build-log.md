# Build log

## Phase 1: Timeline placement

Status: done.

`vdlc_cartoon/timeline.py` puts the lines, pictures and sounds on one timeline in plain Python, and `silent(script)` stands in for the recording.

Deviations: `title` is the number of seconds of the title card (2.4), as the next pieces need it, not a small object; the word a cue waits for is searched in the whole line with `acting.said`, as piece 4 checks it, so words that cross two sentences are found. The tests of the plan are here under other names.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.
