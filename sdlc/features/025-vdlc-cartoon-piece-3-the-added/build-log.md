# Build log

## Phase 1: Book lines and script helpers

Status: done.

The book's narration and spoken lines, numbered, as the film's words, and `script.md` that shows them.

Deviations: the tests have names of their own; each behaviour of the plan's list is in one of them.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.

## Phase 2: Arrange structural rules

Status: done.

`arrange` puts the model's answer together from the book's own lines: every picture and every line once, narration in its place, spoken lines in their scene.

Deviations: the reasons are plain sentences, because the author and the model read them, not rule names with a prefix.

Checked with `sdlc_stage.py verify --phase 2`: exit code 0.

## Phase 3: Added-line content, speaker and duration rules

Status: done.

An added line has a known speaker, few words that a person says, and a film that stays short.

Deviations: none beyond phase 2's.

Checked with `sdlc_stage.py verify --phase 3`: exit code 0.

## Phase 4: Edit, lines_film, retry/fallback and CLI

Status: done.

The command `lines` asks Ollama once, tells it once what it broke, and otherwise films the book's words. The author changes or drops one line with `/line`.

Deviations: after a note `source` is still `ollama`, because Ollama wrote the lines; `edited` means a person did.

Checked with `sdlc_stage.py verify --phase 4 --full`: exit code 0.
