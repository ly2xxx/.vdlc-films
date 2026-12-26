# Build log

## Phase 1: Select scenes and check one line

Status: done.

Code chooses the scenes of each film from the map (`scenes`), and every line a model writes is checked against its scene (`check_line`): claims, numbers, names, words for developers, what nobody can say aloud, length. `arrange` puts a whole answer in order, `plain_lines` says a scene in the map's own sentences.

Deviations: a scene is a dict with its parts and claims, not only a name, because the checks and the drawings need both. A belt is split at a decision (belt:1, gate:1, belt:2) so that the film stops where somebody decides. `check_line` also takes the scene and the known words, worked out once for a film. `arrange` and `plain_lines` are built here instead of in phase 2: the rules for a whole scene belong to the checks.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.
