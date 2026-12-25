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
