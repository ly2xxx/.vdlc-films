# VDLC cartoon: status

Design: [`docs/vdlc-cartoon.md`](../../docs/vdlc-cartoon.md) · Base branch: `main` · State: complete

| Piece | Repository | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- | :-- |
| 1: Share the shows' voice | .vdlc-shows | none, built directly | none | [61](https://github.com/ly2xxx/.vdlc-shows/pull/61) | merged |
| 2: Read the book and find the people | .vdlc-films | `024-vdlc-cartoon-piece-2-read-the` | [166](https://github.com/ly2xxx/.vdlc-films/issues/166), [168](https://github.com/ly2xxx/.vdlc-films/issues/168) | [176](https://github.com/ly2xxx/.vdlc-films/pull/176) | merged |
| 3: The added lines | .vdlc-films | `025-vdlc-cartoon-piece-3-the-added` | [178](https://github.com/ly2xxx/.vdlc-films/issues/178) | [183](https://github.com/ly2xxx/.vdlc-films/pull/183) | merged |
| 4: The acting plan | .vdlc-films | `026-vdlc-cartoon-piece-4-the-acting` | [185](https://github.com/ly2xxx/.vdlc-films/issues/185) | [189](https://github.com/ly2xxx/.vdlc-films/pull/189) | merged |
| 5: Voices and sound | .vdlc-films | `027-vdlc-cartoon-piece-5-voices-and` | [191](https://github.com/ly2xxx/.vdlc-films/issues/191) | [196](https://github.com/ly2xxx/.vdlc-films/pull/196) | merged |
| 6: The film | .vdlc-films | `028-vdlc-cartoon-piece-6-the-film` | [198](https://github.com/ly2xxx/.vdlc-films/issues/198) | [203](https://github.com/ly2xxx/.vdlc-films/pull/203) | merged |
| 7: The workflow | .vdlc-films, yang_film_studio | `029-vdlc-cartoon-piece-7-the-workflow` | [205](https://github.com/ly2xxx/.vdlc-films/issues/205) | [210](https://github.com/ly2xxx/.vdlc-films/pull/210) | merged |
| 8: The skill | vdlc-plugin | none, built directly | none | [8](https://github.com/ly2xxx/vdlc-plugin/pull/8) | merged |
| 9: The README | .vdlc-films | `030-vdlc-cartoon-piece-9-the-readme` | [216](https://github.com/ly2xxx/.vdlc-films/issues/216), [218](https://github.com/ly2xxx/.vdlc-films/issues/218) | [221](https://github.com/ly2xxx/.vdlc-films/pull/221) | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

Decision (Yang, Dec 25, 2026): version B of the test, the book's words plus added lines.
Yang approved the design the same day, asked Claude to merge each piece when green, and
added piece 9.

## Next

Nothing: all nine pieces are merged.

## Deviations and follow-ups

- Piece 1 did not go through the SDLC Pipeline: that repository's pipeline can only quote
  documents of its own default branch, and this design is here. It has no Ollama plan or
  review; its evidence is its tests, and the hosts' lines compared sample by sample.
- Piece 2: Ollama's first plan guessed what the design left out (the shape of `book.json`,
  props without a mark) and lost the order of the shapes. The design now has the shapes a
  prototype proved on all 44 drawings, and the plan was made again.
- Piece 2, as built: the tests run on copies of the three real books, not invented ones;
  an unfinished book is a row of the report on stdout, not a line on stderr; two signs that
  disagree follow the design's order (label, shirt, card, speaker) without a conflict rule;
  a speaker without a card gets a name and a voice. Ollama's review could not see the code
  behind the 44 drawings of the diff, so the code has no second reading but its tests.
- Piece 3: Ollama's review wanted book lines never to move or carry a mood; the design lets
  a spoken line move within its scene, as Yang's version B does. After a note `source` stays
  `ollama`. Three of its remarks were right and are fixed after the merge: a speaker missing
  from a hand-edited `cast.json` is named instead of a crash, `www.` links are refused, and a
  line over 90 characters says so.
- Piece 4: the plan guessed the shape of `cast.json` and `shots.json` and a list of sounds,
  and said so; the files and the design decided. A kept `acting.json` is not rewritten.
- Piece 5: the plan guessed how the shows' code speaks, the package versions and the shape
  of `title`, and said so; the real code decided. `sound` without a recording says to run
  `voices` first.
- Piece 6: phases 1 and 2 changed places, because the camera decides where a caption can
  go; the tests ask the stage's objects, so the drawings carry no marks for them.
- Piece 7: the plan drew the stills before the acting and started `/line` at job 1; the
  design's order is built. The pull request's file, not the comment, says which branch and
  repository a reply belongs to.
- Piece 8, first real run: a close-up of a thing that comes later or moves showed the empty
  place. The camera now waits for it and follows it, and nothing slides off the page.
- Piece 8: a signature under a reply was read as part of the lines. What stands below a rule
  (`---`) is left out now, and a row that is no `/line` is named.
- Piece 8: somebody drawn elsewhere who speaks from behind a door is no longer taken for the
  picture's creature, and the camera finds a speaking thing where it has moved to.
- Piece 8: Field Snail went from the book to a video of 2:28 through the studio's workflow,
  [pull request 181](https://github.com/ly2xxx/yang_film_studio/pull/181). Claude looked at two
  moments of every line before filming, not at the video itself: the artifact can't be
  downloaded from a cloud session. Yang listens and compares it with the test.
- Piece 9: the first plan wrote the README's prose itself and guessed that a show is made from
  a book or a cartoon. The design now says what is true of each skill, and the plan was made
  again.
- Piece 9: each skill's lead-ins are a short list, not one long line; the diagram has a
  row for each product; the `## Cartoon` section is a full reference like its neighbours.
  Drawn with Mermaid: the archify skill was not installed.
