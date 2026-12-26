<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-3@d609d72 -->
# Intent: The explain page

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem

People who receive an explained repository get a checked map, but no readable guide they can follow. The map’s facts, links, decisions and first-day instructions are only usable by someone who already knows the map’s shape. Turning that map into a page by hand costs the owner time and makes the pull request hard to review. This piece adds the page that makes the approved map usable and reviewable without another model call.

## Outcome

A `page` command uses only the existing map to write `docs/explain/README.md` in the agreed order: what it is for; the journey as a Mermaid diagram; a table of parts with plain words, then folder and links to the lines at the map’s commit; who decides; “Your first day” with run, test, read first and where a change goes; words to know; what was left out or is unclear; and the commit. The same run prepares the pull request text: the claims to check with their links, `unclear` ones first, the lines of both films with numbers, the stills, and the replies. The page module is `vdlc_explain/page.py`; it reads the map alone and calls no model.

## Done when

- The `page` command writes `docs/explain/README.md` from a usable map without a model call.
- The README follows the required order, including a Mermaid journey, a parts table with plain words then folder and line links at the map’s commit, decisions, first-day guidance for run, test, read first and where a change goes, words to know, and left-out or unclear items.
- The pull request text lists claims with their links, `unclear` claims first, the numbered lines of both films, the stills, and the replies.
- Tests cover labels with quotes, bars and brackets, and a map without `start`, `decisions` or a journey.
- The existing tests still pass.

## Not in scope

- Rebuilding, rechecking or repairing the map, quoting source files, or judging claims with a model.
- Posting or commenting on the pull request; this piece prepares the page and the pull request text only.
- Changing `vdlc/`, `vdlc_cartoon/`, workflows, templates, requirements or shows.
- Other languages, a 20-second teaser, several guides in one repository, and watching for changes by itself.

## Open questions

- The design’s phrase “the lines of both films” is not defined for the explain map; assumption: the pull request text reproduces the approved piece-3 section and shows only line and still material the map actually supplies, marking anything absent as unclear rather than inventing it.
- Where the pull request text lives and whether the command posts it; assumption: the command prepares the text only, and no GitHub call is added.
- What “labels with quotes, bars and brackets” means; assumption: tests prove generated Markdown and Mermaid labels stay correct when they contain those characters.
- What happens when the map is missing or unusable; assumption: `page` refuses and reports what is missing, using the map’s usability check, rather than writing a partial guide.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-explain.md#rules-for-every-piece`
- `docs/vdlc-explain.md#facts-the-plan-must-not-guess`
- `docs/vdlc-explain.md#done`
- `docs/vdlc-explain.md#piece-3`

