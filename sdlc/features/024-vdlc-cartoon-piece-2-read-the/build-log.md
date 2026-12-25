# Build log

## Phase 1: Read the finished book

Status: done.

`read_book` gives a finished book as panels with their words and drawings, and the command says to finish a book that isn't. The naming comes in phase 3.

Deviations: the message is a row of the usual report on stdout, like every `vdlc` command, not a line on stderr. A panel's `props` are the cards' names; the book's `form` text is not needed.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.
