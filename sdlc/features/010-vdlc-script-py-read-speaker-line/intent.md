<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea@50b0ccf -->
# Intent: Parse speaker dialogue bullets and match spoken lines

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The script stage currently reads Dialogue bullets as raw text, so bullets written as `- Speaker: line (gloss)` and parenthesized stage directions are treated as lines the model must reproduce. This makes the expected dialogue differ from the spoken line the model should match, causing valid script replies to be rejected or dialogue text to carry speaker, gloss, and stage-direction noise. Writers and reviewers therefore cannot rely on the script stage to accept dialogue written in the film’s normal dialogue format.

## Outcome
In `vdlc/script.py`, Dialogue bullets in the form `- Speaker: line (gloss)` are read as a speaker plus the spoken line, parenthesized stage-direction bullets are ignored, and the model’s dialogue is matched against the spoken line only. As a result, valid panel dialogue is compared with what is actually spoken, independent of speaker labels, glosses, and stage directions.

## Done when
- Dialogue bullets in `- Speaker: line (gloss)` form yield the speaker and the spoken line, with the gloss not included in the spoken line.
- Dialogue bullets that are parenthesized stage directions are ignored when deriving expected dialogue.
- Panel dialogue validation compares the model’s spoken lines, in order, to the parsed spoken lines from the scene Dialogue bullets only.
- `tests/test_script.py` covers speaker/line/gloss parsing, stage-direction bullets, and matching on the spoken line only.
- The existing tests still pass.

## Not in scope
- Changing the script JSON or Markdown schema, or adding new dialogue fields.
- Supporting dialogue bullet formats other than `- Speaker: line (gloss)` or parenthesized stage-direction bullets.
- Changing non-dialogue validations, report formats, CLI behavior, or workflow files.

## Open questions
- The idea names `(gloss)` but not whether gloss text must be preserved or used. Assumed the gloss remains outside the spoken line and is not part of matching; existing gloss validation is unchanged.
- The idea says to ignore `(stage direction)` bullets but not how they are distinguished. Assumed a bullet whose text is a parenthesized stage direction is ignored; other malformed bullets keep current behavior.
- The idea does not define matching beyond “spoken line only.” Assumed order is preserved and comparison uses the parsed spoken-line text with existing exact-match semantics otherwise.

