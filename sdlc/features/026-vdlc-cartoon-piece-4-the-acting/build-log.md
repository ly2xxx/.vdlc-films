# Build log

## Phase 1: Validation and file reading

Status: done.

`check` gives every picture's camera and cues, or names the first thing that can't be played; `read_acting` checks an edited file again.

Deviations: `cast_of` gives the people and the things that may be named, and `check` gives the plan, as the design says; the plan's open questions are settled by the design and the files: the sounds are the nine of piece 5, `cast.json` has `panels.<id>.people` and `props`, a picture left out is a still one. The tests have names of their own; each behaviour is in one of them.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.

## Phase 2: Deterministic default plan

Status: done.

`default_plan` needs no model: people look at who speaks, moods set faces, the words of the narration make sounds, the camera follows `book/shots.json`.

Deviations: `read_shots` reads the real shape of `shots.json` (`panels[]` with `id` and `move`) and translates its moves (`zoom-in` is `push-in`).

Checked with `sdlc_stage.py verify --phase 2`: exit code 0.

## Phase 3: Model retry, keep, fallback, and command

Status: done.

The command `acting` keeps a plan that fits the lines, else asks Ollama, tells it once what it broke, and otherwise writes the simple plan.

Deviations: a kept file is left as it is, with its own `source`, not rewritten as `kept`: the author or Claude may have edited it.

Checked with `sdlc_stage.py verify --phase 3 --full`: exit code 0.
