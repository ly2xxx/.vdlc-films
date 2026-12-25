# Build log

## Phase 1: Read the finished book

Status: done.

`read_book` gives a finished book as panels with their words and drawings, and the command says to finish a book that isn't. The naming comes in phase 3.

Deviations: the message is a row of the usual report on stdout, like every `vdlc` command, not a line on stderr. A panel's `props` are the cards' names; the book's `form` text is not needed.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.

## Phase 2: Recover people and parts

Status: done.

`figures` finds the people of a drawing, marks every part that can move and leaves the picture as it is; `plain` takes the marks off again.

Deviations: the tests run on copies of the three real books from the studio, as the design asks, not on invented ones. `mouth` is true or false and `eyes` a number, because the marks in the drawing already say which shapes they are; `arms` holds points for the same reason.

Checked with `sdlc_stage.py verify --phase 2`: exit code 0.

## Phase 3: Name people and write cast

Status: done.

`cast_film` names the people and the speakers and writes `cartoon/cast.json`; what nobody can name is `extra-N` with a `warn` row.

Deviations: when two signs disagree the design's order decides, so no conflict rule. A speaker without a card, such as Co-worker 1, gets a voice and a name too. `read_cast` raises when there is no file, because every later step needs it. `build` returns the cast alone; the rows come from the names.

Checked with `sdlc_stage.py verify --phase 3`: exit code 0.

## Phase 4: Prove the three books and imports

Status: done.

The three books are named as a whole, 65 people in 36 of 44 pictures, and `vdlc` never loads the cartoon.

Deviations: importing the book's own module loads `vdlc.ollama` through `vdlc`, so the test forbids a browser and voice packages instead. No network test: nothing here opens a connection. The plan left out `tests/cartoon/__init__.py`, without which pytest refuses two files called `test_book.py`; it went into main by its own pull request.

Checked with `sdlc_stage.py verify --phase 4 --full`: exit code 0.
