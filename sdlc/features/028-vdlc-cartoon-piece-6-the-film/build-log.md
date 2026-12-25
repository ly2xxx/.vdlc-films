# Build log

## Phase 1: The stage: people, props and the camera

Status: done.

`vdlc_cartoon/stage.py`: `Stage(book, cast, acting, plan).svg(t)` draws any second of the film: the page with its background continued, legs for people whom the book ends at the waist, breathing, blinking, mouths that follow the sound, every cue, and the camera.

Deviations: the plan puts captions and cards here and the cues in phase 2; it is the other way round, because the camera and the people decide where a caption can go. The book is read with piece 2's `read_book`, which gives the drawings, not with a second reader. The frame's inside is returned, without the `<svg>` tag, for the page that Chrome keeps open. The drawings carry no `data-` marks for the tests; the tests ask the stage's own objects. A creature that nobody named takes the missing speaker only when it has two eyes and a mouth, as the design says, never an `extra-N` person.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.

## Phase 2: The stage: captions and cards

Status: done.

Captions in at most two rows with the spoken word lit and the speaker's name above, the title card, the end card and the dark between scenes. The tests look at every half second of the three books.

Deviations: the order of phases 1 and 2, as phase 1 says. A caption row is as long as fits in 1040 pixels, measured with the font, not 18 characters.

Checked with `sdlc_stage.py verify --phase 2`: exit code 0.

## Phase 3: Chrome shooting and review stills

Status: done.

`vdlc_cartoon/frames.py`: `shoot(stage, moments)` draws on up to four pages of Chrome at once, and `stills_film` writes a picture of every panel without any sound.

Deviations: `shoot` takes the moments with the files to write and leaves the pictures on the disk, because a two-minute film has 3,000 frames; four pages draw at the same time instead of in turn; a still is taken 60 per cent into its picture, when everybody is in place, not at its first moment, which can be dark.

Checked with `sdlc_stage.py verify --phase 3`: exit code 0.

## Phase 4: Film render and the film command

Status: done.

`film_film` draws every frame and joins them with the sound through the shows' `film.render`; the command `film` takes `--out` and `--stills`.

Deviations: the video is named after the film's folder (`field-snail-cartoon.mp4`), the design's story name; missing sound says to run the sound step first; the shows' real code is used in the tests where it is installed, with the drawing and the joining faked once and real once.

Checked with `sdlc_stage.py verify --phase 4 --full`: exit code 0.
