# Build log

## Phase 1: Timeline placement

Status: done.

`vdlc_cartoon/timeline.py` puts the lines, pictures and sounds on one timeline in plain Python, and `silent(script)` stands in for the recording.

Deviations: `title` is the number of seconds of the title card (2.4), as the next pieces need it, not a small object; the word a cue waits for is searched in the whole line with `acting.said`, as piece 4 checks it, so words that cross two sentences are found. The tests of the plan are here under other names.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.

## Phase 2: Voice choice and recording

Status: done.

`vdlc_cartoon/voices.py` gives everybody a voice of their own and records every line with the shows' voice code; the tests hum instead of speaking.

Deviations: the plan guessed how the shows' code speaks (an open question in it). `speakers(voices)` gives one `speak(text, pace)` for each person, which is what `voice.model` and `voice.narrator` really offer; numpy and soundfile, which the design names, do the sound work instead of the standard library; the root is found from the film's folder. The tests are skipped, not left out, without the packages, because pytest fails a file with no tests.

Checked with `sdlc_stage.py verify --phase 2`: exit code 0.

## Phase 3: Deterministic sound and mix

Status: done.

`vdlc_cartoon/sound.py` makes piece 4's nine sounds and quiet music from noise and tones, and mixes them with the voices through the shows' `film.loud`; every line gets its first frame and its mouth.

Deviations: the sounds take no arguments and are numpy arrays; `SOUNDS` gives a function for each name; the loudness always comes from the shows' engine, with no second way of doing it; without a recording the command says to run the voices step first instead of writing a film without speech.

Checked with `sdlc_stage.py verify --phase 3`: exit code 0.

## Phase 4: Commands, pinned dependencies and CI

Status: done.

The commands `voices` and `sound`, the pinned `requirements-cartoon.txt`, the shared preparation step and the workflow that runs the cartoon's tests with everything installed.

Deviations: the versions are the ones the shows use and the prototype proved, not the plan's guesses, which it lists as an open question; GitHub's actions are pinned to commits like the other workflows; the shows' engine goes beside the checkout, not into it. A command without its packages says which file to install.

Checked with `sdlc_stage.py verify --phase 4 --full`: exit code 0.
