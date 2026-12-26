# Build log

## Phase 1: Select scenes and check one line

Status: done.

Code chooses the scenes of each film from the map (`scenes`), and every line a model writes is checked against its scene (`check_line`): claims, numbers, names, words for developers, what nobody can say aloud, length. `arrange` puts a whole answer in order, `plain_lines` says a scene in the map's own sentences.

Deviations: a scene is a dict with its parts and claims, not only a name, because the checks and the drawings need both. A belt is split at a decision (belt:1, gate:1, belt:2) so that the film stops where somebody decides. `check_line` also takes the scene and the known words, worked out once for a film. `arrange` and `plain_lines` are built here instead of in phase 2: the rules for a whole scene belong to the checks.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.

## Phase 2: Write both films with model answers or map-sentence fallback

Status: done.

`lines_repo` asks for each film's lines, asks once more with the reasons when a rule is broken, and then keeps the good scenes and says the others in the map's own words. The files are docs/explain/everyone.json and developer.json, with numbers that run on through both. `check_lines` finds lines that a newer map no longer supports.

Deviations: check_lines does not count a film's words again, because the owner may answer with a longer line; `arrange` keeps the limit for a model's lines. A missing traveller is the map's own check (`usable`).

Checked with `sdlc_stage.py verify --phase 2`: exit code 0.

## Phase 3: Add the `lines` command, replies and `--for`

Status: done.

`python -m vdlc_explain lines [--note TEXT] [--reply ROWS] [--for everyone|developer|both]`. A reply is one or several rows "/line 3 new words" or "/line 3 drop": all of them or none.

Deviations: without --for, the films that already have lines are written again, or both when there are none, so that a note never brings back a film the owner did not want. "/lines note" reaches the command as --note: the workflow takes the reply apart. `edit` is its own function, because the cartoon's knows no films.

Checked with `sdlc_stage.py verify --phase 3 --full`: exit code 0.
