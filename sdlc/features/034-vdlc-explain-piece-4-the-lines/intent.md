<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-4@788b838 -->
# Intent: Explain piece 4 — the lines

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The explain guide can already make a page from a map, but it has no reviewable words for a film. Without this piece, a reader who does not code and a new developer on their first day get no short script, and the owner cannot approve what a film will say before recording. Letting a model write freely would risk invented facts, paths in the everyone film, overlong lines or unsafe text, with no code check to catch it.

## Outcome
A usable map can be turned into reviewable film lines for `everyone` and `developer`. This belongs in `vdlc_explain/lines.py` and is exposed as the `lines` command with `--note`, `--reply` and `--for`. Code chooses the scenes and their order from the map; the model only supplies words for those scenes; code rejects lines that fail the map and style checks, and after two failed model answers the film uses the map's own plain or dev sentences without jokes. The result is written under `docs/explain/` as `everyone.json` and `developer.json`, each shaped as `{"film", "lines"}`.

## Done when
- Running `lines` writes the chosen film files under `docs/explain/`: `everyone.json` and/or `developer.json`, each shaped as `{"film", "lines"}`, with line objects `{id, scene, who, text, mood, from, joke}` and ids continuing across both films.
- Code chooses the scenes from the map in the approved order (`door`, `belt`, `gate`, `talk`, `rooms`, `end`), leaves out a scene whose facts are missing, gives `rooms` up to three previously unseen parts without paths for everyone and the folders for a developer, and puts `desk` before `end` only in the developer film.
- Lines use the calm narrator and the traveller; every non-joke line names the claims it tells, a joke states no fact, and text checks enforce map-only numbers, names and paths, at most 14 words a sentence, at most 150 words for everyone and 250 for developers, and no paths, commands or unexplained terms for everyone.
- `--note`, `--reply` (`/line 3 …`, `/line 3 drop`, `/lines note`) and `--for everyone|developer|both` behave as in the cartoon, and after two model failures the film falls back to the map's own `plain` or `dev` sentences with no jokes.
- The existing tests still pass.

## Not in scope
- Recording voices, mixing sound, drawing stages, shooting frames, rendering films or posting videos. Piece 4 only writes the line files; later steps make the films that have lines.
- Changes to `vdlc/`, `vdlc_cartoon/`, their workflows, templates, requirements, or the shows; changes to the existing map and page from pieces 2 and 3.
- Other languages, a 20-second teaser, several guides in one repository, and watching a repository for changes by itself.
- Any factual claim that is not in the map, or softening a claim that failed a check into a guess.

## Open questions
- The design does not say what `--for` does when omitted. Assumed `both`, so both films' lines are written.
- The design gives 150 and 250 word limits without saying per film or per line. Assumed total words per film, with the 14-word limit applied per sentence.
- The design does not define how a joke is recognised. Assumed `joke` marks the line and its `from` is empty; code rejects any factual claim in it.
- The design does not say what happens if the map has no traveller for the two-speaker rule. Assumed the run stops as an input error rather than inventing a speaker.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-explain.md#rules-for-every-piece`
- `docs/vdlc-explain.md#facts-the-plan-must-not-guess`
- `docs/vdlc-explain.md#done`
- `docs/vdlc-explain.md#piece-4`

