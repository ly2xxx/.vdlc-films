# Build log

## Phase 1: The stage: people, props and the camera

Status: done.

`vdlc_cartoon/stage.py`: `Stage(book, cast, acting, plan).svg(t)` draws any second of the film: the page with its background continued, legs for people whom the book ends at the waist, breathing, blinking, mouths that follow the sound, every cue, and the camera.

Deviations: the plan puts captions and cards here and the cues in phase 2; it is the other way round, because the camera and the people decide where a caption can go. The book is read with piece 2's `read_book`, which gives the drawings, not with a second reader. The frame's inside is returned, without the `<svg>` tag, for the page that Chrome keeps open. The drawings carry no `data-` marks for the tests; the tests ask the stage's own objects. A creature that nobody named takes the missing speaker only when it has two eyes and a mouth, as the design says, never an `extra-N` person.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.
